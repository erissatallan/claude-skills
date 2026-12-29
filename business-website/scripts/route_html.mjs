#!/usr/bin/env node
/* Give every page of a single-page app its own static HTML, so search engines and link previews
 * read the right title, description, canonical and share tags without running JavaScript.
 *
 *   node route_html.mjs --meta src/config/meta.json --dist dist
 *
 * Run it after the bundler (package.json: "build": "tsc && vite build && node scripts/route_html.mjs ...").
 * meta.json format: see assets/meta.example.json. The host must serve dist/about.html at /about
 * (Vercel: "cleanUrls": true; Netlify and Cloudflare Pages do it by default).
 * A "/404" entry becomes dist/404.html, marked noindex and with no canonical. Vercel, Netlify and Cloudflare Pages
 * send that file with a real 404 status for unknown addresses, as long as no catch-all rewrite gets there first.
 * Tags missing from index.html are inserted, so the script does not depend on attribute order. */
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';

const args = process.argv.slice(2);
if (args.includes('--help') || args.includes('-h')) {
  console.log('usage: route_html.mjs [--meta src/config/meta.json] [--dist dist]');
  process.exit(0);
}
const opt = (name, fallback) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : fallback; };
const metaPath = opt('--meta', 'src/config/meta.json');
const dist = opt('--dist', 'dist');

const { site, pages } = JSON.parse(readFileSync(metaPath, 'utf8'));
if (!site?.origin || !site?.name || !pages?.['/']) {
  console.error('route_html: meta.json needs site.origin, site.name and a "/" page');
  process.exit(1);
}
const origin = site.origin.replace(/\/$/, '');
const base = readFileSync(join(dist, 'index.html'), 'utf8');
const esc = (s) => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');

/** Replace the first tag matching `find`, or insert `tag` before </head>. */
function put(html, find, tag) {
  if (find.test(html)) return html.replace(find, () => tag);
  if (!/<\/head>/i.test(html)) throw new Error('route_html: no </head> in index.html');
  return html.replace(/<\/head>/i, () => `  ${tag}\n</head>`);
}
const metaTag = (attr, key) => new RegExp(`<meta\\b[^>]*\\b${attr}=["']${key.replace(/[.:]/g, '\\$&')}["'][^>]*>`, 'i');

let written = 0;
for (const [path, page] of Object.entries(pages)) {
  if (page.static === false) continue; // a page that already has its own HTML
  const title = esc(page.fullTitle ?? `${page.title} · ${site.name}`);
  const desc = esc(page.description);
  const url = path === '/' ? `${origin}/` : `${origin}${path}`;
  let html = base;
  html = put(html, /<title>[\s\S]*?<\/title>/i, `<title>${title}</title>`);
  html = put(html, metaTag('name', 'description'), `<meta name="description" content="${desc}" />`);
  html = put(html, /<link\b[^>]*\brel=["']canonical["'][^>]*>/i, `<link rel="canonical" href="${url}" />`);
  html = put(html, metaTag('property', 'og:site_name'), `<meta property="og:site_name" content="${esc(site.name)}" />`);
  html = put(html, metaTag('property', 'og:title'), `<meta property="og:title" content="${title}" />`);
  html = put(html, metaTag('property', 'og:description'), `<meta property="og:description" content="${desc}" />`);
  html = put(html, metaTag('property', 'og:url'), `<meta property="og:url" content="${url}" />`);
  const image = page.image ?? site.image;
  if (image) html = put(html, metaTag('property', 'og:image'), `<meta property="og:image" content="${esc(new URL(image, `${origin}/`).href)}" />`);
  if (path === '/404') {
    html = html.replace(/\s*<link\b[^>]*\brel=["']canonical["'][^>]*>/i, '').replace(metaTag('property', 'og:url'), '');
  }
  if (page.noindex || path === '/404') html = put(html, metaTag('name', 'robots'), '<meta name="robots" content="noindex" />');
  const out = join(dist, path === '/' ? 'index.html' : `${path.replace(/^\//, '')}.html`);
  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, html);
  written += 1;
}
if (!pages['/404']) console.log('route_html: no "/404" entry, so unknown addresses have no page of their own');
console.log(`route_html: wrote ${written} page(s) to ${dist}`);
