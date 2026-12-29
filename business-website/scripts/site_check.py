#!/usr/bin/env python3
"""Check a built site before anyone sees it. Exits 1 if there are errors.

    python3 site_check.py dist --src src --ban demo --ban "lorem ipsum" --ban-file private/never-publish.txt

Errors:   banned words in visible text, code or file names; Git LFS pointers instead of files; placeholder
          text and logos; missing or repeated titles and descriptions; missing, wide or tiny icons; links and
          files that do not exist.
Warnings: media nothing refers to; heavy images and videos; images without alt text or dimensions; missing
          canonical, share image, sitemap or robots.txt; old "last updated" dates; "live"-type claims to re-verify.
Keep the never-publish list (unapproved client names, internal terms) OUTSIDE the repo, or it leaks what it protects.
Standard library only. Text inside images and video cannot be checked here: use contact_sheet.sh and look.
"""
import argparse, datetime, html, json, pathlib, re, struct, sys
from html.parser import HTMLParser
from urllib.parse import unquote, urlparse

TEXT = {".html", ".js", ".mjs", ".css", ".json", ".txt", ".xml", ".svg", ".webmanifest", ".ts", ".tsx", ".jsx", ".md", ".mdx", ".astro", ".vue", ".svelte"}
MEDIA = {".mp4", ".webm", ".mov", ".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif", ".svg", ".mp3", ".pdf"}
PLACEHOLDER = r"lorem ipsum|logoipsum|your company here|\bTODO\b|\bTBC\b|\bFIXME\b|example\.com|\+1 ?\(?555|john@doe|placeholder logo"
DEAD_MAIL = r"[\w.+-]+@[\w.-]+\.(?:test|example|invalid|localhost)\b(?!\()"
CLAIMS = r"\b(live (?:in|for|at|with|across)|in production|trusted by|certified|compliant|guaranteed|award[- ]winning|number one|market[- ]leading)\b"

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""; self.meta = {}; self.links = []; self.refs = []; self.icons = []; self.canonical = None
        self.imgs = []; self.text = []; self.stack = None; self.h1 = 0; self.ids = set()
    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if a.get("id"): self.ids.add(a["id"])
        if tag in ("title", "script", "style"): self.stack = tag
        if tag == "h1": self.h1 += 1
        if tag == "meta": self.meta[(a.get("name") or a.get("property") or "").lower()] = a.get("content", "")
        if tag == "a" and "href" in a: self.links.append(a["href"])
        if tag == "link":
            rel = a.get("rel", "").lower()
            if "icon" in rel: self.icons.append((rel, a.get("href", "")))
            if rel == "canonical": self.canonical = a.get("href")
            elif rel not in ("preconnect", "dns-prefetch"): self.refs.append(a.get("href", ""))
        if tag in ("script", "img", "source", "video", "iframe"):
            for k in ("src", "poster"):
                if a.get(k): self.refs.append(a[k])
        if tag == "img": self.imgs.append(a)
    def handle_endtag(self, tag):
        if tag == self.stack: self.stack = None
    def handle_data(self, d):
        if self.stack == "title": self.title += d
        elif not self.stack: self.text.append(d)

def image_size(p):
    b = p.read_bytes()
    if b[:8] == b"\x89PNG\r\n\x1a\n": return struct.unpack(">II", b[16:24])
    if b[:4] == b"\x00\x00\x01\x00":
        n = struct.unpack("<H", b[4:6])[0]
        return max(((b[6 + 16 * i] or 256), (b[7 + 16 * i] or 256)) for i in range(n))
    if p.suffix == ".svg":
        m = re.search(rb'viewBox=["\']\s*[-\d.]+[ ,]+[-\d.]+[ ,]+([\d.]+)[ ,]+([\d.]+)', b)
        if m: return tuple(round(float(x)) for x in m.groups())
    return None

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dist", help="the built site"); ap.add_argument("--src", help="source folder, also scanned for words")
    ap.add_argument("--ban", action="append", default=[]); ap.add_argument("--ban-file")
    ap.add_argument("--spa", action="store_true", help="single-page app: page content is drawn by JavaScript")
    ap.add_argument("--samples", action="store_true", help="unpublished samples: skip search, sharing and unused-file warnings")
    a = ap.parse_args()
    dist = pathlib.Path(a.dist)
    if not dist.is_dir(): sys.exit(f"site_check: no folder {dist}. Build the site first.")
    errors, warns = [], []
    err = lambda m: errors.append(m) if m not in errors else None
    warn = lambda m: warns.append(m) if m not in warns else None
    files = [p for p in dist.rglob("*") if p.is_file() and p.name != ".DS_Store"]
    rel = {"/" + p.relative_to(dist).as_posix(): p for p in files}
    texts = {p: p.read_text("utf-8", "ignore") for p in files if p.suffix in TEXT}
    src = {p: p.read_text("utf-8", "ignore") for p in pathlib.Path(a.src).rglob("*") if p.is_file() and p.suffix in TEXT} if a.src else {}

    banned = [w for w in a.ban if w.strip()]
    if a.ban_file: banned += [l.strip() for l in pathlib.Path(a.ban_file).read_text().splitlines() if l.strip() and not l.startswith("#")]
    for w in banned:
        rx = re.compile(r"(?<![A-Za-z0-9])" + re.escape(w) + r"(?![A-Za-z0-9])", re.I)
        for p, t in {**texts, **src}.items():
            for m in rx.finditer(t):
                near = re.sub(r"\s+", " ", t[max(0, m.start() - 35):m.end() + 35]); err(f'banned "{w}" in {p}: …{near}…'); break
        for name in rel:
            if w.lower() in name.lower(): err(f'banned "{w}" in a file name: {name}')
    for p, t in (src or texts).items():
        if p.suffix in {".json", ".css"} : continue
        m = re.search(PLACEHOLDER, t, re.I if "TODO" not in t else 0)
        if m: err(f'placeholder "{m[0]}" in {p}')
        m = re.search(DEAD_MAIL, t, re.I)
        if m: err(f'{m[0]} in {p} can never receive mail: that ending is reserved for testing')
        for m in re.finditer(CLAIMS, t, re.I):
            near = re.sub(r"\s+", " ", t[max(0, m.start() - 40):m.end() + 50])
            if p.suffix != ".js": warn(f"claim to re-verify in {p}: …{near}…")
        for m in re.finditer(r"last updated:?\s*(?:on\s*)?([A-Z][a-z]+ \d{1,2},? \d{4}|\d{1,2} [A-Z][a-z]+ \d{4})", t, re.I):
            warn(f'"{m[0]}" in {p}: is that date still right?')

    for name, p in rel.items():
        size = p.stat().st_size
        if size < 400 and b"git-lfs.github.com/spec" in p.read_bytes()[:120]: err(f"{name} is a Git LFS pointer, not the real file")
        ext = p.suffix.lower()
        if ext in {".jpg", ".jpeg", ".png", ".webp", ".gif"} and size > 400_000: warn(f"{name} is {size/1e6:.1f} MB: resize or recompress")
        if ext in {".mp4", ".webm", ".mov"} and size > 12_000_000: warn(f"{name} is {size/1e6:.0f} MB: too heavy for mobile data")
    everything = "\n".join(texts.values())
    for name, p in rel.items():
        # names assembled in code (`/media/${id}.mp4`) leave only the bare stem, in quotes
        named = p.name in everything or re.search(r"[\"'`/]" + re.escape(p.stem) + r"[\"'`]", everything)
        if p.suffix.lower() in MEDIA and not a.samples and not named and p.name not in {"favicon-48.png", "favicon.ico"}:
            if p.name in {"icon-192.png", "icon-512.png"}: warn(f"nothing refers to {name}: link site.webmanifest, or delete both"); continue
            warn(f"nothing refers to {name} ({p.stat().st_size/1e3:.0f} KB): it still ships")

    def exists(path):
        path = unquote(path).rstrip("/") or "/index.html"
        return any(x in rel for x in (path, path + ".html", path + "/index.html"))
    pages, titles, descs = {}, {}, {}
    for p, t in texts.items():
        if p.suffix == ".html": pages[p] = Page(); pages[p].feed(t)
    if not pages: err("no HTML pages found")
    for p, g in pages.items():
        name = "/" + p.relative_to(dist).as_posix(); is404 = p.stem == "404"
        title, desc = g.title.strip(), g.meta.get("description", "").strip()
        if not title: err(f"{name} has no <title>")
        elif title in titles and not is404: err(f"{name} has the same title as {titles[title]}: \"{title}\"")
        titles.setdefault(title, name)
        if len(title) > 65: warn(f"{name} title is {len(title)} characters; Google cuts at about 60")
        if not is404:
            if not desc: err(f"{name} has no meta description")
            elif desc in descs: err(f"{name} has the same description as {descs[desc]}")
            descs.setdefault(desc, name)
            if not g.canonical and not a.samples: warn(f"{name} has no canonical link")
            for k in ("og:title", "og:image"):
                if k not in g.meta and not a.samples: warn(f"{name} has no {k}: shared links will look bare")
            if g.meta.get("og:image", "").startswith("/"): warn(f"{name} og:image must be a full https:// address")
            if not a.spa and g.h1 != 1: warn(f"{name} has {g.h1} <h1> headings; use one")
        if "noindex" in g.meta.get("robots", "") and not is404 and not a.samples: warn(f"{name} is set to noindex")
        if a.samples and "noindex" not in g.meta.get("robots", ""): warn(f"{name} is a sample without noindex")
        for im in g.imgs:
            if "alt" not in im: warn(f"{name}: image without alt: {im.get('src','')[:60]}")
            if not (im.get("width") and im.get("height")): warn(f"{name}: image without width/height (page jumps while loading): {im.get('src','')[:60]}")
        for u in g.refs + g.links:
            q = urlparse(html.unescape(u))
            if q.scheme or q.netloc or not q.path: 
                if u.startswith("#") and len(u) > 1 and not a.spa and u[1:] not in g.ids and u != "#top": err(f"{name} links to {u}, which is not on the page")
                continue
            path = q.path if q.path.startswith("/") else "/" + (p.parent.relative_to(dist) / q.path).as_posix().removeprefix("./")
            if not exists(path): err(f"{name} refers to {u}, which does not exist in the build")
        if not is404:
            real = [(r, h) for r, h in g.icons if not h.startswith(("data:", "http"))]
            if not g.icons: err(f"{name} has no icon link")
            sizes = []
            for r, h in real:
                f = rel.get("/" + h.split("?")[0].lstrip("/"))
                s = image_size(f) if f else None
                if s:
                    sizes.append((r, h, s))
                    if max(s) / max(1, min(s)) > 1.05: err(f"icon {h} is {s[0]}x{s[1]}: Google shows only square icons")
            if sizes and not any(min(s) >= 48 for r, h, s in sizes if "apple" not in r): err("no square icon of 48px or more")
    if a.spa:
        for p, t in src.items():
            for m in re.finditer(r'(?:\bto|href|src|poster)=(?:\{)?["\'](/[^"\'#?{}$]*)', t):
                if not exists(m[1]) and not (m[1] == "/"): err(f"{p} refers to {m[1]}, which does not exist in the build")
    for f in ("/robots.txt", "/sitemap.xml"):
        if f not in rel and not a.samples: warn(f"no {f}")
    if "/robots.txt" in rel and re.search(r"^Disallow:\s*/\s*$", texts[rel["/robots.txt"]], re.M): err("robots.txt blocks the whole site")
    if "/sitemap.xml" in rel:
        for loc in re.findall(r"<loc>\s*([^<\s]+)", texts[rel["/sitemap.xml"]]):
            if not exists(urlparse(loc).path or "/"): err(f"sitemap lists {loc}, which is not in the build")

    for title, items in (("ERRORS", errors), ("WARNINGS", warns)):
        if items: print(f"\n{title} ({len(items)})"); print("\n".join("  - " + i for i in items))
    print(f"\n{len(pages)} page(s), {len(files)} file(s): {len(errors)} error(s), {len(warns)} warning(s).")
    print("Not covered: words inside images and video, whether claims are true, and how it looks.")
    sys.exit(1 if errors else 0)

if __name__ == "__main__":
    main()
