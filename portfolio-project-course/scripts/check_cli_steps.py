"""For every subcommand a lesson adds to an argparse CLI, check that a solution block showing its registration
(the whole file, or a {"parser": ...} block) appears at or before the first step that runs it.

A learner who writes a command's function from a partial block but never sees its add_parser lines gets
"invalid choice" when the step runs the command. trace_steps.py cannot see this (registration is a call inside
main(), not an import). The program name for a CLI file comes from [project.scripts] in the pyproject.toml files at
the lesson's tag; a file with no script entry is matched by its file name (python path/to/takes.py plan).

usage: python3 check_cli_steps.py <course-dir> <reference-repo>     (exit 1 if any problem)
"""
import json, re, subprocess, sys, importlib.util
from pathlib import Path
COURSE, REF = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
spec = importlib.util.spec_from_file_location("emb", Path(__file__).resolve().parent / "embed_solutions.py"); emb = importlib.util.module_from_spec(spec)
_a = sys.argv; sys.argv = ["x"]; spec.loader.exec_module(emb); sys.argv = _a
sol = json.loads((COURSE / "solutions.json").read_text()); order = list(sol)
git = lambda *a: subprocess.run(["git", "-C", str(REF), *a], capture_output=True, text=True).stdout
def cli_files(tag):
    return [p for p in git("grep", "-l", "add_parser(", tag, "--", "*.py").replace(tag + ":", "").split("\n") if p and "/tests/" not in "/" + p]
def names(tag, path):
    return re.findall(r'add_parser\(\s*"([\w-]+)"', git("show", f"{tag}:{path}"))
def steps_text(lid):
    md = next((COURSE / f"part{lid.split('.')[0]}").glob(f"{lid}-*.md")).read_text()
    kept, skip = [], None
    for line in md.split("\n"):  # leave out solution blocks: a usage line in a block is not a step running it
        ind = len(line) - len(line.lstrip())
        if skip is not None and (not line.strip() or ind > skip): continue
        skip = ind if line.lstrip().startswith('??? solution "') else None
        if skip is None: kept.append(line)
    md = "\n".join(kept)
    sec = re.search(r"^## Steps\n(.*?)(?=^## )", md, re.S | re.M).group(1)
    marks = [(m.start(), int(m.group(1) or m.group(2))) for m in re.finditer(r"^(?:(\d+)\.\s|\*\*(\d+)\.)", sec, re.M)]
    out = {}
    for (a, n), (b, _) in zip(marks, marks[1:] + [(len(sec), 0)]):
        out.setdefault(n, "")
        out[n] += sec[a:b]
    return out
def modname(path):
    parts = list(Path(path).with_suffix("").parts)
    if "src" in parts: parts = parts[parts.index("src") + 1:]
    return ".".join(parts)
_scripts = {}
def scripts(tag):
    """module -> console script name, from every pyproject.toml at this tag."""
    if tag not in _scripts:
        out = {}
        for pp in git("ls-tree", "-r", "--name-only", tag).split("\n"):
            if pp.endswith("pyproject.toml"):
                sec = re.search(r"^\[project\.scripts\]\n(.*?)(?=^\[|\Z)", git("show", f"{tag}:{pp}"), re.S | re.M)
                for name, target in re.findall(r'^([\w-]+)\s*=\s*"([\w.]+):', sec.group(1) if sec else "", re.M):
                    out[target] = name
        _scripts[tag] = out
    return _scripts[tag]
problems = 0
for i, lid in enumerate(order):
    tag, prev = f"lesson-{lid}", (f"lesson-{order[i-1]}" if i else "lesson-0.2")
    st = steps_text(lid)
    for path in cli_files(tag):
        new = [n for n in names(tag, path) if n not in names(prev, path)]
        if not new: continue
        # blocks of this file in this lesson that show registrations: full file, or parser excerpts
        shows = []  # (step, set of names whose add_parser line is shown)
        for key, v in sol[lid].items():
            if key.split("#")[0] != path: continue
            stp = v["step"] if isinstance(v, dict) else v
            if not isinstance(stp, int): continue
            d = v if isinstance(v, dict) else {}
            txt = git("show", f"{d.get('ref', tag)}:{path}")
            if d.get("only"): txt = emb.top_level_parts(txt, d["only"])
            if d.get("until"):
                ls = txt.split("\n"); txt = "\n".join(ls[:next(k for k, l in enumerate(ls) if l.startswith(d["until"]))])
            if d.get("parser"):
                cs = [d["parser"]] if isinstance(d["parser"], str) else d["parser"]
                txt = "\n".join(emb.parser_lines(txt, c) for c in cs)
            shows.append((stp, set(re.findall(r'add_parser\(\s*"([\w-]+)"', txt))))
        for n in new:
            # first step whose shell commands use the subcommand as a word after the program or its group
            prog = scripts(tag).get(modname(path)) or Path(path).name
            pat = re.escape(prog) + r"(?:\s+[\w-]+)?\s+" + re.escape(n) + r"\b"   # prog N, or prog <group> N
            code = {s: "\n".join(re.findall(r"```(?:bash|sh|shell|zsh|console)[^\n]*\n(.*?)```", t, re.S)) for s, t in st.items()}  # shell blocks only: a markdown or text block that merely names the command is not a run
            used = [s for s, t in sorted(code.items()) if re.search(pat, "\n".join(l for l in t.split("\n") if not l.strip().startswith("#")))]
            first = used[0] if used else None
            shown = sorted(s for s, ns in shows if n in ns)
            ok = shown and (first is None or shown[0] <= first)
            if not ok:
                problems += 1
                print(f"{lid} {path} '{n}': first run in step {first}, registration shown in steps {shown or 'none'}")
print("problems:", problems)
sys.exit(1 if problems else 0)
