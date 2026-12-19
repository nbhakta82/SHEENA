#!/usr/bin/env python3
"""Draw the model's states and moves from inputs/structure.csv. No modelling program is needed.

    python tools/draw_structure.py [STRUCTURE_CSV] [--out FILE.md] [--title "Option A"] [--picture-prefix NAME]
    python tools/draw_structure.py --self-test

The table has one row per move: from_state, to_state, driven_by (what makes the move happen) and strategies
(the strategies the move applies to, separated by ";"; empty means all). A state that is never a from_state, or whose
only move is to itself, is an end state. The strategies drawn are those named in the rows; one whose moves are all
shared (often the comparator) is named in no row, so give every strategy: --strategies "A; B". The output is a Markdown file with one diagram per strategy in Mermaid, a text format that code editors,
many AI assistants and sites such as GitHub display as a picture; and, for the lead and the clinical experts, the same
diagrams drawn as pictures that open in any browser (reports/structure-STRATEGY.svg, one per strategy), with no
other program needed. The pictures are written beside the page. Beside the default page, reports/structure-diagram.md,
they are named structure-STRATEGY.svg; beside a page given with --out under another name, they are named after that
page (--out reports/structure-diagram-stage2.md gives structure-diagram-stage2-all.svg), so two structure pages in one
folder never overwrite each other's pictures. --picture-prefix NAME names them NAME-STRATEGY.svg instead (start NAME
with "structure-" so the full check finds them). --title puts a name before each picture's strategy ("Option A · Locally made CAR-T"): use it
whenever pictures of more than one structure are shown together, so no two pictures look alike without saying why.
Uses only the Python standard library.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def ident(name):
    return re.sub(r"\W+", "_", name.strip()).strip("_") or "state"


def clean(text):
    return re.sub(r"\s+", " ", re.sub(r"[:;\"]", ",", text or "")).strip(" ,")


def diagram(rows):
    states = []
    for r in rows:
        for s in (r["from_state"], r["to_state"]):
            if s not in states:
                states.append(s)
    sources = {r["from_state"] for r in rows if r["from_state"] != r["to_state"]}      # staying where one is is not a way out
    out = ["```mermaid", "stateDiagram-v2", "    direction LR"]
    for s in states:
        out.append(f'    state "{clean(s)}" as {ident(s)}')
    for r in rows:
        label = clean(r.get("driven_by", ""))
        out.append(f"    {ident(r['from_state'])} --> {ident(r['to_state'])}" + (f": {label}" if label else ""))
    for s in states:
        if s not in sources:
            out.append(f"    {ident(s)} --> [*]")
    out.append("```")
    return "\n".join(out), states, [s for s in states if s not in sources]


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "all"


def picture_name(out, strategy, prefix=None):
    """The file name of a strategy's picture beside the page `out`: structure-STRATEGY.svg beside the default page
    (structure-diagram.md), PAGE-STRATEGY.svg beside a page with another name, PREFIX-STRATEGY.svg when a prefix is given."""
    base = (prefix or "").strip().rstrip("-") or ("structure" if Path(out).name == "structure-diagram.md" else Path(out).stem)
    return f"{base}-{slug(strategy or 'all')}.svg"


def wrap(text, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return lines + ([cur] if cur else [])


MAX_COLUMNS = 6                                        # more columns than this no longer read at the width of a form


def columns_of(mid, inner, starts):
    """The column of each state. First choice: every move goes to a later column unless it closes a loop (found by
    following the moves from the start in the table's order; the move that returns to a state already on the way is
    the one that goes back), each state as far right as its longest way from the start. That shows a disease course
    from left to right. If it needs more than MAX_COLUMNS columns (many states that all exchange patients), fall back
    to the fewest moves from the start, which is compact and leaves some moves inside a column."""
    out = {}
    for r in inner:
        out.setdefault(r["from_state"], []).append(r["to_state"])
    back, seen = set(), {}                             # seen: 1 while on the way, 2 when finished
    for first in list(starts) + mid:
        if first in seen:
            continue
        seen[first] = 1
        stack = [(first, iter(out.get(first, [])))]
        while stack:
            node, it = stack[-1]
            for nxt in it:
                if seen.get(nxt) == 1:
                    back.add((node, nxt))
                elif nxt not in seen:
                    seen[nxt] = 1
                    stack.append((nxt, iter(out.get(nxt, []))))
                    break
            else:
                seen[node] = 2
                stack.pop()
    layer = {x: 0 for x in mid}
    onward = [(r["from_state"], r["to_state"]) for r in inner if (r["from_state"], r["to_state"]) not in back]
    for _ in range(len(mid) + 1):                      # longest way from a start; the moves left are free of loops
        moved = False
        for a_, b_ in onward:
            if layer[b_] < layer[a_] + 1:
                layer[b_] = layer[a_] + 1
                moved = True
        if not moved:
            break
    if max(layer.values(), default=0) + 1 <= MAX_COLUMNS:
        return layer
    layer, frontier = {x: 0 for x in starts}, list(starts)
    while frontier:                                    # fewest moves from a start
        nxt = []
        for a_ in frontier:
            for r in inner:
                if r["from_state"] == a_ and r["to_state"] not in layer:
                    layer[r["to_state"]] = layer[a_] + 1
                    nxt.append(r["to_state"])
        frontier = nxt
    for x in mid:
        layer.setdefault(x, 0)
    return layer


END_COLOURS = ["#c10f3a", "#712d91", "#a24a00", "#145a6e", "#5d6b82", "#5b4300", "#0d6b33"]


def short_names(ends):
    """End states without the words they share ("Dead, cardiac" and "Dead, other causes" become "cardiac" and "other
    causes"), so each fits on a small tag."""
    if len(ends) < 2:
        return {e: e for e in ends}
    pre = ends[0]
    for e in ends[1:]:
        while not e.startswith(pre):
            pre = pre[:-1]
    cut = max(pre.rfind(", ") + 2 if ", " in pre else 0, pre.rfind(" ") + 1)
    return {e: (e[cut:] or e) for e in ends}


def svg(rows, title):
    """The diagram as a picture about 1100 points wide, so it reads at the width of a form. States are in columns from
    left to right so that a move goes to a later column wherever the moves allow it (a move that closes a loop goes back
    and is dashed green); where that would need more than MAX_COLUMNS columns, by the fewest moves needed to reach a
    state from the start. Columns are ordered to keep crossings few. A move that skips a column runs over the top of the
    picture (or, going back, under it), never through a box. Arrows carry no text: what drives each move is listed under
    the picture, by the state it starts from. Moves to end states (death) are drawn as coloured tags on each box,
    matched to the end states in the last column, instead of a line from every box."""
    from html import escape
    mv = lambda a, b: escape(f"{a} → {b}", quote=True)  # noqa: E731  (data-move/data-state let a page point at a move or state)
    states = []
    for r in rows:
        for x in (r["from_state"], r["to_state"]):
            if x not in states:
                states.append(x)
    sources = {r["from_state"] for r in rows if r["from_state"] != r["to_state"]}
    targets = {r["to_state"] for r in rows if r["to_state"] != r["from_state"]}
    ends = [x for x in states if x not in sources]
    mid = [x for x in states if x not in ends]
    inner, seen = [], set()                            # one arrow per pair of states; a stay in the same state is a mark
    for r in rows:
        k = (r["from_state"], r["to_state"])
        if r["to_state"] not in ends and k[0] != k[1] and k not in seen:
            seen.add(k); inner.append(r)
    stays = {r["from_state"] for r in rows if r["from_state"] == r["to_state"]}
    colour = {e: END_COLOURS[k % len(END_COLOURS)] for k, e in enumerate(ends)}
    short = short_names(ends)
    starts = [x for x in mid if x not in targets] or mid[:1]
    layer = columns_of(mid, inner, starts)
    ncol = max(layer.values()) + 1
    cols = [[x for x in mid if layer[x] == c] for c in range(ncol)]
    def place(c):
        n = len(cols[c])
        return {x: k - (n - 1) / 2 for k, x in enumerate(cols[c])}
    for sweep in range(8):                             # order each column by where its neighbours are
        order = range(1, ncol) if sweep % 2 == 0 else range(ncol - 2, -1, -1)
        for c in order:
            ref = {}
            for cc in (c - 1, c + 1):
                if 0 <= cc < ncol:
                    ref.update(place(cc))
            here = place(c)
            def key(x):
                ns = [ref[r["to_state"]] for r in inner if r["from_state"] == x and r["to_state"] in ref] + \
                     [ref[r["from_state"]] for r in inner if r["to_state"] == x and r["from_state"] in ref]
                return (sum(ns) / len(ns) if ns else here[x], here[x])
            cols[c].sort(key=key)
    M, G = 28, (60 if ncol <= 4 else 46)                # narrower gaps and boxes once there are many columns
    BW = max(150 if ncol <= 4 else 138, min(210, (1100 - 2 * M - ncol * G) / (ncol + 1 if ends else ncol)))
    W = 2 * M + ncol * BW + (ncol - 1) * G + ((G + BW) if ends else 0)
    per_line = int((BW - 16) / 7.6)
    dies = {x: [e for e in ends if any(r["from_state"] == x and r["to_state"] == e for r in rows)] for x in mid}
    def chips(x):                                      # tag rows that fit in the box
        lines, cur, used = [], [], 0
        for e in dies[x]:
            w = len("† " + short[e]) * 6.1 + 12
            if cur and used + w > BW - 12:
                lines.append(cur); cur, used = [], 0
            cur.append((e, w)); used += w + 4
        return lines + ([cur] if cur else [])
    names = {x: wrap(x, per_line) for x in mid}
    box_h = {x: 14 + 17 * len(names[x]) + 19 * len(chips(x)) + (4 if dies[x] else 0) for x in mid}
    RH = max(box_h.values()) + 26
    rows_n = max(max(len(c) for c in cols), len(ends))
    over = [r for r in inner if layer[r["to_state"]] - layer[r["from_state"]] > 1]      # skip a column, forwards: over the top
    under = [r for r in inner if layer[r["from_state"]] - layer[r["to_state"]] > 1]     # skip a column, going back: underneath
    row = {x: k for c in cols for k, x in enumerate(c)}
    beside = {id(r) for r in inner if layer[r["from_state"]] == layer[r["to_state"]]
              and abs(row[r["from_state"]] - row[r["to_state"]]) == 1}                  # neighbours in one column: a short arrow
    LANE = 9
    legend = ('Arrows: moves between states'
              + ('; dashed green arrows go back to an earlier state' if any(layer[r["to_state"]] < layer[r["from_state"]] for r in inner) else '')
              + ('; a small loop on a box: a move that stays in that state' if stays else '')
              + ('. Coloured tags: moves to an end state, shown on the right' if ends else '') + '. What drives each move is listed below.')
    legend_lines = wrap(legend, int((W - 2 * M) / 6.9))       # all of it: a narrow picture needs a third line, and the boxes move down for it
    top = M + 66 + 16 * max(0, len(legend_lines) - 2) + LANE * len(over)
    body_h = rows_n * RH
    pos = {}
    for c in range(ncol):
        for k, x in enumerate(cols[c]):
            cy = top + body_h / 2 + (k - (len(cols[c]) - 1) / 2) * RH
            pos[x] = (M + c * (BW + G), cy - box_h[x] / 2)
    ex0 = M + ncol * (BW + G)
    # what drives each move, listed in two columns under the picture
    per_list = int(((W - 2 * M) / 2 - 40) / 6.9)
    groups = []
    for x in mid:
        items = [r for r in rows if r["from_state"] == x]
        lines = [("head", x)]
        for r in items:
            text = clean(r.get("driven_by", "")) or "(no reason given)"
            ws = wrap(f'{r["to_state"]}: {text}', per_list)
            first = ws[0][len(r["to_state"]) + 2:] if ws[0].startswith(r["to_state"] + ": ") else None
            lines.append(("move", r["to_state"], first, ws[0]))
            lines += [("more", t) for t in ws[1:]]
        groups.append(lines)
    total = sum(len(g) for g in groups) + len(groups)
    left, n = [], 0
    for g in groups:
        if n < total / 2 or not left:
            left.append(g); n += len(g) + 1
    right = groups[len(left):]
    LH = 18
    list_top = top + body_h + 34 + LANE * len(under)
    list_h = (max(sum(len(g) + 1 for g in left), sum(len(g) + 1 for g in right) if right else 0) + 1) * LH
    H = list_top + list_h + M
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" font-family="Open Sans, system-ui, sans-serif">',
           '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerUnits="userSpaceOnUse" markerWidth="12" markerHeight="12" orient="auto">'
           '<path d="M0 0 L10 5 L0 10 z" fill="#5d6b82"/></marker>'
           '<marker id="b" viewBox="0 0 10 10" refX="9" refY="5" markerUnits="userSpaceOnUse" markerWidth="12" markerHeight="12" orient="auto">'
           '<path d="M0 0 L10 5 L0 10 z" fill="#145a6e"/></marker></defs>',
           f'<rect width="{W:.0f}" height="{H:.0f}" fill="#f4f6fa"/>',
           f'<text x="{M}" y="{M + 10}" font-size="21" font-weight="700" fill="#0b3a7a">{escape(title)}</text>',
           ]
    for k, t in enumerate(legend_lines):
        out.append(f'<text x="{M}" y="{M + 32 + 16 * k}" font-size="13" fill="#5d6b82">{escape(t)}</text>')
    side = {}                                          # where each arrow meets each box, spread out along the side
    for r in inner:
        a_, b_ = r["from_state"], r["to_state"]
        if id(r) in beside:
            continue
        if layer[b_] > layer[a_]:
            side.setdefault((a_, "R"), []).append((r, b_)); side.setdefault((b_, "L"), []).append((r, a_))
        elif layer[b_] < layer[a_]:
            side.setdefault((a_, "L"), []).append((r, b_)); side.setdefault((b_, "R"), []).append((r, a_))
        else:
            side.setdefault((a_, "L"), []).append((r, b_)); side.setdefault((b_, "L"), []).append((r, a_))
    port = {}
    for (x, s), items in side.items():
        items.sort(key=lambda t: pos[t[1]][1])
        h = box_h[x]
        for k, (r, _) in enumerate(items):
            port[(id(r), x)] = pos[x][1] + h / 2 + (k - (len(items) - 1) / 2) * min(12, (h - 16) / max(1, len(items)))
    grey = 'fill="none" stroke="#8a97ab" stroke-width="1.7" marker-end="url(#a)"'
    green = 'fill="none" stroke="#145a6e" stroke-width="1.6" stroke-dasharray="5 4" marker-end="url(#b)"'
    R = 8                                              # the corner of a move that runs over or under the picture

    def lane(sx, y1, ex, y2, gx1, gx2, ly):
        """From (sx, y1) sideways into the gap beside its column, up or down to the lane at height ly, along it, and
        into the gap beside the target's column to (ex, y2); every corner rounded."""
        d1, d2 = (1 if gx1 > sx else -1), (1 if ly > y1 else -1)       # sideways, then towards the lane
        d3 = 1 if y2 > ly else -1
        return (f"M{sx:.1f},{y1:.1f} L{gx1 - d1 * R:.1f},{y1:.1f} Q{gx1:.1f},{y1:.1f} {gx1:.1f},{y1 + d2 * R:.1f} "
                f"L{gx1:.1f},{ly - d2 * R:.1f} Q{gx1:.1f},{ly:.1f} {gx1 + d1 * R:.1f},{ly:.1f} "
                f"L{gx2 - d1 * R:.1f},{ly:.1f} Q{gx2:.1f},{ly:.1f} {gx2:.1f},{ly + d3 * R:.1f} "
                f"L{gx2:.1f},{y2 - d3 * R:.1f} Q{gx2:.1f},{y2:.1f} {gx2 + d1 * R:.1f},{y2:.1f} L{ex:.1f},{y2:.1f}")

    def arrow(tag, d, style):
        """An arrow, with a wide unseen copy of its line under it: a page that lets the reader point at or click a move
        (the parameter dashboard) then has more than a hair's breadth to aim at."""
        out.append(f'<path {tag} d="{d}" fill="none" stroke="transparent" stroke-width="13"/>')
        out.append(f'<path {tag} d="{d}" {style}/>')

    n_side = {}                                        # arcs inside one column, numbered so that no two lie on each other
    for r in inner:
        a_, b_ = r["from_state"], r["to_state"]
        (x1, t1), (x2, t2) = pos[a_], pos[b_]
        tag = f'data-move="{mv(a_, b_)}"'
        if id(r) in beside:                            # neighbours in one column: straight down, or straight up
            down = row[b_] > row[a_]
            x = x1 + BW / 2 + (-16 if down else 16)
            ya, yb = (t1 + box_h[a_], t2 - 2) if down else (t1, t2 + box_h[b_] + 2)
            arrow(tag, f"M{x:.1f},{ya:.1f} L{x:.1f},{yb:.1f}", grey)
            continue
        y1, y2 = port[(id(r), a_)], port[(id(r), b_)]
        if layer[b_] - layer[a_] > 1:                  # skips a column: over the top
            k = over.index(r)
            sx, ex = x1 + BW, x2 - 2
            d = lane(sx, y1, ex, y2, sx + G * 0.28 + 5 * (k % 4), ex - G * 0.28 - 5 * (k % 4), top - 8 - LANE * k)
            arrow(tag, d, grey)
        elif layer[a_] - layer[b_] > 1:                # goes back past a column: underneath
            k = under.index(r)
            sx, ex = x1, x2 + BW + 2
            d = lane(sx, y1, ex, y2, sx - G * 0.28 - 5 * (k % 4), ex + G * 0.28 + 5 * (k % 4), top + body_h + 8 + LANE * k)
            arrow(tag, d, green)
        elif layer[b_] > layer[a_]:
            sx, ex = x1 + BW, x2 - 2
            mx = (sx + ex) / 2
            d = f"M{sx:.1f},{y1:.1f} C{mx:.1f},{y1:.1f} {ex - G / 2:.1f},{y2:.1f} {ex:.1f},{y2:.1f}"
            arrow(tag, d, grey)
        elif layer[b_] < layer[a_]:
            sx, ex = x1, x2 + BW + 2
            d = f"M{sx:.1f},{y1:.1f} C{sx - G / 2:.1f},{y1:.1f} {ex + G / 2:.1f},{y2:.1f} {ex:.1f},{y2:.1f}"
            arrow(tag, d, green)
        else:                                          # further apart in one column: an arc on the left, wider the further
            k = n_side[layer[a_]] = n_side.get(layer[a_], -1) + 1
            sx, ex = x1, x2 - 2
            bend = sx - min(G * 0.92, 14 + 7 * abs(row[a_] - row[b_]) + 4 * (k % 5))
            d = f"M{sx:.1f},{y1:.1f} C{bend:.1f},{y1:.1f} {bend:.1f},{y2:.1f} {ex:.1f},{y2:.1f}"
            arrow(tag, d, grey)
    for x in mid:
        bx, by = pos[x]
        start = x in starts
        fill, stroke, ink = ("#002856", "#002856", "#fff") if start else ("#fff", "#1f6dc9", "#0f1b2e")
        out.append(f'<rect data-state="{escape(x, quote=True)}" x="{bx:.1f}" y="{by:.1f}" width="{BW:.1f}" height="{box_h[x]}" rx="9" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        for k, t in enumerate(names[x]):
            out.append(f'<text x="{bx + BW / 2:.1f}" y="{by + 24 + 17 * k:.1f}" font-size="14" font-weight="600" fill="{ink}" text-anchor="middle">{escape(t)}</text>')
        if x in stays:                                 # a move that stays in this state: a small loop on the corner
            lx, ly = bx + BW - 4, by + 4
            out.append(f'<path data-move="{mv(x, x)}" d="M{lx - 14:.1f},{ly:.1f} C{lx - 14:.1f},{ly - 18:.1f} {lx + 14:.1f},{ly - 18:.1f} {lx + 6:.1f},{ly + 2:.1f}" fill="none" stroke="#8a97ab" stroke-width="1.6" marker-end="url(#a)"/>')
        cy = by + 14 + 17 * len(names[x]) + 2
        for line in chips(x):
            width = sum(w for _, w in line) + 4 * (len(line) - 1)
            cx = bx + (BW - width) / 2
            for e, w in line:
                out.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{w:.1f}" height="16" rx="8" fill="#fff"/>'
                           f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{w:.1f}" height="16" rx="8" fill="{colour[e]}" opacity=".14"/>'
                           f'<text x="{cx + w / 2:.1f}" y="{cy + 11.8:.1f}" font-size="10.5" font-weight="600" fill="{colour[e]}" text-anchor="middle">{escape("† " + short[e])}</text>'
                           f'<rect data-move="{mv(x, e)}" x="{cx:.1f}" y="{cy:.1f}" width="{w:.1f}" height="16" rx="8" fill="transparent" stroke="{colour[e]}" stroke-width="1"/>')
                cx += w + 4
            cy += 19
    if ends:
        out.append(f'<line x1="{ex0 - G / 2:.1f}" y1="{top - 4}" x2="{ex0 - G / 2:.1f}" y2="{top + body_h}" stroke="#dfe5ee" stroke-width="1.5" stroke-dasharray="3 4"/>')
        out.append(f'<text x="{ex0 + BW / 2:.1f}" y="{top + 8}" font-size="12.5" font-weight="700" fill="#5d6b82" text-anchor="middle">End states</text>')
        en = {e: wrap(e, per_line) for e in ends}
        eh = 18 + 17 * max(len(v) for v in en.values()) + 14
        for k, e in enumerate(ends):
            cy = top + body_h / 2 + (k - (len(ends) - 1) / 2) * max(eh + 14, min(RH, 80)) - eh / 2
            n = sum(1 for x in mid if e in dies[x])
            out.append(f'<rect data-state="{escape(e, quote=True)}" x="{ex0:.1f}" y="{cy:.1f}" width="{BW:.1f}" height="{eh}" rx="9" fill="#fff" stroke="{colour[e]}" stroke-width="2"/>')
            for j, t in enumerate(en[e]):
                out.append(f'<text x="{ex0 + BW / 2:.1f}" y="{cy + 21 + 17 * j:.1f}" font-size="14" font-weight="700" fill="{colour[e]}" text-anchor="middle">{escape(t)}</text>')
            out.append(f'<text x="{ex0 + BW / 2:.1f}" y="{cy + eh - 9:.1f}" font-size="11" fill="#5d6b82" text-anchor="middle">from {n} state{"s" if n != 1 else ""}</text>')
    out.append(f'<line x1="{M}" y1="{list_top - 18}" x2="{W - M:.0f}" y2="{list_top - 18}" stroke="#dfe5ee" stroke-width="1.5"/>')
    out.append(f'<text x="{M}" y="{list_top}" font-size="14" font-weight="700" fill="#0b3a7a">What drives each move</text>')
    for gi, part in enumerate((left, right)):
        x0, y = M + gi * (W - 2 * M) / 2, list_top + LH
        for g in part:
            for item in g:
                y += LH
                if item[0] == "head":
                    out.append(f'<text x="{x0:.1f}" y="{y}" font-size="12.5" font-weight="700" fill="#1b2a41">From {escape(item[1])}</text>')
                elif item[0] == "move":
                    ink = colour.get(item[1], "#1f6dc9")
                    to, why = item[1], item[2]
                    head = escape(to) if why is not None else escape(item[3])
                    out.append(f'<text x="{x0 + 10:.1f}" y="{y}" font-size="12.5" fill="#5d6b82"><tspan fill="{ink}" font-weight="600">→ {head}</tspan>{": " + escape(why) if why else ""}</text>')
                else:
                    out.append(f'<text x="{x0 + 24:.1f}" y="{y}" font-size="12.5" fill="#5d6b82">{escape(item[1])}</text>')
            y += LH
    out.append("</svg>")
    return "\n".join(out)


def stamp(src):
    """A comment for the picture saying what it was drawn from: the table and this tool, each by the first 12 characters
    of its SHA-256. The full check compares it (kit_common.structure_picture_notes) and says when a picture is older
    than its table or was drawn by an earlier version of this tool."""
    import hashlib
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()[:12]      # noqa: E731
    return f"<!-- drawn from {Path(src).name} {sha(src)} by draw_structure {sha(__file__)} -->"


def size_of(drawn):
    """The picture's width and height in points, and a warning if it cannot be read at the width of a form or a page:
    wider than 1,400 points, or more than three times as tall as it is wide."""
    m = re.search(r'<svg[^>]* width="([\d.]+)" height="([\d.]+)"', drawn)
    w, h = (float(m.group(1)), float(m.group(2))) if m else (0.0, 0.0)
    note = ""
    if w > 1400:
        note = (f"WIDER than 1,400 points: shown at the width of a form or a page its text is too small to read. The table is too fine "
                "to draw whole: draw a reader's version of it (playbooks/2-structure.md, \"A table too fine to draw\")")
    elif w and h > 3 * w:
        note = "More than three times as tall as it is wide: look at it before showing it, and consider a reader's version of the table"
    return w, h, note


def main():
    if "-h" in sys.argv[1:] or "--help" in sys.argv[1:]:
        print(__doc__); return 0
    named = {sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a in ("--out", "--title", "--strategies", "--picture-prefix")}
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a not in named]
    prefix = sys.argv[sys.argv.index("--title") + 1] + " · " if "--title" in sys.argv else ""
    src = Path(args[0]) if args else ROOT / "inputs" / "structure.csv"
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else ROOT / "reports" / "structure-diagram.md"
    pic_prefix = sys.argv[sys.argv.index("--picture-prefix") + 1] if "--picture-prefix" in sys.argv[:-1] else None
    if not src.exists():
        print(f"Not found: {src}"); return 2
    with src.open(newline="", encoding="utf-8-sig") as f:
        raw = list(csv.DictReader(f))
    bad = [n for n, r in enumerate(raw, 2) if None in r]
    if bad:                                            # an unquoted comma splits a cell in two
        print(f"{src}: row {', '.join(map(str, bad))} has more cells than the header. Put text that holds a comma in double quotes.")
        return 2
    if True:
        rows = [{k.strip(): (v or "").strip() for k, v in r.items()} for r in raw]
    rows = [r for r in rows if r.get("from_state") and r.get("to_state")]
    if not rows:
        print(f"{src} has no moves yet."); return 2
    given = [x.strip() for x in sys.argv[sys.argv.index("--strategies") + 1].split(";") if x.strip()] if "--strategies" in sys.argv else []
    strategies = list(given)
    for r in rows:
        for s in filter(None, (x.strip() for x in r.get("strategies", "").split(";"))):
            if s not in strategies:
                strategies.append(s)
    if strategies and not given and any(not r.get("strategies") for r in rows):
        print(f"Strategies drawn: {'; '.join(strategies)}, those named in the table; the rows with no strategy apply to each of them. "
            "A strategy whose moves are all shared (often the comparator) is named in no row, so it is not drawn: "
            'give every strategy, --strategies "A; B".')
    parts = ["# Model structure", "", f"Drawn from `{src.name}` by `tools/draw_structure.py`. Edit the table, not this file.", ""]
    for name in strategies or [""]:
        sel = [r for r in rows if not name or not r.get("strategies") or name in [x.strip() for x in r["strategies"].split(";")]]
        text, states, ends = diagram(sel)
        parts += [f"## {name or 'All strategies'}", "", f"{len(states)} states, {len(sel)} moves. End states: {'; '.join(ends) or 'none'}.", "", text, ""]
        pic = out.parent / picture_name(out, name, pic_prefix)
        out.parent.mkdir(parents=True, exist_ok=True)
        drawn = svg(sel, prefix + (name or "All strategies"))
        pic.write_text(drawn.replace("\n", "\n" + stamp(src) + "\n", 1), encoding="utf-8")      # which table and which tool it was drawn from
        parts.insert(len(parts) - 3, f"Picture: `{pic.name}`.\n")
        w, h, note = size_of(drawn)
        print(f"{name or 'All strategies'}: {len(states)} states, {len(sel)} moves; end states: {'; '.join(ends) or 'none'}; picture {pic.name}, "
              f"{w:.0f} by {h:.0f} points" + (f". {note}" if note else ""))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts), encoding="utf-8")
    print(f"Written: {out}")
    return 0


def self_test():
    """The layout rules, each on a small table: what a reader of the picture relies on."""
    import xml.etree.ElementTree as ET

    def draw(moves):
        rows = [{"from_state": a_, "to_state": b_, "driven_by": "why", "strategies": ""} for a_, b_ in moves]
        pic = svg(rows, "Test")
        root = ET.fromstring(pic)                       # the picture is well-formed
        ns = "{http://www.w3.org/2000/svg}"
        box = {e.get("data-state"): float(e.get("x")) for e in root.iter(ns + "rect") if e.get("data-state")}
        path = {e.get("data-move"): e for e in root.iter(ns + "path") if e.get("data-move") and e.get("stroke") != "transparent"}
        hit = {e.get("data-move") for e in root.iter(ns + "path") if e.get("stroke") == "transparent"}
        tags = {e.get("data-move"): e for e in root.iter(ns + "rect") if e.get("data-move")}
        text = [e.text or "" for e in root.iter(ns + "text")]
        draw.hit, draw.tags = hit, tags
        return box, path, text, float(root.get("width"))

    tests = []
    # the lead's sketch: a missed case goes on to early disease, which a state one move from the start also reaches
    box, path, text, _ = draw([("Age 40", "Screened"), ("Age 40", "Not screened"), ("Screened", "Test neg"),
                               ("Test neg", "Early disease"), ("Not screened", "Early disease"), ("Early disease", "Late disease"),
                               ("Late disease", "Dead")])
    tests.append(("a move goes to a later column: no forward move is drawn as going back",
                  box["Test neg"] < box["Early disease"] < box["Late disease"]
                  and not any(e.get("stroke-dasharray") for e in path.values())
                  and not any("go back" in x for x in text)))
    tests.append(("a move that skips a column runs over the top, not through a box",
                  " Q" in path["Not screened → Early disease"].get("d") and "C" not in path["Not screened → Early disease"].get("d")))
    box, path, text, _ = draw([("Start", "Remission"), ("Remission", "Relapse"), ("Relapse", "Remission"), ("Relapse", "Dead")])
    tests.append(("the move that closes a loop is the one drawn dashed, and the legend says so",
                  box["Remission"] < box["Relapse"] and path["Relapse → Remission"].get("stroke-dasharray")
                  and not path["Remission → Relapse"].get("stroke-dasharray") and any("go back" in x for x in text)))
    long = "Prophylaxis treatment with no inhibitor and with a damaged joint after surgery"
    box, path, text, _ = draw([("Start", long), (long, "Dead")])
    tests.append(("a long name is drawn whole, on as many lines as it needs",
                  " ".join(x for x in text if x and x in long and len(x) > 3).count("surgery") >= 1
                  and all(w in " ".join(text) for w in long.split())))
    box, path, text, _ = draw([("Start", "Remission"), ("Remission", "Relapse"), ("Relapse", "Remission"), ("Relapse", "Dead")])
    tests.append(("every arrow has a wide unseen line to click, and the tag of a move to an end state answers a click anywhere on it",
                  draw.hit == {k for k in path if "→ Dead" not in k} and all(e.get("fill") == "transparent" for e in draw.tags.values())
                  and set(draw.tags) == {"Relapse → Dead"}))
    box, path, text, _ = draw([("Well", "Well"), ("Well", "Sick"), ("Sick", "Dead")])
    small = svg([{"from_state": "Alive", "to_state": "Alive", "driven_by": "a relapse", "strategies": ""},
                 {"from_state": "Alive", "to_state": "Dead", "driven_by": "death", "strategies": ""}], "Two states")
    tests.append(("a narrow picture keeps the whole of its legend (it was cut after two lines, in the middle of a sentence)",
                  "listed below." in small and "shown on the right" in re.sub(r"</text>\s*<text[^>]*>", " ", small)))
    tests.append(("a start state that also stays in itself is still the start, with a loop on its box",
                  box["Well"] < box["Sick"] and "Well → Well" in path))
    chain = [f"State {k}" for k in range(9)]
    moves = list(zip(chain, chain[1:])) + [(b_, a_) for a_, b_ in zip(chain, chain[1:])] + [(chain[0], x) for x in chain[2:]] + [(chain[-1], "Dead")]
    box, path, text, width = draw(moves)
    tests.append(("many states that all exchange patients: no more than MAX_COLUMNS columns, and every move still drawn",
                  len(set(box.values())) - 1 <= MAX_COLUMNS and all(f"{a_} → {b_}" in path for a_, b_ in moves if b_ != "Dead")))
    # the moves over the top keep clear of the title and the legend
    box, path, text, _ = draw([("A", "B"), ("B", "C"), ("C", "D"), ("A", "C"), ("A", "D"), ("B", "D"), ("D", "Dead")])
    ys = [float(v) for e in path.values() for v in re.findall(r",(-?[\d.]+)", e.get("d"))]
    tests.append(("moves over the top stay below the title and the legend", min(ys) > 28 + 32 + 16))
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="sheena-draw-"))
    (tmp / "s.csv").write_text("from_state,to_state,driven_by,strategies\nWell,Sick,illness,\nSick,Dead,death,\n")
    mark = stamp(tmp / "s.csv")
    w, h, note = size_of(svg([{"from_state": "Well", "to_state": "Sick", "driven_by": "x", "strategies": ""}, {"from_state": "Sick", "to_state": "Dead", "driven_by": "y", "strategies": ""}], "T"))
    tests.append(("a picture says which table and which tool it was drawn from, and its size is reported; one too wide to read is said to be",
                  re.fullmatch(r"<!-- drawn from s\.csv [0-9a-f]{12} by draw_structure [0-9a-f]{12} -->", mark) is not None and 0 < w <= 1400 and h > 0 and note == ""
                  and "WIDER than 1,400" in size_of('<svg xmlns="x" viewBox="0 0 4680 900" width="4680" height="900">')[2]))
    # two structure pages in one folder keep their own pictures; the default page's pictures keep their names
    import subprocess
    (tmp / "s2.csv").write_text("from_state,to_state,driven_by,strategies\nSick,Cured,treatment,\nSick,Dead,death,\n")
    runs = [subprocess.run([sys.executable, __file__, str(tmp / src_), "--out", str(tmp / page)] + more, capture_output=True, text=True).returncode
            for src_, page, more in (("s.csv", "structure-diagram.md", []), ("s2.csv", "structure-diagram-stage2.md", []),
                                     ("s2.csv", "stage3.md", ["--picture-prefix", "structure-stage3"]))]
    first, second = (tmp / "structure-all.svg"), (tmp / "structure-diagram-stage2-all.svg")
    tests.append(("a second structure page in the folder names its pictures after itself (it overwrote the first page's), the default keeps "
                  "structure-all.svg, and --picture-prefix sets the name",
                  runs == [0, 0, 0] and first.exists() and second.exists() and "Well" in first.read_text() and "Cured" in second.read_text()
                  and "Well" not in second.read_text() and (tmp / "structure-stage3-all.svg").exists()
                  and "`structure-diagram-stage2-all.svg`" in (tmp / "structure-diagram-stage2.md").read_text()
                  and picture_name(Path("reports/structure-diagram.md"), "Locally made CAR-T") == "structure-locally-made-car-t.svg"))
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    for name, ok in tests:
        print(("ok       " if ok else "PROBLEM  ") + name)
    bad = sum(not ok for _, ok in tests)
    print(f"{len(tests) - bad} of {len(tests)} cases pass.")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv[1:] else main())
