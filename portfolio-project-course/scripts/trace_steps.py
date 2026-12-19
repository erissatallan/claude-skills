"""Trace every step of every lesson for code that is needed before it is written.

For each step, rebuild the learner's code state (the previous lesson's end state plus every solution block shown
up to this step, partial blocks applied) and report each project import and each same-file name that the code
shown so far uses but that does not exist yet. A finding means: a step needs code that no step has told the
learner to write yet, or a solution block shows a later version of a file. Read each finding against the step text;
files moved with git mv and names covered by a block's note are expected.

usage: python3 trace_steps.py <course-dir> <reference-repo>
(<course-dir> holds solutions.json, embed_solutions.py's map; the reference repo has tags lesson-<id>.)
"""
import ast, json, re, subprocess, sys, importlib.util
from pathlib import Path
COURSE = Path(sys.argv[1]).resolve()
REF = Path(sys.argv[2]).resolve()
spec = importlib.util.spec_from_file_location("emb", Path(__file__).resolve().parent / "embed_solutions.py")
emb = importlib.util.module_from_spec(spec); _argv = sys.argv; sys.argv = ["x"]; spec.loader.exec_module(emb); sys.argv = _argv
sol = json.loads((COURSE / "solutions.json").read_text())
order = [l for l in sol]  # lessons in course order (solutions.json is in order)
def git(*a): return subprocess.run(["git", "-C", str(REF), *a], capture_output=True, text=True).stdout
def show(ref, path): return git("show", f"{ref}:{path}")
def files_at(ref): return [p for p in git("ls-tree", "-r", "--name-only", ref).split("\n") if p.endswith(".py")]
def modname(path):
    p = Path(path)
    parts = list(p.with_suffix("").parts)
    if "src" in parts: parts = parts[parts.index("src") + 1:]
    if parts[-1] == "__init__": parts = parts[:-1]
    return ".".join(parts)
def top_names(src):
    try: t = ast.parse(src)
    except SyntaxError: return None
    names = set()
    for n in t.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): names.add(n.name)
        elif isinstance(n, (ast.Assign, ast.AnnAssign)):
            for tg in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                for x in ast.walk(tg):
                    if isinstance(x, ast.Name): names.add(x.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names: names.add((a.asname or a.name).split(".")[0])
        elif isinstance(n, (ast.If, ast.Try, ast.With)):
            for x in ast.walk(n):
                if isinstance(x, (ast.FunctionDef, ast.ClassDef)): names.add(x.name)
                if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store): names.add(x.id)
    return names
def spec_of(v):
    if isinstance(v, dict): return v.get("step"), v
    return v, {}
findings = []
prev_state = {}  # path -> source text (end state of previous lesson)
for i, lid in enumerate(order):
    tag = f"lesson-{lid}"
    # end state of the previous lesson: every .py at the previous tag
    if i > 0:
        pt = f"lesson-{order[i-1]}"
        prev_state = {p: None for p in files_at(pt)}
        prev_tag = pt
    else:
        prev_tag = "lesson-0.2"; prev_state = {p: None for p in files_at(prev_tag)}
    def prev_src(p): return show(prev_tag, p)
    entries = []
    for key, v in sol[lid].items():
        step, d = spec_of(v)
        if not isinstance(step, int) or d.get("parser"): continue  # a parser excerpt is a slice of main(), not a module
        path = key.split("#")[0]
        if not path.endswith(".py"): continue
        ref = d.get("ref", tag)
        txt = show(ref, path)
        if d.get("until"):
            ls = txt.split("\n"); cut = next(k for k, l in enumerate(ls) if l.startswith(d["until"])); txt = "\n".join(ls[:cut])
        if d.get("only"): txt = emb.top_level_parts(txt, d["only"])
        if d.get("drop"): txt = "\n".join(l for l in txt.split("\n") if not any(l.strip().startswith(x) for x in d["drop"]))
        entries.append((step, path, txt, key))
    steps = sorted({e[0] for e in entries})
    modules_all = {modname(p): p for p in files_at(tag)}
    for s in steps:
        state = {}
        for st, path, txt, key in sorted(entries, key=lambda e: e[0]):
            if st <= s: state[path] = txt   # later (fuller) blocks of the same file override
        shown_now = [(path, txt, key) for st, path, txt, key in entries if st == s]
        def names_of(path):
            have, known = set(), False
            if path in prev_state:
                known = True; have |= top_names(prev_src(path)) or set()
            for st2, p2, t2, k2 in entries:
                if p2 == path and st2 <= s:
                    known = True; have |= top_names(t2) or set()
            return have if known else None
        for path, txt, key in shown_now:
            try: t = ast.parse(txt)
            except SyntaxError as e:
                findings.append((lid, s, key, f"shown code does not parse: {e.msg} line {e.lineno}")); continue
            # 1. project imports (anywhere, including inside functions)
            for n in ast.walk(t):
                if isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
                    mod = n.module
                    target = modules_all.get(mod)
                    if target is None: continue  # third-party or not a project module
                    have = names_of(target)
                    if have is None:
                        if target.endswith("__init__.py") and not show(tag, target).strip(): continue  # empty package file from uv init
                        findings.append((lid, s, key, f"imports {mod}, a file not written yet at this step")); continue
                    for a in n.names:
                        sub = f"{mod}.{a.name}"
                        if a.name not in have and sub not in modules_all:
                            findings.append((lid, s, key, f"imports {a.name} from {mod}, not written yet at this step"))
            # 2. bare names used in the shown code that the full file defines but the shown part does not
            full = show(dict(e for e in [(k, v) for k, v in [(key, None)]]) and (spec_of(sol[lid][key])[1].get("ref", tag)) or tag, path)
            fulln = top_names(full) or set(); shown = top_names(txt) or set()
            used = {x.id for x in ast.walk(t) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load)}
            missing = sorted((used & fulln) - (names_of(path) or set()))
            if missing:
                findings.append((lid, s, key, f"uses {', '.join(missing)}, defined later in the same file"))
for f in findings: print(f"{f[0]} step {f[1]} | {f[2]} | {f[3]}")
print(len(findings), "findings")
