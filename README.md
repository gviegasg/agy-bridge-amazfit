# Amazfit (Zepp OS) — Antigravity Bridge

Sistema completo ponta a ponta para controlar, monitorar e aprovar ações do ambiente **Antigravity** diretamente pelo seu smartwatch **Amazfit com Zepp OS 2.0 a 5.0** (suporte nativo verificado via `zeus build` para **21 modelos**, quadrados e redondos), composto por:

- **Bridge Server em Python 3 puro (`server/`)**: servidor HTTP concorrente (`ThreadingHTTPServer`), fila de aprovações com expiração (TTL) e *long-polling*, histórico persistente opcional, eventos em tempo real (SSE), conector opcional para o `ConversationService` local do Antigravity, **Painel Web com Simulador Multi-Dispositivo** e **CLI**.
- **Mini Program Zepp OS (`zepp-app/`)**: aplicativo multi-tela com **motor de layout responsivo** (telas quadradas `390×450`, `320×380` e redondas `360×360` até `480×480` com áreas seguras circulares), Side Service com `@zeppos/zml` (`app-side/index.js`) e **Settings App** no celular (`setting/index.js`) para configurar IP e Token sem editar código.

---

## Smartwatches Compatíveis (21 modelos em 10 targets single-chip p/ QR Code `--local`)

| Target em `app.json` | Formato / Resolução | Chip | Modelos suportados |
| --- | --- | --- | --- |
| `gts-4` | Quadrado 390×450 | NXP | Amazfit **GTS 4**, **Cheetah (Square)** |
| `square-390-apollo` | Quadrado 390×450 | APOLLO | Amazfit **Active** |
| `square-390-zps` | Quadrado 390×450 | ZPS | Amazfit **Active 2 (Square)**, **Bip 6** |
| `square-320` | Quadrado 320×380 | APOLLO | Amazfit **Bip 5**, **Bip 5 Unity** |
| `round-480-nxp` | Redondo 480×480 | NXP | Amazfit **Balance**, **Cheetah Pro**, **T-Rex 3** |
| `round-480-zps` | Redondo 480×480 | ZPS | Amazfit **Balance 2**, **T-Rex 3 Pro (48mm)**, **Active Max**, **T-Rex Ultra 2** |
| `round-466-nxp` | Redondo 466×466 | NXP | Amazfit **GTR 4** |
| `round-466-zps` | Redondo 466×466 | ZPS | Amazfit **Active 2 (Round)**, **T-Rex 3 Pro (44mm)**, **Active 3 Premium** |
| `round-454` | Redondo 454×454 | NXP | Amazfit **Cheetah (Round)**, **T-Rex Ultra** |
| `round-360` | Redondo 360×360 | APOLLO | Amazfit **Active Edge** |

*(Observação: modelos Zepp OS 1.0 ou 2.0 Lite sem suporte completo a `API_LEVEL 3.0` / Side Service — como GTS 3, GTS 4 mini, GTR Mini e Falcon — não são incluídos no bundle `.zab`.)*

---

## Arquitetura

```text
Amazfit GTS 4 (390×450)
   │  Bluetooth (BLE / @zeppos/zml)
   ▼
App Zepp no Smartphone (Side Service + Settings UI)
   │  HTTP/JSON na rede local (Authorization: Bearer <token>)
   ▼
Bridge Server Python (server/bridge_server.py — porta 8765)
   ├── Painel Web + Simulador GTS 4 (http://127.0.0.1:8765/)
   ├── CLI de automação (server/cli.py)
   └── Conector opcional Antigravity ConversationService
```

---

## Estrutura do Projeto

```text
.
├── plan.md                         # Escopo completo e checklist de execução
├── .env.example                    # Exemplo de variáveis de ambiente
├── README.md                       # Documentação de uso e referência
├── server/
│   ├── bridge_server.py            # Servidor HTTP concorrente + REST + SSE
│   ├── config.py                   # Carregamento de .env/env vars e detecção de IP LAN
│   ├── state.py                    # Estado thread-safe, fila de aprovações e histórico
│   ├── antigravity_client.py       # Conector opcional para ConversationService
│   ├── dashboard.py                # Painel Web local + Simulador Interativo do GTS 4
│   └── cli.py                      # Utilitário de linha de comando (ask --wait, status, etc.)
├── zepp-app/
│   ├── app.json                    # Manifesto multi-target (6 famílias / 21 modelos Zepp OS)
│   ├── package.json                # Dependência @zeppos/zml, @zeppos/zeus-cli e flag zeppos: true
│   ├── app.js                      # BaseApp (estado global entre páginas)
│   ├── assets/<target>/icon.png    # Ícone oficial 248×248 RGBA para cada família de tela
│   ├── shared/protocol.js          # Normalização de URL/Token e formatadores
│   ├── shared/layout.js            # Motor de layout responsivo (quadrado e círculo seguro)
│   ├── utils/device.js             # Detecção de tela via @zos/device (getDeviceInfo)
│   ├── utils/haptics.js            # Feedback háptico (@zos/sensor Vibrator)
│   ├── app-side/index.js           # Side Service (BaseSideService + Zepp fetch)
│   ├── setting/index.js            # Configurações no App Zepp mobile
│   └── page/
│       ├── index.js                # Dashboard principal responsivo (Status, Confirmar, Cancelar)
│       ├── actions.js              # Ações rápidas (Ping, Pausar/Retomar, Status AGY)
│       └── history.js              # Histórico recente adaptativo (3 ou 4 linhas)
├── tests/
│   └── test_bridge_server.py       # Testes unitários e de integração (Python unittest)
└── scripts/
    └── validate_zepp_app.mjs       # Validador do manifesto, ícone, sintaxe ESM e protocolo
```

---

## Como Executar

### 1. Subir o Bridge Server no PC

Não requer dependências externas (apenas Python 3.10+):

```bash
python3 server/bridge_server.py
```

Opcionalmente (recomendado antes de usar na rede Wi-Fi), gere um `.env` com **token aleatório seguro** (`chmod 0600`) e persistência automática:

```bash
python3 scripts/init_env.py
python3 server/bridge_server.py
```

Ou copie `.env.example` manualmente caso queira personalizar cada variável.

Ao iniciar, o terminal exibirá:
- **Painel Web local**: `http://127.0.0.1:8765/` (com **Simulador Interativo do GTS 4** para testar imediatamente no navegador).
- **URL p/ App Zepp**: `http://<SEU-IP-LAN>:8765`.
- **Bearer Token**: token ativo para configurar no celular.

### 2. Usar a CLI para pedir confirmação no relógio

```bash
# Enviar uma solicitação crítica (exige 2 toques no relógio em até 4s):
python3 server/cli.py ask "Aprovar deploy em producao?" --detail "Release v1.2.0" --critical --wait

# Encadeamento em scripts (exit code 0 = confirmado, 2 = cancelado, 3 = expirado):
python3 server/cli.py ask "Executar migration?" --critical --wait && echo "Aprovado no pulso!"

# Outros comandos úteis:
python3 server/cli.py status
python3 server/cli.py ping
python3 server/cli.py approvals
python3 server/cli.py history --limit 10
```

### 3. Instalar no Amazfit GTS 4 (Zeus CLI + App Zepp)

1. Use **Node.js 22+** (ex.: `nvm use 22`) e instale as dependências locais do Mini Program (inclui `@zeppos/zeus-cli`):
   ```bash
   cd zepp-app
   npm install
   ```
2. Compile o pacote `.zab` (`npm run build`) ou gere o preview/QR Code (`npm run preview:gts4` ou escolha outro target):
   ```bash
   # Build de produção (.zab em zepp-app/dist/):
   npm run build

   # Preview local via QR Code na LAN (sem precisar de login em nuvem) para GTS 4:
   npm run preview:gts4

   # Exemplo para Balance / Cheetah Pro / T-Rex 3:
   npx zeus preview --local --target round-480-nxp

   # Exemplo para Balance 2 / T-Rex 3 Pro (48mm) / Active Max / Ultra 2:
   npx zeus preview --local --target round-480-zps

   # Exemplo para GTR 4:
   npx zeus preview --local --target round-466-nxp
   ```
3. No smartphone, abra o app **Zepp** com o **Modo Desenvolvedor** ativado e escaneie o QR Code para instalar no **Amazfit GTS 4**.
4. Ainda no app **Zepp**, abra as **Configurações (Settings)** do mini-app **AGY Bridge** e informe:
   - **URL do Servidor Bridge**: `http://<IP-DO-PC>:8765`
   - **Bearer Token**: o mesmo valor de `AGY_BRIDGE_TOKEN` (padrão `dev-token-123` ou o token gerado por `scripts/init_env.py`)
   - **Timeout de Rede**, **Vibração** e **Auto-atualização (5s)**: ajuste conforme preferência *(com a auto-atualização ativa, novas solicitações enviadas pelo PC aparecem automaticamente no pulso com alerta háptico único)*.

> **Dica:** Você não precisa mais editar o IP manualmente no código JavaScript — basta alterar nas Configurações do app Zepp no celular.

---

## Referência da API HTTP

Todas as rotas abaixo (exceto `GET /health` e `GET /`) exigem o cabeçalho `Authorization: Bearer <AGY_BRIDGE_TOKEN>`.

| Método | Rota | Descrição |
| --- | --- | --- |
| `GET` | `/` | Painel Web local com Simulador Interativo do GTS 4 |
| `GET` | `/health` | Verificação simples de disponibilidade (sem auth) |
| `GET` | `/status` | Estado atual, solicitação pendente ativa, métricas e resumo Antigravity |
| `POST` | `/command` | Executa ação (`ping`, `status`, `confirm`, `cancel`, `pause`, `resume`, `agy_status`) |
| `GET` | `/history?limit=20` | Lista eventos e comandos recentes |
| `GET` | `/approvals?status=...` | Lista fila de solicitações de aprovação |
| `POST` | `/approvals` | Cria solicitação (`title`, `detail`, `ttl_seconds`, `wait`, `timeout`) |
| `GET` | `/approvals/<id>` | Consulta detalhes de uma solicitação específica |
| `POST` | `/approvals/<id>/resolve` | Resolve manualmente (`decision`: `confirmed` \| `cancelled`) |
| `DELETE` | `/approvals/<id>` | Remove uma solicitação da lista |
| `GET` | `/events?token=...` | Stream SSE (Server-Sent Events) para atualizações em tempo real |

---

## Testes e Validação

Execute toda a suíte de testes (backend Python + validação completa do Mini Program Zepp OS):

```bash
python3 -m unittest discover -s tests -v
node scripts/validate_zepp_app.mjs
```

---

## Notificações Push Instantâneas no Relógio (via `ntfy`)

Como o Zepp OS encerra o Mini Program quando você volta ao mostrador, o Bridge envia alertas Push instantâneos (`<1s`) via **`ntfy`** para o celular — e o **App Zepp** espelha automaticamente a notificação no seu Amazfit GTS 4 (mesmo com o app fechado):

1. Adicione um tópico `ntfy` aleatório secreto ao seu `.env` (preservando o Bearer Token atual):
   ```bash
   python3 scripts/init_env.py --add-ntfy
   ```
2. Instale o app **ntfy** na Play Store/App Store e assine o nome do tópico exibido (`agy-...`).
3. No **App Zepp** (*Dispositivo → Notificações e lembretes → Alertas de aplicativos*), habilite alertas para o app **ntfy**.
4. Reinicie o `python3 server/bridge_server.py` e teste o alerta direto no pulso:
   ```bash
   python3 server/cli.py notify-test
   ```

---

## Segurança e Hardening

O Bridge foi endurecido para uso seguro em rede local:

- **Painel Web restrito a `localhost` (`127.0.0.1`):** clientes na LAN que tentarem abrir `GET /` recebem `403 Forbidden`, evitando exposição do painel ou do token na rede. Também há validação do cabeçalho `Host` contra *DNS Rebinding*.
- **Sem `CORS: *` + cabeçalhos defensivos:** respostas incluem `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` e `Content-Security-Policy` no painel.
- **Bloqueio de token fraco em rede (`0.0.0.0`):** o servidor recusa iniciar na LAN com `dev-token-123` ou tokens curtos (`< 16` caracteres). Use `python3 scripts/init_env.py` para gerar um `.env` (`chmod 0600`) com token forte.
- **Proteção contra força bruta e exaustão:** *rate limiting* em falhas `401` (`429 Too Many Requests` + `Retry-After`), teto de solicitações pendentes (`AGY_BRIDGE_MAX_PENDING=25`), teto de clientes SSE (`AGY_BRIDGE_MAX_SSE_CLIENTS=8`) e sanitização de `?token=***` nos logs HTTP.
- **Confirmação em 2 toques no relógio (`--critical`):** solicitações marcadas como críticas exigem dois toques em até 4 segundos no relógio para evitar aprovações acidentais.
- **HTTPS/TLS 1.2+ opcional:** configure `AGY_BRIDGE_TLS_CERT` e `AGY_BRIDGE_TLS_KEY` (ou acesse via Tailscale/proxy HTTPS) caso utilize fora de um Wi-Fi doméstico privado.

---

## Solução de Problemas (Troubleshooting)

- **"Erro de rede (verifique IP)" no relógio**:
  - Confirme que o smartphone e o PC estão na **mesma rede Wi-Fi** (sem isolamento de clientes AP).
  - Libere a porta `8765/tcp` no firewall do PC (ex. Linux UFW: `sudo ufw allow 8765/tcp`).
  - Teste abrir `http://<IP-DO-PC>:8765/health` no navegador do próprio celular.
- **"Token invalido (ajuste no Zepp)"**:
  - Verifique se o valor salvo em *Bearer Token* nas Configurações do app Zepp coincide exatamente com `AGY_BRIDGE_TOKEN`.
- **Relógio não recebe atualização após alterar Settings no celular**:
  - Salve o campo no app Zepp, volte ao relógio e toque em **Atualizar Status**.
- **Zeus CLI não reconhece o GTS 4**:
  - Confirme que o relógio está pareado no Zepp e que `zepp-app/app.json` contém `deviceSource` `7995648` e `7995649` no target `gts-4`.
