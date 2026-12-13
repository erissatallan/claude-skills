"""Put every figure of some lessons and maps on one page, styled like the course page, for a visual check.

usage: python3 figsheet.py <course-dir> [--site DIR] [--dark] [--page HTML] <ids or map keys...> > figs.html
  ids are lesson ids (1.2) or map keys (project, part-1); with none, every lesson and map is included.
  --site: where course.json is (default <course-dir>/site); --page: the page whose CSS is used
  (default <site>/index.html, else the skill's assets/course-page.html); --dark renders the dark theme.
Then screenshot it, with your own Chrome profile folder:
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu \\
      --hide-scrollbars --user-data-dir=<scratch>/chrome --window-size=820,9000 \\
      --screenshot=<scratch>/figs.png "file://<scratch>/figs.html"
Cut tall PNGs into pieces before reading them (PIL: Image.crop). Check light and dark.
"""
import argparse
import json
import re
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("course_dir")
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--site")
    ap.add_argument("--page")
    ap.add_argument("--dark", action="store_true")
    a = ap.parse_args()
    site = Path(a.site) if a.site else Path(a.course_dir) / "site"
    page = Path(a.page) if a.page else site / "index.html"
    if not page.exists():
        page = Path(__file__).resolve().parent.parent / "assets" / "course-page.html"
    css = re.search(r"<style>(.*?)</style>", page.read_text(), re.S).group(1)
    data = json.loads((site / "course.json").read_text())
    lessons = {l["id"]: l for l in data["lessons"]}
    maps = data.get("maps", {})
    ids = a.ids or [*lessons, *maps]
    parts = []
    for i in ids:
        if i not in maps and i not in lessons:
            raise SystemExit(f"unknown lesson id or map key: {i}")
        html = maps[i]["html"] if i in maps else lessons[i]["html"]
        for n, f in enumerate(re.findall(r"<figure.*?</figure>", html, re.S)):
            parts.append(f"<h3>{i} figure {n + 1}</h3>{f}")
    theme = "dark" if a.dark else "light"
    print(f'<!DOCTYPE html><html data-theme="{theme}"><head><meta charset="utf-8"><style>{css}</style></head>'
          f'<body><div class="body wide" style="padding:12px;max-width:780px">{"".join(parts)}</div></body></html>')


if __name__ == "__main__":
    main()
