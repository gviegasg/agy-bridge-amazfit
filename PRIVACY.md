# Política de Privacidade / Privacy Policy — AGY Bridge

**Última atualização / Last Updated:** 26 de dezembro de 2026 / December 26, 2026  
**Aplicativo / Application:** AGY Bridge (Zepp OS Mini Program)  
**Desenvolvedor / Developer:** gviegasg  
**Repositório oficial / Official Repository:** https://github.com/gviegasg/agy-bridge-amazfit  
**Contato / Contact:** vg.guilherme@gmail.com | https://github.com/gviegasg/agy-bridge-amazfit/issues

---

## Português (PT-BR)

### 1. Visão Geral
O **AGY Bridge** é um aplicativo utilitário (Mini Program) para smartwatches com **Zepp OS** que permite visualizar status, aprovar ou cancelar solicitações e executar comandos rápidos conectados a um servidor local (`bridge_server.py`) operado pelo próprio usuário em sua rede privada ou computador pessoal.

Respeitamos integralmente a sua privacidade. **O AGY Bridge não coleta, não armazena em servidores externos, não compartilha e não vende nenhum dado pessoal, biométrico ou de saúde.**

### 2. Dados e Permissões Utilizados
O aplicativo declara apenas uma permissão estritamente técnica no manifesto (`app.json`):

| Permissão Zepp OS | Finalidade | Envio para terceiros? |
| --- | --- | --- |
| `data:os.device.info` | Ler resolução e formato da tela (quadrada ou redonda) localmente para ajustar o layout responsivo do aplicativo e dos widgets. | **Não.** Usado apenas na memória do relógio. |

**O AGY Bridge NÃO acessa e NÃO coleta:**
- Dados de saúde, frequência cardíaca, sono, passos, SpO2 ou treinos;
- Localização geográfica (GPS);
- Contatos, chamadas, SMS, microfone ou arquivos pessoais;
- Identificadores de publicidade ou telemetria de uso.

### 3. Armazenamento Local no Dispositivo
As configurações inseridas manualmente por você na tela de Configurações do App Zepp (*URL do Servidor Bridge*, *Bearer Token*, *Timeout de Rede*, preferências de *Vibração*, *Auto-atualização* e *Modo Demonstração*) ficam gravadas **exclusivamente no armazenamento local (`settingsStorage`) do aplicativo Zepp no seu smartphone**.

### 4. Comunicação de Rede e Serviços de Terceiros
- **Modo Demonstração (padrão na primeira instalação):** funciona **100% offline**, simulando aprovações em memória sem realizar nenhuma chamada de rede.
- **Modo Conectado (configurado pelo usuário):** o *Side Service* envia requisições HTTP/HTTPS com autenticação `Bearer Token` **exclusivamente para o endereço de servidor definido por você** (tipicamente um IP privado da sua LAN ou rede VPN/Tailscale).
- **Notificações Push opcionais (`ntfy`, Telegram ou Webhook):** caso você habilite push no servidor Python instalado no seu próprio PC, o envio ocorre diretamente do seu computador para o canal que você configurou. O aplicativo do relógio não se comunica diretamente com servidores de terceiros.
- O aplicativo **não contém anúncios, SDKs de rastreamento ou analytics**.

### 5. Retenção e Exclusão de Dados
Como não mantemos banco de dados em nuvem nem contas próprias, você mantém controle total sobre seus dados:
- Para apagar as configurações locais, utilize o botão **"Restaurar configuracoes padrao"** nas Configurações do AGY Bridge no App Zepp ou desinstale o aplicativo.
- Para apagar o histórico local no seu PC, remova o arquivo `bridge_state.json` na pasta do servidor.

### 6. Privacidade Infantil
O AGY Bridge é uma ferramenta técnica de produtividade para desenvolvedores e não é direcionado a menores de 13 anos. Não coletamos intencionalmente informações de crianças.

### 7. Alterações nesta Política e Contato
Podemos atualizar esta Política de Privacidade caso novas funcionalidades exijam permissões adicionais. A data de atualização no topo indicará a revisão vigente. Dúvidas ou solicitações podem ser enviadas para **vg.guilherme@gmail.com** ou via [GitHub Issues](https://github.com/gviegasg/agy-bridge-amazfit/issues).

---

## English (EN-US)

### 1. Overview
**AGY Bridge** is a utility Mini Program for **Zepp OS** smartwatches that lets users check status, approve or cancel pending requests, and run quick actions connected to a self-hosted local Bridge Server (`bridge_server.py`) running on the user's own computer or private network.

We fully respect your privacy. **AGY Bridge does not collect, transmit to external developer servers, share, or sell any personal, biometric, or health data.**

### 2. Permissions and Data Usage
The Mini Program declares only one strictly technical permission in `app.json`:

| Zepp OS Permission | Purpose | Shared with Third Parties? |
| --- | --- | --- |
| `data:os.device.info` | Reads screen resolution and shape (square vs. round) locally on the watch to compute the responsive UI layout for pages and widgets. | **No.** Processed strictly in watch memory. |

**AGY Bridge does NOT access or collect:**
- Health, fitness, heart rate, sleep, SpO2, or workout data;
- Location / GPS data;
- Contacts, calls, SMS, microphone, or personal files;
- Advertising identifiers, analytics, or behavioral telemetry.

### 3. Local Storage on User Device
Configuration values voluntarily entered in the Zepp App Settings screen (*Bridge Server URL*, *Bearer Token*, *Network Timeout*, *Haptics*, *Auto-poll*, and *Demo Mode*) are stored **strictly locally in the Zepp App `settingsStorage` on your smartphone**.

### 4. Network Communications & Third-Party Services
- **Demo Mode (enabled automatically before a server is configured):** runs **100% offline** in memory with sample data and performs zero network requests.
- **Connected Mode (user-configured):** the Zepp Side Service sends authenticated HTTP/HTTPS requests (`Authorization: Bearer <token>`) **only to the user-specified Bridge Server URL** (typically a private LAN or personal VPN/Tailscale address).
- **Optional Push Notifications (`ntfy`, Telegram, or Webhook):** if enabled by the user in their own PC `.env` file, notifications are sent directly from the user's PC to their chosen provider. The smartwatch app itself never contacts third-party servers.
- The app contains **no advertisements, tracking SDKs, or cloud analytics**.

### 5. Data Retention & Deletion
Because no developer cloud backend or user accounts exist, you have full control over all local data:
- Use **"Restaurar configuracoes padrao"** in the Zepp App Settings screen or uninstall the Mini Program to immediately erase all locally stored settings.
- Delete `bridge_state.json` on your PC to erase local server history.

### 6. Children's Privacy
AGY Bridge is a developer productivity utility not directed at children under 13. We do not knowingly collect any information from children.

### 7. Policy Updates & Contact
We may update this Privacy Policy if future versions introduce new capabilities or permissions. The effective date at the top reflects the latest revision. For questions or requests, contact **vg.guilherme@gmail.com** or open an issue at https://github.com/gviegasg/agy-bridge-amazfit/issues.
