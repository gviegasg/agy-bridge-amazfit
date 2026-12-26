#!/usr/bin/env node
/**
 * Validador estatico, testes unitarios e prova geometrica multi-dispositivo
 * do Mini Program Zepp OS (23 modelos Amazfit em 7 familias de tela).
 */

import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "..");
const zeppDir = path.join(rootDir, "zepp-app");

const EXPECTED_TARGETS = {
  "gts-4": { designWidth: 390, sampleIds: [7995648, 7995649, 8257793] },
  "square-390-apollo": { designWidth: 390, sampleIds: [8323328, 8323329] },
  "square-390-zps": { designWidth: 390, sampleIds: [10223873, 9765121] },
  "square-320": { designWidth: 320, sampleIds: [8454401, 8782081] },
  "round-480-nxp": { designWidth: 480, sampleIds: [8519937, 8126721, 8716545] },
  "round-480-zps": { designWidth: 480, sampleIds: [9568513, 10551553, 10813697, 10879233] },
  "round-466-nxp": { designWidth: 466, sampleIds: [7930113] },
  "round-466-zps": { designWidth: 466, sampleIds: [8913153, 10682625, 10944769] },
  "round-454": { designWidth: 454, sampleIds: [8192257, 6553857] },
  "round-360": { designWidth: 360, sampleIds: [8388865] },
};

const SCREEN_PROFILES = [
  { name: "gts-4 (390x450)", width: 390, height: 450, isRound: false },
  { name: "square-320 (320x380)", width: 320, height: 380, isRound: false },
  { name: "round-480 (480x480)", width: 480, height: 480, isRound: true },
  { name: "round-466 (466x466)", width: 466, height: 466, isRound: true },
  { name: "round-454 (454x454)", width: 454, height: 454, isRound: true },
  { name: "round-360 (360x360)", width: 360, height: 360, isRound: true },
];

function readJson(filePath) {
  return JSON.parse(fs.readFileSync(filePath, "utf8"));
}

function collectJsFiles(dir) {
  const out = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === "node_modules" || entry.name === "dist" || entry.name.startsWith(".")) continue;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      out.push(...collectJsFiles(full));
    } else if (entry.name.endsWith(".js")) {
      out.push(full);
    }
  }
  return out;
}

const esmTempDir = fs.mkdtempSync(path.join(os.tmpdir(), "agy-zepp-esm-"));
process.on("exit", () => {
  try {
    fs.rmSync(esmTempDir, { recursive: true, force: true });
  } catch (_err) {
    // ignore cleanup error
  }
});

async function importEsmFile(filePath) {
  const dir = path.dirname(filePath);
  for (const name of fs.readdirSync(dir)) {
    if (!name.endsWith(".js")) continue;
    const src = fs.readFileSync(path.join(dir, name), "utf8");
    const rewritten = src.replace(/from\s+["']\.\/([^"']+)\.js["']/g, 'from "./$1.mjs"');
    fs.writeFileSync(path.join(esmTempDir, name.replace(/\.js$/, ".mjs")), rewritten, "utf8");
  }
  const targetMjs = path.join(esmTempDir, path.basename(filePath).replace(/\.js$/, ".mjs"));
  return import(`file://${targetMjs}`);
}

function validateManifestAndAssets() {
  const pkg = readJson(path.join(zeppDir, "package.json"));
  assert.equal(pkg.zeppos, true, "package.json deve declarar zeppos: true");
  assert.ok(pkg.dependencies && pkg.dependencies["@zeppos/zml"], "package.json deve incluir @zeppos/zml");

  const manifest = readJson(path.join(zeppDir, "app.json"));
  assert.ok(["v2", "v3"].includes(manifest.configVersion), "configVersion deve ser v2 ou v3");
  assert.equal(manifest.app.appId, 1144205, "appId oficial deve ser 1144205 em app.json");
  assert.equal(manifest.defaultLanguage, "en-US", "defaultLanguage deve ser en-US para publicacao global");
  assert.ok(fs.existsSync(path.join(zeppDir, "app.js")), "zepp-app/app.js ausente");

  const allDeviceSources = new Set();
  const pngSig = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

  for (const [targetName, spec] of Object.entries(EXPECTED_TARGETS)) {
    const target = manifest.targets && manifest.targets[targetName];
    assert.ok(target, `Target obrigatorio ausente em app.json: ${targetName}`);
    assert.equal(target.designWidth, spec.designWidth, `designWidth invalido em ${targetName}`);

    const targetSources = (target.platforms || []).map((p) => p.deviceSource);
    for (const id of spec.sampleIds) {
      assert.ok(targetSources.includes(id), `deviceSource ${id} ausente no target ${targetName}`);
    }
    for (const id of targetSources) {
      assert.ok(!allDeviceSources.has(id), `deviceSource duplicado entre targets: ${id}`);
      allDeviceSources.add(id);
    }

    // Garante que GTR 4 (7930113) esteja em round-466, nao em gts-4
    if (targetName === "gts-4") {
      assert.ok(!targetSources.includes(7930113), "7930113 (GTR 4) nao deve estar em gts-4");
    }

    // Verifica existencia dos modulos declarados
    for (const pagePath of target.module.page.pages) {
      assert.ok(fs.existsSync(path.join(zeppDir, `${pagePath}.js`)), `Pagina ausente: ${pagePath}.js`);
    }
    assert.ok(fs.existsSync(path.join(zeppDir, `${target.module["app-side"].path}.js`)), "app-side ausente");
    assert.ok(fs.existsSync(path.join(zeppDir, `${target.module.setting.path}.js`)), "setting ausente");

    const appWidget = target.module["app-widget"];
    assert.ok(appWidget && Array.isArray(appWidget.widgets) && appWidget.widgets.length >= 1, `app-widget ausente em ${targetName}`);
    for (const w of appWidget.widgets) {
      assert.equal(typeof w, "object", `app-widget em ${targetName} deve conter objetos { name, path, icon, runtime }`);
      assert.ok(w.name && w.path && w.icon, `app-widget em ${targetName} deve definir name, path e icon`);
      assert.equal(w.runtime && w.runtime.type, "js", `app-widget em ${targetName} deve declarar runtime.type = "js"`);
      assert.ok(fs.existsSync(path.join(zeppDir, `${w.path}.js`)), `app-widget ausente: ${w.path}.js`);
      assert.ok(fs.existsSync(path.join(zeppDir, "assets", targetName, w.icon)), `icone de app-widget ausente em ${targetName}: ${w.icon}`);
    }

    const secWidget = target.module["secondary-widget"];
    assert.ok(secWidget && Array.isArray(secWidget.widgets) && secWidget.widgets.length >= 1, `secondary-widget ausente em ${targetName}`);
    for (const w of secWidget.widgets) {
      assert.equal(typeof w, "object", `secondary-widget em ${targetName} deve conter objetos`);
      assert.ok(w.name && w.path && w.icon && w.preview, `secondary-widget em ${targetName} deve definir name, path, icon e preview`);
      assert.equal(w.runtime && w.runtime.type, "js", `secondary-widget em ${targetName} deve declarar runtime.type = "js"`);
      assert.ok(fs.existsSync(path.join(zeppDir, `${w.path}.js`)), `secondary-widget ausente: ${w.path}.js`);
      const previewBase = w.preview.replace(/\.png$/i, "");
      const localizedPreview = `${previewBase}_${manifest.defaultLanguage}.png`;
      assert.ok(
        fs.existsSync(path.join(zeppDir, "assets", targetName, localizedPreview)),
        `preview localizado ausente em ${targetName}: ${localizedPreview}`
      );
    }

    // Verifica icone PNG 248x248 para cada target (requisito oficial do Zepp OS Design Guide)
    const iconPath = path.join(zeppDir, "assets", targetName, manifest.app.icon || "icon.png");
    assert.ok(fs.existsSync(iconPath), `Icone ausente para ${targetName}: ${iconPath}`);
    const png = fs.readFileSync(iconPath);
    assert.ok(png.subarray(0, 8).equals(pngSig), `PNG invalido em ${iconPath}`);
    assert.equal(png.readUInt32BE(16), 248, `Largura esperada 248px em ${iconPath}`);
    assert.equal(png.readUInt32BE(20), 248, `Altura esperada 248px em ${iconPath}`);
  }

  console.log(
    `✔ Manifesto multi-dispositivo valido: ${Object.keys(EXPECTED_TARGETS).length} targets, ${allDeviceSources.size} deviceSources unicos e ${Object.keys(EXPECTED_TARGETS).length} icones 248x248`
  );
}

function validateJsSyntaxAndApis() {
  const files = collectJsFiles(zeppDir);
  assert.ok(files.length >= 10, `Esperados >= 10 arquivos JS, encontrados ${files.length}`);

  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "agy-zepp-check-"));
  try {
    for (const file of files) {
      const source = fs.readFileSync(file, "utf8");
      const rel = path.relative(rootDir, file);

      assert.ok(!source.includes("messaging.peerSocket"), `${rel} nao deve usar messaging.peerSocket`);
      assert.ok(!/import\s+hmUI\s+from\s+["']@zos\/ui["']/.test(source), `${rel} deve usar imports nomeados de @zos/ui`);
      assert.ok(!/\bfetch\s*\(\s*url\s*,/.test(source), `${rel} deve usar fetch({ url, method, headers, body })`);
      assert.ok(!source.includes("prop.NORMAL_COLOR"), `${rel} deve usar prop.MORE em vez de prop.NORMAL_COLOR`);
      assert.ok(!source.includes("prop.PRESS_COLOR"), `${rel} deve usar prop.MORE em vez de prop.PRESS_COLOR`);
      if (rel.endsWith("utils/haptics.js")) {
        assert.ok(source.includes("vib.start({ mode })"), "haptics.js deve passar { mode } em vib.start({ mode }) para 1 unico pulso");
      }

      const tempMjs = path.join(tmpDir, `${path.basename(file, ".js")}_${Math.random().toString(16).slice(2)}.mjs`);
      fs.writeFileSync(tempMjs, source, "utf8");
      execFileSync(process.execPath, ["--check", tempMjs], { stdio: "pipe" });
    }
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }

  console.log(`✔ Sintaxe ESM e APIs Zepp OS verificadas em ${files.length} arquivos JS`);
}

function assertBoxInBounds(box, profile, label) {
  assert.ok(box.w >= 40 && box.h >= 16, `${profile.name} ${label}: dimensoes muito pequenas (${box.w}x${box.h})`);
  assert.ok(
    box.x >= 0 && box.y >= 0 && box.x + box.w <= profile.width && box.y + box.h <= profile.height,
    `${profile.name} ${label}: fora da tela (${JSON.stringify(box)})`
  );

  if (profile.isRound) {
    const r = Math.min(profile.width, profile.height) / 2;
    const corners = [
      [box.x, box.y],
      [box.x + box.w, box.y],
      [box.x, box.y + box.h],
      [box.x + box.w, box.y + box.h],
    ];
    for (const [cx, cy] of corners) {
      const dist = Math.hypot(cx - r, cy - r);
      assert.ok(
        dist <= r + 0.01,
        `${profile.name} ${label}: canto (${cx},${cy}) excede raio ${r} (dist=${dist.toFixed(2)})`
      );
    }
  }
}

function assertNoOverlap(boxes, profile, pageName) {
  for (let i = 0; i < boxes.length; i += 1) {
    for (let j = i + 1; j < boxes.length; j += 1) {
      const [nameA, a] = boxes[i];
      const [nameB, b] = boxes[j];
      const overlaps = a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
      assert.ok(!overlaps, `${profile.name} ${pageName}: sobreposicao entre ${nameA} e ${nameB}`);
    }
  }
}

async function testResponsiveLayouts() {
  const layout = await importEsmFile(path.join(zeppDir, "shared", "layout.js"));

  for (const profile of SCREEN_PROFILES) {
    // 1. Home
    const home = layout.computeHomeLayout(profile);
    const homeBoxes = [
      ["connBadge", home.connBadge],
      ...(home.syncClock ? [["syncClock", home.syncClock]] : []),
      ["card", home.card],
      ["confirmBtn", home.confirmBtn],
      ["cancelBtn", home.cancelBtn],
      ["refreshBtn", home.refreshBtn],
      ["actionsBtn", home.actionsBtn],
      ["historyBtn", home.historyBtn],
    ];
    for (const [label, box] of homeBoxes) {
      assertBoxInBounds(box, profile, `home.${label}`);
    }
    assertNoOverlap(homeBoxes, profile, "home");
    assertBoxInBounds(home.decisionBand, profile, "home.decisionBand");
    assertNoOverlap(
      [
        ["connBadge", home.connBadge],
        ...(home.syncClock ? [["syncClock", home.syncClock]] : []),
        ["card", home.card],
        ["decisionBand", home.decisionBand],
        ["refreshBtn", home.refreshBtn],
        ["actionsBtn", home.actionsBtn],
        ["historyBtn", home.historyBtn],
      ],
      profile,
      "home.idle"
    );

    // 2. Actions
    const actions = layout.computeActionsLayout(profile);
    const actionBoxes = [
      ["title", actions.title],
      ["feedbackCard", actions.feedbackCard],
      ["pingBtn", actions.pingBtn],
      ["pauseBtn", actions.pauseBtn],
      ["agyBtn", actions.agyBtn],
      ["aboutBtn", actions.aboutBtn],
      ["backBtn", actions.backBtn],
    ];
    for (const [label, box] of actionBoxes) {
      assertBoxInBounds(box, profile, `actions.${label}`);
    }
    assertNoOverlap(actionBoxes, profile, "actions");

    // 2b. About
    const about = layout.computeAboutLayout(profile);
    const aboutBoxes = [
      ["title", about.title],
      ["card", about.card],
      ["backBtn", about.backBtn],
    ];
    for (const [label, box] of aboutBoxes) {
      assertBoxInBounds(box, profile, `about.${label}`);
    }
    assertNoOverlap(aboutBoxes, profile, "about");
    const aboutInnerBoxes = [
      ["appName", about.appName],
      ["version", about.version],
      ["devLabel", about.devLabel],
      ["devValue", about.devValue],
    ];
    for (const [label, box] of aboutInnerBoxes) {
      assertBoxInBounds(box, profile, `about.${label}`);
    }
    assertNoOverlap(aboutInnerBoxes, profile, "about.inner");

    // 3. History
    const history = layout.computeHistoryLayout(profile);
    assert.ok(history.rows.length >= 3, `${profile.name}: historico deve ter ao menos 3 linhas`);
    const historyBoxes = [
      ["title", history.title],
      ["statusLabel", history.statusLabel],
      ...history.rows.map((r, idx) => [`row${idx}`, r.card]),
      ["refreshBtn", history.refreshBtn],
      ["backBtn", history.backBtn],
    ];
    for (const [label, box] of historyBoxes) {
      assertBoxInBounds(box, profile, `history.${label}`);
    }
    assertNoOverlap(historyBoxes, profile, "history");

    // 4. Secondary Widget (Quick Tile)
    const sw = layout.computeWidgetLayout(profile);
    const swBoxes = [
      ["title", sw.title],
      ["card", sw.card],
      ["openBtn", sw.openBtn],
      ["actionsBtn", sw.actionsBtn],
    ];
    for (const [label, box] of swBoxes) {
      assertBoxInBounds(box, profile, `widget.${label}`);
    }
    assertNoOverlap(swBoxes, profile, "widget");
    const swInner = [
      ["badgeText", sw.badgeText],
      ["subText", sw.subText],
    ];
    for (const [label, box] of swInner) {
      assertBoxInBounds(box, profile, `widget.${label}`);
    }
    assertNoOverlap(swInner, profile, "widget.inner");
  }

  console.log(
    `✔ Prova geometrica (bordas, circulo inscrito e zero sobreposicao) aprovada nos ${SCREEN_PROFILES.length} perfis de tela`
  );
}

async function testProtocolUnitFunctions() {
  const protocol = await importEsmFile(path.join(zeppDir, "shared", "protocol.js"));

  assert.equal(protocol.normalizeServerUrl(" 192.168.1.50:8765/// "), "http://192.168.1.50:8765");
  assert.equal(protocol.normalizeServerUrl("https://bridge.local/"), "https://bridge.local");
  assert.equal(protocol.normalizeServerUrl(""), protocol.DEFAULT_SERVER_URL);

  assert.equal(protocol.isValidServerUrl("http://192.168.0.10:8765"), true);
  assert.equal(protocol.isValidServerUrl("192.168.0.10:8765"), true);
  assert.equal(protocol.isValidServerUrl("http://invalido com espaco"), false);

  assert.equal(protocol.normalizeToken("  meu-token  "), "meu-token");
  assert.equal(protocol.normalizeToken("   "), protocol.DEFAULT_TOKEN);

  assert.equal(protocol.parseTimeoutMs("500"), 2000);
  assert.equal(protocol.parseTimeoutMs("99999"), 30000);
  assert.equal(protocol.parseTimeoutMs("12000"), 12000);
  assert.equal(protocol.parseTimeoutMs("abc"), protocol.DEFAULT_TIMEOUT_MS);

  assert.equal(protocol.parseBooleanSetting("false", true), false);
  assert.equal(protocol.parseBooleanSetting("true", false), true);
  assert.equal(protocol.parseBooleanSetting(null, true), true);

  assert.equal(protocol.truncateWatchText("Texto curto", 20), "Texto curto");
  assert.equal(protocol.truncateWatchText("Mensagem extremamente longa para tela", 15).length, 15);
  assert.ok(protocol.truncateWatchText("Mensagem extremamente longa para tela", 15).endsWith("…"));

  assert.equal(protocol.formatRemainingTime(45), "45s");
  assert.equal(protocol.formatRemainingTime(125), "2m 5s");
  assert.equal(protocol.formatRemainingTime(120), "2m");
  assert.equal(protocol.formatClockTime("invalido"), "--:--");
  assert.match(protocol.formatClockTime("2026-12-25T13:45:00Z"), /^\d{2}:\d{2}$/);

  assert.equal(protocol.shouldNotifyNewApproval(null, { active_approval: { id: "apr_1" } }), true);
  assert.equal(protocol.shouldNotifyNewApproval("apr_1", { active_approval: { id: "apr_1" } }), false);
  assert.equal(protocol.shouldNotifyNewApproval("apr_1", { active_approval: { id: "apr_2" } }), true);
  assert.equal(protocol.shouldNotifyNewApproval("apr_1", { active_approval: null }), false);

  assert.equal(protocol.isHttpsUrl("https://bridge.ts.net:8765"), true);
  assert.equal(protocol.isHttpsUrl("http://192.168.1.100:8765"), false);
  assert.equal(protocol.isWeakToken("dev-token-123"), true);
  assert.equal(protocol.isWeakToken("curto"), true);
  assert.equal(protocol.isWeakToken("super-strong-random-token-123456"), false);

  // Protecao de 2 toques em acoes criticas
  const normalRes = protocol.evaluateCriticalConfirmTap({ id: "a1", critical: false }, null, 1000);
  assert.equal(normalRes.shouldSend, true);

  const critAp = { id: "c1", critical: true };
  const tap1 = protocol.evaluateCriticalConfirmTap(critAp, null, 1000);
  assert.equal(tap1.shouldSend, false);
  assert.equal(tap1.armedState.approvalId, "c1");

  const tap2Valid = protocol.evaluateCriticalConfirmTap(critAp, tap1.armedState, 3500);
  assert.equal(tap2Valid.shouldSend, true);
  assert.equal(tap2Valid.armedState, null);

  const tap2Expired = protocol.evaluateCriticalConfirmTap(critAp, tap1.armedState, 6000);
  assert.equal(tap2Expired.shouldSend, false);

  const tap2Other = protocol.evaluateCriticalConfirmTap({ id: "c2", critical: true }, tap1.armedState, 2000);
  assert.equal(tap2Other.shouldSend, false);
  assert.equal(tap2Other.armedState.approvalId, "c2");

  // Modo Demonstracao (revisao Zepp Store)
  assert.equal(protocol.parseOptionalBooleanSetting(null), null);
  assert.equal(protocol.parseOptionalBooleanSetting("true"), true);
  assert.equal(protocol.parseOptionalBooleanSetting("false"), false);
  assert.equal(
    protocol.shouldUseDemoMode({
      serverUrl: protocol.DEFAULT_SERVER_URL,
      token: protocol.DEFAULT_TOKEN,
      demoMode: null,
    }),
    true
  );
  assert.equal(
    protocol.shouldUseDemoMode({
      serverUrl: "http://100.102.89.19:8765",
      token: "super-strong-random-token-123456",
      demoMode: null,
    }),
    false
  );
  assert.equal(
    protocol.shouldUseDemoMode({
      serverUrl: "http://100.102.89.19:8765",
      token: "super-strong-random-token-123456",
      demoMode: true,
    }),
    true
  );
  const demo = protocol.createDemoBridge("en");
  const s1 = demo.getStatus("en");
  assert.equal(s1.ok, true);
  assert.equal(s1.data.demo_mode, true);
  assert.equal(s1.data.pending_count, 2);
  assert.equal(s1.data.active_approval.critical, false);
  assert.equal(s1.data.active_approval.title, "Approve deploy v1.4?");
  const s1Pt = demo.getStatus("pt");
  assert.equal(s1Pt.data.active_approval.title, "Aprovar deploy v1.4?");
  const c1 = demo.sendCommand(protocol.ACTIONS.CONFIRM, s1.data.active_approval.id, "en");
  assert.equal(c1.ok, true);
  assert.equal(c1.refreshedStatus.pending_count, 1);
  assert.equal(c1.refreshedStatus.active_approval.critical, true);
  const c2 = demo.sendCommand(protocol.ACTIONS.CANCEL, c1.refreshedStatus.active_approval.id, "en");
  assert.equal(c2.ok, true);
  assert.equal(c2.refreshedStatus.pending_count, 0);
  assert.equal(c2.refreshedStatus.active_approval, null);
  assert.ok(demo.getHistory(5, "en").data.items.length >= 3);

  // APP_ID sincronizado + i18n automatico (en padrao global + pt para codigos 15 e 20)
  assert.equal(protocol.APP_ID, 1144205);
  const i18n = await importEsmFile(path.join(zeppDir, "shared", "i18n.js"));
  assert.equal(i18n.resolveLangFromZeppCode(0), "en");
  assert.equal(i18n.resolveLangFromZeppCode(15), "pt");
  assert.equal(i18n.resolveLangFromZeppCode(20), "pt");
  assert.equal(i18n.resolveLangFromLocale("pt-BR"), "pt");
  assert.equal(i18n.resolveLangFromLocale("en-US"), "en");
  assert.equal(i18n.translate("en", "no_pending"), "No pending actions");
  assert.equal(i18n.translate("pt", "no_pending"), "Não há pendências");

  console.log("✔ Testes unitarios de protocol.js e i18n.js (APP_ID 1144205, 2-toques, Modo Demo, EN/PT) aprovados");
}

async function main() {
  validateManifestAndAssets();
  validateJsSyntaxAndApis();
  await testResponsiveLayouts();
  await testProtocolUnitFunctions();
  console.log("\nTodas as validacoes multi-dispositivo do Zepp App passaram com sucesso!");
}

main().catch((err) => {
  console.error("✖ Falha na validacao do Zepp App:", err);
  process.exit(1);
});
