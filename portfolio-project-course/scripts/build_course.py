"""Build site/course.json for the course page from OUTLINE.md and the lesson files.

Usage:
  uv run --with markdown --with pymdown-extensions python build_course.py <course-dir> [--title T] [--subtitle S] [--config course-config.json]

<course-dir> holds OUTLINE.md and part<N>/<ID>-<slug>.md files. Output: <course-dir>/site/course.json.

Optional config (JSON) lets several parts share one line on the map:
  {"title": "...", "subtitle": "...",
   "lines": [{"key": "core", "name": "Core", "parts": ["0", "1"]}, {"key": "p2", "name": "camera-mcp", "parts": ["2"]}]}
Without it, every part is its own line, named from the OUTLINE heading "### Part N: Name (...)".
"""
import argparse
import json
import re
from pathlib import Path

import markdown

PALETTE = [("#ffffff", "#2f6f62"), ("#b8e986", "#5e9a2c"), ("#5ec8e5", "#1f8fb0"),
           ("#f2c14e", "#b5871a"), ("#ff6f59", "#d9483a"), ("#c9a7ff", "#7a52c7"),
           ("#7fe0c4", "#23866b"), ("#ffa8d6", "#b44c87")]
SECTIONS_TO_FOLD = ("Hints",)


def parse_outline(text):
    parts, rows, current = {}, [], None
    for line in text.splitlines():
        h = re.match(r"^#{2,4}\s*Part\s+(\d+)\s*[:.-]\s*(.+?)(?:\s*\(.*\))?\s*$", line)
        if h:
            current = h.group(1)
            parts[current] = h.group(2).strip()
            continue
        m = re.match(r"^\|\s*(\d+\.\d+)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(.*?)\s*\|$", line)
        if m:
            lid, title, hours, readings = m.groups()
            rows.append({"id": lid, "title": title, "hours": hours, "readings": readings})
    return parts, rows


def to_html(md_text):
    md_text = re.sub(r"\A\s*# .*\n", "", md_text, count=1)
    # superfences renders code blocks nested inside numbered steps; plain fenced_code turns them into inline text
    html = markdown.markdown(md_text, extensions=["tables", "pymdownx.highlight", "pymdownx.superfences", "pymdownx.details", "sane_lists"],
                             extension_configs={"pymdownx.highlight": {"use_pygments": False}})
    for name in SECTIONS_TO_FOLD:
        html = re.sub(
            rf"(<h2>{name}</h2>)(.*?)(?=<h2>|\Z)",
            lambda m: f'<details class="hints"><summary>{name} (open only when stuck)</summary>{m.group(2)}</details>',
            html, flags=re.S)
    html = html.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")
    html = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', html)
    return html


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("course_dir")
    ap.add_argument("--title")
    ap.add_argument("--subtitle")
    ap.add_argument("--config")
    a = ap.parse_args()
    course = Path(a.course_dir).resolve()
    cfg = json.loads(Path(a.config).read_text()) if a.config else {}
    part_names, rows = parse_outline((course / "OUTLINE.md").read_text())

    lines = cfg.get("lines") or [{"key": f"p{p}", "name": n, "parts": [p]} for p, n in part_names.items()]
    for i, ln in enumerate(lines):
        ln.setdefault("color", PALETTE[i % len(PALETTE)][0])
        ln.setdefault("listColor", PALETTE[i % len(PALETTE)][1])
    line_of = {p: ln["key"] for ln in lines for p in ln["parts"]}

    lessons = []
    for r in rows:
        part = r["id"].split(".")[0]
        hits = sorted((course / f"part{part}").glob(f"{r['id']}-*.md"))
        meta, html = "", ""
        if hits:
            text = hits[0].read_text()
            m = re.search(r"^Project:.*$", text, flags=re.M)
            if m:
                meta = m.group(0).strip()
                text = text.replace(m.group(0), "", 1)
            html = to_html(text)
        lessons.append({
            "id": r["id"], "key": "l-" + r["id"].replace(".", "-"), "part": part,
            "partName": part_names.get(part, f"Part {part}"), "line": line_of.get(part, ""),
            "title": r["title"], "hours": r["hours"], "optional": "optional" in r["title"].lower(),
            "meta": meta, "ready": bool(hits), "html": html,
        })

    out = {
        "title": a.title or cfg.get("title", "Course"),
        "subtitle": a.subtitle or cfg.get("subtitle", ""),
        "parts": part_names, "lines": lines, "lessons": lessons,
    }
    site = course / "site"
    site.mkdir(exist_ok=True)
    (site / "course.json").write_text(json.dumps(out, ensure_ascii=False))
    print(f"{len(lessons)} lessons, {sum(l['ready'] for l in lessons)} written, "
          f"{len(lines)} lines -> {site / 'course.json'}")


if __name__ == "__main__":
    main()
