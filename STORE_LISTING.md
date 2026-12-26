# Guia de Submissão — Zepp App Store (`console.zepp.com`)

Use os textos e referências abaixo ao preencher o cadastro do **AGY Bridge** em **https://console.zepp.com**.

---

## 1. Informações Básicas

- **App Name:** `AGY Bridge`
- **Official App ID:** `1144205`
- **Category:** `Tools` / `Productivity` (Ferramentas / Produtividade)
- **Developer / Vendor:** `gviegasg`
- **Version:** `1.4.0` (`code: 12`)
- **Languages:** Automatic device language detection — **English (`en-US`, global default)** & **Portuguese (`pt-BR` / `pt-PT`)**
- **Official Repository:** `https://github.com/gviegasg/agy-bridge-amazfit`
- **Privacy Policy URL:** `https://github.com/gviegasg/agy-bridge-amazfit/blob/main/PRIVACY.md`
- **Support Contact:** `vg.guilherme@gmail.com`
- **Icon (Store Thumbnail):** `store-assets/agy-bridge-logo-1024.png` (`1024×1024`) ou `store-assets/agy-bridge-logo-512.png` (`512×512`)
- **Demo Video (English):** `store-assets/agy-bridge-demo.mp4`
- **Screenshots (English):** `store-assets/screenshots/` (telas quadradas `390×450` GTS 4 e redondas `480×480` Balance)

---

## 2. Descrição da Loja (Português — PT-BR)

**Subtítulo curto:**  
Aprove comandos, monitore status e controle o Antigravity direto do pulso.

**Descrição completa:**  
O **AGY Bridge** conecta seu smartwatch Amazfit (Zepp OS 2.0–5.0) ao seu computador pessoal via servidor local open-source (`bridge_server.py`), permitindo aprovar ou cancelar ações do ambiente Antigravity e de scripts de automação diretamente pelo relógio.

**Principais recursos:**
- **Aprovação rápida no pulso:** visualize solicitações pendentes com título, detalhe e tempo restante (TTL), confirmando ou cancelando em um toque.
- **Proteção contra toque acidental:** ações críticas exigem **2 toques em até 4 segundos** para confirmação segura.
- **Tela principal limpa:** quando não há pendências, os botões são ocultados automaticamente e exibem *"Não há pendências"*.
- **Atalho Rápido (Quick Tile):** cartão de atalho (*App Widget*) e widget dedicado (*Secondary Widget*) para abrir o status ou ações rápidas direto da tela inicial do relógio.
- **Feedback háptico suave:** 1 pulso curto e leve ao confirmar ações.
- **Ações rápidas e Histórico:** teste de ping LAN/Tailscale, pausar/retomar o Bridge, consulta de status e histórico recente.
- **Modo Demonstração offline:** experimente todas as telas e fluxos imediatamente, mesmo antes de configurar o servidor Python no PC.
- **Compatível com 21 modelos Amazfit:** layout responsivo para telas quadradas (GTS 4, Active, Active 2 Square, Bip 5/6, Cheetah Square) e redondas (GTR 4, Balance, Balance 2, T-Rex 3/Pro/Ultra, Active 2/3 Round, Active Edge).

**Requisito para uso conectado (instalação em 1 comando no PC):**  
Execute o servidor companion open-source (Python 3 puro, sem dependências externas, instalador automático para Linux, macOS e Windows + Skill pronta do Antigravity) disponível em:  
https://github.com/gviegasg/agy-bridge-amazfit

---

## 3. Store Description (English — EN-US)

**Short Tagline:**  
Approve actions, monitor status, and control your Antigravity workflow from your wrist.

**Full Description:**  
**AGY Bridge** connects your Amazfit smartwatch (Zepp OS 2.0–5.0) to a lightweight, open-source Python Bridge Server (`bridge_server.py`) running on your own PC, letting you review and approve or cancel Antigravity and automation requests straight from your wrist.

**Key Features:**
- **One-Tap Approvals:** View pending requests with title, details, and countdown TTL, then confirm or cancel directly on your watch.
- **2-Tap Critical Safety:** High-impact requests require two taps within 4 seconds to prevent accidental confirmations.
- **Clean Idle Home UI:** Automatically hides Confirm/Cancel buttons when there are no pending approvals.
- **Quick Tile & Shortcut Card:** Built-in `AppWidget` (Shortcut Card) and `SecondaryWidget` for instant access from the watch face.
- **Subtle Single-Pulse Haptics:** Crisp, light single-pulse haptic confirmation.
- **Quick Actions & History:** Ping test, pause/resume bridge, status check, and recent activity history.
- **Offline Demo Mode:** Works right out of the box with interactive sample approvals (normal + critical 2-tap) so you can test every feature before connecting your PC.
- **Multi-Device Responsive Layout:** Supports 21 Amazfit square and round watch models.

**Companion Server (1-Command Setup, Open Source, Zero Dependencies):**  
One-command installer for Linux, macOS, Windows, and `pipx` — plus a ready-to-use Google Antigravity Skill — hosted at:  
https://github.com/gviegasg/agy-bridge-amazfit

---

## 4. Review Notes (Colar no campo de observações para o revisor da Zepp)

> **Testing Instructions for Zepp App Store Reviewers (No PC Setup Required):**
>
> 1. **Built-in Interactive Demo Mode & Automatic Language:** Out of the box (before a custom PC URL/token is configured in Settings), AGY Bridge automatically runs in **offline Demo Mode** in English (or Portuguese automatically if the watch/phone language is Portuguese) with two preloaded sample requests — one standard approval (`Approve deploy v1.4?`) and one critical approval (`[!] Restart prod service?`, testing 2-tap confirmation within 4 seconds).
> 2. **What you can test immediately on the watch:**
>    - Open **AGY Bridge** (or swipe to the **Shortcut Card / Widget** and tap **Open Status**).
>    - Tap **Confirm** on the first sample request → triggers single-pulse confirmation and advances to the critical request.
>    - Tap **Confirm** once on the critical request → button turns amber (`Confirm?`); tap again within 4s to confirm (or tap **Cancel**).
>    - Once both requests are resolved, the Confirm/Cancel buttons hide automatically and display **"No pending actions"**.
>    - Open **Actions** (Test Ping, Pause/Resume Bridge, Antigravity Status, **About**) and **History** to inspect the logged events.
>    - In Zepp App **Settings**, you can toggle **Demo Mode** off/on at any time (toggling it back ON resets the sample requests).
> 3. **Optional Live PC Connection:** The open-source Python 3 stdlib companion server (`bridge_server.py`) and complete setup instructions are publicly hosted at `https://github.com/gviegasg/agy-bridge-amazfit`.
> 4. **Privacy:** Only `data:os.device.info` is declared (strictly for responsive square/round screen adaptation). No health, location, or personal user data is collected. Full privacy policy: `https://github.com/gviegasg/agy-bridge-amazfit/blob/main/PRIVACY.md`.
