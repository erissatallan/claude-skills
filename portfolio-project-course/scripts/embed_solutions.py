"""Write each lesson's "## Solution" section from the reference repo's per-lesson git tags.

usage: python3 embed_solutions.py <course-dir> <reference-repo>
Map: <course-dir>/solutions.json  {"1.1": ["src/pkg/module.py", "tests/test_x.py"], ...}
Each file is shown as it was at git tag lesson-<id> in the reference repo, in a collapsed block
(pymdownx.details "??? solution"), inserted before "## Checkpoint". Re-running replaces the section.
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


def file_at(tag: str, path: str) -> str:
    return subprocess.run(["git", "-C", str(REF), "show", f"{tag}:{path}"],
                          check=True, capture_output=True, text=True).stdout.rstrip("\n")


def section(lesson: str, paths: list[str]) -> str:
    tag = f"lesson-{lesson}"
    date = subprocess.run(["git", "-C", str(REF), "log", "-1", "--format=%cs", tag],
                          check=True, capture_output=True, text=True).stdout.strip()
    out = ["## Solution",
           f"Try each file yourself first. These are the reference versions at the end of this lesson; "
           f"they passed this lesson's tests and checkpoint on {date}. Yours may differ and still be right.", ""]
    for p in paths:
        lang = LANG.get(Path(p).suffix, "text")
        body = "\n".join(("    " + line) if line else "" for line in file_at(tag, p).splitlines())
        out += [f'??? solution "{p}"', f"    ```{lang}", body, "    ```", ""]
    return "\n".join(out).rstrip() + "\n\n"


def main() -> None:
    mapping = json.loads((HERE / "solutions.json").read_text())
    for lesson, paths in mapping.items():
        md = next((HERE / f"part{lesson.split('.')[0]}").glob(f"{lesson}-*.md"))
        text = re.sub(r"## Solution\n.*?(?=^## )", "", md.read_text(), flags=re.S | re.M)
        text = text.replace("## Checkpoint", section(lesson, paths) + "## Checkpoint", 1)
        md.write_text(text)
        print(f"{lesson}: {len(paths)} files -> {md.name}")


if __name__ == "__main__":
    main()
