"""Fix Markdown list structure in lessons (Python-Markdown is strict).

1. A list needs a blank line before it, or it renders as one run-on paragraph (also a bullet list right
   after a code fence), and a numbered step needs a blank line after the previous step's indented content.
2. Content inside a numbered step ("N. **Title**") must be indented at least 4 spaces, or the list ends and
   the next step restarts at 1. Each block (a fenced code block, or a run of non-blank lines) whose first line
   is indented less than 4 is shifted as a whole; blocks already at 4 or more are left alone.
Run before embed_solutions.py (it ignores solution blocks, which the embed script rewrites anyway).
usage: python3 normalize_lists.py <course-dir>   (edits <course-dir>/part*/*.md in place)
"""
import re
from pathlib import Path

ITEM = re.compile(r"^\d+\. ")
STEP = re.compile(r"^\d+\. \*\*")


def indent(line: str) -> int:
    return len(line) - len(line.lstrip())


def blank_before_lists(lines: list[str]) -> list[str]:
    out, fence = [], None
    for line in lines:
        prev = out[-1] if out else ""
        st = line.lstrip()
        if fence is None:
            if ITEM.match(line) and prev.strip() and not ITEM.match(prev) and not prev.startswith(" "):
                out.append("")
            # a numbered step right after the previous step's indented content: without a blank line a loose
            # list glues the two steps together (lesson 1.1, 13 Dec)
            elif STEP.match(line) and prev.strip() and prev.startswith(" "):
                out.append("")
            # a bold step header ("**8. Title.**" at column 0) glued to the previous paragraph renders inside it
            elif re.match(r"^\*\*\d+\. ", line) and prev.strip():
                out.append("")
            # a bullet list glued to the line above (a "Specs:" line, a closing code fence) renders as one
            # run-on paragraph: give it a blank line, unless the line above is itself a list item
            elif (re.match(r"^( *)- ", line) and prev.strip() and indent(prev) == indent(line)
                  and not re.match(r"^ *(- |\d+\. )", prev)):
                out.append("")
        if st.startswith("```"):
            ticks = len(st) - len(st.lstrip("`"))
            if fence is None:
                fence = ticks
            elif ticks >= fence and not st.strip("`").strip():
                fence = None
        out.append(line)
    return out


def indent_steps(lines: list[str]) -> list[str]:
    i = 0
    while i < len(lines):
        if not STEP.match(lines[i]):
            i += 1
            continue
        k = i + 1
        while k < len(lines) and not STEP.match(lines[k]) and not lines[k].startswith("## "):
            if not lines[k].strip():
                k += 1
                continue
            start, fence = k, lines[k].lstrip().startswith("```")
            k += 1
            if fence:  # the block runs to the closing fence
                while k < len(lines) and not lines[k].lstrip().startswith("```"):
                    k += 1
                k += 1
            else:
                while k < len(lines) and lines[k].strip() and not STEP.match(lines[k]):
                    k += 1
            if lines[start].lstrip().startswith('??? solution "'):
                continue
            shift = 4 - indent(lines[start])
            if shift > 0:
                for j in range(start, min(k, len(lines))):
                    if lines[j].strip():
                        lines[j] = " " * shift + lines[j]
        i = k
    return lines


def fix(text: str) -> str:
    return "\n".join(indent_steps(blank_before_lists(text.split("\n"))))


if __name__ == "__main__":
    import sys
    here = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
    for md in sorted(here.glob("part*/*.md")):
        old = md.read_text()
        new = fix(old)
        if new != old:
            md.write_text(new)
            print("fixed", md.name)
