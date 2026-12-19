"""Put each lesson's reference code into the step that writes it, as collapsed blocks.

usage: python3 embed_solutions.py <course-dir> <reference-repo>
Map: <course-dir>/solutions.json  {"1.1": {"src/pkg/geometry.py": 3, ...}, ...}  (file -> step number)
Each file is shown as it is at git tag lesson-<id> in the reference repo.
Placement: inside the numbered step given in the map (the step after which the file is complete), indented to
sit within that step. Files mapped to null go into a closing "## Solution" section before "## Checkpoint".
Re-running removes the old blocks first, so it is safe to repeat. A file written across several steps can also
show part of it earlier: key "path#part" with {"step": N, "until": "<line it stops before>"} or
{"step": N, "only": ["ClassName", "function_name"]} (the header plus those top-level definitions; header imports and constants the
selected code does not use are dropped, in "until" parts too, so a part never imports what a later step writes). Extra keys:
"drop": ["from pkg.later import x"] removes lines starting with that text (code from a later step), and
"note": "skip the second branch until step 7" adds a short label to the block's title.
{"step": N, "parser": "parity"} (or a list of names) shows only the lines in main() that register that subcommand (the learner adds a
command's function and its parser in the same step; main() itself may register later commands too).
"""

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
REF = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else HERE.parent / "reference"
LANG = {".py": "python", ".yaml": "yaml", ".yml": "yaml", ".toml": "toml", ".sql": "sql", ".sh": "bash",
        ".html": "html", ".ts": "typescript", ".tsx": "tsx", ".js": "javascript", ".jsx": "jsx", ".css": "css",
        ".tf": "hcl", ".hcl": "hcl", ".ini": "ini", ".conf": "nginx", ".dockerfile": "dockerfile", ".j2": "html", ".json": "json", ".md": "markdown", ".csv": "text", ".plist": "xml"}
NAMES = {"Dockerfile": "dockerfile", "Makefile": "makefile", ".env.example": "ini"}  # files with no telling suffix
STEP = re.compile(r"^(?:(\d+)\.\s|\*\*(\d+)\.)")


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REF), *args], check=True, capture_output=True, text=True).stdout


def top_level_parts(text: str, names: list[str]) -> str:
    """The named top-level defs and classes (with their decorators and leading comments), plus every other top-level
    statement (docstring, imports, constants anywhere in the file), in file order; then constants and imports the
    kept code does not use are dropped. A name in `names` may also be a constant to keep (one another file imports).
    The `if __name__ == "__main__"` stanza stays only when `main` is kept."""
    import ast
    lines = text.split("\n")
    tree = ast.parse(text)
    def head(i):
        # walk up over decorators (one or several lines) and comments directly above the def or class
        j = i
        while j > 0:
            prev = lines[j - 1]
            if prev.startswith(("@", "#")):
                j -= 1
                continue
            if prev.startswith((" ", "\t", ")", "]")) and prev.strip():
                # a continuation line: keep it only if it belongs to a decorator that starts higher up
                k = j - 1
                while k > 0 and lines[k].startswith((" ", "\t", ")", "]")) and lines[k].strip():
                    k -= 1
                if lines[k].startswith("@"):
                    j = k
                    continue
            break
        return j
    keep = [False] * len(lines)
    in_def = [False] * len(lines)
    found = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            first = min([node.lineno] + [d.lineno for d in node.decorator_list]) - 1
            a, b = head(first), node.end_lineno
            for k in range(a, b):
                in_def[k] = True
            if node.name in names:
                found.add(node.name)
                for k in range(a, b):
                    keep[k] = True
        elif (isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
              and isinstance(node.test.left, ast.Name) and node.test.left.id == "__name__"):
            for k in range(node.lineno - 1, node.end_lineno):
                in_def[k] = "main" not in names  # treated like a def chunk: out unless main is kept
                keep[k] = "main" in names
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            ts = node.targets if isinstance(node, ast.Assign) else [node.target]
            found |= {n.id for t in ts for n in ast.walk(t) if isinstance(n, ast.Name)} & set(names)
    for k in range(len(lines)):
        if not in_def[k]:
            keep[k] = True  # header, constants and blank lines between definitions
    missing = set(names) - found
    if missing:
        raise ValueError(f"no top-level def, class or constant named {sorted(missing)}")
    out = "\n".join(line for line, k in zip(lines, keep) if k)
    return prune_imports(prune_constants(re.sub(r"\n{4,}", "\n\n\n", out).rstrip("\n"), set(names)))


def prune_constants(text: str, keep_names: set | None = None) -> str:
    """Drop top-level assignments that the selected code does not use, directly or through another kept constant,
    so a part never shows a constant that a later step adds (pytestmark and dunder names always stay)."""
    import ast
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return text
    def refs(node):
        out = set()
        for sub in ast.walk(node):
            if isinstance(sub, ast.Name):
                out.add(sub.id)
            elif isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                out.update(re.findall(r"[A-Za-z_]\w*", sub.value))
        return out
    def targets(node):
        ts = node.targets if isinstance(node, ast.Assign) else [node.target]
        return {n.id for t in ts for n in ast.walk(t) if isinstance(n, ast.Name)}
    assigns = [n for n in tree.body if isinstance(n, (ast.Assign, ast.AnnAssign))]
    used = set()
    for n in tree.body:
        if not isinstance(n, (ast.Assign, ast.AnnAssign, ast.Import, ast.ImportFrom)):
            used |= refs(n)
    keep = {id(n) for n in assigns
            if any(t == "pytestmark" or t.startswith("__") or t in (keep_names or ()) for t in targets(n))}
    for n in assigns:
        if id(n) in keep:
            used |= refs(n)
    changed = True
    while changed:
        changed = False
        for n in assigns:
            if id(n) not in keep and targets(n) & used:
                keep.add(id(n)); used |= refs(n); changed = True
    lines = text.split("\n")
    for n in reversed([n for n in assigns if id(n) not in keep]):
        lines[n.lineno - 1:n.end_lineno] = []
    return re.sub(r"\n{4,}", "\n\n\n", "\n".join(lines))


def prune_imports(text: str) -> str:
    """Drop header imports that the kept code does not use, so a partial block never imports a module or name
    that a later step writes (copying it would fail with ImportError). Non-Python text is returned unchanged."""
    import ast
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return text
    used = set()
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        for sub in ast.walk(node):
            if isinstance(sub, ast.Name):
                used.add(sub.id)
            elif isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                used.update(re.findall(r"[A-Za-z_]\w*", sub.value))  # names in string annotations
    lines = text.split("\n")
    for node in reversed([n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]):
        if isinstance(node, ast.ImportFrom) and node.module == "__future__":
            continue
        keep = [a for a in node.names if (a.asname or a.name.split(".")[0]) in used]
        if len(keep) == len(node.names):
            continue
        new = []
        if keep:
            node.names = keep
            new = [ast.unparse(node)]
        lines[node.lineno - 1:node.end_lineno] = new
    return re.sub(r"\n{4,}", "\n\n\n", "\n".join(lines))


def parser_lines(text: str, cmd: str) -> str:
    """The lines that register one subcommand (in main() or whichever function builds the parser): from its add_parser("<cmd>" line to the line before the
    next top-level sub.add_parser(...) or parse_args() call, with a comment saying where they go."""
    lines = text.split("\n")
    start = next((i for i, line in enumerate(lines) if re.search(r'\.add_parser\(\s*"' + re.escape(cmd) + '"', line)), None)
    if start is None:
        raise ValueError(f'no add_parser("{cmd}" line')
    end = start + 1
    while end < len(lines):
        s = lines[end].strip()
        if re.match(r"(\w+ = )?sub\.add_parser\(", s) or "parse_args(" in s or s.startswith("return "):
            break
        end += 1
    chunk = lines[start:end]
    while chunk and not chunk[-1].strip():
        chunk.pop()
    pad = lines[start][:len(lines[start]) - len(lines[start].lstrip())]
    # name the function the registration really sits in (main, build_parser, ...)
    fn = next((m.group(1) for line in reversed(lines[:start]) if (m := re.match(r"\s*def (\w+)\(", line))), "main")
    return "\n".join([f"{pad}# in {fn}(), with the other sub.add_parser blocks, before parse_args()"] + chunk)


def block(tag: str, path: str, indent: int, until: str | None = None, only: list[str] | None = None,
          drop: list[str] | None = None, note: str | None = None, parser: str | None = None) -> list[str]:
    pad = " " * indent
    lang = NAMES.get(Path(path).name) or LANG.get(Path(path).suffix, "text")
    text = git("show", f"{tag}:{path}").rstrip("\n")
    title = path
    if until:  # only the first part of the file, written in an earlier step than the rest
        lines = text.split("\n")
        cut = next((i for i, line in enumerate(lines) if line.startswith(until)), None)
        if cut is None:
            raise ValueError(f"{path} at {tag}: no line starts with {until!r}")
        text = prune_imports("\n".join(lines[:cut]).rstrip("\n"))
        title = f"{path} (first part, up to {until.strip()})"
    if only:  # only some top-level defs and classes, written in an earlier step than the rest of the file
        text = top_level_parts(text, only)
        title = f"{path} (part: {', '.join(only)})"
    if parser:  # just the subcommand's registration in main(), for a step that adds a command
        cmds = [parser] if isinstance(parser, str) else list(parser)
        parts = [parser_lines(text, c) for c in cmds]
        text = parts[0] + "".join("\n\n" + "\n".join(x.split("\n")[1:]) for x in parts[1:])  # one comment line
        title = f"{path} (in main(): the {', '.join(cmds)} parser{'s' if len(cmds) > 1 else ''})"
    if drop:  # lines that refer to code the learner writes in a later step (an import, a constant)
        kept = [line for line in text.split("\n") if not any(line.strip().startswith(d) for d in drop)]
        # nothing left to drop is fine: import pruning may already have removed the line
        text = "\n".join(kept)
    if note:
        title = f"{title[:-1]}; {note})" if title.endswith(")") else f"{title} ({note})"
    fence = "````" if "```" in text else "```"  # a file with its own code fences (a README) needs a longer fence
    body = [(pad + "    " + line) if line else "" for line in text.splitlines()]
    return ["", f'{pad}??? solution "{title}"', f"{pad}    {fence}{lang}", *body, f"{pad}    {fence}", ""]


def strip_old(lines: list[str]) -> list[str]:
    """Remove earlier solution blocks and the closing Solution section."""
    out, skip_indent = [], None
    for line in lines:
        if skip_indent is not None:
            if not line.strip() or len(line) - len(line.lstrip()) > skip_indent:
                continue
            skip_indent = None
            if out and out[-1].strip():  # keep one blank line where the removed block was (a "**8." step header
                out.append("")           # glued to the previous paragraph renders inside it)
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
    for key, spec in paths.items():
        # spec is a step number, or {"step": N, "ref": "<commit>"} to show a later fix of the same file, or
        # {"step": N, "until": "class Next"} under a key "path#part" to show only the file's first part in an
        # earlier step (a file built across several steps: the full file still goes in its last step)
        p = key.split("#", 1)[0]
        step, ref = (spec.get("step"), spec.get("ref", tag)) if isinstance(spec, dict) else (spec, tag)
        until = spec.get("until") if isinstance(spec, dict) else None
        only = spec.get("only") if isinstance(spec, dict) else None
        drop = spec.get("drop") if isinstance(spec, dict) else None
        note = spec.get("note") if isinstance(spec, dict) else None
        parser = spec.get("parser") if isinstance(spec, dict) else None
        st = by_number.get(step) if isinstance(step, int) else None
        if st is None:  # no step (null): the closing Solution section, still honouring ref and the part options
            leftovers.append((p, ref, until, only, drop, note))
        else:
            inserts.setdefault(st[1], []).extend(block(ref, p, st[2], until, only, drop, note, parser))
    for key in sorted(inserts, reverse=True):
        at = key
        while at > 0 and not lines[at - 1].strip():
            at -= 1
        lines[at:at] = inserts[key]
    text = "\n".join(lines)
    if leftovers:
        date = git("log", "-1", "--format=%cs", tag).strip()
        sec = ["## Solution", f"Reference versions at the end of this lesson; they passed its tests on {date}."]
        for p, ref, until, only, drop, note in leftovers:
            sec += block(ref, p, 0, until, only, drop, note, parser)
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
