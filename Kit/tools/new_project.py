#!/usr/bin/env python3
"""Make a new project folder from SHEENA.

    python tools/new_project.py "PATH/TO/New project folder" --route audit --name "Name of the model in text"

A project is a copy of the whole of SHEENA (the standing instructions, the playbooks, the templates, the tools and the
design files), with the project's own folders and the forms from templates/ put in place, and its activity log started.
Run this from the SHEENA folder, or from another project, to start the next one.

    --route   audit, update or new (playbooks/0-start.md, step 1). For audit and update the forms for a legacy model
              are put in place as well: the findings register, the description of the legacy model, the tables that
              compare the published values with the code, and the table of how long the legacy model took.
    --name    what the model is called in text that readers see
    --practice  a practice project (teaching, a test or a first sketch), the lead's choice at set-up: no search of the
              literature, and everything it makes says "Practice model, not for use" (playbooks/0-start.md)
    --setup   also set up the software, so the lead does not have to (playbooks/0-start.md): make the Python environment
              and install requirements.txt into it, start version control, give git the name and email for saved
              versions, run the first check, and write all of it into STATUS.md and the activity log. The choices come
              from tools/preflight.py and are the ones the lead approved:
                --python EXE      the Python to build the environment from (or uv:3.12 to let uv bring its own)
                --env PATH        where the environment goes (outside any synchronised folder)
                --git-data PATH   where the git data go when the project is in a synchronised folder
                --git-name, --git-email   put on saved versions, for this project only
                --no-install      make the environment without installing the packages (tests only)

The new folder must not exist yet (or be empty) and must not be inside the folder this is run from. Where it goes is
the lead's choice: one folder per project, beside other projects, not inside SHEENA.
Without --setup nothing is installed and no version control is set up.
Uses only the Python standard library.
"""
import argparse
import re
import json
import shutil
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
COPY = ("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".github", "README.md", "KIT-STATUS.md", "playbooks", "templates", "tools", "design", "skills")
FOLDERS = ("inputs", "shared/papers", "engine", "checks/fast", "checks/full", "runs", "reports/validation", "reports/methods", "reports/forms", "dashboard",
           "legacy", "reference", "log")
PLACE = {"decision-problem.md": "decision-problem.md", "decisions.md": "decisions.md", "STATUS.md": "STATUS.md",
         "sign-off.md": "sign-off.md", "parameters.csv": "inputs/parameters.csv", "structure.csv": "inputs/structure.csv",
         "states.csv": "inputs/states.csv", "run-log.csv": "runs/run-log.csv", "validation-report.md": "reports/validation-report.md",
         "gitignore": ".gitignore", "requirements.txt": "requirements.txt", "null-tests.csv": "reports/null-tests.csv",
         "scenarios.csv": "inputs/scenarios.csv", "release.md": "reports/release.md", "structure.md": "reports/structure.md", "parameters.md": "reports/parameters.md", "input-check.py": "checks/fast/10_inputs.py",
         "findings-register.csv": "reports/findings-register.csv",
         "build_workbook.py": "reports/build_workbook.py", "check_workbook.py": "reports/check_workbook.py",
         "build_methods.py": "reports/methods/build_methods.py", "methods-template.md": "reports/methods/methods-template.md",
         "decision-register.csv": "reports/methods/decision-register.csv",
         "results-of-record.csv": "reports/results-of-record.csv",
         "methods-confirmed.csv": "reports/methods/confirmed.csv",
         "dashboard-build.py": "dashboard/build.py", "dashboard-template.html": "dashboard/template.html",
         "dashboard-check.py": "checks/full/30_dashboard.py", "reads.json": "checks/reads.json"}
PLACE_LEGACY = {"legacy-description.md": "reports/legacy-description.md",
                "version-differences.csv": "reports/version-comparison/differences.csv",
                "published-inputs.csv": "reference/publication/published-inputs.csv",
                "published-results.csv": "reference/publication/published-results.csv",
                "legacy-times.csv": "reference/legacy-times.csv"}
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--route", required=True, choices=("audit", "update", "new"))
    ap.add_argument("--name", default="")
    ap.add_argument("--practice", action="store_true")
    ap.add_argument("--setup", action="store_true")
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--env")
    ap.add_argument("--git-data")
    ap.add_argument("--git-name")
    ap.add_argument("--git-email")
    ap.add_argument("--no-install", action="store_true")
    a = ap.parse_args()
    if a.setup and not a.env:
        print("Not made: --setup needs --env (where the Python environment goes). tools/preflight.py recommends one."); return 2
    dest = Path(a.folder).expanduser().resolve()
    if dest == KIT or KIT in dest.parents:
        print(f"Not made: {dest} is inside {KIT}. A project is its own folder, beside SHEENA, not inside it."); return 2
    for parent in dest.parents:
        if (parent / "AGENTS.md").exists() and (parent / "tools" / "kit_common.py").exists():
            print(f"Not made: {dest} is inside {parent}, which is SHEENA or another project. A project is its own folder."); return 2
    if dest in KIT.parents:
        print(f"Not made: {dest} contains the folder this is run from."); return 2
    if dest.exists() and any(p.name != ".DS_Store" for p in dest.iterdir()):
        print(f"Not made: {dest} exists and is not empty. Choose a new folder name."); return 2
    missing = [x for x in COPY if not (KIT / x).exists()] + [f"templates/{t}" for t in list(PLACE) + list(PLACE_LEGACY) if not (KIT / "templates" / t).exists()]
    if missing:
        print("Not made: this copy of SHEENA is incomplete. Missing: " + ", ".join(missing)); return 2
    dest.mkdir(parents=True, exist_ok=True)
    for item in COPY:
        src = KIT / item
        if src.is_dir():
            shutil.copytree(src, dest / item, ignore=SKIP)
        else:
            shutil.copy2(src, dest / item)
    for f in FOLDERS:
        (dest / f).mkdir(parents=True, exist_ok=True)
    place = dict(PLACE)
    if a.route in ("audit", "update"):
        place.update(PLACE_LEGACY)
    for template, target in place.items():
        (dest / target).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(KIT / "templates" / template, dest / target)
    if a.name:      # the lead's name for the model, where every page a reader sees takes it from: STATUS.md, and the row of
        for f, old, new in (("STATUS.md", "- **Model** (the name used in text):\n", f"- **Model** (the name used in text): {a.name}\n"),      # the decision problem
                            ("decision-problem.md", "| Name of the model in text that readers see | |", f"| Name of the model in text that readers see | {a.name} |")):
            page = dest / f
            if page.exists() and old in page.read_text(encoding="utf-8"):
                page.write_text(page.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
    kind = ("A practice project (teaching, a test or a first sketch): no search of the literature; results never for use" if a.practice
            else "A real analysis")
    page = dest / "decision-problem.md"
    if page.exists():
        page.write_text(re.sub(r"^\|\s*Kind of project\s*\|.*\|\s*$", f"| Kind of project | {kind} |", page.read_text(encoding="utf-8"), count=1, flags=re.M), encoding="utf-8")
    # the first entry of the project's activity log, written with the new project's own tools
    text = f"Project folder made from SHEENA. Route: {a.route}." + (f" Model: {a.name}." if a.name else "") + (" A practice project." if a.practice else "")   # no path: the log may be shared
    r = subprocess.run([sys.executable, "-c",
                        "import sys; sys.path.insert(0, 'tools'); import kit_common as k, log; "
                        "k.log_event('setup', sys.argv[1], route=sys.argv[2], model_name=sys.argv[3], draft=log.draft())",
                        text, a.route, a.name], cwd=dest, capture_output=True, text=True)
    if r.returncode != 0:
        print("The folder was made, but its activity log could not be started:\n" + r.stderr.strip()); return 1
    print(f"Made {dest}")
    print(f"  SHEENA copied whole; {len(place)} starter files put in place (tables and pages to fill in; the starters of the browser forms are in "
          "templates/forms/, and each form is written to reports/forms/); activity log made (log/activity.jsonl); each session still begins with "
          "python tools/log.py start.")
    if not a.setup:
        print("Next:")
        print("  1. Move the assistant into that folder (or open it there), so that it is the folder the assistant works in.")
        print('  2. There: python tools/log.py start --assistant "NAME" --model "MODEL", then log the lead\'s message.')
        print('  3. Set up the software: playbooks/0-start.md.')
        return 0
    return setup(dest, a)


def tool_log(dest, kind, text, **fields):
    args = [sys.executable, "-c", "import sys, json; sys.path.insert(0, 'tools'); import kit_common as k, log; "
            "k.log_event(sys.argv[1], sys.argv[2], draft=log.draft(), **json.loads(sys.argv[3]))", kind, text, json.dumps(fields)]
    subprocess.run(args, cwd=dest, capture_output=True, text=True)


def env_python(env):
    return env / ("Scripts/python.exe" if sys.platform.startswith("win") else "bin/python")


def step(label, cmd, cwd=None):
    print(f"  {label} ...", end="", flush=True)
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    print(" done" if r.returncode == 0 else " FAILED")
    if r.returncode != 0:
        print("    " + "\n    ".join((r.stdout + r.stderr).strip().splitlines()[-8:]))
    return r


def setup(dest, a):
    """Python environment, version control, first check; each written to STATUS.md and the activity log."""
    env = Path(a.env).expanduser().resolve()
    done, failed, make = [], [], ""
    print("Setting up the software:")
    # 1 the Python environment, outside any synchronised folder
    if env.exists() and any(env.iterdir()):
        print(f"  Not made: {env} exists and is not empty."); failed.append("environment")
    else:
        if a.python.startswith("uv:"):
            r = step(f"Python environment at {env} (uv, Python {a.python[3:]})", ["uv", "venv", "--python", a.python[3:], str(env)])
            install = ["uv", "pip", "install", "--python", str(env_python(env)), "-r", "requirements.txt"]
            make = f"uv venv --python {a.python[3:]} {env} && uv pip install --python {env_python(env)} -r requirements.txt"
        else:
            r = step(f"Python environment at {env}", [a.python, "-m", "venv", str(env)])
            install = [str(env_python(env)), "-m", "pip", "install", "-q", "-r", "requirements.txt"]
            make = f"{a.python} -m venv {env} && {env_python(env)} -m pip install -r requirements.txt"
        if r.returncode == 0 and not a.no_install:
            r = step("Packages from requirements.txt (a few minutes the first time)", install, cwd=dest)
        (done if r.returncode == 0 else failed).append("environment")
        if r.returncode == 0:
            v = subprocess.run([str(env_python(env)), "--version"], capture_output=True, text=True).stdout.strip()
            tool_log(dest, "setup", f"Python environment made outside the project ({v}" + (", packages not installed" if a.no_install else "") + ")")
    # 2 version control
    if a.git_data:
        gd = Path(a.git_data).expanduser().resolve()
        gd.parent.mkdir(parents=True, exist_ok=True)
        r = step(f"Version control, git data at {gd}", ["git", "init", "--separate-git-dir", str(gd)], cwd=dest)
    else:
        gd = dest / ".git"
        r = step("Version control", ["git", "init"], cwd=dest)
    if r.returncode == 0:
        for key, val in (("user.name", a.git_name), ("user.email", a.git_email)):
            if val:
                subprocess.run(["git", "config", key, val], cwd=dest)
        done.append("version control")
        tool_log(dest, "setup", "Version control started" + (" with the git data outside the synchronised folder" if a.git_data else ""))
    else:
        failed.append("version control")
    # 3 the first check
    py = env_python(env) if env_python(env).exists() else Path(sys.executable)
    r = step("First check", [str(py), "tools/check.py"], cwd=dest)
    (done if r.returncode == 0 else failed).append("first check")
    # 4 STATUS.md, so any session can make it all again
    st = dest / "STATUS.md"
    t = st.read_text(encoding="utf-8")
    now = subprocess.run([sys.executable, "tools/log.py", "now"], cwd=dest, capture_output=True, text=True).stdout.strip()
    repl = {
        "Last update (from the clock: `python tools/log.py now`):": f"Last update (from the clock: `python tools/log.py now`): {now}",
        "- **Route:**": f"- **Route:** {a.route}",
        "- **Gate reached:**": "- **Gate reached:** none yet (project set up)",
        "- **Python:** where the environment is, and the command that makes it from `requirements.txt`.":
            f"- **Python:** `{env_python(env)}`. To make it again: `{make}`",
    }
    if "version control" in done:
        repl["- **Version history (git data):** where it is kept."] = \
            f"- **Version history (git data):** `{gd}`" + (" (the `.git` file in this folder points there)" if a.git_data else "")
    if "environment" not in done:
        del repl["- **Python:** where the environment is, and the command that makes it from `requirements.txt`."]
    for k, v in repl.items():
        t = t.replace(k, v, 1)
    st.write_text(t, encoding="utf-8")
    print()
    print("Set up: " + (", ".join(done) or "nothing") + ("." if not failed else f". NOT set up: {', '.join(failed)}."))
    print(f"In this project, `python` means {env_python(env)}.")
    print("Next: move the assistant into the project folder (or open it there), start the session in the log, and record")
    print("the lead's first message as given before the folder was made (playbooks/0-start.md).")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
