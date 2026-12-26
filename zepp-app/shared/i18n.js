/**
 * Internacionalizacao automatica (EN-US padrao global + PT-BR/PT-PT automatico)
 * compartilhada entre Device App, Widgets, Side Service e Settings.
 * Sem dependencias especificas do Zepp OS para ser testavel no Node.js.
 */

export const ZEPP_LANG_PT_PT = 15;
export const ZEPP_LANG_PT_BR = 20;

export function resolveLangFromZeppCode(code) {
  const num = Number(code);
  if (num === ZEPP_LANG_PT_PT || num === ZEPP_LANG_PT_BR) {
    return "pt";
  }
  return "en";
}

export function resolveLangFromLocale(locale) {
  if (typeof locale === "string" && locale.trim().toLowerCase().startsWith("pt")) {
    return "pt";
  }
  return "en";
}

export const MESSAGES = {
  en: {
    // Badges & Home
    badge_connecting: "● CONNECTING",
    badge_paused: "● PAUSED",
    badge_critical: "● CRITICAL",
    badge_pending: "● PENDING",
    badge_pending_n: "● {n} PEND.",
    badge_online: "● ONLINE",
    badge_offline: "● OFFLINE",
    badge_error: "● ERROR",
    sync_clock: "Sync {hhmm}",
    syncing: "Syncing...",
    connecting_pc: "Connecting via Zepp",
    querying_bridge: "Querying PC Bridge",
    no_pending: "No pending actions",
    confirm: "Confirm",
    confirm_armed: "Confirm?",
    cancel: "Cancel",
    refresh: "Refresh",
    refresh_status: "Refresh Status",
    actions: "Actions",
    history: "History",
    history_short: "Hist.",
    next_prefix: "Next: {title}",
    bridge_paused: "Bridge paused",
    waiting_requests: "Waiting for requests",
    expires_in: "Expires in {ttl}",
    ready_title: "Antigravity ready",
    no_connection: "Disconnected",
    check_ip_zepp: "Check IP in Zepp App",
    bt_error: "Bluetooth error",
    open_zepp_phone: "Open Zepp App on phone",
    check_phone_conn: "Check phone connection",
    critical_tap_again: "Critical: tap again (4s)",
    confirming: "Confirming...",
    cancelling: "Cancelling...",
    sending_bridge: "Sending to Bridge...",
    command_sent: "Command sent",
    synced_pc: "Synced with PC",
    send_failed: "Send failed",
    try_again: "Try again",

    // Actions page
    quick_actions: "Quick Actions",
    select_command: "Select a command",
    ping_btn: "Test Ping (LAN)",
    pause_btn: "Pause Bridge",
    resume_btn: "Resume Bridge",
    agy_status_btn: "Antigravity Status",
    about: "About",
    back: "Back",
    testing_conn: "Testing connection...",
    conn_ok: "Connection OK",
    no_response: "No response",
    comm_error: "Communication error",
    sending_cmd: "Sending command...",
    executed: "Executed",
    exec_failed: "Execution failed",
    bt_zepp_error: "Bluetooth/Zepp error",

    // History page
    loading: "Loading...",
    events_count: "{n} events",
    empty: "Empty",
    no_events: "No events yet",
    history_placeholder: "Send commands from watch or PC",
    offline: "Offline",
    load_failed: "Load failed",
    bt_short: "Bluetooth",

    // About page
    version_label: "Version {ver}",
    developed_by: "Developed by",

    // Widgets
    widget_card_sub: "Live status & approvals",
    widget_open_status: "Open Status",
    widget_quick_badge: "● Quick Access",
    widget_quick_sub: "Tap to view live status",

    // Side service & Demo
    err_invalid_token: "Invalid token (check Zepp)",
    err_http: "HTTP Error {code}",
    err_timeout: "Timeout (LAN/PC)",
    err_network: "Network error (check IP)",
    err_unknown_method: "Unknown method: {method}",
    err_internal: "Side Service internal error",
    conn_ok_ms: "Connection OK ({ms}ms)",
    demo_title_1: "Approve deploy v1.4?",
    demo_detail_1: "Demo Mode (offline)",
    demo_title_2: "Restart prod service?",
    demo_detail_2: "Critical action (2 taps)",
    demo_hist_ready: "Demo Mode active",
    demo_ready_msg: "Antigravity ready (Demo)",
    demo_paused_msg: "Bridge paused (Demo)",
    demo_ping_msg: "Demo OK (12ms)",
    demo_paused_ok: "Bridge paused",
    demo_resumed_ok: "Bridge resumed",
    demo_status_ok: "Offline demo active",
    demo_confirmed: "Confirmed!",
    demo_cancelled: "Cancelled",
    demo_confirmed_hist: "Confirmed: {title}",
    demo_cancelled_hist: "Cancelled: {title}",

    // Phone Settings
    set_header_title: "AGY Bridge — Zepp OS",
    set_header_desc: "Enter your bridge_server.py URL (e.g. Tailscale or LAN IP) and Bearer Token from .env, or use offline Demo Mode.",
    set_url_label: "Bridge Server URL",
    set_url_invalid: "Expected format: http://100.x.y.z:8765 or https://...",
    set_url_https: "Encrypted HTTPS active: {url}",
    set_url_http: "Active target: {url} (use via Tailscale or private Wi-Fi)",
    set_token_label: "Bearer Token (AGY_BRIDGE_TOKEN)",
    set_token_weak: "Tip: generate a strong token (>=16 chars) with scripts/init_env.py",
    set_token_strong: "Strong token configured",
    set_timeout_label: "Network Timeout (ms — 2000 to 30000)",
    set_haptics_toggle: "Watch vibration on action feedback",
    set_autopoll_toggle: "Auto-refresh watch status (every 5s)",
    set_demo_toggle: "Demo Mode (offline / no PC required)",
    set_reset_btn: "Restore default settings",
    set_about_ver: "{name} — Version {ver}",
    set_about_dev: "Developed by {dev}",
  },

  pt: {
    // Badges & Home
    badge_connecting: "● CONECTANDO",
    badge_paused: "● PAUSADO",
    badge_critical: "● CRITICO",
    badge_pending: "● PENDENTE",
    badge_pending_n: "● {n} PEND.",
    badge_online: "● ONLINE",
    badge_offline: "● OFFLINE",
    badge_error: "● ERRO",
    sync_clock: "Sync {hhmm}",
    syncing: "Sincronizando...",
    connecting_pc: "Conectando ao PC via Zepp",
    querying_bridge: "Consultando Bridge no PC",
    no_pending: "Não há pendências",
    confirm: "Confirmar",
    confirm_armed: "Confirmar?",
    cancel: "Cancelar",
    refresh: "Atualizar",
    refresh_status: "Atualizar Status",
    actions: "Acoes",
    history: "Historico",
    history_short: "Hist.",
    next_prefix: "Proximo: {title}",
    bridge_paused: "Bridge em pausa",
    waiting_requests: "Aguardando solicitacoes",
    expires_in: "Expira em {ttl}",
    ready_title: "Antigravity pronto",
    no_connection: "Sem conexao",
    check_ip_zepp: "Verifique IP no App Zepp",
    bt_error: "Erro Bluetooth",
    open_zepp_phone: "Abra o app Zepp no celular",
    check_phone_conn: "Verifique conexao com o celular",
    critical_tap_again: "Critico: toque novamente (4s)",
    confirming: "Confirmando...",
    cancelling: "Cancelando...",
    sending_bridge: "Enviando para o Bridge...",
    command_sent: "Comando enviado",
    synced_pc: "Sincronizado com PC",
    send_failed: "Falha ao enviar",
    try_again: "Tente novamente",

    // Actions page
    quick_actions: "Acoes Rapidas",
    select_command: "Selecione um comando",
    ping_btn: "Testar Ping (LAN)",
    pause_btn: "Pausar Bridge",
    resume_btn: "Retomar Bridge",
    agy_status_btn: "Status Antigravity",
    about: "Sobre",
    back: "Voltar",
    testing_conn: "Testando conexao...",
    conn_ok: "Conexao OK",
    no_response: "Sem resposta",
    comm_error: "Erro de comunicacao",
    sending_cmd: "Enviando comando...",
    executed: "Executado",
    exec_failed: "Falha ao executar",
    bt_zepp_error: "Erro Bluetooth/Zepp",

    // History page
    loading: "Carregando...",
    events_count: "{n} eventos",
    empty: "Vazio",
    no_events: "Sem eventos ainda",
    history_placeholder: "Envie comandos pelo relogio ou PC",
    offline: "Offline",
    load_failed: "Falha ao carregar",
    bt_short: "Bluetooth",

    // About page
    version_label: "Versao {ver}",
    developed_by: "Desenvolvido por",

    // Widgets
    widget_card_sub: "Status e aprovacoes ao vivo",
    widget_open_status: "Abrir Status",
    widget_quick_badge: "● Acesso Rapido",
    widget_quick_sub: "Toque para ver status ao vivo",

    // Side service & Demo
    err_invalid_token: "Token invalido (ajuste no Zepp)",
    err_http: "Erro HTTP {code}",
    err_timeout: "Tempo esgotado (LAN/PC)",
    err_network: "Erro de rede (verifique IP)",
    err_unknown_method: "Metodo desconhecido: {method}",
    err_internal: "Falha interna no Side Service",
    conn_ok_ms: "Conexao OK ({ms}ms)",
    demo_title_1: "Aprovar deploy v1.4?",
    demo_detail_1: "Modo Demo (offline)",
    demo_title_2: "Reiniciar servico prod?",
    demo_detail_2: "Acao critica (2 toques)",
    demo_hist_ready: "Modo Demonstracao ativo",
    demo_ready_msg: "Antigravity pronto (Demo)",
    demo_paused_msg: "Bridge pausado (Demo)",
    demo_ping_msg: "Demo OK (12ms)",
    demo_paused_ok: "Bridge pausado",
    demo_resumed_ok: "Bridge retomado",
    demo_status_ok: "Demo offline ativo",
    demo_confirmed: "Confirmado!",
    demo_cancelled: "Cancelado",
    demo_confirmed_hist: "Confirmado: {title}",
    demo_cancelled_hist: "Cancelado: {title}",

    // Phone Settings
    set_header_title: "AGY Bridge — Zepp OS",
    set_header_desc: "Informe o endereco do bridge_server.py (ex.: Tailscale ou IP local) e o Bearer Token do .env, ou use o Modo Demonstracao offline.",
    set_url_label: "URL do Servidor Bridge",
    set_url_invalid: "Formato esperado: http://100.x.y.z:8765 ou https://...",
    set_url_https: "HTTPS criptografado ativo: {url}",
    set_url_http: "Destino ativo: {url} (use via Tailscale ou Wi-Fi privado)",
    set_token_label: "Bearer Token (AGY_BRIDGE_TOKEN)",
    set_token_weak: "Aviso: gere um token forte (>=16 chars) com scripts/init_env.py",
    set_token_strong: "Token forte configurado",
    set_timeout_label: "Timeout de Rede (ms — 2000 a 30000)",
    set_haptics_toggle: "Vibracao no relogio ao receber resposta",
    set_autopoll_toggle: "Auto-atualizar status no relogio (a cada 5s)",
    set_demo_toggle: "Modo Demonstracao (offline / sem PC)",
    set_reset_btn: "Restaurar configuracoes padrao",
    set_about_ver: "{name} — Versao {ver}",
    set_about_dev: "Desenvolvido por {dev}",
  },
};

export function translate(lang, key, vars = null) {
  const dict = MESSAGES[lang] || MESSAGES.en;
  let text = dict[key] !== undefined ? dict[key] : MESSAGES.en[key];
  if (text === undefined) {
    return String(key);
  }
  if (vars && typeof vars === "object") {
    for (const k of Object.keys(vars)) {
      text = text.replace(`{${k}}`, String(vars[k]));
    }
  }
  return text;
}
