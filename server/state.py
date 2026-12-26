"""Gerenciamento de estado thread-safe, aprovacoes pendentes, historico e pub/sub SSE."""

from __future__ import annotations

import json
import queue
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SUPPORTED_ACTIONS = frozenset(
    {
        "ping",
        "status",
        "confirm",
        "cancel",
        "pause",
        "resume",
        "agy_status",
    }
)


def _iso_utc(ts: float | None) -> str | None:
    if ts is None:
        return None
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def _truncate(text: str, limit: int) -> str:
    cleaned = " ".join(str(text).split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: max(0, limit - 1)].rstrip() + "…"


@dataclass
class ApprovalRequest:
    """Representa um pedido de confirmacao enviado do PC para o Amazfit GTS 4."""

    id: str
    title: str
    detail: str
    source: str
    status: str
    created_at: float
    expires_at: float
    critical: bool = False
    resolved_at: float | None = None
    resolved_by: str | None = None

    def to_dict(self, now: float | None = None) -> dict[str, Any]:
        current = time.time() if now is None else now
        remaining = max(0, int(round(self.expires_at - current))) if self.status == "pending" else 0
        return {
            "id": self.id,
            "title": self.title,
            "detail": self.detail,
            "source": self.source,
            "status": self.status,
            "critical": self.critical,
            "created_at": _iso_utc(self.created_at),
            "expires_at": _iso_utc(self.expires_at),
            "resolved_at": _iso_utc(self.resolved_at),
            "resolved_by": self.resolved_by,
            "remaining_seconds": remaining,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ApprovalRequest":
        def parse_ts(value: Any, fallback: float) -> float:
            if isinstance(value, (int, float)):
                return float(value)
            if isinstance(value, str) and value:
                try:
                    return datetime.fromisoformat(value).timestamp()
                except ValueError:
                    return fallback
            return fallback

        now = time.time()
        resolved_raw = payload.get("resolved_at")
        return cls(
            id=str(payload["id"]),
            title=str(payload.get("title", "Solicitacao")),
            detail=str(payload.get("detail", "")),
            source=str(payload.get("source", "api")),
            status=str(payload.get("status", "pending")),
            created_at=parse_ts(payload.get("created_at"), now),
            expires_at=parse_ts(payload.get("expires_at"), now),
            critical=bool(payload.get("critical", False)),
            resolved_at=parse_ts(resolved_raw, now) if resolved_raw else None,
            resolved_by=str(payload["resolved_by"]) if payload.get("resolved_by") else None,
        )


class BridgeState:
    """Estado central concorrente do Bridge Server."""

    def __init__(
        self,
        approval_ttl_seconds: int = 300,
        max_history: int = 100,
        data_file: str | None = None,
        max_pending_approvals: int = 25,
        max_sse_clients: int = 8,
    ) -> None:
        self._lock = threading.RLock()
        self._approval_ttl_seconds = max(5, int(approval_ttl_seconds))
        self._max_history = max(10, int(max_history))
        self._max_pending_approvals = max(1, int(max_pending_approvals))
        self._max_sse_clients = max(1, int(max_sse_clients))
        self._data_file = Path(data_file) if data_file else None

        self._started_at = time.time()
        self._paused = False
        self._last_watch_seen_at: float | None = None
        self._approvals: dict[str, ApprovalRequest] = {}
        self._approval_events: dict[str, threading.Event] = {}
        self._history: list[dict[str, Any]] = []
        self._subscribers: list[queue.Queue[dict[str, Any]]] = []
        self._stats: dict[str, int] = {
            "commands_total": 0,
            "confirmed_total": 0,
            "cancelled_total": 0,
            "approvals_created": 0,
            "approvals_expired": 0,
        }

        self._load_persisted()

    # ------------------------------------------------------------------
    # Persistencia opcional em disco
    # ------------------------------------------------------------------

    def _load_persisted(self) -> None:
        if not self._data_file or not self._data_file.is_file():
            return
        try:
            raw = json.loads(self._data_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return

        with self._lock:
            self._paused = bool(raw.get("paused", False))
            history = raw.get("history", [])
            if isinstance(history, list):
                self._history = history[: self._max_history]
            approvals = raw.get("approvals", [])
            if isinstance(approvals, list):
                for item in approvals:
                    if isinstance(item, dict) and "id" in item:
                        req = ApprovalRequest.from_dict(item)
                        self._approvals[req.id] = req
                        ev = threading.Event()
                        if req.status != "pending":
                            ev.set()
                        self._approval_events[req.id] = ev
            stats = raw.get("stats")
            if isinstance(stats, dict):
                for key in self._stats:
                    if isinstance(stats.get(key), int):
                        self._stats[key] = stats[key]
            self._expire_stale_locked(time.time())

    def _persist_locked(self) -> None:
        if not self._data_file:
            return
        snapshot = {
            "paused": self._paused,
            "history": self._history[: self._max_history],
            "approvals": [req.to_dict() for req in list(self._approvals.values())[-50:]],
            "stats": dict(self._stats),
        }
        try:
            self._data_file.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self._data_file.with_suffix(self._data_file.suffix + ".tmp")
            tmp_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp_path.replace(self._data_file)
        except OSError:
            pass

    # ------------------------------------------------------------------
    # Pub/Sub para Server-Sent Events (SSE)
    # ------------------------------------------------------------------

    def subscribe(self) -> queue.Queue[dict[str, Any]] | None:
        with self._lock:
            if len(self._subscribers) >= self._max_sse_clients:
                return None
            sub: queue.Queue[dict[str, Any]] = queue.Queue(maxsize=32)
            self._subscribers.append(sub)
            return sub

    def unsubscribe(self, sub: queue.Queue[dict[str, Any]]) -> None:
        with self._lock:
            if sub in self._subscribers:
                self._subscribers.remove(sub)

    def _broadcast_locked(self, event_type: str, data: dict[str, Any]) -> None:
        event = {"type": event_type, "timestamp": _iso_utc(time.time()), "data": data}
        dead: list[queue.Queue[dict[str, Any]]] = []
        for sub in self._subscribers:
            try:
                sub.put_nowait(event)
            except queue.Full:
                try:
                    sub.get_nowait()
                    sub.put_nowait(event)
                except queue.Empty:
                    dead.append(sub)
        for sub in dead:
            if sub in self._subscribers:
                self._subscribers.remove(sub)

    # ------------------------------------------------------------------
    # Expiracao e fila de aprovacoes
    # ------------------------------------------------------------------

    def _expire_stale_locked(self, now: float) -> bool:
        changed = False
        for req in self._approvals.values():
            if req.status == "pending" and now >= req.expires_at:
                req.status = "expired"
                req.resolved_at = now
                req.resolved_by = "timeout"
                self._stats["approvals_expired"] += 1
                ev = self._approval_events.get(req.id)
                if ev:
                    ev.set()
                self._append_history_locked(
                    action="expire",
                    ok=False,
                    message=f"Expirado: {_truncate(req.title, 40)}",
                    source="system",
                    approval_id=req.id,
                )
                changed = True
        if changed:
            self._persist_locked()
        return changed

    def _pending_list_locked(self, now: float) -> list[ApprovalRequest]:
        self._expire_stale_locked(now)
        return [req for req in self._approvals.values() if req.status == "pending"]

    def _append_history_locked(
        self,
        action: str,
        ok: bool,
        message: str,
        source: str,
        approval_id: str | None = None,
    ) -> dict[str, Any]:
        entry = {
            "id": f"evt_{uuid.uuid4().hex[:8]}",
            "timestamp": _iso_utc(time.time()),
            "action": action,
            "ok": ok,
            "message": message,
            "source": source,
            "approval_id": approval_id,
        }
        self._history.insert(0, entry)
        if len(self._history) > self._max_history:
            del self._history[self._max_history :]
        return entry

    def create_approval(
        self,
        title: str,
        detail: str = "",
        source: str = "api",
        ttl_seconds: int | None = None,
        critical: bool = False,
    ) -> dict[str, Any]:
        clean_title = _truncate(title.strip(), 80)
        if not clean_title:
            raise ValueError("O titulo da solicitacao e obrigatorio")
        clean_detail = _truncate(detail.strip(), 180)
        ttl = self._approval_ttl_seconds if ttl_seconds is None else max(5, min(int(ttl_seconds), 3600))

        now = time.time()
        req = ApprovalRequest(
            id=f"apr_{uuid.uuid4().hex[:8]}",
            title=clean_title,
            detail=clean_detail,
            source=source.strip() or "api",
            status="pending",
            created_at=now,
            expires_at=now + ttl,
            critical=bool(critical),
        )
        with self._lock:
            pending = self._pending_list_locked(now)
            if len(pending) >= self._max_pending_approvals:
                raise OverflowError(
                    f"Limite de {self._max_pending_approvals} solicitacoes pendentes atingido"
                )
            self._approvals[req.id] = req
            self._approval_events[req.id] = threading.Event()
            self._stats["approvals_created"] += 1
            self._append_history_locked(
                action="approval_created",
                ok=True,
                message=f"Pendente: {_truncate(req.title, 40)}",
                source=req.source,
                approval_id=req.id,
            )
            payload = req.to_dict(now)
            self._persist_locked()
            self._broadcast_locked("approval_created", payload)
            return payload

    def get_approval(self, approval_id: str) -> dict[str, Any] | None:
        now = time.time()
        with self._lock:
            self._expire_stale_locked(now)
            req = self._approvals.get(approval_id)
            return req.to_dict(now) if req else None

    def list_approvals(self, status: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        now = time.time()
        with self._lock:
            self._expire_stale_locked(now)
            items = list(self._approvals.values())
            items.reverse()
            if status:
                items = [item for item in items if item.status == status]
            return [item.to_dict(now) for item in items[: max(1, min(limit, 100))]]

    def delete_approval(self, approval_id: str) -> bool:
        with self._lock:
            req = self._approvals.pop(approval_id, None)
            ev = self._approval_events.pop(approval_id, None)
            if ev:
                ev.set()
            if req is None:
                return False
            self._persist_locked()
            self._broadcast_locked("approval_deleted", {"id": approval_id})
            return True

    def wait_for_approval(self, approval_id: str, timeout: float) -> dict[str, Any] | None:
        with self._lock:
            ev = self._approval_events.get(approval_id)
            req = self._approvals.get(approval_id)
            if req is None or ev is None:
                return None
            if req.status != "pending":
                return req.to_dict()
            effective_timeout = max(0.1, min(float(timeout), max(0.1, req.expires_at - time.time())))

        ev.wait(timeout=effective_timeout)
        return self.get_approval(approval_id)

    def resolve_approval(
        self,
        approval_id: str | None,
        decision: str,
        resolved_by: str = "watch",
    ) -> tuple[bool, str, dict[str, Any] | None]:
        if decision not in ("confirmed", "cancelled"):
            return False, f"Decisao invalida: {decision}", None

        now = time.time()
        with self._lock:
            pending = self._pending_list_locked(now)
            target: ApprovalRequest | None = None
            if approval_id:
                target = self._approvals.get(approval_id)
                if target is None:
                    return False, f"Solicitacao nao encontrada: {approval_id}", None
                if target.status != "pending":
                    return False, f"Solicitacao ja encerrada ({target.status})", target.to_dict(now)
            elif pending:
                target = pending[0]
            else:
                return False, "Nenhuma solicitacao pendente", None

            target.status = decision
            target.resolved_at = now
            target.resolved_by = resolved_by
            ev = self._approval_events.get(target.id)
            if ev:
                ev.set()

            label = "Confirmado" if decision == "confirmed" else "Cancelado"
            if decision == "confirmed":
                self._stats["confirmed_total"] += 1
            else:
                self._stats["cancelled_total"] += 1

            msg = f"{label}: {_truncate(target.title, 34)}"
            self._append_history_locked(
                action="confirm" if decision == "confirmed" else "cancel",
                ok=True,
                message=msg,
                source=resolved_by,
                approval_id=target.id,
            )
            payload = target.to_dict(now)
            self._persist_locked()
            self._broadcast_locked("approval_resolved", payload)
            return True, msg, payload

    # ------------------------------------------------------------------
    # Execucao de comandos e consulta de status/historico
    # ------------------------------------------------------------------

    def get_history(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._history[: max(1, min(limit, self._max_history))])

    def get_status_payload(self, agy_summary: dict[str, Any] | None = None) -> dict[str, Any]:
        now = time.time()
        with self._lock:
            pending = self._pending_list_locked(now)
            active = pending[0].to_dict(now) if pending else None
            pending_count = len(pending)

            if self._paused:
                headline = "Bridge pausado"
            elif active is not None:
                headline = f"Aprovar: {_truncate(active['title'], 32)}"
            elif agy_summary and agy_summary.get("connected"):
                headline = str(agy_summary.get("message", "Antigravity pronto"))
            else:
                headline = "Antigravity pronto"

            return {
                "ok": True,
                "message": headline,
                "state": "paused" if self._paused else ("pending" if active else "ready"),
                "paused": self._paused,
                "uptime_seconds": int(now - self._started_at),
                "server_time": _iso_utc(now),
                "last_watch_seen_at": _iso_utc(self._last_watch_seen_at),
                "pending_count": pending_count,
                "active_approval": active,
                "antigravity": agy_summary
                or {
                    "configured": False,
                    "connected": False,
                    "mode": "standalone",
                    "message": "Modo local ativo",
                },
                "stats": dict(self._stats),
            }

    def execute_command(
        self,
        action: str,
        source: str = "watch",
        approval_id: str | None = None,
        agy_summary: dict[str, Any] | None = None,
    ) -> tuple[int, dict[str, Any]]:
        action_clean = str(action or "").strip().lower()
        if action_clean not in SUPPORTED_ACTIONS:
            return 400, {"ok": False, "message": f"Acao invalida: {action}"}

        now = time.time()
        with self._lock:
            self._expire_stale_locked(now)
            self._stats["commands_total"] += 1
            if source == "watch":
                self._last_watch_seen_at = now

            if action_clean == "ping":
                msg = "Conexao OK"
                self._append_history_locked("ping", True, msg, source)
                self._persist_locked()
                payload = {
                    "ok": True,
                    "action": "ping",
                    "message": msg,
                    "server_time": _iso_utc(now),
                }
                self._broadcast_locked("command", payload)
                return 200, payload

            if action_clean == "status":
                status_payload = self.get_status_payload(agy_summary=agy_summary)
                self._append_history_locked("status", True, status_payload["message"], source)
                self._persist_locked()
                status_payload["action"] = "status"
                self._broadcast_locked("command", {"action": "status", "message": status_payload["message"]})
                return 200, status_payload

            if action_clean == "agy_status":
                summary = agy_summary or {
                    "configured": False,
                    "connected": False,
                    "mode": "standalone",
                    "message": "Modo local ativo",
                }
                msg = str(summary.get("message", "Modo local ativo"))
                self._append_history_locked("agy_status", True, msg, source)
                self._persist_locked()
                payload = {
                    "ok": True,
                    "action": "agy_status",
                    "message": msg,
                    "antigravity": summary,
                    "server_time": _iso_utc(now),
                }
                self._broadcast_locked("command", payload)
                return 200, payload

            if action_clean == "pause":
                self._paused = True
                msg = "Bridge pausado"
                self._append_history_locked("pause", True, msg, source)
                self._persist_locked()
                payload = {"ok": True, "action": "pause", "paused": True, "message": msg}
                self._broadcast_locked("state_changed", payload)
                return 200, payload

            if action_clean == "resume":
                self._paused = False
                msg = "Bridge retomado"
                self._append_history_locked("resume", True, msg, source)
                self._persist_locked()
                payload = {"ok": True, "action": "resume", "paused": False, "message": msg}
                self._broadcast_locked("state_changed", payload)
                return 200, payload

            if action_clean in ("confirm", "cancel"):
                decision = "confirmed" if action_clean == "confirm" else "cancelled"
                pending = self._pending_list_locked(now)
                if approval_id or pending:
                    ok, msg, resolved = self.resolve_approval(
                        approval_id=approval_id,
                        decision=decision,
                        resolved_by=source,
                    )
                    code = 200 if ok else 404
                    return code, {
                        "ok": ok,
                        "action": action_clean,
                        "message": msg,
                        "approval": resolved,
                        "pending_count": len(self._pending_list_locked(now)),
                    }

                # Compatibilidade com envio avulso (sem solicitacao pendente na fila)
                if decision == "confirmed":
                    self._stats["confirmed_total"] += 1
                    msg = "Acao confirmada"
                else:
                    self._stats["cancelled_total"] += 1
                    msg = "Acao cancelada"
                self._append_history_locked(action_clean, True, msg, source)
                self._persist_locked()
                payload = {
                    "ok": True,
                    "action": action_clean,
                    "message": msg,
                    "approval": None,
                    "pending_count": 0,
                }
                self._broadcast_locked("command", payload)
                return 200, payload

        return 400, {"ok": False, "message": f"Acao nao tratada: {action}"}
