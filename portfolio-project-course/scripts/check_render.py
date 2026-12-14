"""Check the built HTML of lessons: each numbered step is its own list item, no run-on bullet lists, no
leftover figure placeholders or ??? markers.

usage: python3 check_render.py <course-dir> [--site DIR] [ids...]
<course-dir> holds OUTLINE.md and part<N>/; --site is the folder build_course.py wrote course.json into
(default <course-dir>/site). Exit code 1 if any lesson has a problem.
"""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path


class TopItems(HTMLParser):
    """Counts the <li> items of the outermost <ol>."""

    def __init__(self):
        super().__init__()
        self.stack, self.top = [], 0

    def handle_starttag(self, t, a):
        if t == "li" and self.stack == ["ol"]:
            self.top += 1
        if t in ("ol", "ul"):
            self.stack.append(t)

    def handle_endtag(self, t):
        if t in ("ol", "ul") and self.stack:
            self.stack.pop()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("course_dir")
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--site")
    a = ap.parse_args()
    course = Path(a.course_dir)
    site = Path(a.site) if a.site else course / "site"
    data = json.loads((site / "course.json").read_text())
    want, bad = set(a.ids), 0
    for l in data["lessons"]:
        if (want and l["id"] not in want) or not l["ready"]:
            continue
        f = sorted((course / f"part{l['part']}").glob(f"{l['id']}-*.md"))[0]
        sec = re.search(r"^## Steps\n(.*?)(?=^## |\Z)", f.read_text(), re.S | re.M)
        steps = len(re.findall(r"^\d+\. \*\*", sec.group(1), re.M)) if sec else 0
        h = re.search(r"<h2>Steps</h2>(.*?)(?=<h2>|<details class=\"hints\">|<section|\Z)", l["html"], re.S)
        p = TopItems()
        p.feed(h.group(1) if h else "")
        problems = []
        if steps and p.top != steps:
            problems.append(f"{steps} numbered steps but {p.top} list items (steps merged or split)")
        if re.search(r"<p>- |\n- <code>", l["html"]):
            problems.append("run-on bullet list (missing blank line before a list)")
        if re.search(r"[^>\s]\s*\n<strong>\d+\. ", l["html"]):
            problems.append("a bold step header glued to the previous paragraph")
        if "FIGTOKEN" in l["html"] or "???" in l["html"]:
            problems.append("leftover placeholder or ??? marker")
        print(l["id"], "OK" if not problems else "; ".join(problems))
        bad += bool(problems)
    for k, m in data.get("maps", {}).items():
        if "FIGTOKEN" in m["html"] or "???" in m["html"]:
            print(k, "leftover placeholder or ??? marker")
            bad += 1
    print("problems:", bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
