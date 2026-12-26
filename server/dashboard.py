"""Painel Web local e Simulador Interativo do Amazfit GTS 4 (100% offline/stdlib)."""

from __future__ import annotations

import html
import json


def _safe_js_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")


def render_dashboard_html(
    local_ip: str,
    port: int,
    token: str,
    version: str,
    scheme: str = "http",
    tailscale_ip: str | None = None,
    ntfy_topic: str = "",
) -> str:
    """Gera o HTML completo do painel de controle local (restrito a localhost) + simulador."""
    lan_url = f"{scheme}://{local_ip}:{port}"
    tailscale_url = f"{scheme}://{tailscale_ip}:{port}" if tailscale_ip else ""
    preferred_url = tailscale_url or lan_url
    escaped_url = html.escape(preferred_url)
    escaped_lan_url = html.escape(lan_url)
    escaped_ts_url = html.escape(tailscale_url)
    escaped_ntfy = html.escape(ntfy_topic)
    escaped_version = html.escape(version)
    js_config = _safe_js_json(
        {
            "lanUrl": lan_url,
            "tailscaleUrl": tailscale_url,
            "preferredUrl": preferred_url,
            "ntfyTopic": ntfy_topic,
            "token": token,
            "version": version,
        }
    )

    ts_block = (
        f"""<div class="kv">
            <div class="kv-label">URL Alternativa (Wi-Fi LAN)</div>
            <div class="kv-row">
              <code>{escaped_lan_url}</code>
              <button class="secondary sm" onclick="copyText(CONFIG.lanUrl, 'URL LAN copiada')">Copiar</button>
            </div>
          </div>"""
        if tailscale_url
        else ""
    )
    ntfy_block = (
        f"""<div class="kv">
            <div class="kv-label">Tópico Push (app ntfy p/ standby)</div>
            <div class="kv-row">
              <code>{escaped_ntfy}</code>
              <button class="secondary sm" onclick="copyText(CONFIG.ntfyTopic, 'Tópico ntfy copiado')">Copiar</button>
            </div>
          </div>"""
        if ntfy_topic
        else ""
    )
    extra_grid = f'<div class="grid-2" style="margin-top:10px">{ts_block}{ntfy_block}</div>' if (ts_block or ntfy_block) else ""
    primary_url_label = "1. URL do Bridge (Tailscale — recomendado)" if tailscale_url else "1. URL do Bridge (LAN)"

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>AGY Bridge v{escaped_version} — Amazfit GTS 4</title>
  <style>
    :root {{
      --bg: #0b1020;
      --panel: #131a2e;
      --panel-alt: #1b2440;
      --border: #293558;
      --text: #e2e8f0;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --primary: #2563eb;
      --green: #16a34a;
      --red: #dc2626;
      --amber: #f59e0b;
      --radius: 14px;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background: radial-gradient(circle at top right, #172554 0%, var(--bg) 52%);
      color: var(--text);
      min-height: 100vh;
    }}
    header {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 18px 24px;
      border-bottom: 1px solid var(--border);
      background: rgba(11, 16, 32, 0.85);
      backdrop-filter: blur(8px);
      position: sticky;
      top: 0;
      z-index: 10;
    }}
    .brand {{
      display: flex;
      align-items: center;
      gap: 12px;
    }}
    .brand-dot {{
      width: 34px;
      height: 34px;
      border-radius: 10px;
      background: linear-gradient(135deg, #2563eb, #06b6d4);
      display: grid;
      place-items: center;
      font-weight: 800;
      font-size: 14px;
      color: #fff;
      box-shadow: 0 4px 16px rgba(37, 99, 235, 0.45);
    }}
    .brand h1 {{ margin: 0; font-size: 18px; }}
    .brand span {{ color: var(--muted); font-size: 12px; }}
    .header-actions {{
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }}
    .pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      border: 1px solid var(--border);
      background: var(--panel);
    }}
    .dot {{
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--muted);
    }}
    .dot.ok {{ background: #22c55e; box-shadow: 0 0 8px #22c55e; }}
    .dot.warn {{ background: var(--amber); }}
    .dot.err {{ background: var(--red); }}

    main {{
      max-width: 1260px;
      margin: 0 auto;
      padding: 22px;
      display: grid;
      grid-template-columns: minmax(0, 1.35fr) minmax(360px, 420px);
      gap: 22px;
      align-items: start;
    }}
    @media (max-width: 960px) {{
      main {{ grid-template-columns: 1fr; }}
    }}
    .stack {{ display: flex; flex-direction: column; gap: 18px; }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.28);
    }}
    .card h2 {{
      margin: 0 0 12px 0;
      font-size: 15px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }}
    .subtle {{ color: var(--muted); font-size: 12px; }}
    .grid-2 {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 12px;
    }}
    .kv {{
      background: var(--panel-alt);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 10px 12px;
    }}
    .kv-label {{ font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
    .kv-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-top: 4px;
    }}
    code {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 13px;
      color: var(--accent);
      word-break: break-all;
    }}
    button {{
      font: inherit;
      cursor: pointer;
      border: none;
      border-radius: 9px;
      padding: 8px 13px;
      font-size: 13px;
      font-weight: 600;
      color: #fff;
      background: var(--primary);
      transition: transform 0.08s ease, opacity 0.15s ease;
    }}
    button:hover {{ opacity: 0.92; }}
    button:active {{ transform: scale(0.98); }}
    button.secondary {{ background: #334155; }}
    button.green {{ background: var(--green); }}
    button.red {{ background: var(--red); }}
    button.amber {{ background: #b45309; }}
    button.sm {{ padding: 5px 9px; font-size: 12px; }}

    label {{ display: block; font-size: 12px; color: var(--muted); margin-bottom: 5px; }}
    input, textarea {{
      width: 100%;
      background: #0d1326;
      border: 1px solid var(--border);
      border-radius: 9px;
      color: var(--text);
      padding: 9px 11px;
      font: inherit;
      font-size: 13px;
      margin-bottom: 10px;
    }}
    input:focus, textarea:focus {{ outline: 2px solid rgba(56, 189, 248, 0.35); border-color: var(--accent); }}
    .presets {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }}
    .list {{ display: flex; flex-direction: column; gap: 8px; max-height: 290px; overflow-y: auto; }}
    .item {{
      background: var(--panel-alt);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 10px 12px;
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 10px;
    }}
    .badge {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
    }}
    .badge.pending {{ background: rgba(245, 158, 11, 0.2); color: #fbbf24; }}
    .badge.confirmed, .badge.ok {{ background: rgba(22, 163, 74, 0.2); color: #4ade80; }}
    .badge.cancelled, .badge.err {{ background: rgba(220, 38, 38, 0.2); color: #f87171; }}
    .badge.expired {{ background: rgba(148, 163, 184, 0.2); color: #cbd5e1; }}

    /* Simulador Multi-Dispositivo Zepp OS (Quadrado e Redondo) */
    .watch-wrap {{
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 12px;
    }}
    .watch-picker {{
      width: 100%;
      background: #0d1326;
      border: 1px solid var(--border);
      border-radius: 9px;
      color: var(--text);
      padding: 8px 10px;
      font: inherit;
      font-size: 12px;
    }}
    .watch-shell {{
      position: relative;
      width: 342px;
      padding: 16px;
      border-radius: 56px;
      background: linear-gradient(145deg, #334155, #0f172a 55%, #1e293b);
      box-shadow: 0 22px 45px rgba(0, 0, 0, 0.55), inset 0 1px 2px rgba(255, 255, 255, 0.16);
      transition: all 0.22s ease;
    }}
    .watch-shell.compact {{
      width: 300px;
      border-radius: 48px;
    }}
    .watch-shell.round {{
      width: 356px;
      height: 356px;
      border-radius: 50%;
      display: grid;
      place-items: center;
      padding: 14px;
    }}
    .watch-shell.round-sm {{
      width: 320px;
      height: 320px;
    }}
    .watch-crown {{
      position: absolute;
      right: -11px;
      top: 132px;
      width: 11px;
      height: 54px;
      border-radius: 0 7px 7px 0;
      background: linear-gradient(180deg, #94a3b8, #475569, #94a3b8);
      box-shadow: 2px 0 8px rgba(0,0,0,0.4);
    }}
    .watch-shell.round .watch-crown {{
      top: 50%;
      transform: translateY(-50%);
      height: 44px;
    }}
    .watch-screen {{
      width: 310px;
      height: 358px;
      border-radius: 42px;
      background: #000000;
      padding: 14px 16px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      border: 2px solid #1e293b;
      overflow: hidden;
      transition: all 0.22s ease;
    }}
    .watch-shell.compact .watch-screen {{
      width: 268px;
      height: 318px;
      border-radius: 36px;
      padding: 12px 13px;
    }}
    .watch-shell.round .watch-screen {{
      width: 324px;
      height: 324px;
      border-radius: 50%;
      padding: 26px 36px 28px;
    }}
    .watch-shell.round-sm .watch-screen {{
      width: 290px;
      height: 290px;
      padding: 22px 30px 24px;
    }}
    .watch-shell.round .w-top {{
      justify-content: center;
      gap: 8px;
    }}
    .watch-shell.round .w-title {{
      font-size: 14px;
      margin: 0;
    }}
    .watch-shell.round .w-card {{
      min-height: 62px;
      padding: 7px 10px;
    }}
    .watch-shell.round .w-btn {{
      padding: 7px 8px;
      font-size: 12px;
    }}
    .watch-shell.round .w-tabs {{
      width: 72%;
      margin: 4px auto 0;
    }}
    .w-top {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 11px;
      color: #94a3b8;
    }}
    .w-title {{
      text-align: center;
      font-size: 18px;
      font-weight: 800;
      color: #fff;
      margin: 2px 0;
    }}
    .w-card {{
      background: #111827;
      border: 1px solid #1f2937;
      border-radius: 16px;
      padding: 10px 12px;
      min-height: 78px;
      display: flex;
      flex-direction: column;
      justify-content: center;
      text-align: center;
    }}
    .w-card-title {{ font-size: 14px; font-weight: 700; color: #38bdf8; }}
    .w-card-sub {{ font-size: 12px; color: #cbd5e1; margin-top: 4px; }}
    .w-btns {{ display: flex; flex-direction: column; gap: 8px; }}
    .w-row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }}
    .w-btn {{
      width: 100%;
      padding: 10px;
      border-radius: 14px;
      font-size: 13px;
      font-weight: 700;
    }}
    .w-tabs {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 6px;
      margin-top: 6px;
    }}
    .w-tab {{
      background: #111827;
      color: #94a3b8;
      padding: 6px;
      border-radius: 10px;
      font-size: 11px;
    }}
    .w-tab.active {{ background: #1d4ed8; color: #fff; }}
    .w-hist {{
      display: flex;
      flex-direction: column;
      gap: 6px;
      max-height: 196px;
      overflow-y: auto;
    }}
    .w-hist-row {{
      background: #111827;
      border-radius: 10px;
      padding: 7px 9px;
      font-size: 11px;
      text-align: left;
    }}
    .toast {{
      position: fixed;
      bottom: 20px;
      right: 20px;
      background: #0f172a;
      border: 1px solid var(--accent);
      color: var(--text);
      padding: 10px 14px;
      border-radius: 10px;
      font-size: 13px;
      opacity: 0;
      transform: translateY(10px);
      transition: all 0.2s ease;
      pointer-events: none;
    }}
    .toast.show {{ opacity: 1; transform: translateY(0); }}
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <div class="brand-dot">AGY</div>
      <div>
        <h1>Amazfit GTS 4 — Antigravity Bridge</h1>
        <span>Painel local v{escaped_version} • 390×450 AMOLED Companion</span>
      </div>
    </div>
    <div class="header-actions">
      <span class="pill"><span id="sseDot" class="dot"></span><span id="sseLabel">Conectando SSE...</span></span>
      <span class="pill"><span id="stateDot" class="dot"></span><span id="stateLabel">Carregando...</span></span>
      <span class="pill" id="pushPill">Push: --</span>
      <button class="secondary sm" onclick="testPush()">Testar Push</button>
      <button class="secondary sm" onclick="sendServerAction('ping')">Ping</button>
      <button id="pauseBtn" class="amber sm" onclick="togglePause()">Pausar</button>
      <button class="sm" onclick="refreshAll()">Atualizar</button>
    </div>
  </header>

  <main>
    <div class="stack">
      <section class="card">
        <h2>Conexão Rápida em 3 Passos (App Zepp → Settings) <span class="subtle" id="agyBadge">Modo local</span></h2>
        <div class="grid-2">
          <div class="kv">
            <div class="kv-label">{primary_url_label}</div>
            <div class="kv-row">
              <code id="lanUrlCode">{escaped_url}</code>
              <button class="secondary sm" onclick="copyText(CONFIG.preferredUrl, 'URL copiada')">Copiar</button>
            </div>
          </div>
          <div class="kv">
            <div class="kv-label">2. Bearer Token (cole no App Zepp)</div>
            <div class="kv-row">
              <code id="tokenCode">••••••••••••</code>
              <div style="display:flex;gap:6px">
                <button class="secondary sm" onclick="toggleToken()" id="tokenToggleBtn">Ver</button>
                <button class="secondary sm" onclick="copyText(CONFIG.token, 'Token copiado')">Copiar</button>
              </div>
            </div>
          </div>
        </div>
        {extra_grid}
        <div style="margin-top:12px;padding:10px 12px;border-radius:10px;background:#0d1326;border:1px solid var(--border);display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">
          <span class="subtle" id="setupStep3Label">3. Cole URL + Token nas Configurações do AGY Bridge no App Zepp e envie um teste:</span>
          <button class="green sm" onclick="sendWelcomeTest()">Enviar Teste ao Relógio</button>
        </div>
      </section>

      <section class="card">
        <h2>Enviar Pedido de Aprovação para o Relógio</h2>
        <div class="presets">
          <button class="secondary sm" onclick="fillPreset('Aprovar deploy?', 'Publicar versao em producao', true)">Deploy (Crítico)</button>
          <button class="secondary sm" onclick="fillPreset('Executar testes?', 'Rodar suite completa de regressao', false)">Testes</button>
          <button class="secondary sm" onclick="fillPreset('Confirmar merge PR?', 'Mesclar branch na main', true)">Merge PR (Crítico)</button>
        </div>
        <form id="approvalForm" onsubmit="submitApproval(event)">
          <label for="titleInput">Título exibido no relógio</label>
          <input id="titleInput" type="text" maxlength="80" placeholder="Ex.: Aprovar deploy em producao?" required />
          <label for="detailInput">Detalhes (opcional)</label>
          <textarea id="detailInput" rows="2" maxlength="180" placeholder="Contexto curto exibido no card do relogio"></textarea>
          <div style="display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap">
            <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap">
              <div style="display:flex;align-items:center;gap:8px">
                <label for="ttlInput" style="margin:0">Expira em (s):</label>
                <input id="ttlInput" type="number" min="10" max="3600" value="300" style="width:90px;margin:0" />
              </div>
              <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;color:#fbbf24">
                <input id="criticalInput" type="checkbox" style="width:auto;margin:0" />
                Ação crítica (2 toques)
              </label>
            </div>
            <button type="submit" class="green">Enviar para o Pulso</button>
          </div>
        </form>
      </section>

      <section class="card">
        <h2>Fila de Aprovações <span class="subtle" id="pendingCounter">0 pendentes</span></h2>
        <div id="approvalsList" class="list"><div class="subtle">Nenhuma solicitacao ainda.</div></div>
      </section>

      <section class="card">
        <h2>Histórico Recente <span class="subtle" id="watchSeenLabel">Relógio: aguardando</span></h2>
        <div id="historyList" class="list"><div class="subtle">Sem eventos registrados.</div></div>
      </section>
    </div>

    <aside class="card watch-wrap">
      <div style="text-align:center;width:100%">
        <h2 style="justify-content:center;margin-bottom:4px">Simulador Amazfit GTS 4 / Zepp OS</h2>
        <div class="subtle" id="watchSpecLabel">390×450 • Quadrado • target: gts-4</div>
      </div>

      <select id="watchModelSelect" class="watch-picker" onchange="applyWatchModel(this.value)">
        <option value="gts-4">GTS 4 / Active / Active 2 Sq / Bip 6 (390×450)</option>
        <option value="square-320">Bip 5 / Bip 5 Unity (320×380 Quadrado)</option>
        <option value="round-480">Balance / Balance 2 / T-Rex 3 / Ultra 2 (480×480)</option>
        <option value="round-466">GTR 4 / Active 2 Round / Active 3 (466×466)</option>
        <option value="round-360">Active Edge (360×360 Redondo)</option>
      </select>

      <div id="watchShell" class="watch-shell">
        <div class="watch-crown" title="Coroa lateral GTS 4"></div>
        <div class="watch-screen">
          <div>
            <div class="w-top">
              <span id="wConnBadge">● ONLINE</span>
              <span id="wClock">--:--</span>
            </div>
            <div class="w-title">AGY Bridge</div>
          </div>

          <div id="watchViewHome" style="display:flex;flex-direction:column;gap:10px">
            <div class="w-card">
              <div class="w-card-title" id="wStatusTitle">Pronto</div>
              <div class="w-card-sub" id="wStatusDetail">Toque em Atualizar ou envie um pedido</div>
            </div>
            <div class="w-btns">
              <div id="wDecisionRow" class="w-row" style="display:none">
                <button id="wConfirmBtn" class="w-btn green" onclick="watchCommand('confirm')">Confirmar</button>
                <button id="wCancelBtn" class="w-btn red" onclick="watchCommand('cancel')">Cancelar</button>
              </div>
              <div id="wNoPendingBox" style="background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:10px;text-align:center;color:#94a3b8;font-size:13px;font-weight:600">
                Não há pendências
              </div>
              <button class="w-btn" onclick="watchRefresh()">Atualizar Status</button>
            </div>
          </div>

          <div id="watchViewActions" style="display:none;flex-direction:column;gap:8px">
            <div class="w-card" style="min-height:56px">
              <div class="w-card-title" id="wActionsFeedback">Ações Rápidas</div>
            </div>
            <button class="w-btn" onclick="watchCommand('ping')">Ping / Latência</button>
            <button class="w-btn amber" id="wPauseToggleBtn" onclick="watchTogglePause()">Pausar Bridge</button>
            <button class="w-btn secondary" onclick="watchCommand('agy_status')">Status Antigravity</button>
          </div>

          <div id="watchViewHistory" style="display:none;flex-direction:column;gap:8px">
            <div id="wHistoryItems" class="w-hist">
              <div class="subtle" style="text-align:center">Sem histórico</div>
            </div>
          </div>

          <div class="w-tabs">
            <button id="tabHome" class="w-tab active" onclick="setWatchTab('home')">Início</button>
            <button id="tabActions" class="w-tab" onclick="setWatchTab('actions')">Ações</button>
            <button id="tabHistory" class="w-tab" onclick="setWatchTab('history')">Histórico</button>
          </div>
        </div>
      </div>
    </aside>
  </main>

  <div id="toast" class="toast"></div>

  <script>
    const CONFIG = {js_config};
    let tokenVisible = false;
    let currentStatus = null;
    let watchTab = 'home';

    function authHeaders(source = 'dashboard') {{
      return {{
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + CONFIG.token,
        'X-AGY-Source': source
      }};
    }}

    function showToast(msg) {{
      const el = document.getElementById('toast');
      el.textContent = msg;
      el.classList.add('show');
      clearTimeout(window.__toastTimer);
      window.__toastTimer = setTimeout(() => el.classList.remove('show'), 2400);
    }}

    function escapeHtml(text) {{
      return String(text || '')
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;');
    }}

    function formatTime(iso) {{
      if (!iso) return '--:--:--';
      try {{ return new Date(iso).toLocaleTimeString('pt-BR'); }}
      catch {{ return iso; }}
    }}

    function toggleToken() {{
      tokenVisible = !tokenVisible;
      document.getElementById('tokenCode').textContent = tokenVisible ? CONFIG.token : '••••••••••••';
      document.getElementById('tokenToggleBtn').textContent = tokenVisible ? 'Ocultar' : 'Ver';
    }}

    async function copyText(value, label) {{
      try {{
        await navigator.clipboard.writeText(value);
        showToast(label);
      }} catch {{
        showToast('Copie manualmente: ' + value);
      }}
    }}

    function fillPreset(title, detail, critical = false) {{
      document.getElementById('titleInput').value = title;
      document.getElementById('detailInput').value = detail;
      document.getElementById('criticalInput').checked = !!critical;
    }}

    function setWatchTab(tab) {{
      watchTab = tab;
      document.getElementById('watchViewHome').style.display = tab === 'home' ? 'flex' : 'none';
      document.getElementById('watchViewActions').style.display = tab === 'actions' ? 'flex' : 'none';
      document.getElementById('watchViewHistory').style.display = tab === 'history' ? 'flex' : 'none';
      document.getElementById('tabHome').classList.toggle('active', tab === 'home');
      document.getElementById('tabActions').classList.toggle('active', tab === 'actions');
      document.getElementById('tabHistory').classList.toggle('active', tab === 'history');
    }}

    async function apiFetch(path, options = {{}}) {{
      const res = await fetch(path, options);
      const data = await res.json();
      if (!res.ok) throw new Error(data.message || ('HTTP ' + res.status));
      return data;
    }}

    async function refreshAll() {{
      try {{
        const [status, approvals, history] = await Promise.all([
          apiFetch('/status', {{ headers: authHeaders('dashboard') }}),
          apiFetch('/approvals?limit=15', {{ headers: authHeaders('dashboard') }}),
          apiFetch('/history?limit=20', {{ headers: authHeaders('dashboard') }}),
        ]);
        currentStatus = status;
        renderStatus(status);
        renderApprovals(approvals.items || []);
        renderHistory(history.items || []);
      }} catch (err) {{
        showToast('Erro: ' + err.message);
      }}
    }}

    function renderStatus(st) {{
      const dot = document.getElementById('stateDot');
      const label = document.getElementById('stateLabel');
      const pauseBtn = document.getElementById('pauseBtn');
      const wPause = document.getElementById('wPauseToggleBtn');

      dot.className = 'dot ' + (st.paused ? 'warn' : (st.active_approval ? 'warn' : 'ok'));
      label.textContent = st.message || 'Pronto';
      pauseBtn.textContent = st.paused ? 'Retomar' : 'Pausar';
      wPause.textContent = st.paused ? 'Retomar Bridge' : 'Pausar Bridge';

      const agy = st.antigravity || {{}};
      document.getElementById('agyBadge').textContent = agy.connected
        ? ('AGY conectado • ' + agy.running_count + ' rodando')
        : (agy.message || 'Modo local');

      const notif = st.notifications || {{}};
      const pushEl = document.getElementById('pushPill');
      if (pushEl) {{
        pushEl.textContent = notif.configured
          ? ('Push: ' + (notif.channels || []).join(', '))
          : 'Push: inativo';
      }}

      document.getElementById('watchSeenLabel').textContent = st.last_watch_seen_at
        ? ('Último sinal do relógio: ' + formatTime(st.last_watch_seen_at))
        : 'Relógio: aguardando';
      const step3El = document.getElementById('setupStep3Label');
      if (step3El) {{
        if (st.last_watch_seen_at) {{
          step3El.textContent = '3. Relógio conectado! Última sincronização às ' + formatTime(st.last_watch_seen_at);
          step3El.style.color = '#4ade80';
        }} else {{
          step3El.textContent = '3. Cole URL + Token nas Configurações do AGY Bridge no App Zepp e envie um teste:';
          step3El.style.color = '';
        }}
      }}

      document.getElementById('wConnBadge').textContent = st.paused ? '● PAUSADO' : '● ONLINE';
      document.getElementById('wConnBadge').style.color = st.paused ? '#fbbf24' : '#4ade80';

      const hasPending = Boolean(st.active_approval);
      const decRow = document.getElementById('wDecisionRow');
      const noPend = document.getElementById('wNoPendingBox');
      if (decRow) decRow.style.display = hasPending ? 'grid' : 'none';
      if (noPend) noPend.style.display = hasPending ? 'none' : 'block';

      if (st.active_approval) {{
        const ap = st.active_approval;
        document.getElementById('wStatusTitle').textContent = (ap.critical ? '[CRÍTICO] ' : '') + ap.title;
        document.getElementById('wStatusDetail').textContent =
          (ap.detail ? ap.detail + ' • ' : '') + ap.remaining_seconds + 's restantes';
      }} else {{
        document.getElementById('wStatusTitle').textContent = st.message || 'Antigravity pronto';
        document.getElementById('wStatusDetail').textContent =
          st.paused ? 'Bridge em pausa' : 'Aguardando solicitações';
      }}
    }}

    function renderApprovals(items) {{
      const pending = items.filter((i) => i.status === 'pending').length;
      document.getElementById('pendingCounter').textContent = pending + ' pendente(s)';
      const box = document.getElementById('approvalsList');
      if (!items.length) {{
        box.innerHTML = '<div class="subtle">Nenhuma solicitação criada.</div>';
        return;
      }}
      box.innerHTML = items.map((ap) => `
        <div class="item">
          <div>
            <div><strong>${{escapeHtml(ap.title)}}</strong> <span class="badge ${{escapeHtml(ap.status)}}">${{escapeHtml(ap.status)}}</span>${{ap.critical ? ' <span class="badge err">CRÍTICO</span>' : ''}}</div>
            <div class="subtle">${{escapeHtml(ap.detail || 'Sem detalhes')}} • ID: ${{escapeHtml(ap.id)}} • ${{formatTime(ap.created_at)}}</div>
          </div>
          <div style="display:flex;gap:6px;flex-shrink:0">
            ${{ap.status === 'pending' ? `
              <button class="green sm" onclick="resolveApproval('${{escapeHtml(ap.id)}}', 'confirmed')">OK</button>
              <button class="red sm" onclick="resolveApproval('${{escapeHtml(ap.id)}}', 'cancelled')">X</button>
            ` : ''}}
            <button class="secondary sm" onclick="deleteApproval('${{escapeHtml(ap.id)}}')">Remover</button>
          </div>
        </div>
      `).join('');
    }}

    function renderHistory(items) {{
      const box = document.getElementById('historyList');
      const wBox = document.getElementById('wHistoryItems');
      if (!items.length) {{
        box.innerHTML = '<div class="subtle">Sem eventos registrados.</div>';
        wBox.innerHTML = '<div class="subtle" style="text-align:center">Sem histórico</div>';
        return;
      }}
      box.innerHTML = items.map((ev) => `
        <div class="item">
          <div>
            <div><strong>${{escapeHtml(ev.message)}}</strong></div>
            <div class="subtle">${{escapeHtml(ev.action)}} • origem: ${{escapeHtml(ev.source)}} • ${{formatTime(ev.timestamp)}}</div>
          </div>
          <span class="badge ${{ev.ok ? 'ok' : 'err'}}">${{ev.ok ? 'OK' : 'ERRO'}}</span>
        </div>
      `).join('');

      wBox.innerHTML = items.slice(0, 6).map((ev) => `
        <div class="w-hist-row">
          <div style="color:${{ev.ok ? '#4ade80' : '#f87171'}};font-weight:700">${{escapeHtml(ev.message)}}</div>
          <div style="color:#94a3b8">${{formatTime(ev.timestamp)}} • ${{escapeHtml(ev.action)}}</div>
        </div>
      `).join('');
    }}

    async function submitApproval(event) {{
      event.preventDefault();
      const title = document.getElementById('titleInput').value.trim();
      const detail = document.getElementById('detailInput').value.trim();
      const ttl = parseInt(document.getElementById('ttlInput').value, 10) || 300;
      const critical = document.getElementById('criticalInput').checked;
      if (!title) return;
      try {{
        await apiFetch('/approvals', {{
          method: 'POST',
          headers: authHeaders('dashboard'),
          body: JSON.stringify({{ title, detail, ttl_seconds: ttl, critical, source: 'dashboard' }}),
        }});
        document.getElementById('titleInput').value = '';
        document.getElementById('detailInput').value = '';
        document.getElementById('criticalInput').checked = false;
        showToast('Solicitação enviada para o relógio!');
        refreshAll();
      }} catch (err) {{
        showToast('Erro: ' + err.message);
      }}
    }}

    async function resolveApproval(id, decision) {{
      try {{
        const res = await apiFetch('/approvals/' + encodeURIComponent(id) + '/resolve', {{
          method: 'POST',
          headers: authHeaders('dashboard'),
          body: JSON.stringify({{ decision, source: 'dashboard' }}),
        }});
        showToast(res.message);
        refreshAll();
      }} catch (err) {{
        showToast('Erro: ' + err.message);
      }}
    }}

    async function deleteApproval(id) {{
      try {{
        await apiFetch('/approvals/' + encodeURIComponent(id), {{
          method: 'DELETE',
          headers: authHeaders('dashboard'),
        }});
        refreshAll();
      }} catch (err) {{
        showToast('Erro: ' + err.message);
      }}
    }}

    async function sendServerAction(action) {{
      try {{
        const res = await apiFetch('/command', {{
          method: 'POST',
          headers: authHeaders('dashboard'),
          body: JSON.stringify({{ action, source: 'dashboard' }}),
        }});
        showToast(res.message);
        refreshAll();
      }} catch (err) {{
        showToast('Erro: ' + err.message);
      }}
    }}

    async function testPush() {{
      try {{
        const res = await apiFetch('/notify/test', {{
          method: 'POST',
          headers: authHeaders('dashboard'),
          body: JSON.stringify({{}}),
        }});
        showToast(res.message || 'Push de teste enviado!');
      }} catch (err) {{
        showToast('Push: ' + err.message);
      }}
    }}

    async function sendWelcomeTest() {{
      try {{
        await apiFetch('/approvals', {{
          method: 'POST',
          headers: authHeaders('dashboard'),
          body: JSON.stringify({{
            title: 'AGY Bridge conectado?',
            detail: 'Toque em Confirmar no relogio',
            ttl_seconds: 180,
            critical: false,
            source: 'dashboard',
          }}),
        }});
        showToast('Teste enviado! Confirme no seu relógio Amazfit.');
        await refreshAll();
      }} catch (err) {{
        showToast('Erro: ' + err.message);
      }}
    }}

    function togglePause() {{
      sendServerAction(currentStatus?.paused ? 'resume' : 'pause');
    }}

    async function watchRefresh() {{
      document.getElementById('wStatusTitle').textContent = 'Sincronizando...';
      try {{
        const st = await apiFetch('/status?source=watch', {{ headers: authHeaders('watch') }});
        currentStatus = st;
        renderStatus(st);
      }} catch (err) {{
        document.getElementById('wStatusTitle').textContent = 'Erro de rede';
        document.getElementById('wStatusDetail').textContent = err.message;
      }}
    }}

    let watchArmedApprovalId = null;
    let watchArmTimer = null;

    function resetWatchConfirmArm() {{
      watchArmedApprovalId = null;
      if (watchArmTimer) {{
        clearTimeout(watchArmTimer);
        watchArmTimer = null;
      }}
      const btn = document.getElementById('wConfirmBtn');
      if (btn) {{
        btn.textContent = 'Confirmar';
        btn.className = 'w-btn green';
      }}
    }}

    async function watchCommand(action) {{
      if (action === 'confirm' && currentStatus?.active_approval?.critical) {{
        const apId = currentStatus.active_approval.id;
        if (watchArmedApprovalId !== apId) {{
          watchArmedApprovalId = apId;
          const btn = document.getElementById('wConfirmBtn');
          if (btn) {{
            btn.textContent = 'Confirmar?';
            btn.className = 'w-btn amber';
          }}
          document.getElementById('wStatusDetail').textContent = 'Ação crítica: toque novamente em 4s';
          clearTimeout(watchArmTimer);
          watchArmTimer = setTimeout(resetWatchConfirmArm, 4000);
          return;
        }}
      }}
      resetWatchConfirmArm();

      const feedbackEl = watchTab === 'actions'
        ? document.getElementById('wActionsFeedback')
        : document.getElementById('wStatusTitle');
      feedbackEl.textContent = 'Enviando...';
      try {{
        const body = {{ action, source: 'watch' }};
        if ((action === 'confirm' || action === 'cancel') && currentStatus?.active_approval) {{
          body.approval_id = currentStatus.active_approval.id;
        }}
        const res = await apiFetch('/command', {{
          method: 'POST',
          headers: authHeaders('watch'),
          body: JSON.stringify(body),
        }});
        feedbackEl.textContent = res.message;
        showToast('Relógio: ' + res.message);
        refreshAll();
      }} catch (err) {{
        feedbackEl.textContent = 'Falha: ' + err.message;
      }}
    }}

    function watchTogglePause() {{
      watchCommand(currentStatus?.paused ? 'resume' : 'pause');
    }}

    function connectSSE() {{
      const dot = document.getElementById('sseDot');
      const label = document.getElementById('sseLabel');
      const es = new EventSource('/events?token=' + encodeURIComponent(CONFIG.token));
      es.addEventListener('connected', () => {{
        dot.className = 'dot ok';
        label.textContent = 'Tempo real ativo';
      }});
      es.addEventListener('update', () => refreshAll());
      es.onerror = () => {{
        dot.className = 'dot err';
        label.textContent = 'Reconectando SSE...';
      }};
    }}

    function updateWatchClock() {{
      const now = new Date();
      document.getElementById('wClock').textContent = now.toLocaleTimeString('pt-BR', {{
        hour: '2-digit',
        minute: '2-digit',
      }});
    }}

    const WATCH_MODELS = {{
      'gts-4': {{ cls: '', label: '390×450 • Quadrado • target: gts-4 (5 modelos)' }},
      'square-320': {{ cls: 'compact', label: '320×380 • Quadrado • target: square-320 (2 modelos)' }},
      'round-480': {{ cls: 'round', label: '480×480 • Redondo • target: round-480 (7 modelos)' }},
      'round-466': {{ cls: 'round', label: '466×466 • Redondo • target: round-466 (4 modelos)' }},
      'round-360': {{ cls: 'round round-sm', label: '360×360 • Redondo • target: round-360 (Active Edge)' }},
    }};

    function applyWatchModel(modelId) {{
      const spec = WATCH_MODELS[modelId] || WATCH_MODELS['gts-4'];
      const shell = document.getElementById('watchShell');
      shell.className = ('watch-shell ' + spec.cls).trim();
      document.getElementById('watchSpecLabel').textContent = spec.label;
    }}

    updateWatchClock();
    setInterval(updateWatchClock, 15000);
    refreshAll();
    connectSSE();
  </script>
</body>
</html>
"""
