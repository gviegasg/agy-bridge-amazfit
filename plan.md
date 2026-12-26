# Plano do Projeto — Amazfit GTS 4 Antigravity Bridge

## 1. Visão Geral

O **Amazfit GTS 4 Antigravity Bridge** é um sistema ponta a ponta que conecta um smartwatch **Amazfit GTS 4** (Zepp OS) a um **servidor bridge local em Python** no PC, permitindo monitorar o estado do ambiente **Antigravity**, receber pedidos de aprovação no pulso (`Confirmar` / `Cancelar`), executar ações rápidas e consultar o histórico de comandos — tudo com configuração dinâmica pelo app **Zepp** no celular e um **Painel Web + CLI** no computador.

### Arquitetura

```text
┌─────────────────────────┐   Bluetooth (BLE / ZML)   ┌──────────────────────────────────┐
│   Amazfit GTS 4 Watch   │ ◄───────────────────────► │      App Zepp (Smartphone)       │
│  (390×450 AMOLED App)   │                           │  • Side Service (app-side)       │
│  • page/index.js        │                           │  • Settings UI (setting)         │
│  • page/actions.js      │                           │    (URL do PC, Token, Timeout)   │
│  • page/history.js      │                           └───────────────┬──────────────────┘
└─────────────────────────┘                                           │ HTTP / JSON (LAN)
                                                                      │ Authorization: Bearer
                                                                      ▼
┌─────────────────────────┐     HTTP + SSE / CLI      ┌──────────────────────────────────┐
│  Painel Web & CLI (PC)  │ ◄───────────────────────► │   Bridge Server (Python 3 Pure)  │
│  • Simulador GTS 4      │                           │  • server/bridge_server.py       │
│  • Fila de Aprovações   │                           │  • server/state.py & config.py   │
│  • server/cli.py        │                           │  • server/antigravity_client.py  │
└─────────────────────────┘                           └───────────────┬──────────────────┘
                                                                      │ Connect HTTP+JSON (opcional)
                                                                      ▼
                                                      ┌──────────────────────────────────┐
                                                      │   Antigravity Language Server    │
                                                      │      (ConversationService)       │
                                                      └──────────────────────────────────┘
```

## 2. Diagnóstico do Protótipo Inicial e Correções Obrigatórias

Durante a análise do protótipo inicial, foram identificados problemas críticos que impediam o funcionamento real no **Amazfit GTS 4** e limitações operacionais no servidor:

1. **`deviceSource` incorreto em `zepp-app/app.json`**: estava configurado `7930113` (Amazfit **GTR 4** redondo 466×466) em vez dos identificadores oficiais do **Amazfit GTS 4** (`7995648` e `7995649`, tela quadrada 390×450).
2. **API de comunicação incompatível**: `messaging.peerSocket` não existe no runtime Zepp OS; o padrão oficial é `@zeppos/zml` (`BaseApp`, `BasePage`, `BaseSideService`) com `this.request()` / `onRequest(req, res)`.
3. **Importação incorreta de UI no Zepp OS 2.0/3.0**: `import hmUI from "@zos/ui"` deve usar exports nomeados (`createWidget`, `widget`, `align`, `text_style`, `prop`).
4. **Assinatura incorreta de `fetch` no Side Service**: o Side Service do Zepp OS exige `fetch({ url, method, headers, body })` (objeto único), e não `fetch(url, options)`.
5. **Configuração engessada em código**: IP do PC e token estavam hardcoded em `app-side/index.js`; será adicionada uma **Settings App (`setting/index.js`)** no Zepp mobile.
6. **Ausência de `package.json`, `app.js` e `assets/gts-4/icon.png`**: essenciais para empacotamento e preview via Zeus CLI.
7. **Servidor local sem estado, concorrência nem fluxo real de aprovação**: `bridge_server.py` usava `HTTPServer` single-thread e respostas estáticas; será evoluído para servidor concorrente com fila de aprovações, long-polling, histórico persistente, integração opcional com Antigravity, painel web com simulador do relógio e CLI.

## 3. Escopo Funcional Detalhado

### 3.1 Backend Python (`server/` — 100% Biblioteca Padrão Python 3)
- **Configuração (`server/config.py`)**: suporte a variáveis de ambiente e arquivo `.env` opcional, detecção automática do IP local da LAN e validação de parâmetros.
- **Estado e Fila de Aprovações (`server/state.py`)**:
  - Fila thread-safe de pedidos de aprovação (`pending`, `confirmed`, `cancelled`, `expired`) com TTL configurável e suporte a espera síncrona (`threading.Event`).
  - Modo operacional do bridge (`ready` / `paused`).
  - Histórico circular persistível em JSON com timestamp, origem, ação, resultado e resumo.
  - Pub/Sub interno para eventos em tempo real via SSE (`GET /events`).
- **Integração Antigravity (`server/antigravity_client.py`)**: conector opcional para o `ConversationService` local (`ANTIGRAVITY_LS_ADDRESS` + `ANTIGRAVITY_CSRF_TOKEN`) para exibir conversas ativas/em execução no status, com fallback elegante quando rodando standalone.
- **Servidor HTTP Concorrente (`server/bridge_server.py`)**:
  - `ThreadingHTTPServer`, comparação segura de token (`hmac.compare_digest`), limite de tamanho do corpo da requisição e cabeçalhos CORS controlados para uso local.
  - Rotas REST: `GET /health`, `GET /status`, `POST /command`, `GET /history`, `GET/POST /approvals`, `GET/DELETE /approvals/<id>`, `POST /approvals/<id>/resolve`, `GET /events`, `GET /`.
- **Painel Web & Simulador Interativo do GTS 4 (`server/dashboard.py`)**:
  - Interface local em `http://localhost:8765/` para monitorar conexão em tempo real, disparar solicitações de aprovação para o relógio, visualizar credenciais de configuração do Zepp App e testar a UI do GTS 4 em um simulador interativo 390×450 direto no navegador.
- **CLI (`server/cli.py`)**: ferramenta de terminal para automações e scripts (`ask --wait`, `status`, `ping`, `command`, `history`, `approvals`).

### 3.2 Mini Program Zepp OS para Amazfit GTS 4 (`zepp-app/`)
- **Configuração e Estrutura**: `package.json` (`"zeppos": true`, `@zeppos/zml`), `app.json` (GTS 4 `7995648`/`7995649`, `apiVersion` 3.0.0 com `minVersion` 2.0.0, i18n `pt-BR` e `en-US`), `app.js` (`BaseApp`) e ícone PNG 124×124 (`assets/gts-4/icon.png`).
- **Módulo Compartilhado (`shared/protocol.js`)**: normalização de URL/token, constantes de ações/métodos e formatadores de payload e tempo.
- **Side Service (`app-side/index.js`)**: baseado em `BaseSideService`, usa `fetch({ url, method, headers, body })` com timeout, leitura de `settings.settingsStorage`, reação em tempo real via `onSettingsChange` e tratamento robusto de erros de rede/autenticação.
- **Settings App (`setting/index.js`)**: interface no app Zepp mobile (`AppSettingsPage`) para editar URL do Bridge, Token Bearer, Timeout e preferência de vibração.
- **Interface Multi-Tela no Relógio (390×450 AMOLED)**:
  - `page/index.js`: Dashboard principal com indicador de conexão, card da solicitação pendente atual, botões táteis de alta visibilidade (`Confirmar`, `Cancelar`, `Atualizar`), proteção contra duplo toque e navegação para `Ações` e `Histórico`.
  - `page/actions.js`: Ações rápidas (`Ping`, `Pausar/Retomar`, `Status Antigravity`) com feedback instantâneo.
  - `page/history.js`: Histórico recente de comandos executados e seus resultados.
  - `utils/haptics.js`: Padrões hápticos distintos para sucesso, confirmação, cancelamento e erro (`@zos/sensor` `Vibrator`).

### 3.3 Qualidade, Testes e Documentação
- Testes automatizados em Python (`tests/test_bridge_server.py`) cobrindo API, autenticação, aprovações, long-polling, concorrência, cliente Antigravity mockado, dashboard e CLI.
- Script de validação Node.js (`scripts/validate_zepp_app.mjs`) verificando `app.json`, `package.json`, dimensões do ícone PNG, sintaxe ESM dos módulos Zepp OS e testes unitários de `shared/protocol.js`.
- Documentação completa em `README.md` (instalação, pareamento no Zepp, Zeus CLI, painel web, CLI, API e troubleshooting).

---

## 4. Tarefas a Concluir

- [x] **Tarefa 1 — Configuração, Estado Thread-Safe e Conector Antigravity (`server/config.py`, `server/state.py`, `server/antigravity_client.py`)**
  Criar estrutura modular do backend com carregamento de configuração (`.env` e variáveis de ambiente), detecção de IP LAN, fila de aprovações com TTL/long-polling, histórico persistente, pub/sub SSE e conector opcional do `ConversationService`.
- [x] **Tarefa 2 — Servidor HTTP Concorrente e API REST Segura (`server/bridge_server.py`)**
  Refatorar o servidor para `ThreadingHTTPServer`, autenticação com comparação em tempo constante, validação de payloads, rotas REST completas (`/health`, `/status`, `/command`, `/history`, `/approvals`, `/events`) e execução limpa.
- [x] **Tarefa 3 — Painel Web Local, Simulador Interativo do GTS 4 e CLI (`server/dashboard.py`, `server/cli.py`)**
  Construir o painel web responsivo com atualização em tempo real (SSE), simulador interativo do relógio GTS 4 e o utilitário de linha de comando (`server/cli.py`).
- [x] **Tarefa 4 — Manifesto, Estrutura, Ícone e Protocolo Compartilhado do Zepp App (`zepp-app/app.json`, `zepp-app/package.json`, `zepp-app/app.js`, `zepp-app/assets/gts-4/icon.png`, `zepp-app/shared/protocol.js`)**
  Corrigir target/deviceSource do Amazfit GTS 4, configurar módulos `page`, `app-side` e `setting`, adicionar `BaseApp`, gerar ícone PNG oficial 124×124 e implementar utilitários compartilhados de protocolo.
- [x] **Tarefa 5 — Side Service e Settings App no Zepp Mobile (`zepp-app/app-side/index.js`, `zepp-app/setting/index.js`)**
  Reescrever o Side Service com `@zeppos/zml` (`BaseSideService`) e `fetch` compatível com Zepp OS, integrando com a tela de configurações móveis (`AppSettingsPage`) via `settingsStorage`.
- [x] **Tarefa 6 — Interface Multi-Tela Otimizada para Amazfit GTS 4 (`zepp-app/page/index.js`, `zepp-app/page/actions.js`, `zepp-app/page/history.js`, `zepp-app/utils/haptics.js`)**
  Implementar as três telas do relógio com `@zos/ui`, `@zos/router`, `@zos/display` e feedback háptico dedicado, layout 390×450 AMOLED e fluxo completo de aprovação.
- [x] **Tarefa 7 — Suíte de Testes Automatizados e Validação Ponta a Ponta (`tests/test_bridge_server.py`, `scripts/validate_zepp_app.mjs`)**
  Implementar e executar testes unitários/integração do servidor Python, testes de validação estática e unitária do projeto Zepp OS e verificação live do servidor HTTP.
- [x] **Tarefa 8 — Documentação Completa, Revisão Final e Validação (`README.md`, `plan.md`)**
  Atualizar o `README.md` com guia completo de uso, arquitetura, API e troubleshooting; validar 100% dos testes e finalizar o plano solicitando validação ao usuário com sugestões de melhorias de UX.

---

## 5. Fase 2 — Expansão Multi-Dispositivo Zepp OS (23 Modelos, API 2.0–5.0)

Expansão do Mini Program (`zepp-app/`) e do Simulador Web para suportar automaticamente todas as famílias de smartwatches **Amazfit com Zepp OS 2.0 a 5.0**, mantendo uma única base de código:

- **Quadrados `390×450` (`gts-4`)**: Amazfit GTS 4, Active, Cheetah (Square), Active 2 (Square), Bip 6.
- **Quadrados `320×380` (`square-320`)**: Amazfit Bip 5, Bip 5 Unity.
- **Redondos `480×480` (`round-480`)**: Amazfit Balance, Balance 2, Cheetah Pro, T-Rex 3, T-Rex 3 Pro (48mm), Active Max, T-Rex Ultra 2.
- **Redondos `466×466` (`round-466`)**: Amazfit GTR 4, Active 2 (Round), T-Rex 3 Pro (44mm), Active 3 Premium.
- **Redondos `454×454` (`round-454`)**: Amazfit Cheetah (Round), T-Rex Ultra.
- **Redondos `416×416` (`round-416`)**: Amazfit GTR Mini, Falcon.
- **Redondos `360×360` (`round-360`)**: Amazfit Active Edge.

### Tarefas da Fase 2

- [x] **Tarefa 9 — Manifesto Multi-Target e Assets (`zepp-app/app.json`, `zepp-app/assets/*/icon.png`)**
  Declarar as 7 famílias de tela (23 modelos Zepp OS 2.0–5.0 com todos os `deviceSource` oficiais) em `app.json` e gerar o ícone `icon.png` para cada target.
- [x] **Tarefa 10 — Motor de Layout Responsivo Quadrado/Redondo (`zepp-app/shared/layout.js`, `zepp-app/utils/device.js`)**
  Implementar cálculo geométrico dinâmico baseado em `getDeviceInfo()` (`width`, `height`, `screenShape`) com áreas seguras circulares (`chord width`) para impedir cortes em telas redondas e adaptar proporções em telas compactas (`320×380` e `360×360`).
- [x] **Tarefa 11 — Adaptação das Telas do Relógio (`zepp-app/page/index.js`, `zepp-app/page/actions.js`, `zepp-app/page/history.js`)**
  Refatorar as três telas do Mini Program para consumir o motor responsivo (incluindo número dinâmico de linhas no histórico e cabeçalho centralizado em telas redondas).
- [x] **Tarefa 12 — Seletor Multi-Dispositivo no Simulador Web (`server/dashboard.py`)**
  Permitir alternar o simulador do painel web entre formatos quadrados (`390×450`, `320×380`) e redondos (`480×480`, `466×466`, `360×360`) em tempo real.
- [x] **Tarefa 13 — Validação Geométrica Automatizada, Testes e Documentação (`scripts/validate_zepp_app.mjs`, `tests/test_bridge_server.py`, `README.md`)**
  Validar todos os 7 targets, `deviceSource` IDs, ícones e provar matematicamente que todos os widgets cabem sem sobreposição nem corte nas bordas circulares nos 7 perfis de tela; atualizar o `README.md`.

---

## 6. Fase 3 — Fechamento de MVP (Auto-Polling e Segurança Local)

- [x] **Tarefa 14 — Auto-Atualização Silenciosa (5s) e Alerta Háptico no Relógio (`zepp-app/shared/protocol.js`, `zepp-app/app-side/index.js`, `zepp-app/setting/index.js`, `zepp-app/page/index.js`)**
  Adicionar polling leve configurável (5s por padrão, encerrado em `onDestroy`), disparando vibração única apenas quando uma nova solicitação pendente chega ao pulso e mantendo a tela sem piscar.
- [x] **Tarefa 15 — Higiene do Repositório e Gerador Seguro de `.env` (`.gitignore`, `scripts/init_env.py`, testes e `README.md`)**
  Criar `.gitignore`, utilitário `scripts/init_env.py` para gerar `.env` com token aleatório (`chmod 0600`), expandir testes automatizados e atualizar documentação.
- [x] **Tarefa 16 — Build Oficial Multi-Dispositivo com Zeus CLI (`zeus build`)**
  Instalar `@zeppos/zml`, `@zeppos/device-types` e `@zeppos/zeus-cli` localmente em `zepp-app/`, elevar os ícones para `248×248`, ajustar o target suportado (6 famílias / 21 modelos / 10 `.zpk`) e gerar o pacote `.zab` sem erros nem avisos.

---

## 7. Fase 4 — Hardening de Segurança (Pré-Instalação Física)

- [x] **Tarefa 17 — Módulo de Segurança, Suporte TLS e Limites de Estado (`server/security.py`, `server/config.py`, `server/state.py`)**
  Criar `AuthRateLimiter` contra força bruta (`429`), validação de loopback e anti-DNS Rebinding, mascaramento de tokens em logs, bloqueio do token padrão em bind de rede, suporte opcional a HTTPS/TLS (`AGY_BRIDGE_TLS_CERT`/`KEY`), campo `critical` nas aprovações e tetos para fila pendente e assinantes SSE.
- [x] **Tarefa 18 — Hardening do Servidor HTTP, Painel Web e CLI (`server/bridge_server.py`, `server/dashboard.py`, `server/cli.py`)**
  Restringir `GET /` e `GET /events` a `127.0.0.1` com validação de cabeçalho `Host`, remover `CORS: *`, aplicar `CSP`/`X-Frame-Options`/`nosniff`, aplicar rate limit em `401`, sanitizar logs HTTP e adicionar flag `--critical` no CLI e no painel web.
- [x] **Tarefa 19 — Confirmação em 2 Toques (Ações Críticas) e Alerta HTTP/HTTPS no Zepp App (`zepp-app/page/index.js`, `zepp-app/setting/index.js`, `zepp-app/shared/protocol.js`)**
  Exigir 2 toques em até 4 segundos no relógio quando `active_approval.critical === true` e indicar claramente na tela de Settings quando a URL usa HTTP na LAN vs HTTPS criptografado.
- [x] **Tarefa 20 — Suíte de Testes de Segurança (`tests/test_bridge_server.py`, `scripts/validate_zepp_app.mjs`)**
  Testar bloqueio de `GET /` fora de loopback (`403`), anti-DNS Rebinding, ausência de `CORS: *`, cabeçalhos CSP/security, rate limiting (`429`), teto de fila/SSE, bloqueio de token fraco em `0.0.0.0`, sanitização de logs e lógica de confirmação em 2 toques.
- [x] **Tarefa 21 — Rebuild Limpo do Pacote `.zab` e Atualização da Documentação (`zeus build`, `README.md`, `plan.md`)**
  Recompilar o pacote `.zab` com todas as melhorias de segurança, atualizar o `README.md` com a seção de segurança e finalizar a checklist.

---

## 8. Fase 5 — Notificações Push (`ntfy`) e Ajuste Háptico (Feedback do GTS 4 Físico)

- [x] **Tarefa 22 — Push Instantâneo via `ntfy` + Telegram/Webhook (`server/notifier.py`, `server/bridge_server.py`, `server/dashboard.py`, `server/cli.py`, `scripts/init_env.py`)**
  Disparar notificações push assíncronas ao criar aprovações (prioridade urgente para `--critical`), adicionar `POST /notify/test`, botão **Testar Push** no painel, `cli.py notify-test` e `scripts/init_env.py --add-ntfy` preservando o Bearer Token atual.
- [x] **Tarefa 23 — Vibração Única (1 Pulso) na Confirmação no GTS 4 (`zepp-app/utils/haptics.js`)**
  Corrigir chamada de `@zos/sensor` `Vibrator` para `vib.start({ mode: VIBRATOR_SCENE_SHORT_MIDDLE })` (1 pulso curto de 20ms em vez do padrão multi-pulso).

---

## 9. Fase 6 — Fechamento do MVP (`v1.2.3`)

- [x] **Tarefa 24 — Ajuste Háptico Suave (`VIBRATOR_SCENE_SHORT_LIGHT`) e Seção **Sobre** (`zepp-app/page/about.js`, `zepp-app/page/actions.js`, `zepp-app/setting/index.js`)**
  Ajustar confirmação/cancelamento para o pulso único mais leve suportado pelo GTS 4 (`VIBRATOR_SCENE_SHORT_LIGHT`, 20ms), incluir tela responsiva **Sobre** no relógio e cartão **Sobre** nas configurações do App Zepp, sincronizando a versão `1.2.3` em `app.json`, `protocol.js` e `bridge_server.py`.
- [x] **Tarefa 25 — Guia de Atualização (`GUIA_ATUALIZACAO.md`) e Validação `ntfy` no GTS 4 Físico**
  Documentar todas as etapas de atualização/reinstalação do projeto e confirmar recebimento real do push `ntfy` no Amazfit GTS 4.
- [x] **Tarefa 26 — Serviço `systemd --user` e Lançamento Git do MVP (`deploy/agy-bridge.service`, `scripts/install_service.sh`)**
  Criar unit file versionado para inicialização automática do `bridge_server.py`, script instalador, inicializar repositório Git e criar commit inicial do MVP `v1.2.3`.

---

## 10. Fase 7 — Evolução Pós-MVP (`v1.3.3`)

- [x] **Tarefa 27 — Atalho Rápido / Quick Tile (`zepp-app/app-widget/index.js`, `zepp-app/secondary-widget/index.js`, `zepp-app/app.json`)**
  Adicionar Cartão de Atalho (`app-widget`) e Widget de tela cheia (`secondary-widget` com `preview_pt-BR.png` nos 10 targets) com `runtime: { type: "js" }` para acesso direto ao status e ações pela tela inicial do relógio.
- [x] **Tarefa 28 — Tela Principal Limpa no Estado Ocioso e Créditos (`zepp-app/page/index.js`, `zepp-app/shared/layout.js`, `zepp-app/shared/protocol.js`, `server/dashboard.py`)**
  Ocultar botões Confirmar/Cancelar quando não houver pendências (exibindo `"Não há pendências"` no lugar), remover contagem de confirmações/cancelamentos da tela principal e atualizar `APP_DEVELOPER` para `"gviegasg"` na seção **Sobre**.

---

## 11. Fase 8 — Publicação na Zepp App Store (`v1.4.0` — `App ID 1144205`)

- [x] **Tarefa 29 — Logo Antigravity, App ID Oficial (`1144205`) e Internacionalização Automática (`EN-US` / `PT-BR`)**
  Aplicar novo logo nos 10 targets (`icon.png`, `preview_en-US.png`, `preview_pt-BR.png`), configurar `appId: 1144205` e `vender: "gviegasg"`, e adicionar tradução automática via `@zos/settings` (`getLanguage()`) + `shared/i18n.js`.
- [x] **Tarefa 30 — Modo Demonstração Offline, `PRIVACY.md`, `STORE_LISTING.md` e Vídeo Demonstrativo em Inglês**
  Implementar Modo Demo offline automático para o revisor da Zepp, redigir Política de Privacidade bilíngue, guia de submissão e gerar vídeo demonstrativo HD (`1280×720`) e 6 screenshots em inglês.
- [x] **Tarefa 31 — Onboarding Zero-Atrito (`scripts/install.sh`, `scripts/install.ps1`, `pyproject.toml`, `antigravity-skill/SKILL.md`, Assistente 3 Passos no Dashboard)**
  Adicionar bootstrap automático de `.env` seguro na primeira execução, detecção automática de Tailscale, Assistente de Conexão em 3 Passos no Painel Web local, instaladores de 1 comando (Linux/macOS/Windows/`pipx`) e Skill oficial pronta do Google Antigravity.




