"""Carregamento de configuracao e utilitarios de rede do Bridge Server."""

from __future__ import annotations

import os
import secrets
import socket
import subprocess
from dataclasses import dataclass
from pathlib import Path


def load_dotenv(env_path: str | Path) -> dict[str, str]:
    """Le um arquivo .env simples (KEY=VALUE) sem sobrescrever variaveis existentes."""
    loaded: dict[str, str] = {}
    path = Path(env_path)
    if not path.is_file():
        return loaded

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        loaded[key] = value
        if key not in os.environ:
            os.environ[key] = value
    return loaded


def detect_local_ip() -> str:
    """Detecta o endereco IP IPv4 local provavel da maquina na LAN."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(0.2)
            sock.connect(("8.8.8.8", 80))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
    except OSError:
        pass

    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass

    return "127.0.0.1"


def detect_tailscale_ip() -> str | None:
    """Detecta o IPv4 do Tailscale (100.x.y.z) caso o cliente esteja conectado."""
    try:
        proc = subprocess.run(
            ["tailscale", "ip", "-4"],
            capture_output=True,
            text=True,
            timeout=0.6,
            check=False,
        )
        if proc.returncode == 0:
            for line in proc.stdout.splitlines():
                candidate = line.strip()
                if candidate and candidate.startswith("100."):
                    return candidate
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def resolve_default_env_path() -> Path:
    """Resolve o caminho padrao do .env (suporta repo local e instalacao global)."""
    explicit = os.environ.get("AGY_BRIDGE_ENV_FILE", "").strip()
    if explicit:
        return Path(explicit).expanduser()
    cwd_env = Path.cwd() / ".env"
    if cwd_env.is_file():
        return cwd_env
    project_root = Path(__file__).resolve().parent.parent
    repo_env = project_root / ".env"
    if repo_env.is_file() or (project_root / "server" / "bridge_server.py").is_file() and os.access(project_root, os.W_OK):
        return repo_env
    home_dir = Path.home() / ".agy-bridge"
    return home_dir / ".env"


def ensure_first_run_env(env_path: str | Path | None = None) -> tuple[Path, bool]:
    """Cria automaticamente um .env seguro na primeira execucao se nao houver token configurado."""
    target = Path(env_path) if env_path is not None else resolve_default_env_path()
    if target.is_file() or os.environ.get("AGY_BRIDGE_TOKEN", "").strip():
        return target, False

    target.parent.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(24)
    ntfy_topic = f"agy-{secrets.token_hex(12)}"
    data_file = str(target.parent / "bridge_state.json")
    content = (
        "# Gerado automaticamente na primeira execucao do AGY Bridge\n"
        "AGY_BRIDGE_HOST=0.0.0.0\n"
        "AGY_BRIDGE_PORT=8765\n"
        f"AGY_BRIDGE_TOKEN={token}\n"
        f"AGY_BRIDGE_DATA_FILE={data_file}\n"
        "AGY_BRIDGE_APPROVAL_TTL=300\n"
        f"AGY_NTFY_URL=https://ntfy.sh/{ntfy_topic}\n"
        "AGY_NTFY_PRIORITY=4\n"
    )
    target.write_text(content, encoding="utf-8")
    try:
        os.chmod(target, 0o600)
    except OSError:
        pass
    return target, True


def _int_env(name: str, default: int, minimum: int = 1) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return max(minimum, value)


def _float_env(name: str, default: float, minimum: float = 0.1) -> float:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    return max(minimum, value)


def _bool_env(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "sim")


@dataclass(frozen=True)
class BridgeConfig:
    """Configuracao imutavel do servidor local do AGY Bridge."""

    host: str = "0.0.0.0"
    port: int = 8765
    token: str = "dev-token-123"
    data_file: str | None = None
    approval_ttl_seconds: int = 300
    max_history: int = 100
    max_pending_approvals: int = 25
    max_sse_clients: int = 8
    max_body_bytes: int = 65536
    auth_max_failures: int = 10
    auth_window_seconds: float = 60.0
    auth_block_seconds: float = 120.0
    allow_default_token: bool = False
    tls_cert_file: str | None = None
    tls_key_file: str | None = None
    ntfy_url: str = ""
    ntfy_token: str = ""
    ntfy_priority: int = 4
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    webhook_url: str = ""
    notify_timeout_seconds: float = 5.0
    antigravity_ls_address: str = ""
    antigravity_csrf_token: str = ""
    antigravity_timeout_seconds: float = 2.5

    @property
    def tls_enabled(self) -> bool:
        return bool(self.tls_cert_file and self.tls_key_file)

    @classmethod
    def from_env(cls, env_file: str | Path | None = None) -> "BridgeConfig":
        """Constroi BridgeConfig a partir do ambiente e opcionalmente de um .env."""
        if env_file is not None:
            load_dotenv(env_file)
        else:
            load_dotenv(resolve_default_env_path())

        data_file_raw = os.environ.get("AGY_BRIDGE_DATA_FILE", "").strip()
        tls_cert = os.environ.get("AGY_BRIDGE_TLS_CERT", "").strip()
        tls_key = os.environ.get("AGY_BRIDGE_TLS_KEY", "").strip()
        return cls(
            host=os.environ.get("AGY_BRIDGE_HOST", "0.0.0.0").strip() or "0.0.0.0",
            port=_int_env("AGY_BRIDGE_PORT", 8765, minimum=0),
            token=os.environ.get("AGY_BRIDGE_TOKEN", "dev-token-123"),
            data_file=data_file_raw or None,
            approval_ttl_seconds=_int_env("AGY_BRIDGE_APPROVAL_TTL", 300, minimum=5),
            max_history=_int_env("AGY_BRIDGE_MAX_HISTORY", 100, minimum=10),
            max_pending_approvals=_int_env("AGY_BRIDGE_MAX_PENDING", 25, minimum=1),
            max_sse_clients=_int_env("AGY_BRIDGE_MAX_SSE_CLIENTS", 8, minimum=1),
            max_body_bytes=_int_env("AGY_BRIDGE_MAX_BODY_BYTES", 65536, minimum=1024),
            auth_max_failures=_int_env("AGY_BRIDGE_AUTH_MAX_FAILURES", 10, minimum=1),
            auth_window_seconds=_float_env("AGY_BRIDGE_AUTH_WINDOW", 60.0, minimum=1.0),
            auth_block_seconds=_float_env("AGY_BRIDGE_AUTH_BLOCK", 120.0, minimum=1.0),
            allow_default_token=_bool_env("AGY_BRIDGE_ALLOW_DEFAULT_TOKEN", False),
            tls_cert_file=tls_cert or None,
            tls_key_file=tls_key or None,
            ntfy_url=os.environ.get("AGY_NTFY_URL", "").strip(),
            ntfy_token=os.environ.get("AGY_NTFY_TOKEN", "").strip(),
            ntfy_priority=min(5, _int_env("AGY_NTFY_PRIORITY", 4, minimum=1)),
            telegram_bot_token=os.environ.get("AGY_TELEGRAM_BOT_TOKEN", "").strip(),
            telegram_chat_id=os.environ.get("AGY_TELEGRAM_CHAT_ID", "").strip(),
            webhook_url=os.environ.get("AGY_WEBHOOK_URL", "").strip(),
            notify_timeout_seconds=_float_env("AGY_NOTIFY_TIMEOUT", 5.0, minimum=1.0),
            antigravity_ls_address=os.environ.get("ANTIGRAVITY_LS_ADDRESS", "").strip(),
            antigravity_csrf_token=os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "").strip(),
            antigravity_timeout_seconds=_float_env("AGY_ANTIGRAVITY_TIMEOUT", 2.5, minimum=0.2),
        )
