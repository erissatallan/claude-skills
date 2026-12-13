"""Put each lesson's reference code into the step that writes it, as collapsed blocks.

usage: python3 embed_solutions.py <course-dir> <reference-repo>
Map: <course-dir>/solutions.json  {"1.1": {"src/pkg/geometry.py": 3, ...}, ...}  (file -> step number)
Each file is shown as it is at git tag lesson-<id> in the reference repo.
Placement: inside the numbered step given in the map (the step after which the file is complete), indented to
sit within that step. Files mapped to null go into a closing "## Solution" section before "## Checkpoint".
Re-running removes the old blocks first, so it is safe to repeat.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
REF = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else HERE.parent / "reference"
LANG = {".py": "python", ".yaml": "yaml", ".yml": "yaml", ".toml": "toml", ".sql": "sql", ".sh": "bash",
        ".html": "html", ".j2": "html", ".json": "json", ".md": "markdown", ".csv": "text", ".plist": "xml"}
STEP = re.compile(r"^(?:(\d+)\.\s|\*\*(\d+)\.)")


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REF), *args], check=True, capture_output=True, text=True).stdout


def block(tag: str, path: str, indent: int) -> list[str]:
    pad = " " * indent
    lang = LANG.get(Path(path).suffix, "text")
    text = git("show", f"{tag}:{path}").rstrip("\n")
    body = [(pad + "    " + line) if line else "" for line in text.splitlines()]
    fence = "````" if "```" in text else "```"  # a file with its own code fences (a README) needs a longer fence
    return ["", f'{pad}??? solution "{path}"', f"{pad}    {fence}{lang}", *body, f"{pad}    {fence}", ""]


def strip_old(lines: list[str]) -> list[str]:
    """Remove earlier solution blocks and the closing Solution section."""
    out, skip_indent = [], None
    for line in lines:
        if skip_indent is not None:
            if not line.strip() or len(line) - len(line.lstrip()) > skip_indent:
                continue
            skip_indent = None
        if line.lstrip().startswith('??? solution "'):
            skip_indent = len(line) - len(line.lstrip())
            while out and not out[-1].strip():
                out.pop()
            continue
        out.append(line)
    text = re.sub(r"^## Solution\n.*?(?=^## )", "", "\n".join(out), flags=re.S | re.M)
    return text.split("\n")


def embed(md: Path, lesson: str, paths: dict) -> str:
    tag = f"lesson-{lesson}"
    lines = strip_old(md.read_text().split("\n"))
    start = lines.index("## Steps") + 1
    end = next(i for i in range(start, len(lines)) if lines[i].startswith("## "))
    steps = []  # (first line, last line exclusive, indent)
    for i in range(start, end):
        m = STEP.match(lines[i])
        if m:
            indent = 4 if m.group(1) else 0  # Markdown needs 4 spaces to nest a block in a list item
            steps.append([i, end, indent])
    for a, b in zip(steps, steps[1:]):
        a[1] = b[0]
    by_number = {int(lines[st[0]].split(".")[0].strip("*")): st for st in steps}
    inserts, leftovers = {}, []
    for p, spec in paths.items():
        # spec is a step number, or {"step": N, "ref": "<commit>"} to show a later fix of the same file
        step, ref = (spec.get("step"), spec.get("ref", tag)) if isinstance(spec, dict) else (spec, tag)
        st = by_number.get(step) if isinstance(step, int) else None
        if st is None:
            leftovers.append(p)
        else:
            inserts.setdefault(st[1], []).extend(block(ref, p, st[2]))
    for key in sorted(inserts, reverse=True):
        at = key
        while at > 0 and not lines[at - 1].strip():
            at -= 1
        lines[at:at] = inserts[key]
    text = "\n".join(lines)
    if leftovers:
        date = git("log", "-1", "--format=%cs", tag).strip()
        sec = ["## Solution", f"Reference versions at the end of this lesson; they passed its tests on {date}."]
        for p in leftovers:
            sec += block(tag, p, 0)
        text = text.replace("## Checkpoint", "\n".join(sec).rstrip() + "\n\n## Checkpoint", 1)
    return text


def main() -> None:
    mapping = json.loads((HERE / "solutions.json").read_text())
    # optional lesson filter: ids or prefixes, e.g. --only 4.5 4.6 or --only 4. (default: every mapped lesson)
    only = sys.argv[sys.argv.index("--only") + 1:] if "--only" in sys.argv else []
    for lesson, paths in mapping.items():
        if only and not any(lesson == o or lesson.startswith(o) for o in only):
            continue
        md = next((HERE / f"part{lesson.split('.')[0]}").glob(f"{lesson}-*.md"))
        old, new = md.read_text(), embed(md, lesson, paths)
        if new != old:  # never rewrite a lesson that did not change: another session may be editing it
            md.write_text(new)
            print(f"{lesson}: {len(paths)} files -> {md.name}")


if __name__ == "__main__":
    main()
