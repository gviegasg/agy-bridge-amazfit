#!/usr/bin/env python3
"""Gera ou atualiza um arquivo .env local seguro (chmod 0600) com token e topico ntfy secretos."""

from __future__ import annotations

import argparse
import os
import secrets
import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from server.config import detect_local_ip, load_dotenv


def generate_ntfy_topic_url(base_url: str = "https://ntfy.sh") -> tuple[str, str]:
    topic = f"agy-{secrets.token_hex(12)}"
    return f"{base_url.rstrip('/')}/{topic}", topic


def ensure_ntfy_in_env(target_path: Path, ntfy_base: str = "https://ntfy.sh") -> tuple[bool, str, str]:
    """Adiciona AGY_NTFY_URL a um .env existente preservando AGY_BRIDGE_TOKEN."""
    if not target_path.exists():
        raise FileNotFoundError(f"Arquivo nao encontrado: {target_path}")

    existing = load_dotenv(target_path)
    if existing.get("AGY_NTFY_URL", "").strip():
        url = existing["AGY_NTFY_URL"].strip()
        topic = url.rstrip("/").split("/")[-1]
        return False, url, topic

    url, topic = generate_ntfy_topic_url(ntfy_base)
    content = target_path.read_text(encoding="utf-8")
    addition = (
        "\n# Push instantaneo via ntfy (assinado no app ntfy do celular e espelhado no GTS 4)\n"
        f"AGY_NTFY_URL={url}\n"
        "AGY_NTFY_PRIORITY=4\n"
    )
    target_path.write_text(content.rstrip() + "\n" + addition, encoding="utf-8")
    try:
        os.chmod(target_path, 0o600)
    except OSError:
        pass
    return True, url, topic


def generate_env_file(
    target_path: Path,
    port: int = 8765,
    host: str = "0.0.0.0",
    persist: bool = True,
    force: bool = False,
    enable_ntfy: bool = True,
    ntfy_base: str = "https://ntfy.sh",
) -> tuple[bool, str, Path]:
    """Cria o arquivo .env com token criptograficamente seguro e topico ntfy opcional."""
    if target_path.exists() and not force:
        return False, "", target_path

    token = secrets.token_urlsafe(24)
    ntfy_url, _ = generate_ntfy_topic_url(ntfy_base)
    lines = [
        "# Gerado por scripts/init_env.py — nao versionar no Git",
        f"AGY_BRIDGE_HOST={host}",
        f"AGY_BRIDGE_PORT={port}",
        f"AGY_BRIDGE_TOKEN={token}",
        "AGY_BRIDGE_APPROVAL_TTL=300",
        "AGY_BRIDGE_MAX_HISTORY=100",
    ]
    if persist:
        lines.append("AGY_BRIDGE_DATA_FILE=./bridge_state.json")
    else:
        lines.append("# AGY_BRIDGE_DATA_FILE=./bridge_state.json")

    lines.append("")
    lines.append("# Push instantaneo via ntfy (espelhado pelo App Zepp no relogio)")
    if enable_ntfy:
        lines.append(f"AGY_NTFY_URL={ntfy_url}")
        lines.append("AGY_NTFY_PRIORITY=4")
    else:
        lines.append(f"# AGY_NTFY_URL={ntfy_url}")

    lines.extend(
        [
            "",
            "# Opcional: integracao com Antigravity Language Server",
            "# ANTIGRAVITY_LS_ADDRESS=127.0.0.1:42100",
            "# ANTIGRAVITY_CSRF_TOKEN=",
            "",
        ]
    )

    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_text("\n".join(lines), encoding="utf-8")
    try:
        os.chmod(target_path, 0o600)
    except OSError:
        pass
    return True, token, target_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gera ou atualiza .env seguro com token aleatorio e topico ntfy."
    )
    parser.add_argument(
        "--output",
        default=str(_PROJECT_ROOT / ".env"),
        help="Caminho do arquivo .env (padrao: .env na raiz do projeto)",
    )
    parser.add_argument("--port", type=int, default=8765, help="Porta HTTP do bridge (padrao: 8765)")
    parser.add_argument("--host", default="0.0.0.0", help="Host de bind (padrao: 0.0.0.0)")
    parser.add_argument(
        "--no-persist",
        action="store_true",
        help="Desabilita persistencia automatica em ./bridge_state.json",
    )
    parser.add_argument(
        "--no-ntfy",
        action="store_true",
        help="Nao habilita AGY_NTFY_URL automaticamente",
    )
    parser.add_argument(
        "--add-ntfy",
        action="store_true",
        help="Adiciona um topico ntfy secreto a um .env ja existente sem trocar o Bearer Token",
    )
    parser.add_argument(
        "--ntfy-base",
        default="https://ntfy.sh",
        help="Servidor base ntfy (padrao: https://ntfy.sh)",
    )
    parser.add_argument("--force", action="store_true", help="Sobrescreve um .env ja existente")
    args = parser.parse_args(argv)

    target = Path(args.output)

    if args.add_ntfy:
        try:
            added, url, topic = ensure_ntfy_in_env(target, ntfy_base=args.ntfy_base)
        except FileNotFoundError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        status = "Topico ntfy adicionado ao .env (Bearer Token preservado)" if added else "AGY_NTFY_URL ja configurado no .env"
        print(status)
        print(f"  AGY_NTFY_URL : {url}")
        print(f"  Topico ntfy  : {topic}  (assine este nome no app ntfy do celular)")
        return 0

    created, token, path = generate_env_file(
        target_path=target,
        port=args.port,
        host=args.host,
        persist=not args.no_persist,
        force=args.force,
        enable_ntfy=not args.no_ntfy,
        ntfy_base=args.ntfy_base,
    )
    if not created:
        print(f"Arquivo ja existe: {path} (use --add-ntfy para adicionar push ou --force para recriar)", file=sys.stderr)
        return 1

    local_ip = detect_local_ip()
    env_data = load_dotenv(path)
    print(f"Arquivo criado com permissao restrita (0600): {path}")
    print(f"  URL p/ App Zepp : http://{local_ip}:{args.port}")
    print(f"  Bearer Token    : {token}")
    if env_data.get("AGY_NTFY_URL"):
        topic = env_data["AGY_NTFY_URL"].rstrip("/").split("/")[-1]
        print(f"  Topico ntfy     : {topic}  (assine este nome no app ntfy do celular)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
