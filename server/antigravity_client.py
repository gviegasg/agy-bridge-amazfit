"""Conector opcional para o ConversationService local do Google Antigravity."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any


class AntigravityClient:
    """Consulta o Language Server local do Antigravity via Connect HTTP+JSON."""

    def __init__(
        self,
        address: str = "",
        csrf_token: str = "",
        timeout: float = 2.5,
    ) -> None:
        self.address = address.strip().removeprefix("http://").removeprefix("https://").rstrip("/")
        self.csrf_token = csrf_token.strip()
        self.timeout = max(0.2, float(timeout))

    @property
    def configured(self) -> bool:
        return bool(self.address and self.csrf_token)

    def _post(self, method: str, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"http://{self.address}/product.v1.ConversationService/{method}"
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Connect-Protocol-Version": "1",
                "x-antigravity-csrf-token": self.csrf_token,
            },
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}

    def list_conversations(self, page_size: int = 10, include_archived: bool = False) -> list[dict[str, Any]]:
        if not self.configured:
            return []
        data = self._post(
            "ListConversations",
            {"pageSize": max(1, min(page_size, 50)), "includeArchived": include_archived},
        )
        conversations = data.get("conversations", [])
        return conversations if isinstance(conversations, list) else []

    def get_summary(self) -> dict[str, Any]:
        """Retorna um resumo enxuto das conversas do Antigravity pronto para o relogio."""
        if not self.configured:
            return {
                "configured": False,
                "connected": False,
                "mode": "standalone",
                "running_count": 0,
                "idle_count": 0,
                "total_count": 0,
                "recent": [],
                "message": "Modo local ativo",
            }

        try:
            conversations = self.list_conversations(page_size=10)
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            return {
                "configured": True,
                "connected": False,
                "mode": "antigravity_offline",
                "running_count": 0,
                "idle_count": 0,
                "total_count": 0,
                "recent": [],
                "error": str(exc),
                "message": "Antigravity indisponivel",
            }

        running_count = 0
        idle_count = 0
        recent: list[dict[str, str]] = []

        for conv in conversations:
            state = conv.get("state") or {}
            annotations = conv.get("annotations") or {}
            run_state = str(state.get("runState", "RUN_STATE_IDLE"))
            if run_state in ("RUN_STATE_RUNNING", "RUN_STATE_CANCELLING"):
                running_count += 1
            else:
                idle_count += 1

            title = str(annotations.get("title") or state.get("summary") or conv.get("id") or "Sem titulo")
            if len(recent) < 5:
                recent.append(
                    {
                        "id": str(conv.get("id", "")),
                        "title": title[:48],
                        "run_state": run_state,
                    }
                )

        total_count = len(conversations)
        if running_count > 0:
            short_msg = f"AGY: {running_count} em execucao"
        elif total_count > 0:
            short_msg = f"AGY: {total_count} pronta(s)"
        else:
            short_msg = "AGY conectado (0 ativas)"

        return {
            "configured": True,
            "connected": True,
            "mode": "antigravity",
            "running_count": running_count,
            "idle_count": idle_count,
            "total_count": total_count,
            "recent": recent,
            "message": short_msg,
        }
