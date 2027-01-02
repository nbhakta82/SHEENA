#!/usr/bin/env python3
"""Capture a dashboard as a reader sees it: every tab screenshotted at the widths asked for, its text, and its controls.
For studying a reference page and for reviewing a project's own page side by side with it (SKILL.md, steps 1 and 5).

    python capture_dashboard.py URL_OR_FILE --out DIR [--widths 1440,390] [--full] [--wait-text Simulating] [--settle 1.5]

URL_OR_FILE is a web address or a local .html file. Only the page's top row of tabs is opened, not a second row
inside a view. Where a phone layout hides the tabs, each view is chosen from the page's "View" menu (a select) or opened by its
address. With --full, each picture taller than --tiles pixels (1200) is cut into tiles (DIR/NN-TAB-WIDTH-pK.png), because a
helper session given very tall pictures has ended with an error; --tiles 0 keeps one picture. Tabs are found as `nav button`, `[role=tab]` or `nav a`, inside
frames too (a page embedded in Google Sites). For each tab and width it writes DIR/NN-TAB-WIDTH.png (whole page at the
first width, the first screen at the others; with --full, the whole page at every width, as a review needs), DIR/NN-TAB.txt (the visible text) and, once, DIR/controls.json (every
select, input and button of each tab, with its options). A tab that computes in the browser is waited for until the
text given by --wait-text is gone (up to three minutes).

Needs playwright; uses Chrome or Edge if Playwright's own browser is not installed.
"""
import argparse, json, re, time
from pathlib import Path


def launch(pw):
    for channel in (None, "chrome", "msedge"):
        try:
            return pw.chromium.launch(channel=channel) if channel else pw.chromium.launch()
        except Exception:
            continue
    raise SystemExit("No browser for playwright: install Chrome or Edge, or run: python -m playwright install chromium")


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


def frame_with_tabs(page):
    for f in [page.main_frame] + page.frames:
        try:
            if f.locator("nav button, [role=tab], nav a").count():
                return f
        except Exception:
            continue
    return page.main_frame


def settle(frame, wait_text, seconds):
    time.sleep(seconds)
    if not wait_text:
        return
    end = time.time() + 180
    while time.time() < end and wait_text in frame.locator("body").inner_text():
        time.sleep(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--out", required=True)
    ap.add_argument("--widths", default="1440,390")
    ap.add_argument("--wait-text", default="")
    ap.add_argument("--settle", type=float, default=1.5)
    ap.add_argument("--full", action="store_true", help="the whole page at every width, not only at the first")
    ap.add_argument("--tiles", type=int, default=1200, help="with --full, cut pictures taller than this into tiles; 0: never")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    url = a.target if re.match(r"^https?://", a.target) else Path(a.target).resolve().as_uri()
    widths = [int(w) for w in a.widths.split(",")]
    from playwright.sync_api import sync_playwright
    controls, errors = {}, []
    with sync_playwright() as pw:
        b = launch(pw)
        for wi, w in enumerate(widths):
            page = b.new_page(viewport={"width": w, "height": 1000})
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url, wait_until="networkidle", timeout=120_000)
            f = frame_with_tabs(page)
            settle(f, a.wait_text, a.settle)
            tabs = f.locator("nav button, [role=tab], nav a")
            names = [(tabs.nth(k).text_content() or "").strip() for k in range(tabs.count())]
            for i, name in enumerate(names):
                slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:24] or f"tab{i}"
                how = open_view(f, tabs.nth(i))
                settle(f, a.wait_text, a.settle)
                full = wi == 0 or a.full
                height = page.evaluate("document.documentElement.scrollHeight")
                if full and a.full and a.tiles and height > a.tiles:
                    for k, top in enumerate(range(0, height, a.tiles)):
                        page.screenshot(path=str(out / f"{i:02d}-{slug}-{w}-p{k + 1}.png"), full_page=True,
                                        clip={"x": 0, "y": top, "width": w, "height": min(a.tiles, height - top)})
                else:
                    page.screenshot(path=str(out / f"{i:02d}-{slug}-{w}.png"), full_page=full)
                if wi == 0:
                    (out / f"{i:02d}-{slug}.txt").write_text(f.locator("body").inner_text(), encoding="utf-8")
                    controls[name] = f.evaluate("""() => [...document.querySelectorAll('select, input, button')]
                        .filter(e => e.offsetParent !== null)
                        .map(e => ({tag: e.tagName.toLowerCase(), id: e.id, text: (e.innerText || e.value || '').trim().slice(0, 60),
                                    options: e.tagName === 'SELECT' ? [...e.options].map(o => o.text.trim()) : undefined}))""")
                print(f"{w} px  {i:02d} {name}  ({how})  scroll width {page.evaluate('document.documentElement.scrollWidth')}")
            page.close()
        b.close()
    (out / "controls.json").write_text(json.dumps(controls, indent=1, ensure_ascii=False), encoding="utf-8")
    if errors:
        (out / "browser-errors.txt").write_text("\n".join(errors), encoding="utf-8")
    print(f"Wrote {out}: {len(controls)} tabs at {len(widths)} widths" + (f"; {len(errors)} browser errors" if errors else ""))


if __name__ == "__main__":
    main()
