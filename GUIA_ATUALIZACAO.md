# Guia Passo a Passo de Atualização — AGY Bridge (Amazfit / Zepp OS)

Este guia documenta todas as etapas para **validar, atualizar e reinstalar** cada parte do projeto **Projeto Amazfit Antigravity** (servidor Python, Mini Program do relógio, configurações de rede/push e compatibilidade multi-dispositivo).

> [!IMPORTANT]
> **Regra de ouro das versões:**
> - **`zepp-app/app.json`** (`app.version.name` e `code`): versão instalada no **relógio**.
> - **`zepp-app/shared/protocol.js`** (`APP_VERSION`): versão exibida na tela **Sobre** (relógio e Settings do App Zepp).
> - **`server/bridge_server.py`** (`BRIDGE_VERSION`): versão exibida no banner do **servidor Python**.
>
> Sempre atualize os três juntos ao fechar uma nova versão.

---

## Etapa 0 — Checklist antes de qualquer atualização

Na raiz do projeto (`/home/gviegasg/Documentos/Projeto Amazfit Antigravity`), rode as validações automatizadas:

```bash
# 1. Testes unitários do servidor Python (config, segurança, fila FIFO, push ntfy, CLI)
python3 -m unittest discover -s tests -v

# 2. Validação do Mini Program Zepp OS (manifesto, ícones 248x248, sintaxe ESM,
#    prova geométrica para telas quadradas e redondas, protocolo e 2 toques)
node scripts/validate_zepp_app.mjs
```

Só siga para a instalação no relógio quando ambos terminarem sem erros (`OK` e `Todas as validacoes... passaram com sucesso!`).

---

## Etapa 1 — Atualização do Servidor Bridge (PC / Python)

Use quando alterar arquivos em `server/` (`bridge_server.py`, `notifier.py`, `dashboard.py`, `config.py`, `security.py`, `state.py`, `cli.py`).

1. Encerre a instância antiga do servidor:
   - No terminal onde o servidor está rodando, pressione `Ctrl+C`, ou execute:
     ```bash
     pkill -f bridge_server.py || true
     ```
2. Suba novamente o servidor:
   ```bash
   python3 server/bridge_server.py
   ```
3. Confira o banner inicial:
   - Versão correta (ex.: `v1.2.2`).
   - `Push Notifier : ntfy (ativo)` (se configurado no `.env`).
   - `Bearer Token` mascarado e batendo com o configurado no App Zepp.
4. Valide o endpoint de saúde e a resposta da CLI:
   ```bash
   python3 server/cli.py health
   python3 server/cli.py status
   ```
5. *(Opcional)* Abra o painel local no navegador do PC: `http://127.0.0.1:8765/`.

---

## Etapa 2 — Atualização de Credenciais (`.env`, Token e Push `ntfy`)

Use quando precisar trocar o `AGY_BRIDGE_TOKEN`, ajustar a URL do `ntfy` ou mudar parâmetros de rede/TLS.

### 2.1 Gerar novo `.env` ou adicionar `ntfy`
- **Apenas adicionar `ntfy` preservando o token atual:**
  ```bash
  python3 scripts/init_env.py --add-ntfy
  ```
- **Gerar um novo token do zero (sobrescreve o `.env`):**
  ```bash
  python3 scripts/init_env.py --force
  ```
- Confira permissões de segurança (o arquivo deve ficar legível apenas pelo seu usuário):
  ```bash
  chmod 600 .env
  ```

### 2.2 Atualizar no celular (App Zepp + `ntfy`)
1. Se mudou o **`AGY_BRIDGE_TOKEN`**, atualize no **App Zepp** → *AGY Bridge → Configurações → Bearer Token*.
2. Se mudou o **`AGY_NTFY_URL`**, inscreva-se no novo tópico dentro do app **`ntfy`** no Android.
3. Reinicie o servidor Python (**Etapa 1**).
4. Dispare um push de teste:
   ```bash
   python3 server/cli.py notify-test
   ```
   Aguarde a resposta `Push enviado com sucesso`.

### 2.3 Liberar notificações do `ntfy` no GTS 4 (Android)
1. Confirme que o app **`ntfy`** está instalado no celular (Google Play ou F-Droid).
2. No Android: **Configurações → Apps → ntfy → Notificações → Permitido**.
3. No **App Zepp** → *Perfil → GTS 4 → Notificações e lembretes → Alertas de aplicativos*:
   - Se `ntfy` não aparecer de imediato, role até o fim e toque em **Mais / Gerenciar aplicativos**.
   - Ative o switch do **`ntfy`**.
   - Desative **"Receber apenas quando a tela estiver apagada"** para receber mesmo com a tela do celular ligada.

---

## Etapa 3 — Atualização e Reinstalação do App no GTS 4 (`zeus bridge`)

Use sempre que alterar arquivos em `zepp-app/` (`page/*.js`, `utils/*.js`, `shared/*.js`, `app-side/index.js`, `setting/index.js`, `app.json` ou `assets/`).

### 3.1 Pré-requisitos
- Node **22** disponível via `nvm` (`@zeppos/zeus-cli` não funciona no Node 18 do sistema).
- Sessão do Zeus autenticada (`npx zeus login --no-browser`, caso tenha expirado).
- **App Zepp** aberto no celular em **Modo Desenvolvedor** e **GTS 4** próximo/conectado por Bluetooth.
- **Tailscale** conectado no PC e no celular (com *"Use Tailscale DNS"* desativado no Android caso a tela de Configurações do Zepp exiba *"Página não disponível"*).

### 3.2 Bump de versão (quando publicar mudança nova)
Atualize em conjunto:
1. `zepp-app/app.json` → incremente `app.version.code` (inteiro) e `app.version.name` (ex.: `1.2.2`).
2. `zepp-app/shared/protocol.js` → atualize `APP_VERSION`.
3. `server/bridge_server.py` → atualize `BRIDGE_VERSION`.
4. Rode novamente a **Etapa 0** (`unittest` + `validate_zepp_app.mjs`).

### 3.3 Reinstalar no relógio físico (GTS 4)
1. Abra o terminal e ative o Node 22 na pasta `zepp-app`:
   ```bash
   nvm use 22
   cd "/home/gviegasg/Documentos/Projeto Amazfit Antigravity/zepp-app"
   npx zeus bridge
   ```
2. Dentro do prompt `bridge$`, conecte ao app Android:
   ```text
   connect
   ```
   Aguarde a mensagem:
   ```text
   [i] successfully connected to app-Android.
   ```
3. Compile e instale a nova versão no GTS 4:
   ```text
   install --target gts-4
   ```
   Aguarde a sequência `ROLLUP → RESIZE → PNG2TGA → QJSC → Start install lite app` terminar com:
   ```text
   [i] Install lite app result: success.
   ```
4. Encerre o `zeus bridge`:
   ```text
   exit
   ```

> [!TIP]
> Para instalar em outro modelo suportado, troque apenas o `--target` (ex.: `round-466-nxp` para GTR 4, `round-480-nxp` para Balance / T-Rex 3, `square-320` para Bip 5, etc.). A lista completa de targets está em `zepp-app/app.json`.

---

## Etapa 4 — Validação Pós-Atualização no Relógio

Com o `bridge_server.py` rodando no PC e o app recém-instalado no GTS 4:

1. **Conferir versão instalada:**
   - No GTS 4: abra **AGY Bridge → Ações → Sobre** e confirme a versão atual (ex.: `Versao 1.2.2`) e o desenvolvedor.
   - No App Zepp (celular): abra as **Configurações** do **AGY Bridge** e confira o cartão **Sobre** no final da tela.
2. **Testar envio e vibração (1 pulso ao confirmar):**
   ```bash
   python3 server/cli.py ask "Teste pos-atualizacao" --wait
   ```
   - Toque em **Confirmar** no GTS 4 e confirme se:
     - O terminal da CLI recebe a confirmação.
     - O relógio vibra conforme o esperado em `zepp-app/utils/haptics.js`.
3. **Testar confirmação crítica (2 toques em até 4s):**
   ```bash
   python3 server/cli.py ask "Acao critica de teste" --critical --wait
   ```
   - O 1º toque deve armar o botão (`Confirmar?` em âmbar) sem enviar.
   - O 2º toque dentro de 4s deve confirmar e enviar ao PC.
4. **Testar push com relógio em standby:**
   - Bloqueie a tela do celular e deixe o GTS 4 em repouso.
   - Rode `python3 server/cli.py notify-test` e verifique a entrega via `ntfy`.

---

## Etapa 5 — Atualização de Novos Modelos / Targets Zepp OS

Use ao adicionar um smartwatch novo em `zepp-app/app.json`:

1. Descubra o `deviceSource` oficial e agrupe o modelo em um target **de chip único** (exigência do Zeus para gerar 1 `.zpk` por target).
2. Caso crie um novo `<target>`, adicione um ícone PNG **`248×248` RGBA** em `zepp-app/assets/<target>/icon.png`.
3. Registre todas as páginas (`page/index`, `page/actions`, `page/history`, `page/about`) no bloco `module.page.pages` do target.
4. Atualize `EXPECTED_TARGETS` em `scripts/validate_zepp_app.mjs` e execute a **Etapa 0**.
5. Teste o build isolado com Node 22:
   ```bash
   nvm use 22
   cd "/home/gviegasg/Documentos/Projeto Amazfit Antigravity/zepp-app"
   npx zeus build
   ```

---

## Solução Rápida de Problemas

| Sintoma | Causa provável | Como resolver |
| :--- | :--- | :--- |
| `SyntaxError` ao rodar `npx zeus ...` | Terminal usando Node 18 do sistema | Execute `nvm use 22` antes do comando `zeus`. |
| `No connectable online App or Simulator.` | App Zepp fechado ou Bridge desconectado | Abra o App Zepp em Modo Desenvolvedor e repita `connect`. |
| `Página não disponível` nas Configurações do Zepp | DNS do Tailscale interferindo no container Web | Desative **"Use Tailscale DNS"** no app Tailscale do Android. |
| `Token invalido (ajuste no Zepp)` | Token do App Zepp diferente do `.env` | Copie `AGY_BRIDGE_TOKEN` do `.env` para o campo Bearer Token no App Zepp. |
| Banner do servidor mostra versão antiga | `bridge_server.py` não foi reiniciado ou `BRIDGE_VERSION` difere | Reinicie o servidor Python e alinhe `BRIDGE_VERSION`, `APP_VERSION` e `app.json`. |
| App no relógio não mostra mudanças novas | Reinstalação não executada após edição | Rode `connect` e `install --target gts-4` no `zeus bridge` (**Etapa 3.3**). |
| `ntfy` não aparece em *Alertas de aplicativos* | App não instalado, sem permissão ou oculto na lista | Instale o `ntfy`, permita notificações no Android, clique em **Mais** no Zepp e envie um `notify-test`. |
