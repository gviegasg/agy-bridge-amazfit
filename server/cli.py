#!/usr/bin/env python3
"""CLI para interagir com o Amazfit GTS 4 — Antigravity Bridge pelo terminal."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from server.config import BridgeConfig


def _request(
    base_url: str,
    path: str,
    token: str,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    timeout: float = 15.0,
) -> tuple[int, dict[str, Any]]:
    url = base_url.rstrip("/") + path
    headers = {
        "Authorization": f"Bearer {token}",
        "X-AGY-Source": "cli",
    }
    body: bytes | None = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw) if raw else {"ok": False, "message": str(exc)}
        except json.JSONDecodeError:
            parsed = {"ok": False, "message": raw or str(exc)}
        return exc.code, parsed


def build_parser(default_url: str, default_token: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agy-bridge-cli",
        description="Envia pedidos de confirmacao e consulta o Amazfit GTS 4 Bridge.",
    )
    parser.add_argument("--url", default=default_url, help=f"URL do bridge (padrao: {default_url})")
    parser.add_argument("--token", default=default_token, help="Bearer token de autenticacao")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Imprime resposta JSON pura")

    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("health", help="Verifica se o servidor esta ativo")
    sub.add_parser("status", help="Exibe o status atual do bridge")
    sub.add_parser("ping", help="Envia um comando ping")
    sub.add_parser("notify-test", help="Dispara uma notificacao Push de teste (ntfy/Telegram/Webhook)")

    cmd_p = sub.add_parser("command", help="Envia uma acao suportada pelo bridge")
    cmd_p.add_argument(
        "action",
        choices=["ping", "status", "confirm", "cancel", "pause", "resume", "agy_status"],
    )
    cmd_p.add_argument("--approval-id", default=None, help="ID especifico de solicitacao (opcional)")

    ask_p = sub.add_parser("ask", help="Cria um pedido de confirmacao para o smartwatch Zepp OS")
    ask_p.add_argument("title", help="Titulo curto mostrado no relogio")
    ask_p.add_argument("--detail", default="", help="Detalhes adicionais")
    ask_p.add_argument("--ttl", type=int, default=300, help="Validade em segundos (padrao: 300)")
    ask_p.add_argument("--critical", action="store_true", help="Exige confirmacao em 2 toques no relogio")
    ask_p.add_argument("--wait", action="store_true", help="Aguarda resposta do relogio (Confirmar/Cancelar)")
    ask_p.add_argument("--timeout", type=int, default=60, help="Tempo maximo de espera em segundos com --wait")

    ap_p = sub.add_parser("approvals", help="Lista solicitacoes de aprovacao")
    ap_p.add_argument("--status", choices=["pending", "confirmed", "cancelled", "expired"], default=None)
    ap_p.add_argument("--limit", type=int, default=15)

    hist_p = sub.add_parser("history", help="Lista historico recente de eventos")
    hist_p.add_argument("--limit", type=int, default=15)
    return parser


def main(argv: list[str] | None = None) -> int:
    cfg = BridgeConfig.from_env()
    default_url = f"http://127.0.0.1:{cfg.port}"
    parser = build_parser(default_url=default_url, default_token=cfg.token)
    args = parser.parse_args(argv)

    try:
        if args.cmd == "health":
            code, data = _request(args.url, "/health", args.token)
        elif args.cmd == "status":
            code, data = _request(args.url, "/status", args.token)
        elif args.cmd == "ping":
            code, data = _request(args.url, "/command", args.token, method="POST", payload={"action": "ping", "source": "cli"})
        elif args.cmd == "notify-test":
            code, data = _request(args.url, "/notify/test", args.token, method="POST", payload={})
        elif args.cmd == "command":
            payload: dict[str, Any] = {"action": args.action, "source": "cli"}
            if args.approval_id:
                payload["approval_id"] = args.approval_id
            code, data = _request(args.url, "/command", args.token, method="POST", payload=payload)
        elif args.cmd == "ask":
            payload = {
                "title": args.title,
                "detail": args.detail,
                "ttl_seconds": args.ttl,
                "critical": bool(args.critical),
                "source": "cli",
                "wait": bool(args.wait),
                "timeout": args.timeout,
            }
            req_timeout = (args.timeout + 10.0) if args.wait else 15.0
            code, data = _request(args.url, "/approvals", args.token, method="POST", payload=payload, timeout=req_timeout)
        elif args.cmd == "approvals":
            qs = {"limit": str(args.limit)}
            if args.status:
                qs["status"] = args.status
            code, data = _request(args.url, f"/approvals?{urllib.parse.urlencode(qs)}", args.token)
        elif args.cmd == "history":
            code, data = _request(args.url, f"/history?limit={args.limit}", args.token)
        else:
            parser.error("Comando desconhecido")
            return 2
    except urllib.error.URLError as exc:
        err = {"ok": False, "message": f"Nao foi possivel conectar em {args.url}: {exc.reason}"}
        print(json.dumps(err, ensure_ascii=False) if args.as_json else err["message"], file=sys.stderr)
        return 1

    if args.as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        if args.cmd == "history":
            for item in data.get("items", []):
                print(f"[{item.get('timestamp', '')}] ({item.get('source', '')}) {item.get('action')}: {item.get('message')}")
        elif args.cmd == "approvals":
            for item in data.get("items", []):
                print(f"{item.get('id')} [{item.get('status')}] {item.get('title')} ({item.get('remaining_seconds')}s)")
        elif args.cmd == "ask" and "approval" in data:
            ap = data["approval"]
            print(f"{ap.get('id')} -> {ap.get('status')}: {ap.get('title')}")
        else:
            print(data.get("message") or json.dumps(data, ensure_ascii=False))

    if code >= 400 or not data.get("ok", False):
        return 1

    if args.cmd == "ask" and args.wait:
        status = (data.get("approval") or {}).get("status")
        if status == "confirmed":
            return 0
        if status == "cancelled":
            return 2
        return 3

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
