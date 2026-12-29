#!/usr/bin/env node
/* Serve a built site locally the way Vercel would, to test clean addresses, redirects and real 404s.
 * `vite preview` cannot do this: it answers unknown addresses with the homepage.
 *
 *   node serve_dist.mjs dist --config vercel.json --port 4173
 *
 * Copies: cleanUrls, trailingSlash false, exact-match redirects, a catch-all rewrite, 404.html, video ranges.
 * Does not copy: patterns in redirects and rewrites, headers, functions, sign-in. Check those on a preview. */
import { createReadStream, existsSync, readFileSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { extname, join, resolve, sep } from 'node:path';

const args = process.argv.slice(2);
if (args.includes('--help') || args.includes('-h')) {
  console.log('usage: serve_dist.mjs [dist] [--config vercel.json] [--port 4173]');
  process.exit(0);
}
const opt = (name, fallback) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : fallback; };
const root = resolve(args[0] && !args[0].startsWith('--') ? args[0] : 'dist');
const configPath = opt('--config', 'vercel.json');
const port = Number(opt('--port', '4173'));
if (!existsSync(join(root, 'index.html'))) { console.error(`serve_dist: no index.html in ${root}. Build first.`); process.exit(1); }
const config = existsSync(configPath) ? JSON.parse(readFileSync(configPath, 'utf8')) : {};
if (!existsSync(configPath)) console.log(`serve_dist: no ${configPath}, using Vercel's defaults`);
const redirects = config.redirects ?? [];
const skipped = [...redirects, ...(config.rewrites ?? [])].filter((r) => /[:*(]/.test(r.source) && r.source !== '/(.*)');
if (skipped.length) console.log(`serve_dist: patterns not tested here: ${skipped.map((r) => r.source).join(', ')}`);
const catchAll = (config.rewrites ?? []).find((r) => r.source === '/(.*)');

const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.avif': 'image/avif',
  '.gif': 'image/gif', '.ico': 'image/x-icon', '.mp4': 'video/mp4', '.webm': 'video/webm', '.woff2': 'font/woff2', '.xml': 'application/xml',
  '.txt': 'text/plain; charset=utf-8', '.webmanifest': 'application/manifest+json', '.pdf': 'application/pdf' };

/** The file inside the site folder for this path, or null. */
function file(path) {
  const full = resolve(root, `.${path}`);
  if (full !== root && !full.startsWith(root + sep)) return null;
  return existsSync(full) && statSync(full).isFile() ? full : null;
}
const page = (path) => file(path === '/' ? '/index.html' : path)
  ?? file(`${path.replace(/\/$/, '')}/index.html`) ?? (config.cleanUrls ? file(`${path}.html`) : null);

function send(req, res, full, status) {
  const size = statSync(full).size;
  const headers = { 'content-type': TYPES[extname(full).toLowerCase()] ?? 'application/octet-stream', 'accept-ranges': 'bytes' };
  const m = status === 200 && /^bytes=(\d+)-(\d*)$/.exec(req.headers.range ?? '');
  let range = {};
  if (m && Number(m[1]) < size) {
    range = { start: Number(m[1]), end: Math.min(m[2] ? Number(m[2]) : size - 1, size - 1) };
    if (range.end < range.start) range = {};
  }
  if ('start' in range) { status = 206; headers['content-range'] = `bytes ${range.start}-${range.end}/${size}`; }
  headers['content-length'] = 'start' in range ? range.end - range.start + 1 : size;
  res.writeHead(status, headers);
  if (req.method === 'HEAD') return res.end();
  createReadStream(full, range).on('error', () => res.destroy()).pipe(res);
}

createServer((req, res) => {
  const [raw, query] = req.url.split('?');
  let path;
  try { path = decodeURIComponent(raw); } catch { res.writeHead(400).end(); return; }
  if (path.includes('\0')) { res.writeHead(400).end(); return; }
  const go = (to, status) => { res.writeHead(status, { location: encodeURI(to) + (query ? `?${query}` : '') }).end(); };
  const r = redirects.find((x) => x.source === path);
  if (r) return go(r.destination, r.statusCode ?? (r.permanent === false ? 307 : 308));
  if (config.cleanUrls && path.endsWith('.html') && file(path)) return go(path.replace(/(?:\/index)?\.html$/, '') || '/', 308);
  if (config.trailingSlash === false && /[^/]\/$/.test(path)) return go(path.replace(/\/+$/, ''), 308);
  const hit = page(path) ?? (catchAll ? page(catchAll.destination) : null);
  if (hit) return send(req, res, hit, 200);
  const missing = file('/404.html');
  if (missing) return send(req, res, missing, 404);
  res.writeHead(404, { 'content-type': 'text/plain' }).end('404: not found');
}).listen(port, '127.0.0.1', () => console.log(`serve_dist: http://127.0.0.1:${port}`));
