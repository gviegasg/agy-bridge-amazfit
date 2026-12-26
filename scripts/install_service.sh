#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
SERVICE_SRC="${ROOT_DIR}/deploy/agy-bridge.service"
TARGET_DIR="${HOME}/.config/systemd/user"
SERVICE_DST="${TARGET_DIR}/agy-bridge.service"

mkdir -p "${TARGET_DIR}"
cp "${SERVICE_SRC}" "${SERVICE_DST}"

systemctl --user daemon-reload
systemctl --user enable --now agy-bridge.service
systemctl --user status agy-bridge.service --no-pager

echo ""
echo "Servico agy-bridge instalado e iniciado!"
echo "Logs: journalctl --user -u agy-bridge.service -f"
