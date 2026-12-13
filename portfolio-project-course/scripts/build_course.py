"""Build course.json for the course page from OUTLINE.md, the lesson files and the optional maps folder.

Usage:
  uv run --with markdown --with pymdown-extensions python build_course.py <course-dir> \
      [--title T] [--subtitle S] [--config course-config.json] [--out DIR]

<course-dir> holds OUTLINE.md, part<N>/<ID>-<slug>.md lesson files and, optionally, maps/project.md and
maps/part<N>.md. Output: <out>/course.json (default <course-dir>/site). Use --out to build into a scratch
folder for checks without touching the published site folder.

Optional config (JSON; --config, else <course-dir>/course-config.json if it exists):
  {"title": "...", "subtitle": "...",
   "lines": [{"key": "core", "name": "Core", "parts": ["0", "1"], "map": "project"},
             {"key": "p2", "name": "camera-app", "parts": ["2"]}],
   "strip": [{"group": "Start", "items": [["setup", "Workspace"], ["data", "Data"]]},
             {"group": "Core", "items": [["detect", "Detect"], ["events", "Events"]]}],
   "defaultMap": {"2": ["app"], "1.3": ["detect"]}}
- lines: several parts can share one line on the transit map. Without it, every part is its own line,
  named from the OUTLINE heading "### Part N: Name (...)". "map" (optional) is the map a line label opens;
  by default the first part of the line that has a maps/part<N>.md.
- strip: the "Where you are" strip at the top of each lesson: the project map's boxes in the order data
  travels, grouped. No strip key, no strip.
- defaultMap: strip ids for lessons that have no "Map:" line, keyed by lesson id or by part number
  (a lesson id wins over its part).

Beyond plain Markdown, lessons and maps may use:
- "Map: id1, id2" (a line under the Project line): the strip boxes this lesson builds; unknown ids fail the build;
- "```flow" fences: a diagram spec for flowmap.py (see its docstring), drawn as inline SVG;
- "```figure" fences: one hand-written <figure><svg>...</svg></figure>, passed through as is;
  both may sit inside a numbered step (indented 4 spaces): they are swapped in after Markdown runs;
- "## In plain words": wrapped in a styled box (high school, college, the one idea to keep);
- "**In short:**" paragraphs: shown as a small tinted callout;
- in maps/part<N>.md, a "```lessons" fence: a "caption:" line, then "<id> <what it produces>" per lesson; it
  becomes a diagram whose arrows come from each lesson's "Builds on:" line (redundant arrows removed).
Maps go into course.json under "maps": {"project": {...}, "part-1": {...}}; the page shows them at #project
and #part-N.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import markdown

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flowmap  # noqa: E402

PALETTE = [("#ffffff", "#2f6f62"), ("#b8e986", "#5e9a2c"), ("#5ec8e5", "#1f8fb0"),
           ("#f2c14e", "#b5871a"), ("#ff6f59", "#d9483a"), ("#c9a7ff", "#7a52c7"),
           ("#7fe0c4", "#23866b"), ("#ffa8d6", "#b44c87")]
SECTIONS_TO_FOLD = ("Hints",)
FENCE = re.compile(r"^( *)```(flow|figure|lessons)[ \t]*\n(.*?)^\1```[ \t]*$", re.M | re.S)
LID = r"\d+\.\d+"


def parse_outline(text):
    parts, rows, current = {}, [], None
    for line in text.splitlines():
        h = re.match(r"^#{2,4}\s*Part\s+(\d+)\s*[:.-]\s*(.+?)(?:\s*\(.*\))?\s*$", line)
        if h:
            current = h.group(1)
            parts[current] = h.group(2).strip()
            continue
        m = re.match(rf"^\|\s*({LID})\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(.*?)\s*\|$", line)
        if m:
            lid, title, hours, readings = m.groups()
            rows.append({"id": lid, "title": title, "hours": hours, "readings": readings})
    return parts, rows


class Figures:
    """Collects diagrams found in fences; Markdown only sees a placeholder token."""

    def __init__(self, prefix):
        self.prefix, self.items = prefix, []

    def take(self, kind, body):
        if kind == "flow":
            fig = flowmap.render(body, uid=f"{self.prefix}x{len(self.items)}")
        else:
            fig = body.strip()
            if not fig.startswith("<figure"):
                raise ValueError("a ```figure fence must hold one <figure> element")
        self.items.append(fig)
        return f"FIGTOKEN{self.prefix}x{len(self.items) - 1}X"

    def swap(self, html):
        for i, fig in enumerate(self.items):
            tok = f"FIGTOKEN{self.prefix}x{i}X"
            html = html.replace(f"<p>{tok}</p>", fig).replace(tok, fig)
        if "FIGTOKEN" in html:
            raise ValueError("a figure placeholder was not replaced")
        return html


def to_html(md_text, prefix, lessons_fence=None):
    md_text = re.sub(r"\A\s*# .*\n", "", md_text, count=1)  # the page shows the title itself
    figs = Figures(prefix)

    def fence(m):
        ind, kind, body = m.group(1), m.group(2), m.group(3)
        body = "\n".join(line[len(ind):] if line.startswith(ind) else line for line in body.splitlines())
        if kind == "lessons":
            if lessons_fence is None:
                raise ValueError("a ```lessons fence only works in maps/*.md")
            body, kind = lessons_fence(body), "flow"
        # blank lines around the token so a following list or paragraph is not glued to it
        return "\n" + ind + figs.take(kind, body) + "\n"

    md_text = FENCE.sub(fence, md_text)
    # superfences renders code blocks nested inside numbered steps; plain fenced_code turns them into inline text
    html = markdown.markdown(md_text, extensions=["tables", "pymdownx.highlight", "pymdownx.superfences", "pymdownx.details", "sane_lists"],
                             extension_configs={"pymdownx.highlight": {"use_pygments": False}})
    for name in SECTIONS_TO_FOLD:
        html = re.sub(
            rf"(<h2>{name}</h2>)(.*?)(?=<h2>|\Z)",
            lambda m: f'<details class="hints"><summary>{name} (open only when stuck)</summary>{m.group(2)}</details>',
            html, flags=re.S)
    html = re.sub(r"<h2>In plain words</h2>(.*?)(?=<h2>|\Z)",
                  lambda m: '<section class="plain"><h2>In plain words</h2>' + m.group(1) + "</section>", html, flags=re.S)
    html = html.replace("<p><strong>In short", '<p class="short"><strong>In short')
    html = html.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")
    html = figs.swap(html)
    html = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', html)
    return html


def strip_html(strip, ids, link):
    groups = []
    for g in strip:
        chips = "".join(
            (f'<a class="chip{" here" if i in ids else ""}" href="#project" data-id="{i}">{label}</a>' if link else
             f'<span class="chip{" here" if i in ids else ""}" data-id="{i}">{label}</span>')
            for i, label in g["items"])
        groups.append(f'<span class="grp"><span class="gl">{g["group"]}</span>{chips}</span>')
    return ('<nav class="where" aria-label="Where this lesson sits in the project">'
            '<span class="wl">Where you are</span>' + '<span class="sep" aria-hidden="true">›</span>'.join(groups)
            + "</nav>")


def builds_on(meta_line, ids_in_order):
    """Lesson ids a lesson builds on, with "a to b" ranges expanded and "(...)" notes dropped."""
    m = re.search(r"Builds on:\s*(.*)$", meta_line)
    if not m:
        return []
    text = re.sub(r"\([^)]*\)", "", m.group(1))
    out = []
    for a, b in re.findall(rf"({LID})(?:\s+to\s+({LID}))?", text):
        if b and a in ids_in_order and b in ids_in_order:
            i, j = ids_in_order.index(a), ids_in_order.index(b)
            out += ids_in_order[i:j + 1]
        else:
            out += [a] + ([b] if b else [])
    return out


def part_flow(body, deps, map_keys):
    """Spec for a part diagram: one box per lesson ("<id> <produces>" lines), arrows from Builds on,
    earlier parts folded into one box each, redundant arrows removed (transitive reduction)."""
    rows, caption = [], ""
    for line in body.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("caption:"):
            caption = line.split(":", 1)[1].strip()
            continue
        lid, produces = line.split(" ", 1)
        rows.append((lid, produces))
    ids = [lid for lid, _ in rows]

    def node(lid):
        return "l" + lid.replace(".", "_")
    edges, outside = set(), {}
    for lid in ids:
        for d in deps.get(lid, []):
            if d in ids:
                edges.add((node(d), node(lid)))
            else:
                p = d.split(".")[0]
                outside.setdefault(p, set()).add(d)
                edges.add((f"p{p}", node(lid)))
    succ = {}
    for a, b in edges:
        succ.setdefault(a, set()).add(b)

    def reach(a, skip):
        seen, stack = set(), [x for x in succ.get(a, ()) if (a, x) != skip]
        while stack:
            x = stack.pop()
            if x not in seen:
                seen.add(x)
                stack += succ.get(x, ())
        return seen
    edges = {(a, b) for a, b in edges if b not in reach(a, (a, b))}
    lines = [f"caption: {caption}"]
    if len(outside) > 3:
        # many earlier parts: one box, or the first row gets too wide to read
        edges = {(("pX" if a.startswith("p") and a[1:].isdigit() else a), b) for a, b in edges}
        link = " @ #project" if "project" in map_keys else ""
        lines.append(f"pX [data] From earlier parts|Parts {', '.join(sorted(outside, key=int))}{link}")
    else:
        for p in sorted(outside, key=int):
            link = f" @ #part-{p}" if f"part-{p}" in map_keys else ""
            lines.append(f"p{p} [data] From Part {p}|{', '.join(sorted(outside[p]))}{link}")
    for lid, produces in rows:
        lines.append(f"{node(lid)} [code] {lid}|{produces} @ #l-{lid.replace('.', '-')}")
    for a, b in sorted(edges):
        lines.append(f"{a} -> {b}")
    return "\n".join(lines)


def map_files(course):
    """maps/project.md -> "project", maps/part<N>.md -> "part-N"; other files are ignored."""
    out = {}
    mdir = course / "maps"
    for f in sorted(mdir.glob("*.md")) if mdir.exists() else []:
        if f.stem == "project":
            out["project"] = f
        elif re.fullmatch(r"part\d+", f.stem):
            out["part-" + f.stem[4:]] = f
        else:
            print(f"maps: skipped {f.name} (name it project.md or part<N>.md)")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("course_dir")
    ap.add_argument("--title")
    ap.add_argument("--subtitle")
    ap.add_argument("--config")
    ap.add_argument("--out", help="folder for course.json (default: <course-dir>/site)")
    a = ap.parse_args()
    course = Path(a.course_dir).resolve()
    cfg_path = Path(a.config) if a.config else course / "course-config.json"
    cfg = json.loads(cfg_path.read_text()) if cfg_path.exists() else {}
    part_names, rows = parse_outline((course / "OUTLINE.md").read_text())
    mfiles = map_files(course)

    lines = cfg.get("lines") or [{"key": f"p{p}", "name": n, "parts": [p]} for p, n in part_names.items()]
    for i, ln in enumerate(lines):
        ln.setdefault("color", PALETTE[i % len(PALETTE)][0])
        ln.setdefault("listColor", PALETTE[i % len(PALETTE)][1])
        if "map" not in ln:
            ln["map"] = next((f"part-{p}" for p in ln["parts"] if f"part-{p}" in mfiles), None)
    line_of = {p: ln["key"] for ln in lines for p in ln["parts"]}

    strip = cfg.get("strip") or []
    strip_ids = {i for g in strip for i, _ in g["items"]}
    default_map = cfg.get("defaultMap") or {}

    ids_in_order = [r["id"] for r in rows]
    lessons, deps = [], {}
    for r in rows:
        part = r["id"].split(".")[0]
        hits = sorted((course / f"part{part}").glob(f"{r['id']}-*.md"))
        meta, html, mapped = "", "", list(default_map.get(r["id"]) or default_map.get(part) or [])
        if hits:
            text = hits[0].read_text()
            m = re.search(r"^Project:.*$", text, flags=re.M)
            if m:
                meta = m.group(0).strip()
                text = text.replace(m.group(0), "", 1)
            mm = re.search(r"^Map:\s*(.+)$", text, flags=re.M)
            if mm:
                mapped = [x.strip() for x in mm.group(1).split(",") if x.strip()]
                text = text.replace(mm.group(0), "", 1)
            if strip and set(mapped) - strip_ids:
                raise SystemExit(f"{hits[0].name}: Map ids {sorted(set(mapped) - strip_ids)} are not in the config strip")
            html = (strip_html(strip, mapped, "project" in mfiles) if strip else "") + \
                to_html(text, "f" + r["id"].replace(".", "_"))
            deps[r["id"]] = builds_on(meta, ids_in_order)
        lessons.append({
            "id": r["id"], "key": "l-" + r["id"].replace(".", "-"), "part": part,
            "partName": part_names.get(part, f"Part {part}"), "line": line_of.get(part, ""),
            "title": r["title"], "hours": r["hours"], "optional": "optional" in r["title"].lower(),
            "meta": meta, "map": mapped, "ready": bool(hits), "html": html,
        })

    maps = {}
    for key, f in mfiles.items():
        text = f.read_text()
        t = re.match(r"\A\s*# (.*)", text)
        if not t:
            raise SystemExit(f"maps/{f.name}: the first line must be a '# Title'")
        part = None if key == "project" else key[5:]
        maps[key] = {"title": t.group(1).strip(), "part": part,
                     "html": to_html(text, "m" + f.stem, lessons_fence=lambda b: part_flow(b, deps, mfiles))}

    out = {
        "title": a.title or cfg.get("title", "Course"),
        "subtitle": a.subtitle or cfg.get("subtitle", ""),
        "parts": part_names, "lines": lines, "lessons": lessons, "maps": maps,
    }
    dest = Path(a.out).resolve() if a.out else course / "site"
    dest.mkdir(parents=True, exist_ok=True)
    body = json.dumps(out, ensure_ascii=False)
    (dest / "course.json").write_text(body)
    print(f"{len(lessons)} lessons, {sum(l['ready'] for l in lessons)} written, {len(lines)} lines, "
          f"maps: {', '.join(maps) or 'none'}, {len(body) // 1024} KB -> {dest / 'course.json'}")


if __name__ == "__main__":
    main()
