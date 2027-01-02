#!/usr/bin/env python3
"""Draw design/process-map.svg, the picture of how a SHEENA project runs, and the same as a table in design/process.md.

    python tools/draw_process.py              draw the picture and write the table into design/process.md
    python tools/draw_process.py --self-test  the picture keeps to the palette and its text fits; the page's table and
                                              the picture say the same

The stages, the rows and what each cell says are in STAGES, LANES and CELLS below: change them here, never in the
picture or the table by hand, and draw again. Colours are from design/tokens.css (skills/house-style/SKILL.md); check
the picture with python tools/check_look.py design/process-map.svg. Uses only the Python standard library.
"""
import re
import sys
from html import escape
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
SVG, PAGE = KIT / "design" / "process-map.svg", KIT / "design" / "process.md"

STAGES = [("Set-up", ""), ("Question", "Gate 1"), ("Structure", "Gate 2"), ("Evidence", "Gate 3"), ("Build", ""),
          ("Validation", "Gate 4"), ("Analyses", ""), ("Release", "Gate 5"), ("Newer draft", "of SHEENA")]
# (lane, stage index, kind, text). kind: sign = a gate signed in a form; form = a form or choice, no signature;
# fast / changed / full = the level of check; review = a second AI model
CELLS = [
    ("lead", 0, "form", "Set-up form: the project, new or update, computing, AI agreement"),
    ("lead", 1, "sign", "Signs the question"),
    ("lead", 2, "form", "Shares drawings and files"),
    ("lead", 2, "sign", "Signs the structure"),
    ("lead", 3, "form", "Checks each value and its source"),
    ("lead", 3, "sign", "Signs the evidence"),
    ("lead", 4, "form", "Decides on findings and on the tests the model must pass"),
    ("lead", 5, "sign", "Signs the validation"),
    ("lead", 6, "form", "Chooses which computer runs long analyses"),
    ("lead", 6, "form", "Judges the dashboard"),
    ("lead", 7, "form", "Says whether the dashboard may go on a public website"),
    ("lead", 7, "sign", "Signs the release"),
    ("lead", 8, "form", "Agrees to move to the newer draft"),
    ("check", 0, "fast", "Quick checks as the work goes"),
    ("check", 1, "fast", "Quick checks"),
    ("check", 1, "changed", "Before each save: checks of what changed"),
    ("check", 2, "fast", "Quick checks"),
    ("check", 2, "changed", "Before each save: checks of what changed"),
    ("check", 3, "fast", "Quick checks, including the values"),
    ("check", 3, "changed", "Before each save: checks of what changed"),
    ("check", 4, "changed", "Checks of what changed, before each save and each analysis"),
    ("check", 5, "full", "Every check, before first signing"),
    ("check", 6, "changed", "Checks of what changed, before each save and each analysis"),
    ("check", 7, "full", "Every check, before signing"),
    ("check", 8, "fast", "A quick check of the new SHEENA tools"),
    ("check", 8, "changed", "Then checks of what changed"),
    ("review", 5, "review", "The model and its checks"),
    ("review", 6, "review", "The dashboard, before the lead judges it"),
    ("review", 7, "review", "The dashboard, before it goes online and if a view changed"),
]
LANES = [("lead", "The lead", "decides and signs, in forms"), ("check", "The checks", "scripts the computer runs"),
         ("review", "A second AI model", "works from the files only; at the points shown, and on anything sent outside (note below)")]
# fill, text, outline: all from design/tokens.css
NAVY, BLUE, TEXT, MUTED, BORDER, BORDER_SOFT, BG, WHITE = "#002856", "#1f6dc9", "#1b2a41", "#5d6b82", "#c9d1de", "#dfe5ee", "#f4f6fa", "#fff"
STYLE = {"sign": (NAVY, WHITE, NAVY), "form": (WHITE, NAVY, BLUE), "fast": ("#e8edf4", TEXT, BORDER),
         "changed": ("#e3f5ea", "#0d6b33", "#12a244"), "full": ("#0d6b33", WHITE, "#0d6b33"), "review": ("#fff4d6", "#5b4300", "#e0a100")}
KIND_SAID = {"sign": "a gate: signed in a form", "form": "a form or a choice, not signed", "fast": "quick checks, seconds",
             "changed": "checks of what changed: those an edit can affect", "full": "every check: all of them, before a signature", "review": "a second AI model reviews"}
NOTES = ["At any stage: what goes to people outside the project and could change a result or be quoted is reviewed by a second AI model before it is sent.",
         "Every save needs the checks of what changed to pass; an analysis whose results will be reported runs on checked files.",
         "The lead may decide a review is not made: the gate's form then says so, and why. Before Gate 5 a gate is signed again only for a fundamental change.",
         "Signing Gate 5 makes the release. No form, check or review follows until the engine or inputs change; then Gate 5 is signed again."]


def font_face():
    """Open Sans inside the picture itself: a picture shown with <img> (a web page, GitHub, a PDF) cannot load a font file."""
    import base64
    f = KIT / "design" / "fonts" / "OpenSans-latin-wght.woff2"
    if not f.exists():
        return ""
    data = base64.b64encode(f.read_bytes()).decode("ascii")
    return f"<style>@font-face{{font-family:'Open Sans';src:url(data:font/woff2;base64,{data}) format('woff2');font-weight:300 800}}</style>"


def wrap(text, width):
    lines, cur = [], ""
    for w in text.split():
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    return lines + [cur]


def svg():
    LEFT, COL, TOP, HEAD, PAD, CH, LH = 150, 122, 52, 50, 8, 7.0, 15
    W = LEFT + COL * len(STAGES) + 10
    per = {}
    for lane, i, kind, text in CELLS:
        per.setdefault((lane, i), []).append((kind, text))
    lane_h = {}
    for lane, _, _ in LANES:
        need = 0
        for i in range(len(STAGES)):
            h = sum(len(wrap(t, 15)) * LH + 12 + 6 for _, t in per.get((lane, i), []))
            need = max(need, h)
        lane_h[lane] = max(need + 2 * PAD, 40 + 14 * len(wrap([x for x in LANES if x[0] == lane][0][2], 21)) + 10)
    H = TOP + HEAD + sum(lane_h.values()) + 153
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Open Sans, Arial, sans-serif" role="img" aria-labelledby="pm-t">',
         f'<title id="pm-t">How a SHEENA project runs</title>',
         font_face(),
         f'<rect width="{W}" height="{H}" fill="{WHITE}"/>',
         f'<text x="10" y="28" font-size="18" font-weight="700" fill="{NAVY}">How a SHEENA project runs: what the lead is asked, which check runs, where a second AI reviews</text>']
    y0 = TOP
    for i, (name, gate) in enumerate(STAGES):
        x = LEFT + i * COL
        o.append(f'<rect x="{x + 2}" y="{y0}" width="{COL - 4}" height="{HEAD - 4}" rx="8" fill="{NAVY if gate.startswith("Gate") else MUTED}"/>')
        o.append(f'<text x="{x + COL / 2}" y="{y0 + 20}" font-size="13" font-weight="700" fill="#fff" text-anchor="middle">{escape(name)}</text>')
        if gate:
            o.append(f'<text x="{x + COL / 2}" y="{y0 + 37}" font-size="11.5" fill="#fff" text-anchor="middle">{escape(gate)}</text>')
    y = y0 + HEAD
    for lane, title, sub in LANES:
        h = lane_h[lane]
        o.append(f'<rect x="2" y="{y}" width="{W - 4}" height="{h}" fill="{BG if lane != "check" else WHITE}" stroke="{BORDER_SOFT}"/>')
        o.append(f'<text x="10" y="{y + 22}" font-size="13.5" font-weight="700" fill="{NAVY}">{escape(title)}</text>')
        for k, line in enumerate(wrap(sub, 21)):
            o.append(f'<text x="10" y="{y + 40 + k * 14}" font-size="11.5" fill="{MUTED}">{escape(line)}</text>')
        for i in range(len(STAGES)):
            cy = y + PAD
            if lane == "review" and not per.get((lane, i)):
                o.append(f'<text x="{LEFT + i * COL + COL / 2}" y="{y + h / 2 + 4}" font-size="11.5" fill="{MUTED}" text-anchor="middle">none</text>')
            for kind, text in per.get((lane, i), []):
                lines = wrap(text, 15)
                bh = len(lines) * LH + 12
                bg, fg, edge = STYLE[kind]
                x = LEFT + i * COL + 6
                o.append(f'<rect x="{x}" y="{cy}" width="{COL - 12}" height="{bh}" rx="6" fill="{bg}" stroke="{edge}" stroke-width="1.5" data-kind="{kind}"/>')
                for k, line in enumerate(lines):
                    o.append(f'<text x="{x + 7}" y="{cy + 16 + k * LH}" font-size="11.5" fill="{fg}">{escape(line)}</text>')
                cy += bh + 6
        y += h
    # the key, in two rows of four
    y += 22
    o.append(f'<text x="10" y="{y}" font-size="12.5" font-weight="700" fill="{NAVY}">Key</text>')
    items = [(STYLE[k][0], STYLE[k][2], said) for k, said in KIND_SAID.items()] + [(MUTED, MUTED, "grey heading: a stage with no gate")]
    for n, (bg, edge, said) in enumerate(items):
        x, yy = 60 + (n % 4) * 290, y + (n // 4) * 22
        o.append(f'<rect x="{x}" y="{yy - 12}" width="16" height="16" rx="3" fill="{bg}" stroke="{edge}" stroke-width="1.5"/>')
        o.append(f'<text x="{x + 22}" y="{yy + 1}" font-size="11.5" fill="{TEXT}">{escape(said)}</text>')
    y += 22
    for k, n in enumerate(NOTES):
        o.append(f'<text x="10" y="{y + 28 + k * 17}" font-size="11.5" fill="{TEXT}">{escape(n)}</text>')
    o.append("</svg>")
    return "\n".join(o)


def table():
    rows = ["| Stage | The lead | The checks | A second AI model |", "|---|---|---|---|"]
    for i, (name, gate) in enumerate(STAGES):
        cell = lambda lane: "; ".join(t for l, j, _, t in CELLS if l == lane and j == i) or "-"   # noqa: E731
        rows.append(f"| {name}{' (' + gate + ')' if gate else ''} | {cell('lead')} | {cell('check')} | {cell('review')} |")
    return "\n".join(rows)



TABLE = re.compile(r"\| Stage \| The lead \| The checks \| A second AI model \|\n\|[-|]+\|\n(?:\|.*\|\n)+")


def write():
    SVG.write_text(svg() + "\n", encoding="utf-8")
    page = PAGE.read_text(encoding="utf-8")
    if not TABLE.search(page):
        raise SystemExit(f"{PAGE.name} has no table headed | Stage | The lead | The checks | A second AI model |: add one, then draw again.")
    PAGE.write_text(TABLE.sub(lambda m: table() + "\n", page, count=1), encoding="utf-8")
    print(f"Drew {SVG.relative_to(KIT)} and wrote its table into {PAGE.relative_to(KIT)}. Check it: python tools/check_look.py {SVG.relative_to(KIT)}")


def self_test():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from check_look import palette, read_file
    import tempfile
    t = []
    pic = svg()
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "p.svg"
        f.write_text(pic, encoding="utf-8")
        t.append(("every colour of the picture is in the palette and its typeface is Open Sans",
                  read_file(f, palette(KIT / "design" / "tokens.css")) == []))
    t.append(("every cell's text is in the picture, and every stage has a row in the table",
              all(escape(w) in pic for _, _, _, x in CELLS for w in x.split()) and len(table().splitlines()) == len(STAGES) + 2))
    t.append(("each kind of cell has a colour of its own, so the key can tell them apart", len({s[0] for s in STYLE.values()}) == len(STYLE)))
    if SVG.exists() and PAGE.exists():
        t.append(("the kit's picture and the table in design/process.md are the ones drawn from the cells (no hand edits; draw again if not)",
                  SVG.read_text(encoding="utf-8").strip() == pic.strip() and table() in PAGE.read_text(encoding="utf-8")))
    for name, ok in t:
        print(("ok       " if ok else "PROBLEM  ") + name)
    good = all(ok for _, ok in t)
    print(f"{sum(ok for _, ok in t)} of {len(t)} cases pass." if good else "THE SELF-TEST FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv[1:] else write())
