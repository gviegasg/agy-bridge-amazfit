"""Envio de notificacoes Push instantaneas (ntfy, Telegram e Webhook) para o celular/relogio."""

from __future__ import annotations

import json
import logging
import threading
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from server.config import BridgeConfig

logger = logging.getLogger("agy_bridge.notifier")


def split_ntfy_url(ntfy_url: str) -> tuple[str, str]:
    """Separa 'https://ntfy.sh/meu-topico' em ('https://ntfy.sh/', 'meu-topico')."""
    parsed = urllib.parse.urlsplit(ntfy_url.strip())
    if not parsed.scheme or not parsed.netloc:
        raise ValueError("AGY_NTFY_URL invalida (ex.: https://ntfy.sh/agy-meu-topico)")
    path_parts = [p for p in parsed.path.split("/") if p]
    if not path_parts:
        raise ValueError("AGY_NTFY_URL deve incluir o nome do topico no final da URL")
    topic = path_parts[-1]
    base_parts = path_parts[:-1]
    base_path = ("/" + "/".join(base_parts) + "/") if base_parts else "/"
    root_url = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, base_path, "", ""))
    return root_url, topic


class PushNotifier:
    """Dispara alertas push instantaneos via ntfy, Telegram ou Webhook HTTP."""

    def __init__(self, config: BridgeConfig) -> None:
        self._ntfy_url = config.ntfy_url.strip()
        self._ntfy_token = config.ntfy_token.strip()
        self._ntfy_priority = max(1, min(5, int(config.ntfy_priority)))
        self._telegram_token = config.telegram_bot_token.strip()
        self._telegram_chat_id = config.telegram_chat_id.strip()
        self._webhook_url = config.webhook_url.strip()
        self._timeout = max(1.0, float(config.notify_timeout_seconds))

    def channels(self) -> list[str]:
        active: list[str] = []
        if self._ntfy_url:
            active.append("ntfy")
        if self._telegram_token and self._telegram_chat_id:
            active.append("telegram")
        if self._webhook_url:
            active.append("webhook")
        return active

    @property
    def configured(self) -> bool:
        return bool(self.channels())

    def summary(self) -> dict[str, Any]:
        """Resumo seguro (sem vazar URLs/tokens secretos de topicos)."""
        ch = self.channels()
        return {
            "configured": bool(ch),
            "channels": ch,
        }

    def _post_json(self, url: str, payload: dict[str, Any], headers: dict[str, str] | None = None) -> tuple[bool, str]:
        req_headers = {"Content-Type": "application/json; charset=utf-8"}
        if headers:
            req_headers.update(headers)
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=req_headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                return (200 <= resp.status < 300), f"HTTP {resp.status}"
        except urllib.error.HTTPError as exc:
            return False, f"HTTP {exc.code}"
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return False, str(exc)

    def _send_ntfy(self, title: str, message: str, critical: bool = False) -> tuple[bool, str]:
        try:
            root_url, topic = split_ntfy_url(self._ntfy_url)
        except ValueError as exc:
            return False, str(exc)

        priority = 5 if critical else self._ntfy_priority
        tags = ["rotating_light", "watch"] if critical else ["bell", "watch"]
        payload: dict[str, Any] = {
            "topic": topic,
            "title": title,
            "message": message,
            "priority": priority,
            "tags": tags,
        }
        headers: dict[str, str] = {}
        if self._ntfy_token:
            headers["Authorization"] = f"Bearer {self._ntfy_token}"
        return self._post_json(root_url, payload, headers=headers)

    def _send_telegram(self, title: str, message: str) -> tuple[bool, str]:
        url = f"https://api.telegram.org/bot{self._telegram_token}/sendMessage"
        payload = {
            "chat_id": self._telegram_chat_id,
            "text": f"{title}\n{message}",
        }
        return self._post_json(url, payload)

    def _send_webhook(self, event_type: str, title: str, message: str, data: dict[str, Any] | None = None) -> tuple[bool, str]:
        payload = {
            "event": event_type,
            "title": title,
            "message": message,
            "data": data or {},
        }
        return self._post_json(self._webhook_url, payload)

    def _dispatch(
        self,
        event_type: str,
        title: str,
        message: str,
        critical: bool = False,
        data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not self.configured:
            return {
                "ok": False,
                "configured": False,
                "channels": [],
                "results": {},
                "message": "Nenhum canal Push configurado (defina AGY_NTFY_URL no .env)",
            }

        results: dict[str, dict[str, Any]] = {}
        any_ok = False

        if self._ntfy_url:
            ok, detail = self._send_ntfy(title=title, message=message, critical=critical)
            results["ntfy"] = {"ok": ok, "detail": detail}
            any_ok = any_ok or ok

        if self._telegram_token and self._telegram_chat_id:
            ok, detail = self._send_telegram(title=title, message=message)
            results["telegram"] = {"ok": ok, "detail": detail}
            any_ok = any_ok or ok

        if self._webhook_url:
            ok, detail = self._send_webhook(event_type=event_type, title=title, message=message, data=data)
            results["webhook"] = {"ok": ok, "detail": detail}
            any_ok = any_ok or ok

        return {
            "ok": any_ok,
            "configured": True,
            "channels": list(results.keys()),
            "results": results,
            "message": "Push enviado com sucesso" if any_ok else "Falha ao enviar push",
        }

    def notify_approval(self, approval: dict[str, Any]) -> dict[str, Any]:
        critical = bool(approval.get("critical", False))
        prefix = "[CRITICO] " if critical else ""
        title = f"AGY Bridge: {prefix}{approval.get('title', 'Nova solicitacao')}"
        detail = str(approval.get("detail") or "").strip()
        hint = "Abra o AGY Bridge no relogio (2 toques para confirmar)." if critical else "Abra o AGY Bridge no relogio para responder."
        message = f"{detail} — {hint}" if detail else hint
        return self._dispatch(
            event_type="approval_created",
            title=title,
            message=message,
            critical=critical,
            data=approval,
        )

    def notify_async(self, approval: dict[str, Any]) -> None:
        if not self.configured:
            return

        def _worker() -> None:
            res = self.notify_approval(approval)
            if not res.get("ok"):
                logger.warning("Falha no envio push (%s): %s", res.get("channels"), res.get("results"))

        threading.Thread(target=_worker, daemon=True).start()

    def send_test(self) -> dict[str, Any]:
        return self._dispatch(
            event_type="test",
            title="AGY Bridge — Teste de Push",
            message="Notificacao ativa! Seu Amazfit GTS 4 vai alertar automaticamente a cada evento.",
            critical=False,
        )
