#!/usr/bin/env python3
"""Check that a picture or a page keeps to the house style (skills/house-style/SKILL.md): its colours, its typeface, and
text that can be read.

    python tools/check_look.py FILE [FILE ...] [--widths 1440,1024,390] [--tokens design/tokens.css] [--no-browser]
    python tools/check_look.py --self-test

FILE is an .svg, an .html or .css file, or a tool's source (.py), which is read for its colours and typefaces only.

Read from the file (no browser needed):
  * a colour that is not in the palette (design/tokens.css, or the file given with --tokens: a project with its own
    house palette, such as a partner's website, keeps it in a tokens file of its own). White, and black or white with
    some transparency for a shadow, are allowed;
  * a typeface other than Open Sans (or var(--font)); a monospace face for code is allowed.

Measured in a browser (playwright, with Chrome, Edge or Playwright's Chromium), for an .svg as drawn and for an .html at
each width:
  * text on top of other text, text spilling out of the box it sits in, text outside the picture;
  * text too faint to read on what is behind it (a contrast below 4.5 to 1, or 3 to 1 for large text: WCAG 2.1 AA);
  * text smaller than 9 px in a picture, or 11 px on a page;
  * on a page: a page that scrolls sideways, a menu (<nav>) that cannot be reached at that width, a picture that did not
    load.

The script writes nothing. Exit code 0 when nothing is found. Without playwright the browser checks are skipped, and the
output says so.
"""
import argparse
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEX = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![0-9a-zA-Z_-])")
RGBA = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+)\s*)?\)")
FONT = re.compile(r"font-family\s*[:=]\s*\\?[\"']?([^;\"'>}\\]*)")      # a quotation mark may be escaped (a page's data inside a script)
FONT_OK = re.compile(r"^\s*(var\(--font|['\"]?open sans|inherit|monospace|ui-monospace|menlo|sfmono|sf mono|consolas|courier)", re.I)


def tokens_file(given=None):
    for p in ([Path(given)] if given else []) + [HERE.parent / "design" / "tokens.css", Path.cwd() / "design" / "tokens.css"]:
        if p.exists():
            return p
    raise SystemExit("No palette found: give the tokens file with --tokens (the SHEENA one is design/tokens.css).")


def full(h):
    h = h.lower().lstrip("#")
    if len(h) in (3, 4):
        h = "".join(c * 2 for c in h)
    return h


def palette(path):
    return {full(h)[:6] for h in HEX.findall(Path(path).read_text(encoding="utf-8"))} | {"ffffff"}


def read_file(path, allowed):
    """Colours outside the palette and typefaces other than Open Sans, from the file's text."""
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    excused = set()
    if path.suffix == ".py":                           # a tool: a line marked "look: not drawn" names colours it recognises and never draws
        excused = {full(h)[:6] for x in text.splitlines() if "look: not drawn" in x for h in HEX.findall(x)}
    found = []
    for h in sorted({h.lower() for h in HEX.findall(text)}):
        f = full(h)
        if len(f) not in (6, 8) or f[:6] in allowed or f[:6] in excused:
            continue
        if len(f) == 8 and f[:6] in ("000000", "ffffff"):
            continue
        found.append(f"colour {h} is not in the palette")
    for r, g, b, a in set(RGBA.findall(text)):
        f = "%02x%02x%02x" % (int(r), int(g), int(b))
        if f in allowed or (f in ("000000", "ffffff") and a and float(a) < 1):
            continue
        found.append(f"colour rgb({r}, {g}, {b}) is not in the palette")
    for face in sorted({m.strip() for m in FONT.findall(text) if m.strip()}):
        if not FONT_OK.match(face):
            found.append(f"typeface {face!r} is not Open Sans (var(--font))")
    return found


JS = r"""(opts) => {
  const out = [], lum = c => { const m = c.match(/[\d.]+/g); if (!m) return null; const v = m.slice(0, 3).map(x => { x = +x / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return { L: 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2], a: m.length > 3 ? +m[3] : 1 }; };
  const ratio = (f, b) => { const x = lum(f), y = lum(b); if (!x || !y) return 99; const hi = Math.max(x.L, y.L), lo = Math.min(x.L, y.L); return (hi + 0.05) / (lo + 0.05); };
  const say = s => s.trim().replace(/\s+/g, ' ').slice(0, 50);
  const large = cs => { const px = parseFloat(cs.fontSize), w = parseInt(cs.fontWeight) || 400; return px >= 24 || (px >= 18.66 && w >= 700); };
  if (opts.kind === 'svg') {
    const svg = document.querySelector('svg'), sr = svg.getBoundingClientRect();
    const boxes = [...svg.querySelectorAll('rect')].map(r => ({ r: r.getBoundingClientRect(), fill: getComputedStyle(r).fill, op: +(getComputedStyle(r).fillOpacity || 1) }))
      .filter(b => b.r.width > 0 && b.fill !== 'none' && b.op > 0.2);
    const bg = getComputedStyle(document.body).backgroundColor;
    const texts = [...svg.querySelectorAll('text')].filter(t => t.textContent.trim()).map(t => ({ el: t, r: t.getBoundingClientRect(), cs: getComputedStyle(t), s: say(t.textContent) }));
    texts.forEach(t => {
      const { r, cs } = t, an = cs.textAnchor, cy = (r.top + r.bottom) / 2;      // the box a label belongs to holds the point it is anchored at
      const cx = an === 'middle' ? (r.left + r.right) / 2 : an === 'end' ? r.right - 2 : r.left + 2;
      if (r.left < sr.left - 1 || r.right > sr.right + 1 || r.top < sr.top - 1 || r.bottom > sr.bottom + 1) out.push(['problem', `"${t.s}" is outside the picture`]);
      const under = boxes.filter(b => cx > b.r.left && cx < b.r.right && cy > b.r.top && cy < b.r.bottom).sort((a, b) => a.r.width * a.r.height - b.r.width * b.r.height);
      const box = under.find(b => b.r.width * b.r.height < 0.5 * sr.width * sr.height);
      if (box && (r.left < box.r.left - 1 || r.right > box.r.right + 1 || r.top < box.r.top - 2 || r.bottom > box.r.bottom + 2)) out.push(['problem', `"${t.s}" spills out of its box`]);
      const behind = under.length ? under[0].fill : bg, k = ratio(cs.fill, behind), need = large(cs) ? 3 : 4.5;
      if (k < need) out.push(['problem', `"${t.s}" is too faint to read: contrast ${k.toFixed(1)} to 1, at least ${need} needed`]);
      if (parseFloat(cs.fontSize) < 9) out.push(['problem', `"${t.s}" is smaller than 9 px`]);
    });
    for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
      const a = texts[i].r, b = texts[j].r;
      if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 3) out.push(['problem', `"${texts[i].s}" overlaps "${texts[j].s}"`]);
    }
    return out;
  }
  const W = opts.width, de = document.documentElement;
  if (de.scrollWidth > de.clientWidth + 1) out.push(['problem', `the page scrolls sideways at ${W} px (${de.scrollWidth} px wide)`]);
  document.querySelectorAll('nav, [role=navigation]').forEach(n => {
    const r = n.getBoundingClientRect(), cs = getComputedStyle(n);
    const shown = e => { if (!e) return false; const b = e.getBoundingClientRect(), s = getComputedStyle(e); return b.width > 1 && b.height > 1 && s.display !== 'none' && s.visibility !== 'hidden'; };
    const toggle = document.querySelector('[aria-controls="' + (n.id || '-') + '"]');
    // another way to the same pages at this width: a menu button, or a "View" menu (a <select>) near the top of the page
    const other = [...document.querySelectorAll('select, button[aria-expanded], [aria-haspopup]')].some(e => shown(e) && e.getBoundingClientRect().top < 600);
    if ((r.width < 2 || r.height < 2 || cs.display === 'none' || cs.visibility === 'hidden') && !shown(toggle) && !other)
      out.push(['problem', `the menu cannot be reached at ${W} px`]);
  });
  document.querySelectorAll('img').forEach(im => { if (im.complete && im.naturalWidth === 0 && im.getBoundingClientRect().width >= 0) out.push(['problem', `a picture did not load: ${im.getAttribute('src')}`]); });
  // what is behind a text: the nearest solid colour; for a gradient, each of its colours (the worst one counts); for a
  // picture behind it, nothing can be measured
  const bgOf = el => { for (let e = el; e; e = e.parentElement) { const s = getComputedStyle(e), img = s.backgroundImage;
      if (img && img !== 'none') { const stops = img.match(/rgba?\([^)]*\)/g); return stops && !/url\(/.test(img) ? stops : null; }
      const l = lum(s.backgroundColor); if (l && l.a > 0.5) return [s.backgroundColor]; } return ['rgb(255, 255, 255)']; };
  const seen = new Set();
  [...document.body.querySelectorAll('*')].forEach(el => {
    if (!['SCRIPT', 'STYLE', 'svg'].includes(el.tagName) && !el.closest('svg') && [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) {
      const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
      if (r.width < 1 || r.height < 1 || cs.visibility === 'hidden' || +cs.opacity === 0) return;
      const s = say(el.textContent), px = parseFloat(cs.fontSize);
      if (px < 11 && !seen.has('s' + s)) { seen.add('s' + s); out.push(['problem', `"${s}" is ${px} px, smaller than 11 px, at ${W} px`]); }
      const behind = bgOf(el), k = behind ? Math.min(...behind.map(b => ratio(cs.color, b))) : 99, need = large(cs) ? 3 : 4.5;
      if (k < need && !seen.has('c' + s)) { seen.add('c' + s); out.push(['problem', `"${s}" is too faint to read at ${W} px: contrast ${k.toFixed(1)} to 1, at least ${need} needed`]); }
    }
  });
  return out;
}"""


def measure(files, widths):
    """Browser checks. Returns {file: [findings]}, or None if no browser could be used."""
    try:
        from playwright.sync_api import sync_playwright
        sys.path.insert(0, str(HERE))
        from check_dashboard_layout import launch, settle
    except ImportError:
        return None
    found = {}
    with sync_playwright() as pw:
        browser = launch(pw)
        try:
            for f in files:
                got = []
                if f.suffix == ".svg":
                    pg = browser.new_page(viewport={"width": 1600, "height": 1000})
                    with tempfile.TemporaryDirectory() as tmp:
                        wrap = Path(tmp) / "wrap.html"
                        font = (HERE.parent / "design" / "fonts" / "OpenSans-latin-wght.woff2").as_uri()
                        wrap.write_text("<!doctype html><html><head><style>@font-face{font-family:'Open Sans';src:url('" + font +
                                        "') format('woff2');font-weight:300 800}body{margin:0;background:#fff}</style></head><body>" +
                                        re.sub(r"<\?xml[^>]*>", "", f.read_text(encoding="utf-8")) + "</body></html>", encoding="utf-8")
                        pg.goto(wrap.as_uri())
                        settle(pg, 1500)
                        got += [m for _, m in pg.evaluate(JS, {"kind": "svg"})]
                    pg.close()
                elif f.suffix in (".html", ".htm"):
                    for w in widths:
                        pg = browser.new_page(viewport={"width": w, "height": 900})
                        pg.goto(f.resolve().as_uri())
                        settle(pg, 2500)
                        got += [m for _, m in pg.evaluate(JS, {"kind": "page", "width": w})]
                        pg.close()
                found[f] = list(dict.fromkeys(got))
        finally:
            browser.close()
    return found


def check(files, widths, tokens=None, browser=True):
    allowed = palette(tokens_file(tokens))
    report = {f: [] if f.resolve() == Path(__file__).resolve() else read_file(f, allowed) for f in files}      # its own self-test plants faults
    measured = measure([f for f in files if f.suffix in (".svg", ".html", ".htm")], widths) if browser else None
    if measured:
        for f, got in measured.items():
            report[f] += got
    return report, measured is not None or not browser


def show(report, browsed, browser):
    bad = 0
    for f, found in report.items():
        for m in found:
            print(f"PROBLEM  {f}: {m}")
        bad += len(found)
        if not found:
            print(f"ok       {f}")
    if browser and not browsed:
        print("NOTE     the browser checks were not run: playwright is not installed in this Python (pip install playwright, then playwright install chromium)")
    return bad


def self_test():
    tok = HERE.parent / "design" / "tokens.css"
    tmp = Path(tempfile.mkdtemp(prefix="sheena-look-test-"))
    t = []
    try:
        good = tmp / "good.svg"
        good.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="400" height="120" font-family="Open Sans, Arial, sans-serif">'
                        '<rect width="400" height="120" fill="#fff"/><rect x="10" y="10" width="180" height="40" rx="6" fill="#002856"/>'
                        '<text x="20" y="36" font-size="14" fill="#fff">Signs the question</text>'
                        '<text x="220" y="36" font-size="13" fill="#1b2a41">A label beside it</text></svg>', encoding="utf-8")
        bad = tmp / "bad.svg"
        bad.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="400" height="120" font-family="Arial">'
                       '<rect width="400" height="120" fill="#fff"/><rect x="10" y="10" width="80" height="40" fill="#123456"/>'
                       '<text x="16" y="36" font-size="14" fill="#fff">This label is far too long for its box</text>'
                       '<text x="200" y="90" font-size="14" fill="#1b2a41">First label</text><text x="210" y="92" font-size="14" fill="#1b2a41">Second</text>'
                       '<text x="20" y="110" font-size="13" fill="#e0a100">Faint amber words</text></svg>', encoding="utf-8")
        page = tmp / "bad.html"
        page.write_text('<!doctype html><html><head><meta name="viewport" content="width=device-width"><style>body{font-family:Arial;margin:0}'
                        '@media (max-width:600px){nav{display:none}} .wide{width:900px;color:#dfe5ee}</style></head><body>'
                        '<header><nav><a href="#">Home</a></nav></header><div class="wide">Pale words on white</div></body></html>', encoding="utf-8")
        hero = tmp / "hero.html"
        hero.write_text('<!doctype html><html><head><meta name="viewport" content="width=device-width"><style>body{font-family:var(--font);margin:0}'
                        '.hero{background:linear-gradient(90deg,#002856,#022366);color:#fff;padding:20px}nav{display:flex}@media (max-width:600px){nav{display:none}}'
                        '</style></head><body><header><nav><a href="#a">Results</a></nav><select aria-label="View"><option>Results</option><option>Methods</option></select></header>'
                        '<div class="hero">White words on a navy gradient</div>'
                        '<script type="application/json">{"svg": "<text font-family=\\"Open Sans\\">x</text>"}</script></body></html>', encoding="utf-8")
        okpage = tmp / "good.html"
        okpage.write_text('<!doctype html><html><head><meta name="viewport" content="width=device-width"><style>body{font-family:var(--font);margin:0;color:#1b2a41}'
                          'nav{display:flex;overflow-x:auto}</style></head><body><header><nav><a style="color:#1f6dc9" href="#">Home</a></nav></header><p>Readable words.</p></body></html>',
                          encoding="utf-8")
        src = tmp / "tool.py"
        src.write_text('CSS = "a{color:#1f6dc9}b{color:#abcdef}"\nx = 0x123456  # not a colour\n', encoding="utf-8")
        report, browsed = check([good, bad, page, okpage, src, hero], [1440, 390], tok)
        r = {f.name: " | ".join(v) for f, v in report.items()}
        t.append(("a colour outside the palette is found, in a picture, a page and a tool's source; one in the palette is not",
                  "#123456" in r["bad.svg"] and "#dfe5ee" not in r["bad.html"].split("colour")[0] and "#abcdef" in r["tool.py"] and "1f6dc9" not in r["tool.py"]))
        t.append(("a typeface other than Open Sans is found", "'Arial'" in r["bad.svg"] and "'Arial'" in r["bad.html"]))
        if browsed:
            t.append(("in the browser: a label spilling out of its box is found", "spills out of its box" in r["bad.svg"]))
            t.append(("in the browser: two labels on top of each other are found", 'overlaps "Second"' in r["bad.svg"]))
            t.append(("in the browser: faint text is found (amber on white; pale grey on white)", "Faint amber words" in r["bad.svg"] and "too faint" in r["bad.html"]))
            t.append(("in the browser: a menu hidden on a phone, and a page that scrolls sideways, are found",
                      "menu cannot be reached at 390" in r["bad.html"] and "scrolls sideways at 390" in r["bad.html"] and "reached at 1440" not in r["bad.html"]))
            t.append(("a clean picture and a clean page give nothing", r["good.svg"] == "" and r["good.html"] == ""))
            t.append(("white words on a navy gradient are measured against the gradient, not called faint; a 'View' menu on a phone counts as "
                      "the menu; an escaped quotation mark in a page's data is not taken for a typeface", r["hero.html"] == ""))
        else:
            print("skipped  the browser checks: playwright is not installed in this Python")
            t.append(("a clean picture gives nothing from its text", r["good.svg"] == ""))
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    for name, ok in t:
        print(("ok       " if ok else "PROBLEM  ") + name)
    good_all = all(ok for _, ok in t)
    print(f"{sum(ok for _, ok in t)} of {len(t)} cases pass." if good_all else "THE SELF-TEST FAILED")
    return 0 if good_all else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--widths", default="1440,1024,390")
    ap.add_argument("--tokens", default=None)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.files:
        ap.error("give at least one file")
    files = [Path(f) for f in a.files]
    for f in files:
        if not f.exists():
            raise SystemExit(f"No such file: {f}")
    report, browsed = check(files, [int(w) for w in a.widths.split(",")], a.tokens, not a.no_browser)
    return 1 if show(report, browsed, not a.no_browser) else 0


if __name__ == "__main__":
    sys.exit(main())
