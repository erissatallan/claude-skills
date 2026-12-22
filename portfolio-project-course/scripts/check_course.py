"""Consistency checks for a course built with this skill (lessons in part*/, maps/*.md and OUTLINE.md titles for names).

Usage:
  python3 check_course.py <course-dir> [--map provider-map.json --link-regex REGEX] [--banned "A,B"] [--max-block 25]

--map is a JSON file {course_slug: {lesson_slug: description}}; --link-regex must capture (course, lesson)
from a URL. Defaults fit Ultralytics Academy. Repeat --map/--link-regex pairs for several providers.
Exit code 1 if any problem is found.
"""
import argparse
import glob
import json
import re
import sys
from pathlib import Path

SECTIONS = ["## Why this lesson", "## Read first", "## What you will build", "## Steps", "## Hints",
            "## Checkpoint", "## Common traps", "## Explain it in an interview", "## Commit"]
DEFAULT_RE = r"academy\.ultralytics\.com/courses/([a-z0-9-]+)/([a-z0-9-]+)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("course_dir")
    ap.add_argument("--map", action="append", default=[])
    ap.add_argument("--link-regex", action="append", default=[])
    ap.add_argument("--banned", default="")
    ap.add_argument("--max-block", type=int, default=25)
    a = ap.parse_args()
    files = sorted(glob.glob(str(Path(a.course_dir) / "part*" / "*.md")))
    banned = [b.strip() for b in a.banned.split(",") if b.strip()]
    maps = [(json.loads(Path(m).read_text()), (a.link_regex[i] if i < len(a.link_regex) else DEFAULT_RE))
            for i, m in enumerate(a.map)]
    problems, alltext = [], ""
    for f in files:
        t = Path(f).read_text()
        alltext += t
        n = Path(f).name.split("-")[0]
        miss = [s[3:] for s in SECTIONS if s not in t]
        if miss:
            problems.append(f"{n}: missing sections {miss}")
        if "\u2014" in t:
            problems.append(f"{n}: em dash")
        for b in banned:
            # whole words only: a short name such as "Ada" must not match "adapter"
            if re.search(r"(?<![A-Za-z0-9])" + re.escape(b) + r"(?![A-Za-z0-9])", t, re.I):
                problems.append(f"{n}: banned name '{b}'")
        # verified reference code (collapsed "??? solution" blocks, or a "## Solution" section) has no length limit
        kept, skip = [], None
        for line in t.split("\n"):
            ind = len(line) - len(line.lstrip())
            if skip is not None and (not line.strip() or ind > skip):
                continue
            skip = ind if line.lstrip().startswith('??? solution "') else None
            if skip is None:
                kept.append(line)
        outside = re.sub(r"^## Solution\n.*?(?=^## |\Z)", "", "\n".join(kept), flags=re.S | re.M)
        for m in re.finditer(r"^## Steps\n(.*?)(?=^## )", outside, re.S | re.M):
            seen_step = False
            for line in m.group(1).split("\n"):
                if re.match(r"^\d+\. \*\*", line):
                    seen_step = True
                elif seen_step and line.strip() and not line.startswith(" "):
                    problems.append(f"{n}: unindented text inside a numbered step (the list breaks; indent 4 spaces)")
                    break
        for lang, blk in re.findall(r"```([^\n]*)\n(.*?)```", outside, re.S):
            # diagrams (```flow specs, ```figure SVG) are pictures, not code to type
            if lang.strip() in ("flow", "figure", "lessons"):
                continue
            if blk.count("\n") > a.max_block:
                problems.append(f"{n}: code block over {a.max_block} lines outside a Solution section")
        for mp, rx in maps:
            for c, l in re.findall(rx, t):
                if l not in mp.get(c, {}):
                    problems.append(f"{n}: link to unknown lesson {c}/{l}")
    # maps (project and part views) are published too: same em dash and name rules
    for f in sorted(glob.glob(str(Path(a.course_dir) / "maps" / "*.md"))):
        t = Path(f).read_text()
        n = "maps/" + Path(f).name
        if "\u2014" in t:
            problems.append(f"{n}: em dash")
        for b in banned:
            if re.search(r"(?<![A-Za-z0-9])" + re.escape(b) + r"(?![A-Za-z0-9])", t, re.I):
                problems.append(f"{n}: banned name '{b}'")
    # OUTLINE.md's lesson rows and part headings become the page's titles: same name rule for those lines only
    outline = Path(a.course_dir) / "OUTLINE.md"
    if outline.exists():
        for i, line in enumerate(outline.read_text().splitlines(), start=1):
            if not (line.startswith("| ") or line.startswith("### Part")):
                continue
            for b in banned:
                if re.search(r"(?<![A-Za-z0-9])" + re.escape(b) + r"(?![A-Za-z0-9])", line, re.I):
                    problems.append(f"OUTLINE.md line {i}: banned name '{b}'")
    print(f"{len(files)} lesson files")
    for mp, rx in maps:
        found = set(re.findall(rx, alltext))
        for c, items in mp.items():
            cited = [k for k in items if (c, k) in found]
            print(f"coverage {c}: {len(cited)}/{len(items)}; not cited: {', '.join(k for k in items if k not in cited) or 'none'}")
    for p in problems:
        print("PROBLEM", p)
    print("OK" if not problems else f"{len(problems)} problem(s)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
