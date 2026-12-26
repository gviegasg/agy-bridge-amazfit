#!/usr/bin/env python3
"""Servidor HTTP(S) concorrente e endurecido do Amazfit (Zepp OS) — Antigravity Bridge."""

from __future__ import annotations

import hmac
import json
import logging
import queue
import signal
import ssl
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

# Permite executar tanto via `python3 server/bridge_server.py` quanto `python3 -m server.bridge_server`
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from server.antigravity_client import AntigravityClient
from server.config import BridgeConfig, detect_local_ip, detect_tailscale_ip, ensure_first_run_env
from server.notifier import PushNotifier, split_ntfy_url
from server.security import (
    AuthRateLimiter,
    is_allowed_local_origin,
    is_allowed_loopback_host,
    is_loopback_ip,
    sanitize_log_text,
    validate_token_for_bind,
)
from server.state import BridgeState

BRIDGE_VERSION = "1.4.0"

logger = logging.getLogger("agy_bridge")


class BridgeHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer com dependencias injetadas e controles de seguranca."""

    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        server_address: tuple[str, int],
        config: BridgeConfig,
        state: BridgeState,
        antigravity: AntigravityClient,
        notifier: PushNotifier | None = None,
        quiet_logs: bool = False,
    ) -> None:
        self.config = config
        self.state = state
        self.antigravity = antigravity
        self.notifier = notifier or PushNotifier(config)
        self.quiet_logs = quiet_logs
        self.stop_event = threading.Event()
        self.rate_limiter = AuthRateLimiter(
            max_failures=config.auth_max_failures,
            window_seconds=config.auth_window_seconds,
            block_seconds=config.auth_block_seconds,
        )
        super().__init__(server_address, BridgeRequestHandler)

    def shutdown(self) -> None:
        self.stop_event.set()
        super().shutdown()


class BridgeRequestHandler(BaseHTTPRequestHandler):
    """Handler REST + SSE + Painel Web (restrito a localhost) do AGY Bridge."""

    protocol_version = "HTTP/1.1"
    server: BridgeHTTPServer

    def log_message(self, format: str, *args: Any) -> None:
        if self.server.quiet_logs:
            return
        safe_msg = sanitize_log_text(format % args)
        logger.info("%s - %s", self.address_string(), safe_msg)

    # ------------------------------------------------------------------
    # Helpers HTTP e seguranca
    # ------------------------------------------------------------------

    @property
    def _scheme(self) -> str:
        return "https" if self.server.config.tls_enabled else "http"

    def _client_ip(self) -> str:
        return str(self.client_address[0]) if self.client_address else ""

    def _is_local_dashboard_request(self) -> bool:
        """Exige IP loopback E cabecalho Host localhost/127.0.0.1 (anti-DNS Rebinding)."""
        if not is_loopback_ip(self._client_ip()):
            return False
        host_header = self.headers.get("Host", "")
        return is_allowed_loopback_host(host_header, self.server.server_port)

    def _send_security_headers(self, is_html: bool = False) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        if is_html:
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
                "connect-src 'self'; frame-ancestors 'none'",
            )
        origin = self.headers.get("Origin", "")
        if origin and is_allowed_local_origin(origin, self.server.server_port, self._scheme):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type, X-AGY-Source")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")

    def _send_json(
        self,
        code: int,
        payload: dict[str, Any],
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._send_security_headers(is_html=False)
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, code: int, html: str) -> None:
        body = html.encode("utf-8")
        self.send_response(code)
        self._send_security_headers(is_html=True)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _require_auth(
        self,
        allow_query_token: bool = False,
        query: dict[str, list[str]] | None = None,
    ) -> bool:
        """Valida rate limit + Bearer token em tempo constante. Envia 429/401 se falhar."""
        client_ip = self._client_ip()
        blocked, retry_after = self.server.rate_limiter.is_blocked(client_ip)
        if blocked:
            self._send_json(
                429,
                {"ok": False, "message": "Muitas tentativas invalidas. Aguarde para tentar novamente."},
                extra_headers={"Retry-After": str(retry_after)},
            )
            return False

        expected = self.server.config.token
        authorized = False
        auth_header = self.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            authorized = hmac.compare_digest(auth_header[7:], expected)
        elif allow_query_token and query:
            token_vals = query.get("token")
            if token_vals:
                authorized = hmac.compare_digest(token_vals[0], expected)

        if authorized:
            self.server.rate_limiter.record_success(client_ip)
            return True

        now_blocked, retry_after = self.server.rate_limiter.record_failure(client_ip)
        if now_blocked:
            self._send_json(
                429,
                {"ok": False, "message": "Limite de falhas de autenticacao excedido."},
                extra_headers={"Retry-After": str(retry_after)},
            )
            return False

        self._send_json(401, {"ok": False, "message": "Nao autorizado"})
        return False

    def _read_json_body(self) -> tuple[dict[str, Any] | None, tuple[int, str] | None]:
        length_header = self.headers.get("Content-Length", "0").strip()
        try:
            length = int(length_header)
        except ValueError:
            return None, (400, "Cabecalho Content-Length invalido")
        if length < 0:
            return None, (400, "Content-Length negativo")
        if length > self.server.config.max_body_bytes:
            return None, (413, "Payload excede o limite permitido")

        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            decoded = raw.decode("utf-8")
            parsed = json.loads(decoded) if decoded.strip() else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None, (400, "JSON invalido")

        if not isinstance(parsed, dict):
            return None, (400, "O corpo JSON deve ser um objeto")
        return parsed, None

    def _query_int(self, query: dict[str, list[str]], key: str, default: int, minimum: int, maximum: int) -> int:
        raw_list = query.get(key)
        if not raw_list:
            return default
        try:
            value = int(raw_list[0])
        except ValueError:
            return default
        return max(minimum, min(value, maximum))

    def _query_bool(self, query: dict[str, list[str]], key: str, default: bool = False) -> bool:
        raw_list = query.get(key)
        if not raw_list:
            return default
        return raw_list[0].strip().lower() in ("1", "true", "yes", "sim")

    # ------------------------------------------------------------------
    # Metodos HTTP
    # ------------------------------------------------------------------

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_security_headers(is_html=False)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)

        if path == "/health":
            self._send_json(
                200,
                {
                    "ok": True,
                    "service": "agy-bridge",
                    "version": BRIDGE_VERSION,
                    "tls": self.server.config.tls_enabled,
                    "message": "Servidor operacional",
                },
            )
            return

        if path == "/":
            if not self._is_local_dashboard_request():
                self._send_json(
                    403,
                    {"ok": False, "message": "Painel web disponivel apenas em localhost (127.0.0.1)"},
                )
                return
            self._serve_dashboard()
            return

        if path == "/events":
            # Query ?token= permitida somente para o painel web em localhost
            allow_q = self._is_local_dashboard_request()
            if not self._require_auth(allow_query_token=allow_q, query=query):
                return
            self._serve_sse()
            return

        if not self._require_auth():
            return

        if path == "/status":
            source = self.headers.get("X-AGY-Source") or (query.get("source", [""])[0])
            if source == "watch":
                with self.server.state._lock:
                    self.server.state._last_watch_seen_at = time.time()
            agy_summary = self.server.antigravity.get_summary()
            payload = self.server.state.get_status_payload(agy_summary=agy_summary)
            payload["notifications"] = self.server.notifier.summary()
            self._send_json(200, payload)
            return

        if path == "/history":
            limit = self._query_int(query, "limit", default=20, minimum=1, maximum=100)
            items = self.server.state.get_history(limit=limit)
            self._send_json(200, {"ok": True, "items": items, "count": len(items)})
            return

        if path == "/notify/test":
            res = self.server.notifier.send_test()
            code = 200 if res.get("ok") else (400 if not res.get("configured") else 502)
            self._send_json(code, res)
            return

        if path == "/approvals":
            limit = self._query_int(query, "limit", default=20, minimum=1, maximum=100)
            status_filter = query.get("status", [None])[0]
            items = self.server.state.list_approvals(status=status_filter, limit=limit)
            pending_count = sum(1 for item in items if item["status"] == "pending")
            self._send_json(200, {"ok": True, "items": items, "count": len(items), "pending_count": pending_count})
            return

        if path.startswith("/approvals/"):
            approval_id = path.split("/", 2)[2]
            item = self.server.state.get_approval(approval_id)
            if item is None:
                self._send_json(404, {"ok": False, "message": "Solicitacao nao encontrada"})
                return
            self._send_json(200, {"ok": True, "approval": item})
            return

        self._send_json(404, {"ok": False, "message": "Rota nao encontrada"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)

        if not self._require_auth():
            return

        data, err = self._read_json_body()
        if err is not None:
            self._send_json(err[0], {"ok": False, "message": err[1]})
            return
        assert data is not None

        if path == "/command":
            action = str(data.get("action", "")).strip()
            source = str(data.get("source") or self.headers.get("X-AGY-Source") or "watch").strip()
            approval_id = data.get("approval_id")
            if approval_id is not None:
                approval_id = str(approval_id).strip() or None

            agy_summary = None
            if action.lower() in ("status", "agy_status"):
                agy_summary = self.server.antigravity.get_summary()

            code, payload = self.server.state.execute_command(
                action=action,
                source=source,
                approval_id=approval_id,
                agy_summary=agy_summary,
            )
            self._send_json(code, payload)
            return

        if path == "/notify/test":
            res = self.server.notifier.send_test()
            code = 200 if res.get("ok") else (400 if not res.get("configured") else 502)
            self._send_json(code, res)
            return

        if path == "/approvals":
            title = str(data.get("title", "")).strip()
            detail = str(data.get("detail", "")).strip()
            source = str(data.get("source") or self.headers.get("X-AGY-Source") or "api").strip()
            critical = bool(data.get("critical", False))
            ttl_raw = data.get("ttl_seconds")
            ttl_seconds: int | None = None
            if ttl_raw is not None:
                try:
                    ttl_seconds = int(ttl_raw)
                except (TypeError, ValueError):
                    self._send_json(400, {"ok": False, "message": "ttl_seconds invalido"})
                    return

            try:
                created = self.server.state.create_approval(
                    title=title,
                    detail=detail,
                    source=source,
                    ttl_seconds=ttl_seconds,
                    critical=critical,
                )
            except ValueError as exc:
                self._send_json(400, {"ok": False, "message": str(exc)})
                return
            except OverflowError as exc:
                self._send_json(429, {"ok": False, "message": str(exc)})
                return

            # Dispara push instantaneo (ntfy/Telegram/Webhook) sem bloquear a resposta HTTP
            self.server.notifier.notify_async(created)

            wait = bool(data.get("wait", False)) or self._query_bool(query, "wait", False)
            if wait:
                timeout_default = min(60, self.server.config.approval_ttl_seconds)
                timeout_val = data.get("timeout")
                if timeout_val is not None:
                    try:
                        timeout = max(0.5, min(float(timeout_val), 300.0))
                    except (TypeError, ValueError):
                        timeout = float(timeout_default)
                else:
                    timeout = float(self._query_int(query, "timeout", timeout_default, 1, 300))

                resolved = self.server.state.wait_for_approval(created["id"], timeout=timeout)
                final_item = resolved or created
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "message": f"Status da solicitacao: {final_item['status']}",
                        "approval": final_item,
                    },
                )
                return

            self._send_json(
                201,
                {
                    "ok": True,
                    "message": f"Solicitacao criada: {created['title']}",
                    "approval": created,
                },
            )
            return

        if path.startswith("/approvals/") and path.endswith("/resolve"):
            parts = path.strip("/").split("/")
            if len(parts) == 3:
                approval_id = parts[1]
                decision = str(data.get("decision", "")).strip().lower()
                source = str(data.get("source") or self.headers.get("X-AGY-Source") or "dashboard").strip()
                ok, msg, resolved = self.server.state.resolve_approval(
                    approval_id=approval_id,
                    decision=decision,
                    resolved_by=source,
                )
                code = 200 if ok else (404 if "nao encontrada" in msg else 400)
                self._send_json(code, {"ok": ok, "message": msg, "approval": resolved})
                return

        self._send_json(404, {"ok": False, "message": "Rota nao encontrada"})

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"

        if not self._require_auth():
            return

        if path.startswith("/approvals/"):
            approval_id = path.split("/", 2)[2]
            removed = self.server.state.delete_approval(approval_id)
            if not removed:
                self._send_json(404, {"ok": False, "message": "Solicitacao nao encontrada"})
                return
            self._send_json(200, {"ok": True, "message": "Solicitacao removida", "id": approval_id})
            return

        self._send_json(404, {"ok": False, "message": "Rota nao encontrada"})

    # ------------------------------------------------------------------
    # SSE e Painel Web
    # ------------------------------------------------------------------

    def _serve_sse(self) -> None:
        sub = self.server.state.subscribe()
        if sub is None:
            self._send_json(503, {"ok": False, "message": "Limite de conexoes SSE simultaneas atingido"})
            return

        self.send_response(200)
        self._send_security_headers(is_html=False)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()

        try:
            hello = json.dumps({"type": "connected", "version": BRIDGE_VERSION})
            self.wfile.write(f"event: connected\ndata: {hello}\n\n".encode("utf-8"))
            self.wfile.flush()

            idle_ticks = 0
            while not self.server.stop_event.is_set():
                try:
                    event = sub.get(timeout=1.0)
                    idle_ticks = 0
                    payload = json.dumps(event, ensure_ascii=False)
                    self.wfile.write(f"event: update\ndata: {payload}\n\n".encode("utf-8"))
                    self.wfile.flush()
                except queue.Empty:
                    idle_ticks += 1
                    if idle_ticks >= 15:
                        idle_ticks = 0
                        self.wfile.write(b": keepalive\n\n")
                        self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            self.server.state.unsubscribe(sub)

    def _serve_dashboard(self) -> None:
        try:
            from server.dashboard import render_dashboard_html

            ntfy_topic = ""
            if self.server.config.ntfy_url:
                try:
                    _, ntfy_topic = split_ntfy_url(self.server.config.ntfy_url)
                except ValueError:
                    ntfy_topic = ""

            html = render_dashboard_html(
                local_ip=detect_local_ip(),
                port=self.server.server_port,
                token=self.server.config.token,
                version=BRIDGE_VERSION,
                scheme=self._scheme,
                tailscale_ip=detect_tailscale_ip(),
                ntfy_topic=ntfy_topic,
            )
            self._send_html(200, html)
        except ImportError:
            self._send_html(
                200,
                "<!doctype html><html><body><h1>AGY Bridge</h1><p>API operacional.</p></body></html>",
            )


def _mask_token(token: str) -> str:
    if len(token) <= 8:
        return "••••••••"
    return f"{token[:4]}••••{token[-4:]}"


def create_server(
    config: BridgeConfig | None = None,
    antigravity_client: AntigravityClient | None = None,
    notifier: PushNotifier | None = None,
    quiet_logs: bool = False,
) -> BridgeHTTPServer:
    """Cria uma instancia configurada do BridgeHTTPServer (HTTP ou HTTPS/TLS)."""
    cfg = config or BridgeConfig.from_env()
    state = BridgeState(
        approval_ttl_seconds=cfg.approval_ttl_seconds,
        max_history=cfg.max_history,
        data_file=cfg.data_file,
        max_pending_approvals=cfg.max_pending_approvals,
        max_sse_clients=cfg.max_sse_clients,
    )
    agy = antigravity_client or AntigravityClient(
        address=cfg.antigravity_ls_address,
        csrf_token=cfg.antigravity_csrf_token,
        timeout=cfg.antigravity_timeout_seconds,
    )
    push = notifier or PushNotifier(cfg)
    srv = BridgeHTTPServer(
        (cfg.host, cfg.port),
        config=cfg,
        state=state,
        antigravity=agy,
        notifier=push,
        quiet_logs=quiet_logs,
    )

    if cfg.tls_enabled:
        assert cfg.tls_cert_file and cfg.tls_key_file
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(certfile=cfg.tls_cert_file, keyfile=cfg.tls_key_file)
        srv.socket = ctx.wrap_socket(srv.socket, server_side=True)

    return srv


def main(argv: list[str] | None = None) -> int:
    import webbrowser

    args = argv if argv is not None else sys.argv[1:]
    open_browser = "--open" in args

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    env_path, created_env = ensure_first_run_env()
    cfg = BridgeConfig.from_env(env_file=env_path if env_path.is_file() else None)
    ok_token, reason = validate_token_for_bind(
        host=cfg.host,
        token=cfg.token,
        allow_default_token=cfg.allow_default_token,
    )
    if not ok_token:
        print(f"[ERRO DE SEGURANCA] {reason}", file=sys.stderr)
        return 2

    server = create_server(config=cfg)
    local_ip = detect_local_ip()
    ts_ip = detect_tailscale_ip()
    actual_port = server.server_port
    scheme = "https" if cfg.tls_enabled else "http"
    dashboard_url = f"{scheme}://127.0.0.1:{actual_port}/"

    def _handle_signal(signum: int, _frame: Any) -> None:
        logger.info("Encerrando AGY Bridge (sinal %s)...", signum)
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, _handle_signal)

    print("=" * 66)
    print(f"  Amazfit (Zepp OS) — Antigravity Bridge v{BRIDGE_VERSION}")
    print("=" * 66)
    if created_env:
        print(f"  Primeiro acesso  : .env seguro gerado em {env_path}")
    print(f"  Painel Web local : {dashboard_url}  (restrito a localhost)")
    print(f"  URL p/ App Zepp  : {scheme}://{local_ip}:{actual_port}")
    if ts_ip:
        print(f"  URL Tailscale    : {scheme}://{ts_ip}:{actual_port}  (recomendado)")
    print(f"  Bearer Token     : {_mask_token(cfg.token)} (copie no Painel Web local)")
    print(f"  Transporte       : {'HTTPS (TLS 1.2+)' if cfg.tls_enabled else 'HTTP LAN (use apenas em Wi-Fi privado ou via Tailscale/TLS)'}")
    push_channels = ", ".join(server.notifier.channels())
    print(f"  Push Notifier    : {push_channels + ' (ativo)' if push_channels else 'Desativado (rode python3 scripts/init_env.py --add-ntfy)'}")
    print(f"  Antigravity LS   : {'Conectavel (' + cfg.antigravity_ls_address + ')' if server.antigravity.configured else 'Modo standalone'}")
    print("=" * 66)

    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(dashboard_url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
