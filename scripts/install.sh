#!/usr/bin/env bash
# Instalador 1-comando do AGY Bridge (Linux e macOS)
# Uso: curl -fsSL https://raw.githubusercontent.com/gviegasg/agy-bridge-amazfit/main/scripts/install.sh | bash
set -euo pipefail

REPO_URL="https://github.com/gviegasg/agy-bridge-amazfit"
TARBALL_URL="${REPO_URL}/archive/refs/heads/main.tar.gz"
BASE_DIR="${HOME}/.agy-bridge"
APP_DIR="${BASE_DIR}/app"
BIN_DIR="${HOME}/.local/bin"
ENV_FILE="${BASE_DIR}/.env"

echo "============================================================"
echo "  AGY Bridge — Instalador Rápido (Linux / macOS)"
echo "============================================================"

if ! command -v python3 >/dev/null 2>&1; then
  echo "[ERRO] Python 3.10+ não encontrado. Instale Python 3 e tente novamente." >&2
  exit 1
fi

PY_OK="$(python3 -c 'import sys; print(1 if sys.version_info >= (3, 10) else 0)')"
if [ "${PY_OK}" != "1" ]; then
  echo "[ERRO] Python 3.10 ou superior é necessário (atual: $(python3 --version))." >&2
  exit 1
fi

mkdir -p "${BASE_DIR}" "${BIN_DIR}"

echo "[1/4] Baixando AGY Bridge..."
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "${TMP_DIR}"' EXIT

if command -v curl >/dev/null 2>&1; then
  curl -fsSL "${TARBALL_URL}" -o "${TMP_DIR}/agy.tar.gz"
elif command -v wget >/dev/null 2>&1; then
  wget -qO "${TMP_DIR}/agy.tar.gz" "${TARBALL_URL}"
else
  echo "[ERRO] Instale curl ou wget para baixar o AGY Bridge." >&2
  exit 1
fi

tar -xzf "${TMP_DIR}/agy.tar.gz" -C "${TMP_DIR}"
EXTRACTED="$(find "${TMP_DIR}" -maxdepth 1 -mindepth 1 -type d | head -n 1)"
rm -rf "${APP_DIR}"
mv "${EXTRACTED}" "${APP_DIR}"

echo "[2/4] Criando comandos globais (agy-bridge e agy-cli)..."
cat > "${BIN_DIR}/agy-bridge" <<EOF
#!/usr/bin/env bash
export AGY_BRIDGE_ENV_FILE="${ENV_FILE}"
exec python3 "${APP_DIR}/server/bridge_server.py" "\$@"
EOF

cat > "${BIN_DIR}/agy-cli" <<EOF
#!/usr/bin/env bash
export AGY_BRIDGE_ENV_FILE="${ENV_FILE}"
exec python3 "${APP_DIR}/server/cli.py" "\$@"
EOF

chmod +x "${BIN_DIR}/agy-bridge" "${BIN_DIR}/agy-cli"

echo "[3/4] Configurando credenciais seguras (${ENV_FILE})..."
if [ ! -f "${ENV_FILE}" ]; then
  AGY_BRIDGE_ENV_FILE="${ENV_FILE}" python3 -c "
import sys
sys.path.insert(0, '${APP_DIR}')
from server.config import ensure_first_run_env
ensure_first_run_env('${ENV_FILE}')
"
  echo "  ✔ .env seguro gerado (token forte + tópico ntfy privado, chmod 600)"
else
  echo "  ✔ .env existente preservado (${ENV_FILE})"
fi

# Instala Skill do Antigravity automaticamente se o Google Antigravity estiver presente
if [ -d "${HOME}/.gemini/antigravity" ] && [ -f "${APP_DIR}/antigravity-skill/SKILL.md" ]; then
  SKILL_DST="${HOME}/.gemini/antigravity/skills/agy-bridge"
  mkdir -p "${SKILL_DST}"
  cp "${APP_DIR}/antigravity-skill/SKILL.md" "${SKILL_DST}/SKILL.md"
  echo "  ✔ Skill do Antigravity instalada em ${SKILL_DST}/SKILL.md"
fi

echo "[4/4] Verificando inicialização automática..."
SERVICE_ACTIVE=0
if command -v systemctl >/dev/null 2>&1 && systemctl --user status >/dev/null 2>&1; then
  UNIT_DIR="${HOME}/.config/systemd/user"
  mkdir -p "${UNIT_DIR}"
  cat > "${UNIT_DIR}/agy-bridge.service" <<EOF
[Unit]
Description=AGY Bridge Server (Amazfit / Zepp OS)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=${APP_DIR}
Environment=PYTHONUNBUFFERED=1
Environment=AGY_BRIDGE_ENV_FILE=${ENV_FILE}
ExecStart=/usr/bin/python3 "${APP_DIR}/server/bridge_server.py"
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
EOF
  systemctl --user daemon-reload
  systemctl --user enable --now agy-bridge.service
  SERVICE_ACTIVE=1
  echo "  ✔ Serviço systemd --user ativado (inicia automaticamente com o PC)"
fi

echo ""
echo "============================================================"
echo "  Instalação concluída!"
echo "============================================================"
if [ "${SERVICE_ACTIVE}" = "1" ]; then
  echo "  O servidor já está ONLINE em segundo plano!"
  echo "  1. Abra no navegador:  http://127.0.0.1:8765/"
else
  echo "  1. Inicie o servidor:  ${BIN_DIR}/agy-bridge --open"
fi
echo "  2. Copie a URL e o Token no Painel Web e cole no App Zepp"
echo "     (AGY Bridge → Configurações / Settings)."
echo "  3. Teste no terminal:  ${BIN_DIR}/agy-cli ask \"Tudo pronto?\" --wait"
if ! echo ":${PATH}:" | grep -q ":${BIN_DIR}:"; then
  echo ""
  echo "  Dica: adicione ${BIN_DIR} ao seu PATH:"
  echo "    export PATH=\"\$HOME/.local/bin:\$PATH\""
fi
echo "============================================================"
