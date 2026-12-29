#!/usr/bin/env node
/* Full-page screenshots in real time, at desktop and phone width, plus a health report.
 *
 *   node capture.mjs http://127.0.0.1:4173 --out shots / /about /pricing [--widths 1440,390] [--wait 2500] [--dark] [--first]
 *
 * Why not `chrome --headless --screenshot`: it uses virtual time, so lazy-loaded pages can come out blank and
 * animations do not run. Its window also cannot go as narrow as a phone. This drives Chrome over its debugging
 * protocol instead: real time, real phone emulation, and it scrolls the page so scroll-triggered content appears.
 * --first saves only the first screen, as a visitor sees it. In full-page images, bars fixed to the bottom are hidden,
 * because they would be drawn across the middle; those pages also get a first-screen image with the bar in place.
 * Reports console errors, failed requests, broken images and sideways overflow; exits 1 if it finds any.
 * Needs Node 22+ and Chrome (set CHROME if it is not found). No npm packages. */
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const args = process.argv.slice(2);
if (!args.length || args.includes('--help') || args.includes('-h')) {
  console.log('usage: capture.mjs BASE_URL [--out shots] [--widths 1440,390] [--wait 2500] [--dark] [--first] PATH [PATH ...]');
  process.exit(0);
}
if (typeof WebSocket === 'undefined') { console.error('capture: needs Node 22 or newer'); process.exit(1); }
const flags = { out: 'shots', widths: '1440,390', wait: '2500' };
const paths = []; let base = ''; let dark = false; let first = false;
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--dark') dark = true;
  else if (args[i] === '--first') first = true;
  else if (args[i].startsWith('--')) { flags[args[i].slice(2)] = args[++i]; }
  else if (!base) base = args[i].replace(/\/$/, '');
  else paths.push(args[i]);
}
if (!paths.length) paths.push('/');
const wait = Number(flags.wait);
const chrome = [process.env.CHROME, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome',
  '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser',
  'C:/Program Files/Google/Chrome/Application/chrome.exe'].find((p) => p && existsSync(p));
if (!chrome) { console.error('capture: Chrome not found; set CHROME to its path'); process.exit(1); }

// the host injects these; they are missing on a local server and that is fine
const hostOnly = (u) => /\/\/(localhost|127\.0\.0\.1)[:/]/.test(u) && /\/_vercel\/|\/cdn-cgi\//.test(u);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const profile = mkdtempSync(join(tmpdir(), 'capture-'));
const proc = spawn(chrome, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--hide-scrollbars',
  '--no-first-run', '--no-default-browser-check', '--mute-audio', 'about:blank'], { stdio: 'ignore' });
const portFile = join(profile, 'DevToolsActivePort');
let problems = 0;

async function open() {
  for (let i = 0; i < 100 && !existsSync(portFile); i++) await sleep(100);
  await sleep(100);
  const port = readFileSync(portFile, 'utf8').split('\n')[0];
  const tab = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' })).json();
  const ws = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = no; });
  let id = 0; const pending = new Map(); const listeners = new Set();
  ws.onmessage = ({ data }) => {
    const m = JSON.parse(data);
    if (m.id) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.no(new Error(m.error.message)) : p.ok(m.result); }
    else listeners.forEach((f) => f(m));
  };
  const send = (method, params = {}) => new Promise((ok, no) => { pending.set(++id, { ok, no }); ws.send(JSON.stringify({ id, method, params })); });
  return { send, listeners, close: () => ws.close() };
}
const evalJs = async (t, expression) => (await t.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result.value;

async function shoot(path, width) {
  const t = await open(); const issues = new Set(); const urls = new Map();
  t.listeners.add((m) => {
    if (m.method === 'Runtime.exceptionThrown') issues.add(`script error: ${m.params.exceptionDetails.exception?.description?.split('\n')[0] ?? m.params.exceptionDetails.text}`);
    if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') issues.add(`console error: ${m.params.args.map((a) => a.value ?? a.description ?? '').join(' ').slice(0, 160)}`);
    if (m.method === 'Network.requestWillBeSent') urls.set(m.params.requestId, m.params.request.url);
    if (m.method === 'Network.responseReceived' && m.params.response.status >= 400 && !hostOnly(m.params.response.url)) issues.add(`HTTP ${m.params.response.status}: ${m.params.response.url}`);
    if (m.method === 'Network.loadingFailed' && !m.params.canceled && !/ERR_ABORTED/.test(m.params.errorText)) issues.add(`failed: ${urls.get(m.params.requestId)} (${m.params.errorText})`);
  });
  const phone = width < 700; const height = phone ? 844 : 900;
  await Promise.all(['Page.enable', 'Runtime.enable', 'Network.enable'].map((m) => t.send(m)));
  await t.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: phone ? 2 : 1, mobile: phone });
  if (phone) await t.send('Emulation.setTouchEmulationEnabled', { enabled: true });
  await t.send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: dark ? 'dark' : 'light' }] });
  const loaded = new Promise((r) => t.listeners.add((m) => m.method === 'Page.loadEventFired' && r()));
  await t.send('Page.navigate', { url: base + path });
  await Promise.race([loaded, sleep(20000)]);
  await sleep(wait);
  await evalJs(t, `(async () => { const s = innerHeight * .8; for (let y = 0; y < document.documentElement.scrollHeight && y < 60000; y += s) {
    scrollTo({ top: y, behavior: 'instant' }); await new Promise(r => setTimeout(r, 160)); } scrollTo({ top: 0, behavior: 'instant' }); await new Promise(r => setTimeout(r, 500)); })()`);
  const page = await evalJs(t, `(() => { const de = document.documentElement, W = de.clientWidth;
    const wide = [...document.querySelectorAll('body *')].filter(e => { const r = e.getBoundingClientRect(); return r.width && r.right > W + 1; });
    return { height: de.scrollHeight, over: Math.max(de.scrollWidth, document.body.scrollWidth) - W,
      clipped: ['hidden','clip'].includes(getComputedStyle(document.body).overflowX) || ['hidden','clip'].includes(getComputedStyle(de).overflowX),
      wide: wide.slice(0, 3).map(e => e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\\s+/)[0] : '')),
      broken: [...document.images].filter(i => i.complete && !i.naturalWidth && i.currentSrc).map(i => i.currentSrc),
      text: document.body.innerText.trim().length, title: document.title }; })()`);
  if (page.over > 1 && !page.clipped) issues.add(`page scrolls sideways by ${page.over}px (${page.wide.join(', ')})`);
  page.broken.forEach((s) => issues.add(`broken image: ${s}`));
  if (page.text < 40) issues.add('page is nearly empty: did the app render?');
  const name = `${path.replace(/[?#].*$/, '').replace(/^\/|\/$/g, '').replace(/\W+/g, '-') || 'home'}-${width}`;
  const part = phone ? 2400 : 3000; const files = [];
  const save = async (label, params) => {
    const { data } = await t.send('Page.captureScreenshot', { format: 'png', ...params });
    const f = join(flags.out, `${name}-${label}.png`); writeFileSync(f, Buffer.from(data, 'base64')); files.push(f);
  };
  const bars = await evalJs(t, `[...document.querySelectorAll('body *')].filter(e => { const r = e.getBoundingClientRect();
    return getComputedStyle(e).position === 'fixed' && r.height > 0 && r.height < innerHeight * .5 && r.top > innerHeight * .5 && r.top < innerHeight; }).length`);
  if (first || bars) await save('first', {});
  if (bars && !first) await evalJs(t, `document.querySelectorAll('body *').forEach(e => { const r = e.getBoundingClientRect();
    if (getComputedStyle(e).position === 'fixed' && r.height < innerHeight * .5 && r.top > innerHeight * .5) e.style.setProperty('visibility', 'hidden', 'important'); })`);
  for (let y = 0, n = 1; !first && y < Math.min(page.height, 45000); y += part, n++) {
    const h = Math.min(part, page.height - y); if (h < 2) break;
    await save(String(n).padStart(2, '0'), { captureBeyondViewport: true, clip: { x: 0, y, width, height: h, scale: 1 } });
  }
  t.close(); problems += issues.size;
  console.log(`${issues.size ? 'CHECK' : 'ok   '} ${path} @${width}  "${page.title}"  ${page.height}px tall, ${files.length} image(s)`);
  issues.forEach((x) => console.log(`      - ${x}`));
}

let crashed = false;
try {
  mkdirSync(flags.out, { recursive: true });
  const jobs = paths.flatMap((p) => flags.widths.split(',').map((w) => [p, Number(w)]));
  // three at a time: quick, and light enough that animations keep their frame rate
  const next = async () => { for (let j = jobs.shift(); j; j = jobs.shift()) await shoot(...j); };
  await Promise.all([next(), next(), next()]);
  console.log(`Images are in ${flags.out}. Look at every one: a clean report does not mean the page looks right.`);
} catch (e) { crashed = true; console.error(`capture: ${e.message}`); } finally {
  proc.kill(); await sleep(400);
  try { rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch { /* temp folder; the system clears it */ }
}
process.exit(crashed || problems ? 1 : 0);
