"""Turn a short text spec into an inline SVG flow diagram (left-to-right, plus a top-to-bottom copy for phones).

Spec, one item per line (blank lines and lines starting with # are ignored):

    caption: One sentence that says what the picture shows.
    frame [data] One frame|BGR array          node: id, [kind], label ("|" breaks the line)
    l1_1 [code] 1.1|Detector @ #l-1-1         a node that links somewhere (" @ #hash" at the end)
    det [ai] Detector.predict|YOLO26
    frame -> det : pixels                     edge with an optional label ("|" breaks it)
    det ~> drop : below conf                  failure or fallback edge (drawn dashed, coral)

Kinds: code (outlined), ai (filled, tagged AI), store (cylinder), data (pill), person (dashed),
ext (outside the machine), fail (coral), here (highlighted). Colours come from page CSS classes
(.fl-*), so the SVG follows the light and dark theme. Layout: nodes are ranked by longest path
from the sources; long edges get bend points so they do not cross boxes.

Usage from build.py:  flowmap.render(spec_text, uid="f3")  ->  "<figure ...>...</figure>"
Preview for checking: python3 flowmap.py spec.txt out_dir   (writes lr.svg and tb.svg with inline colours)
"""
import html
import re
import sys
from pathlib import Path

KINDS = {"code", "ai", "store", "data", "person", "ext", "fail", "here"}
CH = 6.9           # average glyph width at 12.5px, a little generous
LINE = 15          # label line height
PAD_X, PAD_Y = 14, 10
NODE_RE = re.compile(r"^([A-Za-z_][\w.-]*)\s*\[(\w+)\]\s*(.+)$")
EDGE_RE = re.compile(r"^([A-Za-z_][\w.-]*)\s*(->|~>)\s*([A-Za-z_][\w.-]*)\s*(?::\s*(.*))?$")


def esc(s):
    return html.escape(s, quote=True)


def parse(spec):
    nodes, edges, caption = {}, [], ""
    for raw in spec.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.lower().startswith("caption:"):
            caption = line.split(":", 1)[1].strip()
            continue
        m = EDGE_RE.match(line)
        if m:
            a, kind, b, label = m.groups()
            edges.append({"a": a, "b": b, "fail": kind == "~>", "label": (label or "").strip()})
            continue
        m = NODE_RE.match(line)
        if m:
            nid, kind, label = m.groups()
            link = None
            if " @ #" in label:
                label, link = label.rsplit(" @ ", 1)
            if kind not in KINDS:
                raise ValueError(f"unknown kind [{kind}] in: {line}")
            nodes[nid] = {"id": nid, "kind": kind, "lines": [p.strip() for p in label.split("|")], "link": link}
            continue
        raise ValueError(f"cannot read flow line: {line}")
    for e in edges:
        for end in (e["a"], e["b"]):
            if end not in nodes:
                raise ValueError(f"edge uses undefined node '{end}'")
    if not caption:
        raise ValueError("flow spec needs a caption: line")
    return nodes, edges, caption


def layout(nodes, edges):
    """Rank by longest path, add dummy points on long edges, order each rank by barycentre."""
    order = list(nodes)
    rank = {n: 0 for n in order}
    for _ in range(len(order)):
        changed = False
        for e in edges:
            if rank[e["b"]] < rank[e["a"]] + 1:
                rank[e["b"]] = rank[e["a"]] + 1
                changed = True
        if not changed:
            break
    else:
        raise ValueError("flow has a cycle; draw back edges as notes instead")
    ranks = {}
    for n in order:
        ranks.setdefault(rank[n], []).append(n)
    # chains of dummy points for edges that skip ranks
    chains = []
    for i, e in enumerate(edges):
        ra, rb = rank[e["a"]], rank[e["b"]]
        chain = [e["a"]]
        for r in range(ra + 1, rb):
            d = f"_d{i}_{r}"
            rank[d] = r
            ranks[r].append(d)
            chain.append(d)
        chain.append(e["b"])
        chains.append(chain)
    preds = {}
    for chain in chains:
        for u, v in zip(chain, chain[1:]):
            preds.setdefault(v, []).append(u)
    for _ in range(3):
        for r in sorted(ranks)[1:]:
            prev = {n: i for i, n in enumerate(ranks[r - 1])}
            def bary(n, r=r, prev=prev):
                ps = [prev[p] for p in preds.get(n, []) if p in prev]
                return sum(ps) / len(ps) if ps else ranks[r].index(n)
            ranks[r].sort(key=bary)
    return rank, ranks, chains


def size(node):
    w = max(len(s) for s in node["lines"]) * CH + 2 * PAD_X
    if node["kind"] == "ai":
        w += 22
    h = len(node["lines"]) * LINE + 2 * PAD_Y
    if node["kind"] == "store":
        h += 10
    return w, h


def draw(nodes, edges, caption, uid, vertical, inline_colours=False):
    rank, ranks, chains = layout(nodes, edges)
    sizes = {n: size(nodes[n]) for n in nodes}
    nw = max(w for w, _ in sizes.values())
    nw = max(nw, 96)
    label_len = max([max((len(p) for p in e["label"].split("|")), default=0) for e in edges] or [0])
    label_lines = max([len(e["label"].split("|")) for e in edges if e["label"]] or [0])
    if not vertical:
        gap_main = max(44, label_len * 6.3 + 22)        # between ranks (x)
        gap_cross = 18                                   # within a rank (y)
    else:
        gap_main = max(34, label_lines * 14 + 20)        # between ranks (y)
        gap_cross = 16                                   # within a rank (x)
    pos = {}
    # cross-axis extent of each rank
    def cross(n):
        if n.startswith("_d"):
            return 24
        return sizes[n][1] if not vertical else nw
    extents = {r: sum(cross(n) for n in ns) + gap_cross * (len(ns) - 1) for r, ns in ranks.items()}
    full = max(extents.values())
    main_step = (nw if not vertical else max(h for _, h in sizes.values())) + gap_main
    for r, ns in ranks.items():
        c = (full - extents[r]) / 2
        for n in ns:
            ext = cross(n)
            m = r * main_step
            if not vertical:
                pos[n] = (m + nw / 2, c + ext / 2)
            else:
                rowh = max(h for _, h in sizes.values())
                pos[n] = (c + ext / 2, m + rowh / 2)
            c += ext + gap_cross
    margin = 6
    if not vertical:
        W = (max(ranks) + 1) * main_step - gap_main + 2 * margin
        H = full + 2 * margin
    else:
        rowh = max(h for _, h in sizes.values())
        W = full + 2 * margin
        H = (max(ranks) + 1) * main_step - gap_main + 2 * margin
    ox = oy = margin
    out, labels, extra = [], [], []

    def box(n):
        x, y = pos[n]
        w, h = (nw, sizes[n][1])
        return x - w / 2 + ox, y - h / 2 + oy, w, h

    # edges first, so boxes sit on top
    for e, chain in zip(edges, chains):
        pts = []
        for i, n in enumerate(chain):
            x, y = pos[n]
            x += ox
            y += oy
            if n.startswith("_d"):
                # pass straight through the skipped rank, so the bend happens in the gaps
                half = (nw / 2) if not vertical else (max(hh for _, hh in sizes.values()) / 2)
                pts += [(x - half, y), (x + half, y)] if not vertical else [(x, y - half), (x, y + half)]
                continue
            bx, by, w, h = box(n)
            if i == 0:
                pts.append((bx + w, y) if not vertical else (x, by + h))
            else:
                pts.append((bx - 2, y) if not vertical else (x, by - 2))
        d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if not vertical:
                mx = (x0 + x1) / 2
                d += f" C{mx:.1f} {y0:.1f} {mx:.1f} {y1:.1f} {x1:.1f} {y1:.1f}"
            else:
                my = (y0 + y1) / 2
                d += f" C{x0:.1f} {my:.1f} {x1:.1f} {my:.1f} {x1:.1f} {y1:.1f}"
        cls = "fl-e fail" if e["fail"] else "fl-e"
        out.append(f'<path class="{cls}" d="{d}" fill="none" marker-end="url(#{uid}{"f" if e["fail"] else "a"})"/>')
        if e["label"]:
            (x0, y0), (x1, y1) = pts[0], pts[1]
            # on the curve; in tall layouts nearer the child, where sibling arrows have spread apart
            # arrows that meet: label near the start; arrows that split: near the end
            fan_in = sum(1 for o in edges if o["b"] == e["b"]) > 1
            fan_out = sum(1 for o in edges if o["a"] == e["a"]) > 1
            t = 0.28 if fan_in else 0.72 if fan_out else 0.5
            b = 3 * t * t - 2 * t ** 3          # how far along the cross axis a cubic with flat ends has moved
            if not vertical:
                lx, ly = x0 + (x1 - x0) * t, y0 + (y1 - y0) * b
            else:
                lx, ly = x0 + (x1 - x0) * b, y0 + (y1 - y0) * t
            parts = e["label"].split("|")
            lw = max(len(p) for p in parts) * 6.3 + 8
            lh = len(parts) * 13 + 4
            labels.append(f'<rect class="fl-lb" x="{lx - lw / 2:.1f}" y="{ly - lh / 2:.1f}" width="{lw:.1f}" height="{lh:.1f}" rx="3"/>')
            extra.append((lx - lw / 2, ly - lh / 2, lx + lw / 2, ly + lh / 2))
            for i, p in enumerate(parts):
                ty = ly - lh / 2 + 13 + i * 13 - 1
                labels.append(f'<text class="fl-lt{" fail" if e["fail"] else ""}" x="{lx:.1f}" y="{ty:.1f}" text-anchor="middle">{esc(p)}</text>')
    out.extend(labels)
    for n in nodes:
        node = nodes[n]
        k = node["kind"]
        bx, by, w, h = box(n)
        g = [f'<g class="fl-n k-{k}" data-id="{esc(n)}">']
        if k == "store":
            ry = 6
            g.append(f'<path class="fl-s" d="M{bx:.1f} {by + ry:.1f} a{w / 2:.1f} {ry} 0 0 1 {w:.1f} 0 v{h - 2 * ry:.1f} a{w / 2:.1f} {ry} 0 0 1 {-w:.1f} 0 z"/>')
            g.append(f'<path class="fl-s" d="M{bx:.1f} {by + ry:.1f} a{w / 2:.1f} {ry} 0 0 0 {w:.1f} 0" fill="none"/>')
            ty0 = by + ry + 4
        else:
            rx = 14 if k in ("data", "person") else 6
            g.append(f'<rect class="fl-s" x="{bx:.1f}" y="{by:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}"/>')
            ty0 = by
        if k == "ai":
            g.append(f'<text class="fl-tag" x="{bx + w - 8:.1f}" y="{by + 13:.1f}" text-anchor="end">AI</text>')
        lines = node["lines"]
        inner = h - (ty0 - by) - (0 if k != "store" else 0)
        start = ty0 + (inner - len(lines) * LINE) / 2 + 11.5
        for i, s in enumerate(lines):
            cls = "fl-t b" if i == 0 else "fl-t"
            g.append(f'<text class="{cls}" x="{bx + w / 2:.1f}" y="{start + i * LINE:.1f}" text-anchor="middle">{esc(s)}</text>')
        g.append("</g>")
        if node["link"]:
            g = [f'<a href="{esc(node["link"])}">'] + g + ["</a>"]
        out.append("".join(g))
    defs = (f'<defs><marker id="{uid}a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0 0L10 5L0 10z" class="fl-ah"/></marker>'
            f'<marker id="{uid}f" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0 0L10 5L0 10z" class="fl-ah fail"/></marker></defs>')
    minx = min([0] + [a for a, _, _, _ in extra]) - 2
    miny = min([0] + [b for _, b, _, _ in extra]) - 2
    W = max([W] + [c + 2 for _, _, c, _ in extra]) - minx
    H = max([H] + [d + 2 for _, _, _, d in extra]) - miny
    style = f"<style>{PREVIEW_CSS}</style>" if inline_colours else ""
    cls = "tb" if vertical else "lr"
    return (f'<svg class="{cls}" viewBox="{minx:.0f} {miny:.0f} {W:.0f} {H:.0f}"{f' width="{W:.0f}"' if inline_colours else ""} role="img" aria-label="{esc(caption)}" '
            f'xmlns="http://www.w3.org/2000/svg">{style}{defs}{"".join(out)}</svg>'), W


def render(spec, uid="f"):
    """Return one <figure>: left-to-right when it fits a reading column, else top-to-bottom.

    Each <svg> scales down to the column but never below 70% (the figure scrolls sideways instead),
    so labels stay readable on a phone.
    """
    nodes, edges, caption = parse(spec)
    lr, lw = draw(nodes, edges, caption, uid + "l", vertical=False)
    tb, tw = draw(nodes, edges, caption, uid + "t", vertical=True)
    if lw <= 760:
        svg, w = lr, lw
    else:
        svg, w = tb, tw
    svg = svg.replace("<svg ", f'<svg style="width:100%;max-width:{w:.0f}px;min-width:{w * 0.7:.0f}px;height:auto" ', 1)
    return f'<figure class="flow"><div class="scroll">{svg}</div><figcaption>{esc(caption)}</figcaption></figure>'


# Used only for previews outside the page (qlmanage). The page defines the same classes in index.html.
PREVIEW_CSS = (
    "text{font:12.5px Inter,Helvetica,sans-serif;fill:#10201c}.b{font-weight:600}"
    ".fl-s{fill:#fff;stroke:#10201c;stroke-width:1.4}.k-ai .fl-s{fill:#00463c;stroke:#00463c}.k-ai text{fill:#fff}"
    ".fl-tag{font-size:10px;font-weight:700}.k-store .fl-s{fill:#f2f7f0}.k-data .fl-s{fill:#f2f7f0;stroke:#5a6b66}"
    ".k-person .fl-s{stroke-dasharray:5 4}.k-ext .fl-s{stroke-dasharray:1.5 3;stroke-width:2}"
    ".k-fail .fl-s{stroke:#d9483a}.k-fail text{fill:#d9483a}.k-here .fl-s{stroke:#00695a;stroke-width:3;fill:#e6f5c8}"
    ".fl-e{stroke:#5a6b66;stroke-width:1.4}.fl-e.fail{stroke:#d9483a;stroke-dasharray:5 4}"
    ".fl-ah{fill:#5a6b66}.fl-ah.fail{fill:#d9483a}.fl-lb{fill:#fff}.fl-lt{font-size:11.5px;fill:#5a6b66}.fl-lt.fail{fill:#d9483a}"
)


if __name__ == "__main__":
    spec = Path(sys.argv[1]).read_text()
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    nodes, edges, caption = parse(spec)
    for vertical, name in ((False, "lr"), (True, "tb")):
        svg, _ = draw(nodes, edges, caption, "p", vertical, inline_colours=True)
        (out / f"{name}.svg").write_text(svg)
    print("wrote", out / "lr.svg", out / "tb.svg")
