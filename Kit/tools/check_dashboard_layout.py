#!/usr/bin/env python3
"""Measure every chart of a dashboard page for text that is cut off, overlapped, or crossed by a line.

    python tools/check_dashboard_layout.py PAGE [--routes a,b,c] [--tabs-selector SELECTOR] [--widths 1440,1024,390]
    python tools/check_dashboard_layout.py --self-test

PAGE is a file or a web address. The views are opened one by one, either by their address after the # (--routes) or by
clicking the buttons that match --tabs-selector (default: nav buttons and role=tab); where a phone layout hides them,
each view is chosen from the page's "View" menu (a select) or opened by its address. At each width, for each view, in every
<svg> wider than 100 px, the script finds the position of every <text> and reports:

  * text cut off at the edge of its chart;
  * text on top of other text;
  * a line, a curve or a marker drawn over a number (a line that is drawn before the text, when the text has a white
    outline (paint-order: stroke), does not count, nor does a pale grid line; the outline is what keeps the number clear);
  * a line that comes within 2 px of an outlined number;
  * a view that scrolls sideways.

Add --wait-selector to wait for something that shows a view has finished drawing (a live view that simulates in the browser).
The script writes nothing. Exit code 0 when nothing is found. It needs the playwright package and Chrome, Edge or
Playwright's Chromium. Show once that it can fail: --self-test runs it on a small page with a line through a number and a
label cut off, and on a clean one.
"""
import argparse
import sys
import tempfile
from pathlib import Path

JS = """(opts) => {
  const out = [], follows = (a, b) => !!(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING);
  const pale = new Set(opts.paleStrokes);
  // a grid line: one of the named pale colours, or any light or faint stroke as drawn (a class in the page's style sheet counts too)
  const light = el => { const s = getComputedStyle(el), m = (s.stroke || '').match(/[\d.]+/g), op = +(s.strokeOpacity || 1) * +(s.opacity || 1);
    if (pale.has(el.getAttribute('stroke')) || op < 0.35) return true; if (!m) return false;
    const v = m.slice(0, 3).map(x => { x = +x / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2] > 0.6; };
  [...document.querySelectorAll('svg')].filter(sv => sv.getBoundingClientRect().width > 100 && sv.closest(opts.scope)).forEach(svg => {
    const card = svg.closest('.card') || svg.closest('figure') || svg.parentElement, title = ((card.querySelector('h1,h2,h3') || card).textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 40);
    const m = svg.getScreenCTM(), sr = svg.getBoundingClientRect(), pt = (x, y) => { const q = svg.createSVGPoint(); q.x = x; q.y = y; const r = q.matrixTransform(m); return [r.x, r.y]; };
    const texts = [...svg.querySelectorAll('text')].filter(t => t.textContent.trim() && t.getBoundingClientRect().width > 0).map(t => {
      const r = t.getBoundingClientRect(), cs = getComputedStyle(t);
      return {el: t, t: t.textContent.trim().replace(/\\s+/g, ' '), x0: r.left, x1: r.right, y0: r.top, y1: r.bottom, halo: cs.paintOrder.startsWith('stroke') && cs.stroke !== 'none', white: cs.fill === 'rgb(255, 255, 255)'};
    });
    texts.forEach(t => {
      if (t.x0 < sr.left - 1 || t.x1 > sr.right + 1) out.push([title, t.t, 'is cut off at the edge of its chart']);
      if (t.white) return;             // white text on a coloured bar: the bar was drawn first
      // a line drawn after an outlined number must keep 2 px clear of it; one drawn before is hidden by the outline only near the
      // letters, so it must not run through the number itself (a red reference line through two value labels passed before)
      const box = pd => (x, y) => x > t.x0 + pd && x < t.x1 - pd && y > t.y0 + pd && y < t.y1 - pd;
      const near = box(t.halo ? -2 : 1), through = box(Math.min(3, (t.y1 - t.y0) / 4));
      svg.querySelectorAll('line').forEach(l => {
        if (light(l)) return;
        const inside = t.halo && !follows(t.el, l) ? through : near;
        const [ax, ay] = pt(+l.getAttribute('x1'), +l.getAttribute('y1')), [bx, by] = pt(+l.getAttribute('x2'), +l.getAttribute('y2'));
        for (let i = 0; i <= 60; i++) if (inside(ax + (bx - ax) * i / 60, ay + (by - ay) * i / 60)) { out.push([title, t.t, 'has a line through it']); break; }
      });
      svg.querySelectorAll('path').forEach(pa => {
        const stroke = pa.getAttribute('stroke'), fill = pa.getAttribute('fill');
        if (!stroke || stroke === 'none' || light(pa) || (fill && fill !== 'none' && stroke === '#fff')) return;
        const inside = t.halo && !follows(t.el, pa) ? through : near;
        let L; try { L = pa.getTotalLength(); } catch (e) { return; }
        for (let s = 0; s <= L; s += Math.max(1, L / 400)) { const q = pa.getPointAtLength(s), [x, y] = pt(q.x, q.y); if (inside(x, y)) { out.push([title, t.t, 'has a curve through it']); break; } }
      });
    });
    for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
      const a = texts[i], b = texts[j];
      if (Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0) > 2 && Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0) > 3) out.push([title, a.t, 'overlaps ' + b.t]);
    }
  });
  return out;
}"""


OPEN_HIDDEN = """(k) => {      // a view whose tab is hidden at this width: through a visible "View" menu (a select), else by its address
  const s = [...document.querySelectorAll('select')].find(s => s.offsetParent !== null && [...s.options].some(o => o.value === k || o.value === '#' + k));
  if (s) { s.value = [...s.options].find(o => o.value === k || o.value === '#' + k).value; s.dispatchEvent(new Event('change', {bubbles: true})); return 'menu'; }
  if (k) { location.hash = k; return 'address'; } return ''; }"""


def open_view(frame, tab):
    """Open the view of one tab: click it where it can be seen; where a phone layout hides it, choose it from the View menu
    or go to its address (the tab's data-view, href or aria-controls). Returns how it was opened."""
    if tab.is_visible():
        tab.click()
        return "tab"
    key = tab.get_attribute("data-view") or (tab.get_attribute("href") or "").lstrip("#") or tab.get_attribute("aria-controls") or ""
    return frame.evaluate(OPEN_HIDDEN, key) or "not opened"


def launch(pw):
    for channel in (None, "chrome", "msedge"):
        try:
            return pw.chromium.launch(channel=channel) if channel else pw.chromium.launch()
        except Exception:
            continue
    raise SystemExit("No browser could be started: Playwright's Chromium is not installed and neither Chrome nor Edge was found.")


STEADY = """() => { const b = document.body; let n = 0, t = '';
  document.querySelectorAll('svg text').forEach(e => { n++; if (n < 40) { const r = e.getBoundingClientRect(); t += Math.round(r.x) + ',' + Math.round(r.y) + ';'; } });
  return [b.scrollWidth, b.scrollHeight, n, t].join('|'); }"""


def settle(pg, most_ms):
    """Wait until the page has stopped changing (its size and the place of its chart text the same twice running, 80 ms
    apart, fonts loaded), and at most most_ms. A page drawn at once (the dashboard starter's) settles in about 0.2 s;
    a fixed wait of 0.7 s at every view and width made this check two thirds of the dashboard check's time."""
    import time
    end, last = time.time() + most_ms / 1000, None
    try:
        pg.wait_for_function("document.fonts ? document.fonts.status === 'loaded' : true", timeout=max(1, most_ms))
    except Exception:                                  # noqa: BLE001  fonts still loading at the limit: measure anyway
        pass
    while time.time() < end:
        now = pg.evaluate(STEADY)
        if now == last:
            return
        last = now
        pg.wait_for_timeout(80)


def run(page_url, routes, tabs_selector, widths, wait_selector, scope, pale, settle_ms):
    from playwright.sync_api import sync_playwright
    found = {}
    with sync_playwright() as pw:
        browser = launch(pw)
        for width in widths:
            pg = browser.new_context(viewport={"width": width, "height": 1000}).new_page()
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.goto(page_url); settle(pg, settle_ms)
            views = routes or [i for i in range(pg.locator(tabs_selector).count())]
            for v in views:
                if routes:
                    pg.goto(page_url.split("#")[0] + "#" + v); pg.reload()
                else:
                    open_view(pg, pg.locator(tabs_selector).nth(v))
                if wait_selector:
                    pg.wait_for_selector(wait_selector, timeout=120000)
                settle(pg, settle_ms)
                label = v if routes else (pg.locator(tabs_selector).nth(v).text_content() or "").strip()
                if pg.evaluate("document.documentElement.scrollWidth > innerWidth"):
                    found.setdefault((label, "(page)", "", "scrolls sideways"), set()).add(width)
                for title, text, what in pg.evaluate(JS, {"paleStrokes": pale, "scope": scope}):
                    found.setdefault((label, title, text, what), set()).add(width)
            for e in errors:
                found.setdefault(("(page)", "", e, "gave a browser error"), set()).add(width)
            pg.context.close()
        browser.close()
    return found


def report(found):
    for (view, title, text, what), ws in sorted(found.items()):
        print(f"PROBLEM: view '{view}', chart '{title}': {('the text ' + repr(text) + ' ') if text else ''}{what} (at {', '.join(str(w) for w in sorted(ws))} px)")
    print("PASS" if not found else f"FAIL: {len(found)} problems")


TOY = """<!doctype html><meta charset=utf-8><style>body{font:13px sans-serif}svg text{paint-order:stroke;stroke:#fff;stroke-width:3.5px}svg text.light{fill:#fff;stroke:none}</style>
<div class=card><h2>Clean chart</h2><svg width=420 height=160>
<line x1=10 x2=410 y1=40 y2=40 stroke="#e3e9f1"/><line x1=10 x2=410 y1=100 y2=100 stroke="#0f1b2e" stroke-dasharray="6 4"/>
<rect x=60 y=70 width=60 height=70 fill="#12a244"/><text x=90 y=128 text-anchor=middle class=light>85%</text>
<text x=90 y=62 text-anchor=middle>71.9</text><line x1=150 x2=150 y1=50 y2=150 stroke="#D11947" stroke-width=2 /><text x=154 y=90>beside the line</text><text x=220 y=40 text-anchor=middle>label on a pale grid line</text></svg></div>"""
BAD = """<!doctype html><meta charset=utf-8><style>body{font:13px sans-serif}</style>
<div class=card><h2>Flawed chart</h2><svg width=420 height=160>
<text x=90 y=104 text-anchor=middle>71.9</text><line x1=10 x2=410 y1=100 y2=100 stroke="#0f1b2e"/>
<path d="M200,20 C220,60 260,60 280,20" stroke="#D11947" fill="none"/><text x=240 y=47 text-anchor=middle>curve</text>
<line x1=60 x2=60 y1=60 y2=150 stroke="#D11947" stroke-width=2 /><text x=60 y=112 text-anchor=middle style="paint-order:stroke;stroke:#fff;stroke-width:3.5px">8,780,763</text>
<text x=300 y=140>a label that runs off the edge of its chart</text><text x=20 y=20>first</text><text x=24 y=22>second</text></svg></div>"""


def self_test():
    tmp = Path(tempfile.mkdtemp())
    (tmp / "good.html").write_text(TOY); (tmp / "bad.html").write_text(BAD)
    from playwright.sync_api import sync_playwright
    results = {}
    with sync_playwright() as pw:
        browser = launch(pw)
        for name in ("good", "bad"):
            pg = browser.new_page(viewport={"width": 800, "height": 600}); pg.goto((tmp / f"{name}.html").as_uri())
            results[name] = pg.evaluate(JS, {"paleStrokes": ["#e3e9f1", "#eef2f7"], "scope": "body"})  # look: not drawn (grid colours this check recognises)
        browser.close()
    print("clean page:", results["good"] or "nothing found")
    print("flawed page:", [(t, w) for _, t, w in results["bad"]])
    ok = not results["good"] and any("line through" in w for _, _, w in results["bad"]) and any("curve through" in w for _, _, w in results["bad"]) \
        and any("cut off" in w for _, _, w in results["bad"]) and any("overlaps" in w for _, _, w in results["bad"]) \
        and any(x == "8,780,763" and "line through" in w for _, x, w in results["bad"])
    print("self-test:", "the tool finds what it should and nothing on a clean page" if ok else "FAILED")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page", nargs="?")
    ap.add_argument("--routes", help="comma-separated addresses after the # that open each view")
    ap.add_argument("--tabs-selector", default="nav button, [role=tab]")
    ap.add_argument("--widths", default="1440,1024,390")
    ap.add_argument("--wait-selector", help="something that is on screen when a view has finished drawing")
    ap.add_argument("--scope", default="body", help="only charts inside this selector are measured")
    ap.add_argument("--pale-strokes", default="#e3e9f1,#eef2f7", help="stroke colours of grid lines that may lie behind numbers")  # look: not drawn (grid colours this check recognises)
    ap.add_argument("--settle-ms", type=int, default=700, help="the most to wait for a view to stop changing")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        sys.exit(self_test())
    if not a.page:
        ap.error("give the page, or --self-test")
    url = a.page if "://" in a.page else Path(a.page).resolve().as_uri()
    found = run(url, [r for r in a.routes.split(",") if r] if a.routes else None, a.tabs_selector, [int(w) for w in a.widths.split(",")],
                a.wait_selector, a.scope, a.pale_strokes.split(","), a.settle_ms)
    report(found)
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
