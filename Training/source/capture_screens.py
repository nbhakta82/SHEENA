"""Take the pictures for the website and the video from made-up test projects. Never a real project: these are public.

    python capture_screens.py A_PROJECT B_PROJECT SHEENA_COPY [--only name,name] [--sign]

A_PROJECT   a made-up new model with its gates signed (its Gate 5 waiting to be signed again shows "what signing confirms")
B_PROJECT   a made-up legacy update
SHEENA_COPY a copy of the kit, for the set-up page
--sign      sign A's Gate 5 first (in the page, as the made-up lead), for the pictures taken after release

Writes assets/screens/NAME.jpg (1120 x 672, for the video) and ../../Website/screens/NAME.jpg (1440 x 900).
Home paths, the computer's name and the git name are replaced before each picture. Needs playwright and Chrome.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

SRC = Path(__file__).resolve().parent
VIDEO = SRC / "assets" / "screens"
WEB = SRC.parent.parent / "Website" / "screens"
SIGNER = "SMOKE TEST simulated lead"


def run(cwd, *args, env=None):
    r = subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True, env=env)
    return r.stdout + r.stderr


def address(out):
    m = re.search(r"(http://127\.0\.0\.1:\d+)/\S*\?t=([\w-]+)", out)
    if not m:
        raise SystemExit("No address for the page:\n" + out)
    return m.group(1), m.group(2)


def private():
    words = {str(Path.home()): "/Users/you"}
    for cmd, repl in ((["scutil", "--get", "ComputerName"], "your computer"), (["git", "config", "--global", "user.name"], "Your name"),
                      (["git", "config", "--global", "user.email"], "you@example.org")):
        got = subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
        if got:
            words[got] = repl
    return words


CLEAN = """w => { const fix = s => Object.entries(w).reduce((t, [a, b]) => t.split(a).join(b), s);
 document.querySelectorAll('.box.tell').forEach(e => e.remove());      // "the assistant is not watching": true only while capturing
 const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n; while ((n = tw.nextNode())) n.nodeValue = fix(n.nodeValue);
 document.querySelectorAll('input,textarea').forEach(e => e.value = fix(e.value)); }"""

FIND = """([q, off]) => { let el = null;
 if (q.startsWith('css=')) el = document.querySelector(q.slice(4));
 else if (q.startsWith('[') || q.startsWith('#') || q.startsWith('.')) el = document.querySelector(q);
 else el = [...document.querySelectorAll('h1,h2,h3,h4,legend,label,summary,caption,b,strong,p')].find(e => e.offsetParent && e.textContent.includes(q));
 if (!el) return false; window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - off); return true; }"""


def shoot(page, url, name, folder, size, scroll=None, before=None, tab=None, offset=90):
    page.set_viewport_size({"width": size[0], "height": size[1]})
    page.goto(url)
    page.wait_for_timeout(900)
    if tab:
        page.click(f'[role=tab][data-view="{tab}"]')
        page.wait_for_timeout(700)
    if before:
        page.evaluate(before)
        page.wait_for_timeout(300)
    page.evaluate(CLEAN, private())
    if scroll and not page.evaluate(FIND, [scroll, offset]):
        print(f"  {name}: '{scroll}' not found; captured the top")
    page.wait_for_timeout(400)
    folder.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(folder / f"{name}.jpg"), type="jpeg", quality=88)
    print(f"  {folder.parent.name}/{folder.name}/{name}.jpg")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    only = next((a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("--only=")), None)
    a_dir, b_dir, kit = (Path(x).resolve() for x in args)
    a_url, a_t = address(run(a_dir, "tools/form.py", "home", "--no-browser"))
    b_url, b_t = address(run(b_dir, "tools/form.py", "home", "--no-browser"))
    form = lambda f: f"{a_url}/f/{f}?t={a_t}"                    # noqa: E731
    bform = lambda f: f"{b_url}/f/{f}?t={b_t}"                   # noqa: E731
    env = dict(os.environ, SHEENA_SETUP_HOME=str(a_dir.parent / "setup-home"))
    s_out = run(kit, "tools/setup_form.py", "open", "--name", "Screening for condition X", "--no-browser", env=env)
    s_url, s_t = address(s_out)
    setup = f"{s_url}/f/setup?t={s_t}"
    dash = (a_dir / "reports/dashboard.html").as_uri()
    report = (a_dir / "reports/screening-summary.html").as_uri()
    explain = "() => { const d = document.querySelector('[data-key=perspective] details'); if (d) d.open = true; }"
    home, params = f"{a_url}/?t={a_t}", f"{a_url}/parameters?t={a_t}"

    video = [("setup", setup, {}), ("setup-kind", setup, {"scroll": "Kind of project"}),
             ("g1", form("gate1-question"), {}), ("g1-strat", form("gate1-question"), {"scroll": "[data-key=perspective]", "before": explain}),
             ("g2-mat", form("gate2-materials"), {}), ("g2", form("gate2-structure"), {"scroll": "css=figure"}),
             ("g2-opt", form("gate2-structure"), {"scroll": "Which structure"}), ("g2-null", form("gate2-structure"), {"scroll": "null tests apply"}),
             ("src", form("source-review"), {}), ("g3", form("gate3-evidence"), {}), ("g3-ph", form("gate3-evidence"), {"scroll": "Placeholders that remain"}),
             ("params", params, {}), ("params-form", form("params-effect"), {}),
             ("newp", form("new-parameters"), {"scroll": "css=input[type=radio]:checked", "offset": 330}),
             ("ev", form("evidence-hr_progress_treated"), {"scroll": "css=input[type=radio]:checked", "offset": 420}), ("ev-dec", form("evidence-hr_progress_treated"), {"scroll": "Your decision"}),
             ("dash-val", dash, {"tab": "validation"}), ("g4", form("gate4-validation"), {}),
             ("g5-prod", form("gate5-release"), {"scroll": "[data-key=products]"}), ("dash", dash, {"tab": "overview"}),
             ("dash-sens", dash, {"tab": "sensitivity"}), ("dash-unc", dash, {"tab": "uncertainty"}),
             ("g5-confirm", form("gate5-release"), {}), ("report", report, {}),
             ("b-legacy", bform("legacy-materials"), {}), ("b-find", bform("audit-decisions"), {"scroll": "Finding 1"}),
             ("b-g4", bform("gate4-validation"), {"scroll": "The reproduction"}), ("home", home, {})]
    web = [("parameters", params, {}), ("gate1", form("gate1-question"), {}), ("gate2", form("gate2-structure"), {}),
           ("evidence", form("evidence-hr_progress_treated"), {}), ("dashboard", dash, {"tab": "overview"}),
           ("gate5", form("gate5-release"), {}), ("report", report, {}), ("forms-home", home, {})]
    signing = "--sign" in sys.argv
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome")
        page = b.new_page()
        if signing:
            page.goto(form("gate5-release"))
            page.wait_for_timeout(900)
            page.fill("#name", SIGNER)
            page.check("#approve")
            page.click("#signbtn")
            page.wait_for_timeout(4000)
            print("signed Gate 5:", page.inner_text("body")[:300].replace("\n", " "))
        for folder, shots, size in ((VIDEO, video, (1120, 672)), (WEB, web, (1440, 900))):
            for name, url, how in shots:
                if only and name not in only:
                    continue
                shoot(page, url, name, folder, size, **how)
        b.close()
    run(a_dir, "tools/form.py", "stop")
    run(b_dir, "tools/form.py", "stop")
    run(kit, "tools/setup_form.py", "stop", env=env)


if __name__ == "__main__":
    main()
