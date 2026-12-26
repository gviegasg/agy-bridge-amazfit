"""Utilitarios de seguranca: rate limiting, validacao loopback/Host, sanitizacao de logs e token."""

from __future__ import annotations

import ipaddress
import re
import threading
import time
from collections import deque

DEFAULT_DEV_TOKEN = "dev-token-123"
MIN_NETWORK_TOKEN_LEN = 16

_TOKEN_QUERY_RE = re.compile(r"([?&]token=)[^&\s]+", re.IGNORECASE)


def is_loopback_ip(ip_str: str) -> bool:
    """Retorna True somente se o endereco IP pertencer ao loopback local."""
    if not ip_str:
        return False
    clean = ip_str.strip().lower()
    if clean == "localhost":
        return True
    if clean.startswith("::ffff:"):
        clean = clean[7:]
    try:
        return ipaddress.ip_address(clean).is_loopback
    except ValueError:
        return False


def is_allowed_loopback_host(host_header: str, port: int) -> bool:
    """Valida o cabecalho Host contra ataques de DNS Rebinding em rotas localhost."""
    if not host_header:
        return False
    clean = host_header.strip().lower()
    allowed = {
        "127.0.0.1",
        f"127.0.0.1:{port}",
        "localhost",
        f"localhost:{port}",
        "[::1]",
        f"[::1]:{port}",
    }
    return clean in allowed


def is_allowed_local_origin(origin_header: str, port: int, scheme: str = "http") -> bool:
    """Permite CORS apenas para a propria origem localhost/127.0.0.1 (nunca wildcard '*')."""
    if not origin_header:
        return False
    clean = origin_header.strip().lower().rstrip("/")
    allowed = {
        f"{scheme}://127.0.0.1:{port}",
        f"{scheme}://localhost:{port}",
        f"{scheme}://[::1]:{port}",
    }
    return clean in allowed


def sanitize_log_text(text: str) -> str:
    """Mascara parametros ?token=... para evitar vazamento de segredos em logs."""
    return _TOKEN_QUERY_RE.sub(r"\1***", str(text))


def validate_token_for_bind(
    host: str,
    token: str,
    allow_default_token: bool = False,
) -> tuple[bool, str]:
    """Impede expor o servidor na rede (0.0.0.0/LAN) com token padrao ou fraco."""
    if is_loopback_ip(host):
        return True, ""

    if not token or not token.strip():
        return False, "AGY_BRIDGE_TOKEN vazio nao e permitido fora de localhost."

    if allow_default_token:
        return True, ""

    if token == DEFAULT_DEV_TOKEN:
        return (
            False,
            "Token padrao 'dev-token-123' bloqueado ao expor na rede (0.0.0.0). "
            "Execute 'python3 scripts/init_env.py' para gerar um token seguro "
            "(ou defina AGY_BRIDGE_ALLOW_DEFAULT_TOKEN=1 apenas para testes locais).",
        )

    if len(token.strip()) < MIN_NETWORK_TOKEN_LEN:
        return (
            False,
            f"AGY_BRIDGE_TOKEN muito curto ({len(token.strip())} chars) para exposicao na rede. "
            f"Use ao menos {MIN_NETWORK_TOKEN_LEN} caracteres (ex.: python3 scripts/init_env.py).",
        )

    return True, ""


class AuthRateLimiter:
    """Rate limiter thread-safe por IP cliente para falhas de autenticacao (401 -> 429)."""

    def __init__(
        self,
        max_failures: int = 10,
        window_seconds: float = 60.0,
        block_seconds: float = 120.0,
    ) -> None:
        self._lock = threading.Lock()
        self._max_failures = max(1, int(max_failures))
        self._window = max(1.0, float(window_seconds))
        self._block = max(1.0, float(block_seconds))
        self._failures: dict[str, deque[float]] = {}
        self._blocked_until: dict[str, float] = {}

    def is_blocked(self, client_ip: str, now: float | None = None) -> tuple[bool, int]:
        ts = time.monotonic() if now is None else now
        with self._lock:
            until = self._blocked_until.get(client_ip, 0.0)
            if ts < until:
                return True, max(1, int(until - ts) + 1)
            if until > 0.0:
                self._blocked_until.pop(client_ip, None)
            return False, 0

    def record_failure(self, client_ip: str, now: float | None = None) -> tuple[bool, int]:
        ts = time.monotonic() if now is None else now
        with self._lock:
            q = self._failures.setdefault(client_ip, deque())
            cutoff = ts - self._window
            while q and q[0] < cutoff:
                q.popleft()
            q.append(ts)
            if len(q) >= self._max_failures:
                self._blocked_until[client_ip] = ts + self._block
                q.clear()
                return True, int(self._block)
            return False, 0

    def record_success(self, client_ip: str) -> None:
        with self._lock:
            self._failures.pop(client_ip, None)
            self._blocked_until.pop(client_ip, None)
