"""Suite de testes unitarios e de integracao do Amazfit GTS 4 — Antigravity Bridge."""

from __future__ import annotations

import http.client
import io
import json
import shutil
import ssl
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from server import cli
from server.antigravity_client import AntigravityClient
from server.bridge_server import create_server
from server.config import BridgeConfig, load_dotenv
from server.notifier import PushNotifier, split_ntfy_url
from server.security import (
    AuthRateLimiter,
    is_allowed_loopback_host,
    is_loopback_ip,
    sanitize_log_text,
    validate_token_for_bind,
)
from server.state import BridgeState


def _http_json(
    url: str,
    method: str = "GET",
    token: str | None = None,
    payload: dict | None = None,
    raw_body: bytes | None = None,
    extra_headers: dict[str, str] | None = None,
    timeout: float = 5.0,
) -> tuple[int, dict]:
    headers = dict(extra_headers or {})
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    data = raw_body
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return exc.code, json.loads(body) if body else {}


class MockConversationHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        return

    def do_POST(self) -> None:
        csrf = self.headers.get("x-antigravity-csrf-token", "")
        if csrf != "secret-csrf" or self.path != "/product.v1.ConversationService/ListConversations":
            self.send_response(403)
            self.end_headers()
            return
        body = json.dumps(
            {
                "conversations": [
                    {
                        "id": "conv-1",
                        "annotations": {"title": "Deploy API"},
                        "state": {"runState": "RUN_STATE_RUNNING", "summary": "Rodando testes"},
                    },
                    {
                        "id": "conv-2",
                        "annotations": {},
                        "state": {"runState": "RUN_STATE_IDLE", "summary": "Refatorar UI"},
                    },
                ]
            }
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class BridgeServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.token = "unit-test-token-999"
        self.config = BridgeConfig(
            host="127.0.0.1",
            port=0,
            token=self.token,
            approval_ttl_seconds=60,
            max_body_bytes=2048,
        )
        self.server = create_server(config=self.config, quiet_logs=True)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def test_health_endpoint_does_not_require_auth(self) -> None:
        code, data = _http_json(f"{self.base_url}/health")
        self.assertEqual(code, 200)
        self.assertTrue(data["ok"])
        self.assertEqual(data["service"], "agy-bridge")

    def test_auth_rejects_missing_and_wrong_token(self) -> None:
        code_missing, _ = _http_json(f"{self.base_url}/status")
        code_wrong, _ = _http_json(f"{self.base_url}/status", token="wrong-token")
        code_post_wrong, _ = _http_json(
            f"{self.base_url}/command",
            method="POST",
            token="wrong-token",
            payload={"action": "ping"},
        )
        self.assertEqual(code_missing, 401)
        self.assertEqual(code_wrong, 401)
        self.assertEqual(code_post_wrong, 401)

    def test_status_ping_and_watch_telemetry(self) -> None:
        code, st = _http_json(f"{self.base_url}/status?source=watch", token=self.token)
        self.assertEqual(code, 200)
        self.assertTrue(st["ok"])
        self.assertEqual(st["state"], "ready")
        self.assertIsNotNone(st["last_watch_seen_at"])

        code, ping = _http_json(
            f"{self.base_url}/command",
            method="POST",
            token=self.token,
            payload={"action": "ping", "source": "watch"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(ping["message"], "Conexao OK")

    def test_invalid_action_malformed_json_and_oversize_payload(self) -> None:
        code, data = _http_json(
            f"{self.base_url}/command",
            method="POST",
            token=self.token,
            payload={"action": "format_disk"},
        )
        self.assertEqual(code, 400)
        self.assertFalse(data["ok"])

        code_bad, _ = _http_json(
            f"{self.base_url}/command",
            method="POST",
            token=self.token,
            raw_body=b"{invalid json",
            extra_headers={"Content-Type": "application/json"},
        )
        self.assertEqual(code_bad, 400)

        oversize = b'{"action":"ping","pad":"' + (b"x" * 3000) + b'"}'
        code_big, _ = _http_json(
            f"{self.base_url}/command",
            method="POST",
            token=self.token,
            raw_body=oversize,
            extra_headers={"Content-Type": "application/json"},
        )
        self.assertEqual(code_big, 413)

    def test_approval_fifo_queue_confirm_cancel_and_delete(self) -> None:
        c1, a1 = _http_json(
            f"{self.base_url}/approvals",
            method="POST",
            token=self.token,
            payload={"title": "Deploy v1", "detail": "Producao"},
        )
        c2, a2 = _http_json(
            f"{self.base_url}/approvals",
            method="POST",
            token=self.token,
            payload={"title": "Deploy v2", "detail": "Staging"},
        )
        self.assertEqual(c1, 201)
        self.assertEqual(c2, 201)

        _, status = _http_json(f"{self.base_url}/status", token=self.token)
        self.assertEqual(status["state"], "pending")
        self.assertEqual(status["pending_count"], 2)
        self.assertEqual(status["active_approval"]["id"], a1["approval"]["id"])

        # Watch confirma o primeiro da fila
        code, res = _http_json(
            f"{self.base_url}/command",
            method="POST",
            token=self.token,
            payload={"action": "confirm", "source": "watch"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(res["approval"]["status"], "confirmed")
        self.assertEqual(res["pending_count"], 1)

        # Watch cancela o segundo por ID explicito
        code, res2 = _http_json(
            f"{self.base_url}/command",
            method="POST",
            token=self.token,
            payload={"action": "cancel", "approval_id": a2["approval"]["id"]},
        )
        self.assertEqual(code, 200)
        self.assertEqual(res2["approval"]["status"], "cancelled")
        self.assertEqual(res2["pending_count"], 0)

        # Remocao
        del_code, _ = _http_json(
            f"{self.base_url}/approvals/{a1['approval']['id']}",
            method="DELETE",
            token=self.token,
        )
        self.assertEqual(del_code, 200)

    def test_approval_long_poll_waits_for_watch_confirmation(self) -> None:
        result_box: dict = {}

        def requester() -> None:
            code, data = _http_json(
                f"{self.base_url}/approvals?wait=true&timeout=5",
                method="POST",
                token=self.token,
                payload={"title": "Liberar release?"},
                timeout=6.0,
            )
            result_box["code"] = code
            result_box["data"] = data

        worker = threading.Thread(target=requester)
        worker.start()

        # Aguarda a solicitacao entrar na fila
        for _ in range(30):
            _, st = _http_json(f"{self.base_url}/status", token=self.token)
            if st["pending_count"] == 1:
                break
            time.sleep(0.05)

        _http_json(
            f"{self.base_url}/command",
            method="POST",
            token=self.token,
            payload={"action": "confirm", "source": "watch"},
        )
        worker.join(timeout=4.0)

        self.assertFalse(worker.is_alive())
        self.assertEqual(result_box.get("code"), 200)
        self.assertEqual(result_box["data"]["approval"]["status"], "confirmed")

    def test_pause_resume_and_history(self) -> None:
        _, p = _http_json(
            f"{self.base_url}/command",
            method="POST",
            token=self.token,
            payload={"action": "pause"},
        )
        self.assertTrue(p["paused"])

        _, st = _http_json(f"{self.base_url}/status", token=self.token)
        self.assertEqual(st["state"], "paused")

        _, r = _http_json(
            f"{self.base_url}/command",
            method="POST",
            token=self.token,
            payload={"action": "resume"},
        )
        self.assertFalse(r["paused"])

        _, hist = _http_json(f"{self.base_url}/history?limit=10", token=self.token)
        self.assertGreaterEqual(hist["count"], 2)

    def test_dashboard_html_and_sse_stream(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/", timeout=3.0) as resp:
            html = resp.read().decode("utf-8")
            self.assertEqual(resp.status, 200)
            self.assertIn("Simulador Amazfit GTS 4", html)
            self.assertIn("watchModelSelect", html)
            self.assertIn("round-480", html)
            self.assertIn("square-320", html)

        # SSE sem token deve ser rejeitado
        code_unauth, _ = _http_json(f"{self.base_url}/events")
        self.assertEqual(code_unauth, 401)

        # SSE com token recebe evento connected e update apos comando
        req = urllib.request.Request(f"{self.base_url}/events?token={self.token}")
        with urllib.request.urlopen(req, timeout=4.0) as stream:
            first_line = stream.readline().decode("utf-8")
            self.assertIn("event: connected", first_line)
            _ = stream.readline()  # data
            _ = stream.readline()  # blank line

            threading.Thread(
                target=lambda: _http_json(
                    f"{self.base_url}/command",
                    method="POST",
                    token=self.token,
                    payload={"action": "ping"},
                ),
                daemon=True,
            ).start()

            update_event = stream.readline().decode("utf-8")
            self.assertIn("event: update", update_event)

    def test_cli_ask_wait_exit_codes(self) -> None:
        # Confirmado -> exit code 0
        def confirm_later() -> None:
            time.sleep(0.15)
            _http_json(
                f"{self.base_url}/command",
                method="POST",
                token=self.token,
                payload={"action": "confirm", "source": "watch"},
            )

        threading.Thread(target=confirm_later, daemon=True).start()
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(
                ["--url", self.base_url, "--token", self.token, "ask", "Aprovar via CLI?", "--wait", "--timeout", "4"]
            )
        self.assertEqual(rc, 0)
        self.assertIn("confirmed", buf.getvalue())

        # Cancelado -> exit code 2
        def cancel_later() -> None:
            time.sleep(0.15)
            _http_json(
                f"{self.base_url}/command",
                method="POST",
                token=self.token,
                payload={"action": "cancel", "source": "watch"},
            )

        threading.Thread(target=cancel_later, daemon=True).start()
        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            rc2 = cli.main(
                ["--url", self.base_url, "--token", self.token, "ask", "Cancelar via CLI?", "--wait", "--timeout", "4"]
            )
        self.assertEqual(rc2, 2)

    def test_security_headers_no_wildcard_cors_and_dns_rebinding_block(self) -> None:
        # 1. Origin externo nao recebe Access-Control-Allow-Origin
        req_evil = urllib.request.Request(
            f"{self.base_url}/health",
            headers={"Origin": "https://evil.attacker.example"},
        )
        with urllib.request.urlopen(req_evil, timeout=3.0) as resp:
            self.assertIsNone(resp.headers.get("Access-Control-Allow-Origin"))
            self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
            self.assertEqual(resp.headers.get("X-Frame-Options"), "DENY")
            self.assertEqual(resp.headers.get("Referrer-Policy"), "no-referrer")

        # 2. Origin localhost legitimo recebe eco exato (nunca '*')
        local_origin = f"http://127.0.0.1:{self.server.server_port}"
        req_ok = urllib.request.Request(f"{self.base_url}/health", headers={"Origin": local_origin})
        with urllib.request.urlopen(req_ok, timeout=3.0) as resp:
            self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), local_origin)

        # 3. Painel Web em localhost traz CSP
        with urllib.request.urlopen(f"{self.base_url}/", timeout=3.0) as resp:
            self.assertIn("frame-ancestors 'none'", resp.headers.get("Content-Security-Policy", ""))

        # 4. Anti-DNS Rebinding: Host invalido em GET / deve retornar 403 e nao vazar o token
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=3.0)
        try:
            conn.request("GET", "/", headers={"Host": "evil.attacker.example"})
            resp = conn.getresponse()
            body = resp.read().decode("utf-8")
            self.assertEqual(resp.status, 403)
            self.assertNotIn(self.token, body)
        finally:
            conn.close()

    def test_critical_approval_flag_via_cli(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(
                ["--url", self.base_url, "--token", self.token, "ask", "Deploy critico?", "--critical"]
            )
        self.assertEqual(rc, 0)
        _, st = _http_json(f"{self.base_url}/status", token=self.token)
        self.assertIsNotNone(st["active_approval"])
        self.assertTrue(st["active_approval"]["critical"])


class SecurityHardeningTests(unittest.TestCase):
    def test_security_helpers(self) -> None:
        self.assertTrue(is_loopback_ip("127.0.0.1"))
        self.assertTrue(is_loopback_ip("::1"))
        self.assertTrue(is_loopback_ip("::ffff:127.0.0.1"))
        self.assertFalse(is_loopback_ip("192.168.1.50"))
        self.assertFalse(is_loopback_ip("10.0.0.5"))

        self.assertTrue(is_allowed_loopback_host("127.0.0.1:8765", 8765))
        self.assertTrue(is_allowed_loopback_host("localhost:8765", 8765))
        self.assertFalse(is_allowed_loopback_host("evil.com:8765", 8765))

        ok_lan_default, _ = validate_token_for_bind("0.0.0.0", "dev-token-123", allow_default_token=False)
        self.assertFalse(ok_lan_default)
        ok_lan_short, _ = validate_token_for_bind("0.0.0.0", "curto123", allow_default_token=False)
        self.assertFalse(ok_lan_short)
        ok_lan_strong, _ = validate_token_for_bind("0.0.0.0", "token-aleatorio-forte-123456", allow_default_token=False)
        self.assertTrue(ok_lan_strong)
        ok_local_default, _ = validate_token_for_bind("127.0.0.1", "dev-token-123", allow_default_token=False)
        self.assertTrue(ok_local_default)

        sanitized = sanitize_log_text('"GET /events?token=segredo-real-123&x=1 HTTP/1.1" 200')
        self.assertNotIn("segredo-real-123", sanitized)
        self.assertIn("token=***", sanitized)

    def test_rate_limiting_and_queue_and_sse_caps(self) -> None:
        cfg = BridgeConfig(
            host="127.0.0.1",
            port=0,
            token="strong-token-for-hardening-test",
            auth_max_failures=3,
            auth_window_seconds=30.0,
            auth_block_seconds=30.0,
            max_pending_approvals=2,
            max_sse_clients=1,
        )
        srv = create_server(config=cfg, quiet_logs=True)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        base = f"http://127.0.0.1:{srv.server_port}"
        try:
            # 1. Teto de aprovacoes pendentes (max=2 -> 3a retorna 429)
            c1, _ = _http_json(f"{base}/approvals", method="POST", token=cfg.token, payload={"title": "A1"})
            c2, _ = _http_json(f"{base}/approvals", method="POST", token=cfg.token, payload={"title": "A2"})
            c3, _ = _http_json(f"{base}/approvals", method="POST", token=cfg.token, payload={"title": "A3"})
            self.assertEqual((c1, c2, c3), (201, 201, 429))

            # 2. Teto de clientes SSE simultaneos (max=1)
            sub1 = srv.state.subscribe()
            sub2 = srv.state.subscribe()
            self.assertIsNotNone(sub1)
            self.assertIsNone(sub2)
            srv.state.unsubscribe(sub1)

            # 3. Rate limit de falhas de autenticacao (3 falhas -> 429)
            f1, _ = _http_json(f"{base}/status", token="wrong-1")
            f2, _ = _http_json(f"{base}/status", token="wrong-2")
            f3, _ = _http_json(f"{base}/status", token="wrong-3")
            f4, _ = _http_json(f"{base}/status", token=cfg.token)  # bloqueado durante cooldown
            self.assertEqual((f1, f2, f3, f4), (401, 401, 429, 429))
        finally:
            srv.shutdown()
            srv.server_close()

    def test_optional_native_tls_https_server(self) -> None:
        openssl = shutil.which("openssl")
        if not openssl:
            self.skipTest("openssl nao disponivel")

        with tempfile.TemporaryDirectory() as tmpdir:
            cert = Path(tmpdir) / "cert.pem"
            key = Path(tmpdir) / "key.pem"
            subprocess.run(
                [
                    openssl,
                    "req",
                    "-x509",
                    "-newkey",
                    "rsa:2048",
                    "-keyout",
                    str(key),
                    "-out",
                    str(cert),
                    "-days",
                    "1",
                    "-nodes",
                    "-subj",
                    "/CN=127.0.0.1",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            cfg = BridgeConfig(
                host="127.0.0.1",
                port=0,
                token="strong-tls-token-123456",
                tls_cert_file=str(cert),
                tls_key_file=str(key),
            )
            srv = create_server(config=cfg, quiet_logs=True)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                ctx = ssl._create_unverified_context()
                url = f"https://127.0.0.1:{srv.server_port}/health"
                with urllib.request.urlopen(url, context=ctx, timeout=3.0) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    self.assertEqual(resp.status, 200)
                    self.assertTrue(data["ok"])
                    self.assertTrue(data["tls"])
            finally:
                srv.shutdown()
                srv.server_close()


class StateAndAntigravityTests(unittest.TestCase):
    def test_persistence_and_expiration(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            data_path = str(Path(tmpdir) / "state.json")
            state1 = BridgeState(approval_ttl_seconds=10, data_file=data_path)
            state1.execute_command("pause", source="watch")
            ap = state1.create_approval("Teste persistencia")
            # Forca expiracao manipulando timestamp interno para testar sem dormir 10s
            state1._approvals[ap["id"]].expires_at = time.time() - 1
            expired = state1.get_approval(ap["id"])
            self.assertEqual(expired["status"], "expired")

            state2 = BridgeState(approval_ttl_seconds=10, data_file=data_path)
            st = state2.get_status_payload()
            self.assertTrue(st["paused"])
            self.assertGreaterEqual(len(state2.get_history()), 2)

    def test_dotenv_loader(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            env_file = Path(tmpdir) / ".env"
            env_file.write_text('# comentario\nAGY_TEST_KEY="valor 123"\n', encoding="utf-8")
            loaded = load_dotenv(env_file)
            self.assertEqual(loaded["AGY_TEST_KEY"], "valor 123")

    def test_init_env_script_generates_secure_token_and_respects_force(self) -> None:
        from scripts.init_env import generate_env_file

        with tempfile.TemporaryDirectory() as tmpdir:
            env_file = Path(tmpdir) / ".env"
            created, token1, _ = generate_env_file(env_file, port=9001, persist=True, force=False)
            self.assertTrue(created)
            self.assertGreaterEqual(len(token1), 24)
            self.assertNotEqual(token1, "dev-token-123")

            loaded = load_dotenv(env_file)
            self.assertEqual(loaded["AGY_BRIDGE_PORT"], "9001")
            self.assertEqual(loaded["AGY_BRIDGE_TOKEN"], token1)
            self.assertEqual(loaded["AGY_BRIDGE_DATA_FILE"], "./bridge_state.json")

            # Sem --force nao sobrescreve
            created_again, _, _ = generate_env_file(env_file, port=9002, force=False)
            self.assertFalse(created_again)

            # Com --force gera novo token
            created_forced, token2, _ = generate_env_file(env_file, port=9002, force=True)
            self.assertTrue(created_forced)
            self.assertNotEqual(token1, token2)

    def test_ensure_ntfy_in_env_preserves_existing_token(self) -> None:
        from scripts.init_env import ensure_ntfy_in_env, generate_env_file

        with tempfile.TemporaryDirectory() as tmpdir:
            env_file = Path(tmpdir) / ".env"
            _, original_token, _ = generate_env_file(env_file, enable_ntfy=False)
            added, url, topic = ensure_ntfy_in_env(env_file)
            self.assertTrue(added)
            self.assertTrue(url.startswith("https://ntfy.sh/agy-"))
            self.assertTrue(topic.startswith("agy-"))
            loaded = load_dotenv(env_file)
            self.assertEqual(loaded["AGY_BRIDGE_TOKEN"], original_token)
            self.assertEqual(loaded["AGY_NTFY_URL"], url)

            # Segunda chamada e idempotente
            added2, url2, _ = ensure_ntfy_in_env(env_file)
            self.assertFalse(added2)
            self.assertEqual(url2, url)

    def test_ntfy_push_notifier_dispatch_and_notify_test_endpoint(self) -> None:
        root, topic = split_ntfy_url("https://ntfy.sh/agy-demo-123")
        self.assertEqual(root, "https://ntfy.sh/")
        self.assertEqual(topic, "agy-demo-123")

        received: list[dict] = []
        evt = threading.Event()

        class MockNtfyHandler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args) -> None:
                return

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                received.append({"path": self.path, "auth": self.headers.get("Authorization"), "body": body})
                evt.set()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"id":"ok"}')

        ntfy_srv = HTTPServer(("127.0.0.1", 0), MockNtfyHandler)
        threading.Thread(target=ntfy_srv.serve_forever, daemon=True).start()

        cfg = BridgeConfig(
            host="127.0.0.1",
            port=0,
            token="strong-notify-token-123456",
            ntfy_url=f"http://127.0.0.1:{ntfy_srv.server_port}/agy-secret-topic",
            ntfy_token="ntfy-bearer-xyz",
            ntfy_priority=4,
        )
        bridge_srv = create_server(config=cfg, quiet_logs=True)
        threading.Thread(target=bridge_srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{bridge_srv.server_port}"

        try:
            # 1. Status mostra canal ativo sem vazar URL secreta
            _, st = _http_json(f"{base}/status", token=cfg.token)
            self.assertTrue(st["notifications"]["configured"])
            self.assertEqual(st["notifications"]["channels"], ["ntfy"])
            self.assertNotIn("agy-secret-topic", json.dumps(st))

            # 2. POST /notify/test envia sincronamente com UTF-8 e auth Bearer
            code_test, res_test = _http_json(f"{base}/notify/test", method="POST", token=cfg.token, payload={})
            self.assertEqual(code_test, 200)
            self.assertTrue(res_test["ok"])
            self.assertEqual(len(received), 1)
            self.assertEqual(received[0]["auth"], "Bearer ntfy-bearer-xyz")
            self.assertEqual(received[0]["body"]["topic"], "agy-secret-topic")

            # 3. POST /approvals critico dispara push assincrono com priority=5
            evt.clear()
            code_ap, _ = _http_json(
                f"{base}/approvals",
                method="POST",
                token=cfg.token,
                payload={"title": "Deploy produção?", "detail": "v1.2.1", "critical": True},
            )
            self.assertEqual(code_ap, 201)
            self.assertTrue(evt.wait(timeout=3.0))
            last = received[-1]["body"]
            self.assertEqual(last["topic"], "agy-secret-topic")
            self.assertEqual(last["priority"], 5)
            self.assertIn("[CRITICO]", last["title"])
            self.assertIn("Deploy produção?", last["title"])
        finally:
            bridge_srv.shutdown()
            bridge_srv.server_close()
            ntfy_srv.shutdown()
            ntfy_srv.server_close()

    def test_antigravity_client_connected_and_offline(self) -> None:
        mock_srv = HTTPServer(("127.0.0.1", 0), MockConversationHandler)
        t = threading.Thread(target=mock_srv.serve_forever, daemon=True)
        t.start()
        try:
            client = AntigravityClient(
                address=f"127.0.0.1:{mock_srv.server_port}",
                csrf_token="secret-csrf",
                timeout=2.0,
            )
            summary = client.get_summary()
            self.assertTrue(summary["connected"])
            self.assertEqual(summary["running_count"], 1)
            self.assertEqual(summary["idle_count"], 1)
            self.assertEqual(summary["total_count"], 2)
            self.assertIn("1 em execucao", summary["message"])

            # Token CSRF invalido -> degrada sem quebrar
            bad_client = AntigravityClient(
                address=f"127.0.0.1:{mock_srv.server_port}",
                csrf_token="wrong",
                timeout=1.0,
            )
            bad_summary = bad_client.get_summary()
            self.assertTrue(bad_summary["configured"])
            self.assertFalse(bad_summary["connected"])
        finally:
            mock_srv.shutdown()
            mock_srv.server_close()

    def test_first_run_env_bootstrap_and_dashboard_wizard(self) -> None:
        import os
        from server.config import ensure_first_run_env
        from server.dashboard import render_dashboard_html

        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            prev_token = os.environ.pop("AGY_BRIDGE_TOKEN", None)
            try:
                path1, created1 = ensure_first_run_env(env_file)
                self.assertTrue(created1)
                self.assertEqual(path1, env_file)
                text1 = env_file.read_text(encoding="utf-8")
                self.assertIn("AGY_BRIDGE_TOKEN=", text1)
                self.assertIn("AGY_NTFY_URL=https://ntfy.sh/agy-", text1)
                self.assertEqual(os.stat(env_file).st_mode & 0o777, 0o600)

                # Segunda chamada preserva .env existente sem sobrescrever
                _, created2 = ensure_first_run_env(env_file)
                self.assertFalse(created2)
                self.assertEqual(env_file.read_text(encoding="utf-8"), text1)
            finally:
                if prev_token is not None:
                    os.environ["AGY_BRIDGE_TOKEN"] = prev_token

        html_doc = render_dashboard_html(
            local_ip="192.168.1.50",
            port=8765,
            token="strong-test-token-123456",
            version="1.4.0",
            tailscale_ip="100.102.89.19",
            ntfy_topic="agy-demo-topic",
        )
        self.assertIn("http://100.102.89.19:8765", html_doc)
        self.assertIn("http://192.168.1.50:8765", html_doc)
        self.assertIn("agy-demo-topic", html_doc)
        self.assertIn("Enviar Teste ao Relógio", html_doc)


if __name__ == "__main__":
    unittest.main(verbosity=2)
