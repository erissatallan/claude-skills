"""Consistency checks for a course built with this skill.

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
        if "—" in t:
            problems.append(f"{n}: em dash")
        for b in banned:
            if b.lower() in t.lower():
                problems.append(f"{n}: banned name '{b}'")
        # an optional "## Solution" section holds verified reference code in collapsed blocks: no length limit
        outside = re.sub(r"^## Solution\n.*?(?=^## |\Z)", "", t, flags=re.S | re.M)
        for blk in re.findall(r"```[^\n]*\n(.*?)```", outside, re.S):
            if blk.count("\n") > a.max_block:
                problems.append(f"{n}: code block over {a.max_block} lines outside a Solution section")
        for mp, rx in maps:
            for c, l in re.findall(rx, t):
                if l not in mp.get(c, {}):
                    problems.append(f"{n}: link to unknown lesson {c}/{l}")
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
