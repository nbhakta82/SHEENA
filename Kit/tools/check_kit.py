#!/usr/bin/env python3
"""Check SHEENA itself: the pages agree with the files, and the tools that can test themselves pass.

    python tools/check_kit.py          in the SHEENA folder, or in a project's copy of it
    python tools/check_kit.py --all    also the self-test that needs a browser (tools/check_dashboard_layout.py)
    python tools/check_kit.py --quick  the pages (1 to 5), the packages and the browser of this Python, and only the
                                       self-tests that a change since the last full pass can touch

The full run (about two and a half minutes on a quiet computer) is for a change to the kit itself, before it is
released. When every self-test passes it writes tools/kit-manifest.json: the fingerprint of every tool and template as
they were. --quick then compares with it and runs only the self-tests a changed file can touch (its own file,
kit_common.py, or a file whose name it holds), and says which it carried. In a project moved to a newer draft
(playbooks/upgrade.md), the kit's files are those that passed at the kit's release, so --quick tests this computer's
Python and browser and any tool the project changed or merged, in a minute or less. The long dashboard self-test runs
beside the others; a self-test that fails while the computer is busy is run once more alone, and the output says so.

Run it after any change to the pages, templates or tools, before the change is used on a project. It tests that:
  1. every file of SHEENA that a page names exists;
  2. every template, every tool and every skill is named in at least one page (or is a form that tools/new_project.py
     puts in place), so none is forgotten;
  3. the draft number is stated in KIT-STATUS.md only;
  4. every form that tools/new_project.py puts in place exists;
  5. every Python file can be read by Python;
  6. the self-tests pass: the activity log, the sharing of version history between computers, the side copy that a second chat works in, the copying of legacy files, the time report, marking runs, the cluster
     tools, the check of the computer before set-up, the long-run guard of awake.py and its markers of runs in progress, the table of null tests read by check.py and the choice of checks an edit can affect (--changed), the rule for publishing, printing a text to pages, the dashboard starters (a scratch page built, checked and shown to fail; needs playwright, and says so when it is skipped), the layout of the structure picture, the TreeAge reading template, the null-test and own-stream
     templates, and the editable PDF of questions (needs reportlab and pypdf, and says so when it is skipped).
Exit code 0 if nothing is wrong. Uses only the Python standard library (the two template self-tests need numpy and are
skipped with a message if it is missing).
"""
import ast
import re
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
SKIPPED = []                                          # self-tests with a part that did not run here
PAGES = [KIT / n for n in ("AGENTS.md", "README.md", "KIT-STATUS.md")] + sorted((KIT / "playbooks").glob("*.md")) \
    + sorted((KIT / "design").glob("*.md")) + sorted((KIT / "templates").glob("*.md")) + sorted((KIT / "skills").glob("*/SKILL.md"))
NAMED = re.compile(r"`((?:templates|playbooks|tools|design|skills)/[A-Za-z0-9_./-]+)`")


def main():
    problems = []
    text = {p: p.read_text(encoding="utf-8") for p in PAGES if p.exists()}
    # 1 every file named exists
    for page, t in text.items():
        for name in sorted(set(NAMED.findall(t))):
            if not (KIT / name.rstrip("/.")).exists() and name != "tools/kit-manifest.json":      # written by this check once it passes
                problems.append(f"{page.relative_to(KIT)} names {name}, which does not exist")
    # 2 nothing forgotten (KIT-STATUS.md lists changes; being named only there does not count as being used)
    used = "\n".join(t for p, t in text.items() if p.name != "KIT-STATUS.md")
    placed = (KIT / "tools" / "new_project.py").read_text(encoding="utf-8")     # a form that new_project.py puts in place is in use
    for folder in ("templates", "tools"):
        for f in sorted((KIT / folder).iterdir()):
            if f.name.startswith(".") or f.name == "__pycache__" or f.name == "kit_common.py":
                continue
            if f"{folder}/{f.name}" not in used and not (folder == "templates" and f'"{f.name}"' in placed):
                problems.append(f"{folder}/{f.name} is not named in any page")
    # 3 the draft number in one place
    status = text.get(KIT / "KIT-STATUS.md", "")
    if not re.search(r"^Draft [0-9.]+", status, re.M):
        problems.append("KIT-STATUS.md does not state the draft number on a line that starts with 'Draft'")
    for page, t in text.items():
        if page.name not in ("KIT-STATUS.md",) and re.search(r"\b[Dd]raft [0-9]+\.[0-9]+", t):
            problems.append(f"{page.relative_to(KIT)} states a draft number; it belongs in KIT-STATUS.md only")
    # 4 the forms new_project.py places
    src = (KIT / "tools" / "new_project.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("PLACE", "PLACE_LEGACY"):
            for key in ast.literal_eval(node.value):
                if not (KIT / "templates" / key).exists():
                    problems.append(f"tools/new_project.py places templates/{key}, which does not exist")
    # 4b the form starters: each can be read by the form tool, and a starter that fills a document names only rows that
    # document's template has (a row renamed in the template would otherwise be found only when a lead signs)
    sys.path.insert(0, str(KIT / "tools"))
    import form as form_tool
    for f in sorted((KIT / "templates" / "forms").glob("*.json")):
        try:
            spec = form_tool.load_spec(f)
        except (ValueError, OSError) as err:
            problems.append(f"templates/forms/{f.name} cannot be used as a form: {err}")
            continue
        target = KIT / "templates" / Path(spec.get("target") or "").name
        if spec.get("target") and target.exists():
            rows = set(re.findall(r"^\|\s*([^|]+?)\s*\|", target.read_text(encoding="utf-8"), re.M))
            for i in spec["items"]:
                if i.get("row") and i["row"] not in rows:
                    problems.append(f"templates/forms/{f.name}: the entry '{i['key']}' fills the row '{i['row']}', which templates/{target.name} does not have")
    # 5 Python files parse
    for d in sorted((KIT / "skills").iterdir()) if (KIT / "skills").is_dir() else []:      # a skill is a folder with SKILL.md, named in a page
        if d.is_dir() and not (d / "SKILL.md").exists():
            problems.append(f"skills/{d.name} has no SKILL.md")
        if d.is_dir() and f"skills/{d.name}/" not in used:
            problems.append(f"skills/{d.name}/ is not named in any page")
    for f in sorted(list((KIT / "tools").rglob("*.py")) + list((KIT / "templates").glob("*.py")) + list((KIT / "skills").rglob("*.py"))):
        try:
            ast.parse(f.read_text(encoding="utf-8"))
        except SyntaxError as err:
            problems.append(f"{f.relative_to(KIT)} cannot be read by Python: {err}")
    # 6 self-tests
    tests = [("tools/ai_use_report.py", False), ("tools/starters.py", False), ("tools/transcript.py", False), ("tools/setup_form.py", False), ("tools/decide.py", False), ("tools/results.py", False), ("tools/home.py", False), ("tools/log.py", False), ("tools/legacy_files.py", False), ("tools/time_report.py", False), ("tools/runs.py", False),
             ("tools/cluster.py", False), ("tools/awake.py", False), ("tools/check.py", False), ("tools/preflight.py", False), ("tools/form.py", False), ("tools/read_shared.py", False), ("tools/check_structure.py", False), ("tools/kit_common.py", False), ("tools/devlog.py", False), ("tools/source_review.py", False), ("tools/evidence_review.py", False), ("tools/parameter_board.py", False), ("tools/draw_structure.py", False), ("tools/publish.py", False), ("tools/print_pages.py", False),
             ("templates/dashboard-check.py", False),      # builds a scratch page in a browser; skips itself, saying so, without playwright
             ("templates/null-test-check.py", True), ("templates/own-stream-check.py", True),
             ("templates/engine-cohort.py", True),         # the starter engines: each runs its example in a scratch project, with the
             ("templates/engine-patient.py", "numba"),     # Kit's own check of the streams and null test hooked to it
             ("templates/treeage-read.py", False),
             ("tools/fillable_pdf.py", False),             # skips itself, saying so, without reportlab and pypdf
             ("tools/check_look.py", False),               # its browser part skips itself, saying so, without playwright
             ("tools/draw_process.py", False), ("tools/history_sync.py", False), ("tools/side_copy.py", False), ("tools/release.py", False)]
    if "--all" in sys.argv[1:]:
        tests.append(("tools/check_dashboard_layout.py", False))
    try:
        import numpy  # noqa: F401
        have_numpy = True
    except ImportError:
        have_numpy = False
    try:
        import numba  # noqa: F401
        have_numba = True
    except ImportError:
        have_numba = False
    quick = "--quick" in sys.argv[1:]
    record = read_manifest()
    changed = changed_since(record) if quick and record else None
    if quick:
        problems += environment_problems()
        if record is None:
            print("No record of a full pass of these tools (tools/kit-manifest.json): every self-test runs.")
        else:
            print(f"Since the full pass recorded on {record.get('when', '?')}: " + (", ".join(sorted(changed)[:8]) + ("..." if len(changed) > 8 else "")
                                                                                 if changed else "no tool or template has changed") + ".")
    todo = []
    for name, needs_numpy in tests:
        if needs_numpy and not have_numpy:
            print(f"skipped  {name} --self-test (numpy is not installed in this Python)")
            SKIPPED.append(name)
            continue
        if needs_numpy == "numba" and not have_numba:
            print(f"skipped  {name} --self-test (numba is not installed in this Python)")
            SKIPPED.append(name)
            continue
        if changed is not None and not affected(name, changed):
            print(f"passed   {name} --self-test (at the full pass of {record.get('when', '?')}; nothing it uses has changed)")
            continue
        todo.append(name)
    failed = run_self_tests(todo)
    problems += failed
    if SKIPPED:
        print(f"NOTE  parts of {len(SKIPPED)} self-test{'s' if len(SKIPPED) > 1 else ''} were skipped ({', '.join(SKIPPED)}), so this is not "
              "recorded as a full pass. For a release, use a Python with numpy, numba, openpyxl, playwright, reportlab and pypdf.")
    if not problems and not SKIPPED and not quick and "--all" not in sys.argv[1:]:
        write_manifest()                               # what passed: a --quick run later tests only what has changed since
    for p in problems:
        print("PROBLEM:", p)
    draft = re.search(r"^Draft ([0-9.]+)", status, re.M)
    print(f"\nSHEENA draft {draft.group(1) if draft else '?'}: {len(text)} pages read; {len(problems)} problems.")
    return 1 if problems else 0


MANIFEST = KIT / "tools" / "kit-manifest.json"
LONG = ("templates/dashboard-check.py",)              # run beside the others: it alone takes as long as the rest together


def code_files():
    return sorted(p for p in list((KIT / "tools").glob("*.py")) + list((KIT / "templates").rglob("*")) if p.is_file() and "__pycache__" not in p.parts)


def write_manifest():
    """The SHA-256 of every tool and template as they were when every self-test passed. Written only when it differs."""
    import datetime
    import hashlib
    import json
    files = {p.relative_to(KIT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in code_files()}
    old = read_manifest()
    if old and old.get("files") == files:
        return
    MANIFEST.write_text(json.dumps({"when": datetime.date.today().isoformat(), "files": files}, indent=0, sort_keys=True) + "\n", encoding="utf-8")


def read_manifest():
    import json
    try:
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def changed_since(record):
    import hashlib
    now = {p.relative_to(KIT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in code_files()}
    was = record.get("files", {})
    return {f for f in set(now) | set(was) if now.get(f) != was.get(f)}


def affected(name, changed):
    """Does a change touch this self-test? Its own file; kit_common.py, which every tool uses; or a file whose name the
    tool's text holds (a tool that imports form.py, a template's test that copies parameter_board.py)."""
    if name in changed or "tools/kit_common.py" in changed:
        return True
    text = (KIT / name).read_text(encoding="utf-8", errors="replace")
    return any(Path(f).name in text or Path(f).stem in text.split() for f in changed)


def environment_problems():
    """What --quick asks of this Python, since the self-tests it skips also tried the packages: the packages the tools
    need import, a browser starts, and a function compiles with numba where numba is installed."""
    out = []
    for mod in ("numpy", "openpyxl", "playwright"):
        try:
            __import__(mod)
        except ImportError:
            out.append(f"this Python has no {mod} (templates/requirements.txt)")
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            for channel in (None, "chrome", "msedge"):
                try:
                    b = pw.chromium.launch(channel=channel) if channel else pw.chromium.launch()
                    b.close()
                    break
                except Exception:                      # noqa: BLE001
                    continue
            else:
                out.append("no browser starts for playwright: python -m playwright install chromium")
    except ImportError:
        pass
    try:
        import numba
        numba.njit(lambda x: x + 1)(1)
    except ImportError:
        pass
    except Exception as err:                           # noqa: BLE001
        out.append(f"numba is installed and cannot compile: {err}")
    print("The packages and the browser: " + ("PROBLEM" if out else "ok"))
    return out


def busy():
    import os
    try:
        return os.getloadavg()[0] > (os.cpu_count() or 1) / 2
    except (AttributeError, OSError):
        return False


def run_self_tests(names):
    """Run the self-tests, the long one beside the others; a test that fails while the computer is busy is run once more,
    alone, and the output says so (a few cases time a page in a browser, and fail when another project holds the
    computer). Returns the problems."""
    import time
    long_ = [n for n in names if n in LONG]
    procs = {n: subprocess.Popen([sys.executable, str(KIT / n), "--self-test"], cwd=KIT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
             for n in long_}
    results = {}
    for n in names:
        if n in long_:
            continue
        r = subprocess.run([sys.executable, str(KIT / n), "--self-test"], cwd=KIT, capture_output=True, text=True)
        results[n] = (r.returncode, r.stdout + r.stderr)
        print(f"{'ok      ' if r.returncode == 0 else 'PROBLEM '} {n} --self-test", flush=True)
    for n, pr in procs.items():
        out, _ = pr.communicate()
        results[n] = (pr.returncode, out)
        print(f"{'ok      ' if pr.returncode == 0 else 'PROBLEM '} {n} --self-test", flush=True)
    problems = []
    SKIPPED.extend(n for n in names if any(x.startswith("skip") for x in (line.strip() for line in results[n][1].splitlines())))
    for n in names:
        code, out = results[n]
        if code != 0 and busy():
            time.sleep(2)
            r = subprocess.run([sys.executable, str(KIT / n), "--self-test"], cwd=KIT, capture_output=True, text=True)
            print(f"{'ok      ' if r.returncode == 0 else 'PROBLEM '} {n} --self-test, run again alone: the computer was busy "
                  f"(load above half its cores) when it failed" + (" the first time" if r.returncode == 0 else ""), flush=True)
            if r.returncode == 0:
                continue
            out = r.stdout + r.stderr
        if code != 0:
            problems.append(f"{n} --self-test failed: " + " / ".join(out.strip().splitlines()[-3:]))
    return problems


if __name__ == "__main__":
    sys.exit(main())
