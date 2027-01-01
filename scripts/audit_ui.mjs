#!/usr/bin/env node
// UI audit for Creative Studio (see documentation/id/ARSITEKTUR-DAN-OPERASI.md §8.6).
//
// Usage:
//   node scripts/audit_ui.mjs [--url http://127.0.0.1:8765] [--out output/ui-audit] [--port 9340] [--quick]
//
// Drives the real UI in headless Microsoft Edge over raw CDP (no npm installs):
//   full  : 1920x1080, 960x900, 390x844 -> dark+light x id+en all tabs (72 states)
//   --quick: 1920x1080 dark+id all tabs + 390x844 dark+id all tabs (12 states)
// One PNG per state into --out (old PNGs wiped), checks in --out/audit-report.json.
// Exit 0 only when there are no console errors, no page errors, no failed requests (status >= 400),
// no horizontal overflow, and no harness state failures. Info checks (ellipsis, clipped text,
// terminology, dead buttons) are report-only.

import { writeFileSync, readFileSync, mkdirSync, readdirSync, unlinkSync, rmSync, existsSync } from 'fs';
import path from 'path';
import os from 'os';
import { spawn, execSync } from 'child_process';
import { createServer } from 'net';

const T0 = Date.now();
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const EDGE_CANDIDATES = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
];
const DEFAULTS = { url: 'http://127.0.0.1:8765', out: 'output/ui-audit', port: 9340, portExplicit: false, quick: false };
const VIEWPORTS = [
  { label: '1920x1080', width: 1920, height: 1080 },
  { label: '960x900', width: 960, height: 900 },
  { label: '390x844', width: 390, height: 844 },
];

// ---------- CLI ----------
function usage() {
  return [
    'Usage: node scripts/audit_ui.mjs [options]',
    '  --url <url>     Studio UI base URL (default ' + DEFAULTS.url + ')',
    '  --out <dir>     Screenshot + report directory (default ' + DEFAULTS.out + ')',
    '  --port <n>      Preferred CDP port; default falls back if busy (' + DEFAULTS.port + ')',
    '  --quick         1920 dark ID all tabs + 390 dark ID all tabs only',
    '  -h, --help      Show this help',
  ].join('\n');
}

function parseArgs(argv) {
  const args = { ...DEFAULTS, help: false };
  const need = (i, flag) => {
    if (i >= argv.length) throw new Error('missing value for ' + flag);
    return argv[i];
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--quick') args.quick = true;
    else if (a === '--help' || a === '-h') args.help = true;
    else if (a === '--url') args.url = need(++i, a);
    else if (a.startsWith('--url=')) args.url = a.slice(6);
    else if (a === '--out') args.out = need(++i, a);
    else if (a.startsWith('--out=')) args.out = a.slice(6);
    else if (a === '--port' || a === '--cdp-port') {
      args.port = parseInt(need(++i, a), 10);
      args.portExplicit = true;
    } else if (a.startsWith('--port=')) {
      args.port = parseInt(a.slice(7), 10);
      args.portExplicit = true;
    } else if (a.startsWith('--cdp-port=')) {
      args.port = parseInt(a.slice(11), 10);
      args.portExplicit = true;
    }
    else throw new Error('unknown option: ' + a);
  }
  if (!/^https?:\/\//i.test(args.url)) throw new Error('--url must start with http:// or https://');
  if (!Number.isInteger(args.port) || args.port < 1 || args.port > 65535) throw new Error('--port must be 1-65535');
  return args;
}

let args;
try {
  args = parseArgs(process.argv.slice(2));
} catch (e) {
  console.error('audit_ui: ' + e.message + '\n' + usage());
  process.exit(2);
}
if (args.help) {
  console.log(usage());
  process.exit(0);
}

const OUT_DIR = path.resolve(process.cwd(), args.out);
const OUT_DISPLAY = path.relative(process.cwd(), OUT_DIR).replace(/\\/g, '/') || '.';
const REPORT_PATH = path.join(OUT_DIR, 'audit-report.json');
const EDGE = EDGE_CANDIDATES.find((p) => existsSync(p));
// pid alone can be reused across runs; add a timestamp so two audits never share a profile dir
const PROFILE_DIR = path.join(os.tmpdir(), 'opencode', 'edge-audit-ui-' + process.pid + '-' + Date.now());

// ---------- report ----------
const report = {
  tool: 'scripts/audit_ui.mjs',
  startedAt: new Date().toISOString(),
  url: args.url,
  out: OUT_DIR,
  mode: args.quick ? 'quick' : 'full',
  cdpPort: args.port,
  browser: EDGE || null,
  screenshotMode: 'viewport screenshot per state (app shell scrolls inside main; one PNG per state)',
  fatal: null,
  tabs: null,
  matrix: [],
  screenshots: [],
  states: [],
  events: { consoleErrors: [], pageErrors: [], failedRequests: [] },
  errors: [],
  summary: null,
  limitations: [
    'Screenshots capture the viewport; the app shell scrolls inside <main>, so content below the fold is not in the PNG.',
    'Dead-button heuristic checks @click / x-on:click / onclick attributes and form submit handlers; a button wired only programmatically would be listed false-positive.',
    'Terminology scan reads visible body.innerText only; open modals/help overlays and other dynamic job states are not exercised.',
    'The harness drives tab/theme/lang on the live server with whatever data exists at run time; it starts no jobs and does not touch server data.',
  ],
};

function writeReport() {
  try {
    report.durationSec = Math.round((Date.now() - T0) / 100) / 10;
    writeFileSync(REPORT_PATH, JSON.stringify(report, null, 2));
  } catch (e) {
    console.error('audit_ui: cannot write report: ' + e.message);
  }
}

// ---------- output dir ----------
const LOCK_PATH = path.join(OUT_DIR, '.audit.lock');
let auditLockHeld = false;

function auditPidIsAlive(pid) {
  if (!Number.isInteger(pid) || pid < 1) return false;
  try {
    process.kill(pid, 0);
    return true;
  } catch (e) {
    return e && e.code === 'EPERM';
  }
}

function acquireAuditLock() {
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      writeFileSync(LOCK_PATH, JSON.stringify({ pid: process.pid, startedAt: report.startedAt }), { flag: 'wx' });
      auditLockHeld = true;
      return;
    } catch (e) {
      if (!e || e.code !== 'EEXIST') throw e;
      let owner = null;
      try { owner = JSON.parse(readFileSync(LOCK_PATH, 'utf8')); } catch {}
      if (owner && auditPidIsAlive(Number(owner.pid))) {
        throw new Error('another UI audit is already running (pid ' + owner.pid + ')');
      }
      try { unlinkSync(LOCK_PATH); } catch {}
    }
  }
  throw new Error('could not acquire audit output lock');
}

function releaseAuditLock() {
  if (!auditLockHeld) return;
  try { unlinkSync(LOCK_PATH); } catch {}
  auditLockHeld = false;
}

async function portIsAvailable(port) {
  return await new Promise((resolve) => {
    const server = createServer();
    server.once('error', () => resolve(false));
    server.listen(port, '127.0.0.1', () => server.close(() => resolve(true)));
  });
}

async function allocatePort() {
  return await new Promise((resolve, reject) => {
    const server = createServer();
    server.once('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const address = server.address();
      server.close((err) => err ? reject(err) : resolve(address.port));
    });
  });
}

try {
  mkdirSync(OUT_DIR, { recursive: true });
  acquireAuditLock();
  process.once('exit', releaseAuditLock);
} catch (e) {
  console.error('audit_ui: cannot acquire output lock in ' + OUT_DIR + ': ' + e.message);
  process.exit(1);
}

try {
  if (!(await portIsAvailable(args.port))) {
    if (args.portExplicit) throw new Error('CDP port ' + args.port + ' is already in use');
    const preferred = args.port;
    args.port = await allocatePort();
    report.cdpPort = args.port;
    console.error('audit_ui: preferred CDP port ' + preferred + ' is busy; using ' + args.port);
  }
} catch (e) {
  console.error('audit_ui: cannot use CDP port: ' + e.message);
  process.exit(1);
}

try {
  for (const f of readdirSync(OUT_DIR)) {
    if (/\.png$/i.test(f)) {
      try { unlinkSync(path.join(OUT_DIR, f)); } catch {}
    }
  }
} catch (e) {
  console.error('audit_ui: cannot clear screenshots in ' + OUT_DIR + ': ' + e.message);
  process.exit(1);
}

// ---------- server precheck ----------
try {
  const r = await fetch(args.url, { signal: AbortSignal.timeout(5000), redirect: 'follow' });
  if (!r.ok) throw new Error('HTTP ' + r.status);
  await r.text();
} catch (e) {
  report.fatal = 'studio server unreachable at ' + args.url + ': ' + e.message;
  writeReport();
  console.error('audit_ui: ' + report.fatal);
  console.error('audit_ui: start the studio server first (e.g. python core/studio_ui.py) and rerun.');
  process.exit(1);
}

if (!EDGE) {
  report.fatal = 'Microsoft Edge not found at ' + EDGE_CANDIDATES.join(' or ');
  writeReport();
  console.error('audit_ui: ' + report.fatal);
  process.exit(1);
}

// ---------- Edge process ----------
try { rmSync(PROFILE_DIR, { recursive: true, force: true }); } catch {}

const edge = spawn(EDGE, [
  '--headless=new',
  '--disable-gpu',
  '--remote-debugging-port=' + args.port,
  '--user-data-dir=' + PROFILE_DIR,
  '--no-first-run',
  '--no-default-browser-check',
  '--disable-extensions',
  '--disable-background-networking',
  '--window-size=1920,1080',
  'about:blank',
], { stdio: 'ignore', windowsHide: true });

function killEdge() {
  try { execSync('taskkill /pid ' + edge.pid + ' /t /f', { stdio: 'ignore' }); } catch {}
  try { edge.kill(); } catch {}
}

let wsUrl = null;
for (let i = 0; i < 80 && !wsUrl; i++) {
  try {
    const list = await (await fetch('http://127.0.0.1:' + args.port + '/json')).json();
    const target = list.find((t) => t.type === 'page');
    if (target && target.webSocketDebuggerUrl) wsUrl = target.webSocketDebuggerUrl;
  } catch {}
  if (!wsUrl) await sleep(350);
}
if (!wsUrl) {
  report.fatal = 'Edge DevTools endpoint not reachable on port ' + args.port;
  writeReport();
  console.error('audit_ui: ' + report.fatal);
  killEdge();
  process.exit(1);
}

// ---------- CDP ----------
let ws = null;
let seq = 0;
const pending = new Map();
let currentState = 'load';
const allConsoleErrors = report.events.consoleErrors;
const allPageErrors = report.events.pageErrors;
const allFailedRequests = report.events.failedRequests;
const requestMeta = new Map();

const trunc = (s, n) => {
  s = String(s == null ? '' : s);
  return s.length > n ? s.slice(0, n) + '…' : s;
};
const isFavicon = (url) => /\/favicon\.ico(\?|#|$)/i.test(String(url || ''));

const argText = (a) => {
  if (!a) return '';
  if (a.type === 'string') return a.value != null ? String(a.value) : '';
  if (a.value !== undefined) return String(a.value);
  if (a.unserializableValue) return String(a.unserializableValue);
  return a.description || a.className || a.type || '';
};

function onCdpMessage(ev) {
  let m;
  try { m = JSON.parse(typeof ev.data === 'string' ? ev.data : String(ev.data)); } catch { return; }
  if (m.id && pending.has(m.id)) {
    const p = pending.get(m.id);
    clearTimeout(p.timer);
    pending.delete(m.id);
    if (m.error) p.rej(new Error(m.error.message || 'CDP error')); else p.res(m.result);
    return;
  }
  if (m.method === 'Runtime.consoleAPICalled') {
    if (m.params.type === 'error' || m.params.type === 'assert') {
      const text = trunc((m.params.args || []).map(argText).join(' '), 500);
      allConsoleErrors.push({ state: currentState, text });
    }
  } else if (m.method === 'Runtime.exceptionThrown') {
    const d = m.params.exceptionDetails || {};
    const text = trunc((d.exception && d.exception.description) || d.text || 'unknown exception', 800);
    allPageErrors.push({ state: currentState, text });
  } else if (m.method === 'Log.entryAdded') {
    const e = m.params.entry || {};
    // network failures are tracked via Network.*; javascript errors via Runtime.exceptionThrown/consoleAPICalled
    if (e.level === 'error' && e.source !== 'network' && e.source !== 'javascript' && !/runtime\.lastError/.test(e.text || '')) {
      allConsoleErrors.push({ state: currentState, text: trunc('[' + (e.source || 'log') + '] ' + (e.text || ''), 500) });
    }
  } else if (m.method === 'Network.requestWillBeSent') {
    requestMeta.set(m.params.requestId, { url: m.params.request && m.params.request.url, method: m.params.request && m.params.request.method });
  } else if (m.method === 'Network.responseReceived') {
    const r = m.params.response || {};
    if (typeof r.status === 'number' && r.status >= 400 && !isFavicon(r.url)) {
      const meta = requestMeta.get(m.params.requestId) || {};
      allFailedRequests.push({ state: currentState, status: r.status, method: meta.method || '', url: r.url, type: m.params.type || '' });
    }
  } else if (m.method === 'Network.loadingFailed') {
    const p = m.params;
    if (p.canceled) return;
    const meta = requestMeta.get(p.requestId) || {};
    const err = String(p.errorText || '');
    if (/ERR_ABORTED/.test(err)) return;
    if (isFavicon(meta.url)) return;
    if (p.blockedReason === 'inspector') return; // DevTools-initiated block, not a page failure
    allFailedRequests.push({ state: currentState, status: 0, method: meta.method || '', url: meta.url || '', type: p.type || '', error: err || p.blockedReason || 'loadingFailed' });
  }
}

// Re-resolve the page target from /json; the target id changes when Edge recreates it.
async function fetchPageTarget() {
  try {
    const list = await (await fetch('http://127.0.0.1:' + args.port + '/json', { signal: AbortSignal.timeout(5000) })).json();
    const target = Array.isArray(list) && list.find((t) => t.type === 'page' && t.webSocketDebuggerUrl);
    return target || null;
  } catch { return null; }
}

// If the page target is gone (renderer crash), create a fresh one through the
// browser-level DevTools endpoint (/json/version -> Target.createTarget).
async function createPageTarget() {
  let ver;
  try {
    ver = await (await fetch('http://127.0.0.1:' + args.port + '/json/version', { signal: AbortSignal.timeout(5000) })).json();
  } catch { return false; }
  if (!ver || !ver.webSocketDebuggerUrl) return false;
  return await new Promise((res) => {
    let sock;
    try { sock = new WebSocket(ver.webSocketDebuggerUrl); } catch { res(false); return; }
    const done = (v) => { clearTimeout(t); try { sock.close(); } catch {} res(v); };
    const t = setTimeout(() => done(false), 10000);
    sock.addEventListener('message', (ev) => {
      let m; try { m = JSON.parse(String(ev.data)); } catch { return; }
      if (m.id === 1) done(!!(m.result && m.result.targetId));
    });
    sock.addEventListener('error', () => done(false), { once: true });
    sock.addEventListener('open', () => {
      try { sock.send(JSON.stringify({ id: 1, method: 'Target.createTarget', params: { url: 'about:blank' } })); }
      catch { done(false); }
    }, { once: true });
  });
}

async function connect(maxAttempts = 3) {
  let lastErr = null;
  for (let attempt = 0; attempt < maxAttempts; attempt++) {
    if (attempt > 0) {
      // previous attempt failed: re-resolve the page target, recreate it if gone
      let target = await fetchPageTarget();
      if (!target) { await createPageTarget(); target = await fetchPageTarget(); }
      if (target && target.webSocketDebuggerUrl) wsUrl = target.webSocketDebuggerUrl;
      await sleep(350 * attempt);
    }
    try {
      const sock = new WebSocket(wsUrl);
      await new Promise((res, rej) => {
        const t = setTimeout(() => rej(new Error('websocket open timeout')), 10000);
        sock.addEventListener('open', () => { clearTimeout(t); res(); }, { once: true });
        sock.addEventListener('error', () => { clearTimeout(t); rej(new Error('websocket error')); }, { once: true });
      });
      sock.addEventListener('message', onCdpMessage);
      sock.addEventListener('close', () => {
        for (const [, p] of pending) { clearTimeout(p.timer); p.rej(new Error('ws-closed')); }
        pending.clear();
      });
      ws = sock;
      for (const d of ['Page.enable', 'Runtime.enable', 'Log.enable', 'Network.enable']) {
        try { await sendRaw(d, {}); } catch {}
      }
      return;
    } catch (e) { lastErr = e; }
  }
  throw lastErr || new Error('websocket error');
}

function sendRaw(method, params = {}, timeoutMs = 20000) {
  return new Promise((res, rej) => {
    if (!ws || ws.readyState !== 1) { rej(new Error('ws-not-open')); return; }
    const id = ++seq;
    const timer = setTimeout(() => {
      if (pending.has(id)) { pending.delete(id); rej(new Error('cdp-timeout ' + method)); }
    }, timeoutMs);
    pending.set(id, { res, rej, timer });
    try { ws.send(JSON.stringify({ id, method, params })); }
    catch (e) { clearTimeout(timer); pending.delete(id); rej(e); }
  });
}

async function send(method, params = {}, timeoutMs = 20000) {
  try {
    return await sendRaw(method, params, timeoutMs);
  } catch (e) {
    if (/ws-closed|ws-not-open/.test(e.message)) {
      await connect(3);
      return await sendRaw(method, params, timeoutMs);
    }
    throw e;
  }
}

async function evalJs(expression, timeoutMs = 20000) {
  const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }, timeoutMs);
  if (r.exceptionDetails) {
    const d = r.exceptionDetails;
    throw new Error('page eval threw: ' + trunc((d.exception && d.exception.description) || d.text || 'unknown', 300));
  }
  return r.result ? r.result.value : undefined;
}

// ---------- in-page expressions ----------
const APP_STATE_EXPR = String.raw`(() => {
  const d = (document.body._x_dataStack && document.body._x_dataStack[0]) || (() => {
    const e = document.querySelector('[x-data]');
    return e && e._x_dataStack && e._x_dataStack[0];
  })();
  if (!d) return JSON.stringify({ ok: false });
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem('cs-settings') || '{}') || {}; } catch (e) {}
  const sections = Array.from(document.querySelectorAll('main > section'));
  const visibleSection = sections.findIndex(s => getComputedStyle(s).display !== 'none');
  const tabs = Array.from(d.tabs || []).map(t => ({ id: t.id, label: d.tr(t.labelKey), nav: d.tr(t.navKey) }));
  const rail = Array.from(document.querySelectorAll('nav.rail [data-nav-tab]'));
  const bottom = Array.from(document.querySelectorAll('nav.bottomnav [data-nav-tab]'));
  const railActive = rail.findIndex(b => b.getAttribute('aria-current') === 'page');
  const bottomActive = bottom.findIndex(b => b.getAttribute('aria-current') === 'page');
  return JSON.stringify({
    ok: true,
    tab: d.tab, theme: d.theme, lang: d.lang, serverStatus: d.serverStatus, initDone: !!d._initDone,
    htmlLang: document.documentElement.lang,
    htmlLight: document.documentElement.classList.contains('light'),
    visibleSection, tabs, railActive, bottomActive,
    focusedId: document.activeElement?.id || '',
    saved: { theme: saved.theme, lang: saved.lang, tab: saved.tab, resolution: saved.resolution, fastMode: saved.fastMode },
    innerWidth: window.innerWidth, innerHeight: window.innerHeight,
    docReady: document.readyState,
    testImageCount: Array.isArray(d.testImages) ? d.testImages.length : -1
  });
})()`;

const CHECKS_EXPR = String.raw`(() => {
  const iw = window.innerWidth;
  const doc = document.scrollingElement || document.documentElement;
  const visible = (el) => {
    if (!el) return false;
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return false;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || cs.visibility === 'collapse') return false;
    return true;
  };
  const selectorOf = (el) => {
    let s = el.tagName.toLowerCase();
    if (el.id) s += '#' + el.id;
    const cls = (el.getAttribute('class') || '').trim().split(/\s+/).filter(Boolean).slice(0, 2);
    if (cls.length) s += '.' + cls.join('.');
    return s.slice(0, 80);
  };
  const snippet = (el, n) => String(el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, n || 60);
  const all = Array.from(document.querySelectorAll('body *'));

  // ---- horizontal overflow ----
  const docSW = doc.scrollWidth;
  const bodySW = document.body.scrollWidth;
  const main = document.querySelector('main');
  const mainInfo = main ? { clientWidth: main.clientWidth, scrollWidth: main.scrollWidth, overflowX: getComputedStyle(main).overflowX } : null;
  const isHorizontalClip = (a) => {
    const ox = getComputedStyle(a).overflowX;
    if (ox === 'hidden' || ox === 'clip') return true;
    if (ox === 'auto' || ox === 'scroll') {
      const cls = a.getAttribute('class') || '';
      if (cls.indexOf('overflow-x-auto') >= 0 || cls.indexOf('overflow-x-scroll') >= 0 || cls.indexOf('overflow-auto') >= 0) return true;
    }
    return false;
  };
  const offenders = [];
  for (const el of all) {
    if (!visible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.right <= iw + 1) continue;
    let clipped = false;
    for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
      if (isHorizontalClip(a)) { clipped = true; break; }
    }
    if (clipped) continue;
    offenders.push({ selector: selectorOf(el), right: Math.round(r.right), text: snippet(el, 40) });
  }
  offenders.sort((a, b) => b.right - a.right);
  const overflow = {
    detected: docSW > iw + 1,
    innerWidth: iw,
    docScrollWidth: docSW,
    bodyScrollWidth: bodySW,
    main: mainInfo,
    offenderCount: offenders.length,
    offenders: offenders.slice(0, 10)
  };

  // ---- ellipsis (info) ----
  const ellipsis = [];
  for (const el of all) {
    if (!visible(el)) continue;
    const cs = getComputedStyle(el);
    if (cs.textOverflow !== 'ellipsis') continue;
    const t = snippet(el, 60);
    if (!t) continue;
    if (el.scrollWidth > el.clientWidth + 1) {
      ellipsis.push({ selector: selectorOf(el), text: t, clientWidth: el.clientWidth, scrollWidth: el.scrollWidth });
    }
  }

  // ---- clipped text on overflow-hidden elements with own text (info) ----
  const clipped = [];
  for (const el of all) {
    if (!visible(el)) continue;
    const cs = getComputedStyle(el);
    if (cs.overflowX !== 'hidden' && cs.overflowX !== 'clip') continue;
    if (el.scrollWidth <= el.clientWidth + 2) continue;
    const ownText = Array.from(el.childNodes).some(n => n.nodeType === 3 && n.textContent.trim().length > 0);
    if (!ownText) continue;
    clipped.push({ selector: selectorOf(el), text: snippet(el, 60), clientWidth: el.clientWidth, scrollWidth: el.scrollWidth });
  }

  // ---- forbidden raw terminology on visible text (info) ----
  const visibleText = String(document.body.innerText || '').replace(/\s+/g, ' ');
  const TERMS = [
    { name: '²', re: /²/g },
    { name: 'dtk', re: /\bdtk\b/gi },
    { name: 'step/s', re: /steps?\/s/gi },
    { name: 'Antre ke-N', re: /Antre ke-\d+/gi },
    { name: 'Riwayat versi', re: /Riwayat versi/gi },
    { name: 'Ekstrak frame', re: /Ekstrak frame/gi },
    { name: 'Self-test', re: /Self-test/gi },
    { name: 'Eksposur', re: /Eksposur/gi },
    { name: 'Highlight', re: /\bHighlight\b/g }
    // "Speed ramp" sengaja tidak di-flag: §8 baris 186 menyetujui EN "Speed ramp";
    // label ID adalah "Ubah kecepatan bertahap" (bukan jargon mentah).
  ];
  const termMatches = [];
  for (const t of TERMS) {
    let m;
    let guard = 0;
    while ((m = t.re.exec(visibleText)) && guard < 30) {
      guard++;
      const at = m.index;
      termMatches.push({
        term: t.name,
        match: m[0],
        context: visibleText.slice(Math.max(0, at - 28), at + m[0].length + 28).trim()
      });
    }
  }

  // ---- dead buttons heuristic (info) ----
  const hasClickAttr = (el) => Array.from(el.attributes).some(a => a.name === 'onclick' || /^(x-on:|@)click(\b|[.:])/.test(a.name));
  const deadButtons = [];
  for (const b of Array.from(document.querySelectorAll('button'))) {
    if (!visible(b)) continue;
    if (b.disabled || b.getAttribute('aria-disabled') === 'true') continue;
    if (hasClickAttr(b) || typeof b.onclick === 'function') continue;
    const f = b.form;
    if (f && (b.type || 'submit') === 'submit') {
      const formHandled = Array.from(f.attributes).some(a => a.name === 'onsubmit' || /^(x-on:|@)submit(\b|[.:])/.test(a.name));
      if (formHandled || f.hasAttribute('action') || typeof f.onsubmit === 'function') continue;
    }
    deadButtons.push({ selector: selectorOf(b), text: snippet(b, 60) });
  }

  return JSON.stringify({
    overflow,
    ellipsis: { count: ellipsis.length, items: ellipsis.slice(0, 10) },
    clippedText: { count: clipped.length, items: clipped.slice(0, 10) },
    terminology: { count: termMatches.length, matches: termMatches.slice(0, 30) },
    deadButtons: { count: deadButtons.length, items: deadButtons.slice(0, 20) }
  });
})()`;

// ---------- page helpers ----------
async function readAppState() {
  const raw = await evalJs(APP_STATE_EXPR, 15000);
  return raw ? JSON.parse(raw) : { ok: false };
}

async function waitAppReady(timeoutMs) {
  const start = Date.now();
  let last = null;
  while (Date.now() - start < timeoutMs) {
    try {
      last = await readAppState();
      if (last.ok && last.initDone && last.docReady === 'complete' && last.serverStatus === 'online') {
        await sleep(700); // let init()'s Promise.all loaders settle
        try { return await readAppState(); } catch { return last; } // a failed confirmation read must not lose the ready state
      }
    } catch {}
    await sleep(150);
  }
  throw new Error('app not ready after ' + timeoutMs + 'ms (last=' + JSON.stringify(last) + ')');
}

async function clickTopbarButton(kind) {
  const pick = kind === 'theme'
    ? 'btns.find(x => /toggleTheme/.test(attrs(x))) || btns[btns.length - 1]'
    : 'btns.find(x => /setLang/.test(attrs(x))) || btns[0]';
  const expr = `(() => {
    const btns = Array.from(document.querySelectorAll('header.topbar button'));
    const attrs = (b) => (b.getAttribute('@click') || '') + (b.getAttribute('x-on:click') || '');
    const b = ${pick};
    if (!b) return false;
    b.click();
    return true;
  })()`;
  return await evalJs(expr);
}

async function ensureTheme(target) {
  let st = await readAppState();
  for (let i = 0; i < 6 && st.theme !== target; i++) {
    const ok = await clickTopbarButton('theme');
    if (!ok) throw new Error('theme toggle button not found');
    await sleep(160);
    st = await readAppState();
  }
  if (st.theme !== target) throw new Error('could not set theme to ' + target + ' (current ' + st.theme + ')');
  await send('Emulation.setEmulatedMedia', { media: 'screen', features: [{ name: 'prefers-color-scheme', value: target }] });
  await sleep(120);
  return st;
}

async function ensureLang(target) {
  let st = await readAppState();
  for (let i = 0; i < 3 && st.lang !== target; i++) {
    const ok = await clickTopbarButton('lang');
    if (!ok) throw new Error('language toggle button not found');
    await sleep(220);
    st = await readAppState();
  }
  if (st.lang !== target) throw new Error('could not set language to ' + target + ' (current ' + st.lang + ')');
  return st;
}

async function ensureTab(tabId) {
  const res = await evalJs(String.raw`(() => {
    const d = (document.body._x_dataStack && document.body._x_dataStack[0]) || (() => {
      const e = document.querySelector('[x-data]');
      return e && e._x_dataStack && e._x_dataStack[0];
    })();
    if (!d) return JSON.stringify({ ok: false, reason: 'no alpine data' });
    const want = ${JSON.stringify(tabId)};
    const idx = (d.tabs || []).findIndex(t => t.id === want);
    if (idx < 0) return JSON.stringify({ ok: false, reason: 'unknown tab id', tab: d.tab });
    const selectors = ['nav.rail [data-nav-tab]', 'nav.bottomnav [data-nav-tab]'];
    let btn = null;
    for (const sel of selectors) {
      const el = Array.from(document.querySelectorAll(sel)).find(b => b.dataset.navTab === want);
      if (!el) continue;
      const r = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      if (r.width > 0 && r.height > 0 && cs.display !== 'none' && cs.visibility !== 'hidden') { btn = el; break; }
    }
    if (!btn) return JSON.stringify({ ok: false, reason: 'tab button not visible at this viewport', tab: d.tab, idx });
    btn.click();
    return JSON.stringify({ ok: true, before: d.tab, idx });
  })()`, 15000);
  const r = res ? JSON.parse(res) : { ok: false, reason: 'empty result' };
  if (!r.ok) throw new Error('tab switch to ' + tabId + ' failed: ' + r.reason);
  for (let i = 0; i < 30; i++) {
    const st = await readAppState();
    if (st.tab === tabId) return st;
    await sleep(60);
  }
  throw new Error('tab did not become ' + tabId + ' after click');
}

async function waitAssets() {
  await evalJs(String.raw`(async () => {
    try { if (document.fonts && document.fonts.ready) await Promise.race([document.fonts.ready, new Promise(r => setTimeout(r, 1500))]); } catch (e) {}
    const imgs = Array.from(document.images).filter(i => {
      const r = i.getBoundingClientRect();
      return r.width > 0 && r.height > 0 && !i.complete;
    });
    if (imgs.length) {
      await Promise.race([
        Promise.all(imgs.map(i => new Promise(res => {
          i.addEventListener('load', res, { once: true });
          i.addEventListener('error', res, { once: true });
        }))),
        new Promise(r => setTimeout(r, 3000))
      ]);
    }
    return 1;
  })()`, 10000).catch(() => {});
}

function pngDims(buf) {
  if (buf.length > 24 && buf.toString('ascii', 1, 4) === 'PNG') {
    return { width: buf.readUInt32BE(16), height: buf.readUInt32BE(20) };
  }
  return null;
}

async function capturePng(timeoutMs = 60000) {
  let lastErr = null;
  for (let attempt = 1; attempt <= 4; attempt++) {
    try {
      // headless Edge occasionally answers "Unable to capture screenshot" while the compositor is busy
      const shot = await send('Page.captureScreenshot', { format: 'png', fromSurface: true, captureBeyondViewport: false }, timeoutMs);
      if (shot && shot.data) return { buf: Buffer.from(shot.data, 'base64'), attempts: attempt };
      lastErr = new Error('empty screenshot data');
    } catch (e) {
      lastErr = e;
    }
    await sleep(250 * attempt);
    try { await send('Page.bringToFront', {}, 5000); } catch {}
    await evalJs('new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(1))))', 5000).catch(() => {});
  }
  throw lastErr || new Error('screenshot failed');
}

// ---------- connect + navigate ----------
try {
  await connect();
  await send('Emulation.setDeviceMetricsOverride', { width: VIEWPORTS[0].width, height: VIEWPORTS[0].height, deviceScaleFactor: 1, mobile: false });
} catch (e) {
  report.fatal = 'CDP connection failed: ' + (e && e.message);
  writeReport();
  console.error('audit_ui: ' + report.fatal);
  killEdge();
  process.exit(1);
}
let initial;
try {
  await send('Page.navigate', { url: args.url }, 30000);
  initial = await waitAppReady(30000);
} catch (e) {
  report.fatal = 'could not load UI: ' + (e && e.message);
  writeReport();
  console.error('audit_ui: ' + report.fatal);
  killEdge();
  process.exit(1);
}

report.tabs = initial.tabs;
const tabIds = (initial.tabs || []).map((t) => t.id);
if (!tabIds.length) {
  report.fatal = 'no tabs found in alpine data';
  writeReport();
  console.error('audit_ui: ' + report.fatal);
  killEdge();
  process.exit(1);
}
if (tabIds.length !== 6) console.error('audit_ui: WARN expected 6 tabs, found ' + tabIds.length + ': ' + tabIds.join(','));

// ---------- matrix ----------
function stateName(combo) {
  return combo.viewport.label + '-' + combo.theme + '-' + combo.lang + '-' + combo.tab;
}

function buildCombos() {
  const out = [];
  const add = (vp, theme, lang) => {
    for (const tab of tabIds) {
      out.push({ viewport: vp, theme, lang, tab, tabIndex: tabIds.indexOf(tab) });
    }
  };
  if (args.quick) {
    add(VIEWPORTS[0], 'dark', 'id');
    add(VIEWPORTS[2], 'dark', 'id');
  } else {
    for (const vp of VIEWPORTS) {
      for (const theme of ['dark', 'light']) {
        for (const lang of ['id', 'en']) add(vp, theme, lang);
      }
    }
  }
  return out;
}

const combos = buildCombos();
report.matrix = combos.map((c) => ({
  name: stateName(c),
  viewport: c.viewport.label,
  width: c.viewport.width,
  height: c.viewport.height,
  theme: c.theme,
  lang: c.lang,
  tab: c.tab,
  file: stateName(c) + '.png',
}));

console.log('audit_ui: ' + report.mode + ' matrix, ' + combos.length + ' states @ ' + args.url + ' -> ' + OUT_DISPLAY);

// ---------- main loop ----------
const warnings = [];
let currentViewport = VIEWPORTS[0].label;
let metricsDirty = false;

const WS_CLASS = /websocket error|websocket open timeout|ws-closed|ws-not-open|cdp-timeout/i;

// Apply one audit state to the live page. Throws on CDP/page failure;
// the caller decides whether to recover (reconnect/reload) and retry.
async function applyState(combo, rec) {
  if (metricsDirty || currentViewport !== combo.viewport.label) {
    await send('Emulation.setDeviceMetricsOverride', {
      width: combo.viewport.width, height: combo.viewport.height, deviceScaleFactor: 1, mobile: false,
    });
    currentViewport = combo.viewport.label;
    metricsDirty = false;
    await sleep(320);
  }
  // if the page died (renderer crash / target recreated), reload and wait until ready
  let st0 = null;
  try { st0 = await readAppState(); } catch {}
  if (!st0 || !st0.ok || st0.docReady !== 'complete' || !st0.initDone) {
    await send('Page.navigate', { url: args.url }, 30000);
    await waitAppReady(30000);
    warnings.push(rec.name + ': reloaded page (app was not ready)');
  }
  await ensureTheme(combo.theme);
  await ensureLang(combo.lang);
  await ensureTab(combo.tab);
  await evalJs(String.raw`(() => {
    const m = document.querySelector('main');
    if (m) { m.scrollTop = 0; m.scrollLeft = 0; }
    if (document.scrollingElement) document.scrollingElement.scrollTop = 0;
    return 1;
  })()`);
  await waitAssets();
  await sleep(380);

  // verify the requested state is actually active and persisted in cs-settings
  const st = await readAppState();
  const mismatch = [];
  if (st.tab !== combo.tab) mismatch.push('tab');
  if (st.visibleSection !== combo.tabIndex) mismatch.push('visibleSection');
  if (st.railActive !== combo.tabIndex || st.bottomActive !== combo.tabIndex) mismatch.push('navCurrent');
  if (st.focusedId !== 'screen-title-' + combo.tab) mismatch.push('screenFocus');
  if (st.theme !== combo.theme) mismatch.push('theme');
  if (st.lang !== combo.lang) mismatch.push('lang');
  if (st.htmlLang !== combo.lang) mismatch.push('htmlLang');
  if (st.htmlLight !== (combo.theme === 'light')) mismatch.push('htmlLight');
  if (st.saved.theme !== combo.theme) mismatch.push('saved.theme');
  if (st.saved.lang !== combo.lang) mismatch.push('saved.lang');
  if (st.saved.tab !== combo.tab) mismatch.push('saved.tab');
  if (st.innerWidth !== combo.viewport.width) mismatch.push('innerWidth');
  if (st.innerHeight !== combo.viewport.height) mismatch.push('innerHeight');
  rec.applied = {
    ok: mismatch.length === 0,
    mismatch,
    theme: st.theme, lang: st.lang, tab: st.tab,
    htmlLang: st.htmlLang, htmlLight: st.htmlLight, visibleSection: st.visibleSection,
    innerWidth: st.innerWidth, innerHeight: st.innerHeight,
    persisted: st.saved,
  };
  if (mismatch.length) {
    const msg = rec.name + ': state mismatch [' + mismatch.join(',') + ']';
    warnings.push(msg);
    console.error('audit_ui: WARN ' + msg + ' ' + JSON.stringify({ tab: st.tab, theme: st.theme, lang: st.lang, saved: st.saved, section: st.visibleSection, w: st.innerWidth, h: st.innerHeight }));
  }

  const checksRaw = await evalJs(CHECKS_EXPR, 30000);
  rec.checks = JSON.parse(checksRaw);

  const shot = await capturePng(60000);
  const buf = shot.buf;
  writeFileSync(path.join(OUT_DIR, rec.file), buf);
  const dims = pngDims(buf);
  rec.shot = { file: rec.file, bytes: buf.length, width: dims ? dims.width : null, height: dims ? dims.height : null };
  if (shot.attempts > 1) warnings.push(rec.name + ': screenshot needed ' + shot.attempts + ' attempts');
  if (!dims || dims.width !== combo.viewport.width || dims.height !== combo.viewport.height) {
    rec.shot.dimensionMismatch = true;
    const msg = rec.name + ': screenshot dimensions ' + (dims ? dims.width + 'x' + dims.height : '?') + ' != ' + combo.viewport.width + 'x' + combo.viewport.height;
    warnings.push(msg);
    console.error('audit_ui: WARN ' + msg);
  }
  report.screenshots.push(rec.file);
}

const deadline = T0 + 120000 + combos.length * 15000;
const watchdog = setInterval(() => {
  if (Date.now() > deadline) {
    report.fatal = 'deadline exceeded after ' + Math.round((Date.now() - T0) / 1000) + 's';
    writeReport();
    console.error('audit_ui: ' + report.fatal);
    try { clearInterval(watchdog); } catch {}
    killEdge();
    process.exit(1);
  }
}, 2000);

for (let i = 0; i < combos.length; i++) {
  const combo = combos[i];
  const name = stateName(combo);
  const rec = {
    name,
    file: name + '.png',
    viewport: { label: combo.viewport.label, width: combo.viewport.width, height: combo.viewport.height },
    theme: combo.theme,
    lang: combo.lang,
    tab: combo.tab,
    applied: null,
    checks: null,
    shot: null,
    error: null,
  };
  currentState = name;
  let err = null;
  try {
    await applyState(combo, rec);
  } catch (e) {
    err = (e && e.message) || String(e);
    if (WS_CLASS.test(err)) {
      // CDP connection or page died mid-run: reconnect (re-resolving / recreating the
      // target), mark emulation dirty, and retry this state once.
      console.error('audit_ui: [' + (i + 1) + '/' + combos.length + '] ' + name + ' lost CDP (' + err + '); recovering and retrying');
      try { await connect(4); } catch {}
      metricsDirty = true;
      rec.applied = null; rec.checks = null; rec.shot = null;
      report.screenshots = report.screenshots.filter((f) => f !== rec.file);
      try {
        await applyState(combo, rec);
        err = null;
        warnings.push(name + ': recovered after CDP loss');
      } catch (e2) {
        err = (e2 && e2.message) || String(e2);
      }
    }
  }
  rec.error = err;
  if (err) {
    report.errors.push({ state: name, message: err });
    console.error('audit_ui: [' + (i + 1) + '/' + combos.length + '] ' + name + ' FAILED: ' + err);
  }
  report.states.push(rec);
  writeReport();
  const flag = rec.error ? 'ERROR' : ('ovf=' + (rec.checks.overflow.detected ? 'PAGE' : (rec.checks.overflow.offenderCount ? 'el' + rec.checks.overflow.offenderCount : 'ok')));
  console.log('  [' + String(i + 1).padStart(2) + '/' + combos.length + '] ' + name + (rec.error ? ' ERROR' : ' ' + flag));
}

clearInterval(watchdog);

// ---------- attach per-state events + summary ----------
for (const s of report.states) {
  if (!s.checks) s.checks = {};
  s.checks.consoleErrors = allConsoleErrors.filter((e) => e.state === s.name);
  s.checks.pageErrors = allPageErrors.filter((e) => e.state === s.name);
  s.checks.failedRequests = allFailedRequests.filter((e) => e.state === s.name);
}

const sum = (fn) => report.states.reduce((acc, s) => acc + (s.checks ? fn(s.checks) || 0 : 0), 0);
const overflowStates = report.states
  .filter((s) => s.checks && s.checks.overflow && (s.checks.overflow.detected || s.checks.overflow.offenderCount > 0))
  .map((s) => s.name);
const stateErrors = report.states.filter((s) => s.error).map((s) => ({ name: s.name, error: s.error }));
const appliedMismatches = report.states.filter((s) => s.applied && !s.applied.ok).map((s) => ({ name: s.name, mismatch: s.applied.mismatch }));

const failReasons = [];
if (allConsoleErrors.length) failReasons.push('consoleErrors=' + allConsoleErrors.length);
if (allPageErrors.length) failReasons.push('pageErrors=' + allPageErrors.length);
if (allFailedRequests.length) failReasons.push('failedRequests=' + allFailedRequests.length);
if (overflowStates.length) failReasons.push('overflowStates=' + overflowStates.length);
if (stateErrors.length) failReasons.push('stateErrors=' + stateErrors.length);

report.summary = {
  states: report.states.length,
  screenshots: report.screenshots.length,
  consoleErrors: allConsoleErrors.length,
  pageErrors: allPageErrors.length,
  failedRequests: allFailedRequests.length,
  overflowStates: overflowStates.length,
  overflowStateNames: overflowStates,
  stateErrors: stateErrors.length,
  appliedMismatches: appliedMismatches.length,
  info: {
    ellipsis: sum((c) => c.ellipsis && c.ellipsis.count),
    clippedText: sum((c) => c.clippedText && c.clippedText.count),
    terminology: sum((c) => c.terminology && c.terminology.count),
    deadButtons: sum((c) => c.deadButtons && c.deadButtons.count),
  },
  warnings,
  pass: failReasons.length === 0,
  failReasons,
};
report.finishedAt = new Date().toISOString();
writeReport();

// ---------- stdout summary table ----------
const rows = report.states.map((s) => {
  const c = s.checks || {};
  const ov = c.overflow
    ? (c.overflow.detected ? 'PAGE' : (c.overflow.offenderCount ? 'el:' + c.overflow.offenderCount : 'ok'))
    : 'ERR';
  return {
    viewport: s.viewport.label,
    theme: s.theme,
    lang: s.lang,
    tab: s.tab,
    ovf: ov,
    err: s.error ? 'ERR' : String((c.consoleErrors ? c.consoleErrors.length : 0) + (c.pageErrors ? c.pageErrors.length : 0)),
    req: s.error ? 'ERR' : String(c.failedRequests ? c.failedRequests.length : 0),
    ell: s.error ? '-' : String(c.ellipsis ? c.ellipsis.count : 0),
    clp: s.error ? '-' : String(c.clippedText ? c.clippedText.count : 0),
    jrn: s.error ? '-' : String(c.terminology ? c.terminology.count : 0),
    btn: s.error ? '-' : String(c.deadButtons ? c.deadButtons.count : 0),
    shot: s.shot ? 'ok' : 'FAIL',
  };
});
const cols = [
  ['viewport', 'viewport', 'left'],
  ['theme', 'theme', 'left'],
  ['lang', 'lang', 'left'],
  ['tab', 'tab', 'left'],
  ['ovf', 'ovf', 'left'],
  ['err', 'err', 'right'],
  ['req', 'req', 'right'],
  ['ell', 'ell', 'right'],
  ['clp', 'clp', 'right'],
  ['jrn', 'jrn', 'right'],
  ['btn', 'btn', 'right'],
  ['shot', 'shot', 'left'],
];
const cell = (v, w, align) => align === 'right' ? String(v).padStart(w) : String(v).padEnd(w);
const widths = {};
for (const [key, title, align] of cols) {
  widths[key] = Math.max(String(title).length, ...rows.map((r) => String(r[key]).length));
}
const line = (r) => cols.map(([key, , align]) => cell(r[key], widths[key], align)).join('  ').trimEnd();
console.log('');
console.log(line(Object.fromEntries(cols.map(([key, title]) => [key, title]))));
console.log(cols.map(([key]) => '-'.repeat(widths[key])).join('  '));
for (const r of rows) console.log(line(r));
console.log('');
console.log('TOTAL  states=' + report.summary.states
  + ' screenshots=' + report.summary.screenshots
  + ' consoleErrors=' + report.summary.consoleErrors
  + ' pageErrors=' + report.summary.pageErrors
  + ' failedRequests=' + report.summary.failedRequests
  + ' overflowStates=' + report.summary.overflowStates
  + ' stateErrors=' + report.summary.stateErrors
  + ' appliedMismatches=' + report.summary.appliedMismatches
  + ' | info: ellipsis=' + report.summary.info.ellipsis
  + ' clippedText=' + report.summary.info.clippedText
  + ' terminology=' + report.summary.info.terminology
  + ' deadButtons=' + report.summary.info.deadButtons);
if (allConsoleErrors.length || allPageErrors.length || allFailedRequests.length) {
  console.log('events:');
  for (const e of allConsoleErrors.slice(0, 8)) console.log('  console  [' + e.state + '] ' + trunc(e.text, 160));
  for (const e of allPageErrors.slice(0, 8)) console.log('  pageerr  [' + e.state + '] ' + trunc(e.text, 160));
  for (const e of allFailedRequests.slice(0, 8)) console.log('  request  [' + e.state + '] ' + (e.status || e.error) + ' ' + (e.method || '') + ' ' + trunc(e.url, 120));
}
if (overflowStates.length) {
  console.log('overflow states: ' + overflowStates.slice(0, 12).join(', ') + (overflowStates.length > 12 ? ', …' : ''));
}
if (warnings.length) {
  console.log('warnings:');
  for (const w of warnings.slice(0, 10)) console.log('  ' + w);
}
if (stateErrors.length) {
  console.log('state errors:');
  for (const e of stateErrors.slice(0, 10)) console.log('  ' + e.name + ': ' + trunc(e.error, 160));
}
const code = report.summary.pass ? 0 : 1;
console.log('RESULT: ' + (code === 0 ? 'PASS' : 'FAIL') + ' (exit ' + code + ')' + (failReasons.length ? ' — ' + failReasons.join(', ') : ''));
console.log('report: ' + OUT_DISPLAY + '/audit-report.json  (' + report.screenshots.length + ' PNGs in ' + OUT_DISPLAY + ')');

// ---------- cleanup ----------
try { await send('Browser.close', {}, 3000); } catch {}
killEdge();
await sleep(250);
try { rmSync(PROFILE_DIR, { recursive: true, force: true, maxRetries: 3, retryDelay: 150 }); } catch {}
process.exit(code);
