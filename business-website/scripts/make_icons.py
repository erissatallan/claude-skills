#!/usr/bin/env python3
"""Make a full, search-friendly icon set from one logo mark.

    python3 make_icons.py mark.svg public --name "Acme" --bg "#FBFAF7" [--pad 0.14]

Google shows only square icons, at least 48px. A wide wordmark used as a favicon is the usual reason a
site has no icon in search results. Give this script the mark (symbol), never the full wordmark.
Writes favicon.ico (16/32/48), favicon-48.png, apple-touch-icon.png (180), icon-192.png, icon-512.png,
favicon.svg (SVG input only) and site.webmanifest, then prints the <head> lines to paste.
Needs Pillow. SVG input also needs Chrome or Chromium (set CHROME to its path if it is not found).
"""
import argparse, base64, json, os, pathlib, re, shutil, subprocess, sys, tempfile

def chrome():
    for c in (os.environ.get("CHROME"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Chromium.app/Contents/MacOS/Chromium", *(shutil.which(n) for n in
              ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"))):
        if c and os.path.exists(c):
            return c
    sys.exit("make_icons: Chrome not found; set CHROME, or pass a PNG of at least 512px")

def rasterise(svg):
    from PIL import Image
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        page, shot = pathlib.Path(d, "p.html"), pathlib.Path(d, "s.png")
        data = base64.b64encode(svg.read_bytes()).decode()
        page.write_text("<style>html,body{margin:0;background:transparent}img{width:1024px;height:1024px;"
                        f"object-fit:contain;display:block}}</style><img src='data:image/svg+xml;base64,{data}'>")
        subprocess.run([chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={d}/prof",
                        "--default-background-color=00000000", "--window-size=1024,1024", f"--screenshot={shot}",
                        page.as_uri()], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        return Image.open(shot).convert("RGBA").copy()

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mark"); ap.add_argument("out")
    ap.add_argument("--name", required=True, help="site name for the manifest")
    ap.add_argument("--bg", default="#FFFFFF", help="tile colour behind the mark")
    ap.add_argument("--pad", type=float, default=0.14, help="empty margin on each side, 0 to 0.4")
    a = ap.parse_args()
    from PIL import Image
    src, out = pathlib.Path(a.mark), pathlib.Path(a.out)
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", a.bg):
        sys.exit("make_icons: --bg must look like #RRGGBB")
    if not 0 <= a.pad <= 0.4:
        sys.exit("make_icons: --pad must be between 0 and 0.4")
    out.mkdir(parents=True, exist_ok=True)
    is_svg = src.suffix.lower() == ".svg"
    art = rasterise(src) if is_svg else Image.open(src).convert("RGBA")
    box = art.getchannel("A").getbbox()
    if not box:
        sys.exit("make_icons: the mark is empty or fully transparent")
    art = art.crop(box)
    w, h = art.size
    if max(w, h) / min(w, h) > 2.2:
        sys.exit(f"make_icons: this artwork is {w}x{h}, too wide for an icon. Use the symbol, not the wordmark.")
    if max(w, h) < 360:
        print(f"make_icons: warning, the mark is only {w}x{h}; the 512px icon will look soft")
    size, inner = 1024, int(1024 * (1 - 2 * a.pad))
    k = inner / max(w, h)
    art = art.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
    tile = Image.new("RGBA", (size, size), a.bg)
    tile.alpha_composite(art, ((size - art.width) // 2, (size - art.height) // 2))
    tile = tile.convert("RGB")
    for name, px in (("favicon-48.png", 48), ("apple-touch-icon.png", 180), ("icon-192.png", 192), ("icon-512.png", 512)):
        tile.resize((px, px), Image.LANCZOS).save(out / name, optimize=True)
    tile.resize((256, 256), Image.LANCZOS).save(out / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    lines = ['<link rel="icon" href="/favicon.ico" sizes="48x48" />',
             '<link rel="icon" type="image/png" href="/favicon-48.png" sizes="48x48" />']
    if is_svg:
        data = base64.b64encode(src.read_bytes()).decode()
        p = a.pad * 100
        (out / "favicon.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="22" fill="{a.bg}"/>'
            f'<image x="{p:g}" y="{p:g}" width="{100-2*p:g}" height="{100-2*p:g}" href="data:image/svg+xml;base64,{data}"/></svg>\n')
        lines.append('<link rel="icon" type="image/svg+xml" href="/favicon.svg" />')
    (out / "site.webmanifest").write_text(json.dumps({
        "name": a.name, "short_name": a.name, "display": "browser", "theme_color": a.bg, "background_color": a.bg,
        "icons": [{"src": f"/icon-{n}.png", "sizes": f"{n}x{n}", "type": "image/png"} for n in (192, 512)]}, indent=2) + "\n")
    lines += ['<link rel="apple-touch-icon" href="/apple-touch-icon.png" />', '<link rel="manifest" href="/site.webmanifest" />']
    print("Written to", out, "\nPaste into <head> and remove any older icon links:\n  " + "\n  ".join(lines))
    print("If the page will be opened as a file rather than served, remove the leading / from these links.")
    print("Now look at favicon-48.png at real size: it must be recognisable that small.")

if __name__ == "__main__":
    main()
