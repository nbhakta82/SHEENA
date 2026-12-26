#!/usr/bin/env python3
"""Check this computer before a project is set up, and recommend every setup choice, so the lead is asked only what a
command cannot find out.

    python tools/preflight.py --name "Name of the model"            what is ready, what will be set up, what needs the lead
    python tools/preflight.py --name "..." --route new --json      the same as JSON, for the assistant to fill its form
    python tools/preflight.py --self-test

Run it from the SHEENA folder before anything else (playbooks/0-start.md, step 1). It changes nothing. It finds:
  - a Python the project's packages can be installed in (requirements.txt), and uv if present;
  - git, and whether it already has a name and email for saving; one found only in another project is recommended,
    cleaned of "(via assistant)" and never a placeholder, and the lead confirms it;
  - whether the recommended project folder sits in a folder a cloud service synchronises (OneDrive, Dropbox, iCloud,
    Google Drive), in which case the environment and the git data are put outside it;
  - the recommended project folder, environment folder and git-data folder;
  - free disk space;
  - optional pieces: Chrome or Edge (dashboard checks), the GitHub command line (website), R (legacy R models);
  - the models already beside SHEENA: projects made with it, and folders that hold a legacy model's files (TreeAge,
    R, Excel, Python). The assistant reads the list to recommend a route: an existing model of the same disease or
    question points to an audit or an update; a related one may feed a new model. A SHEENA project's route and gate are
    read from its STATUS.md, and one whose name shares a distinctive word with the new name (a disease, a drug) is
    flagged as possibly the same model, for the lead to decide whether to continue it instead;
Each item is reported as: ready, will be set up (by tools/new_project.py --setup, no action from the lead),
needs the lead, or optional.
Uses only the Python standard library.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import os
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
ENVS = Path("~/ModelKit-envs").expanduser()          # the convention of the worked examples
GIT_DATA = Path("~/ModelKit-versions").expanduser()
PY_MIN, PY_MAX = (3, 9), (3, 12)                      # numba 0.60 in templates/requirements.txt supports 3.9 to 3.12
SYNCED = (("OneDrive", "OneDrive"), ("Dropbox", "Dropbox"), ("GoogleDrive", "Google Drive"), ("Google Drive", "Google Drive"),
          ("Mobile Documents", "iCloud"), ("iCloud Drive", "iCloud"), ("Box Sync", "Box"), ("CloudStorage", "a cloud service"))
MIN_FREE_GB = 5


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s or "new-model"


def synced(path):
    """The cloud service whose synchronised folder holds path, or ''."""
    parts = Path(path).expanduser().resolve().parts      # also for a folder that does not exist yet, and one given from where the tool is run
    for marker, service in SYNCED:
        if any(marker.lower() in p.lower() for p in parts):
            return service
    return ""


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired):
        return 127, ""


def py_version(exe):
    code, out = run([exe, "-c", "import sys; print('%d.%d.%d' % sys.version_info[:3])"])
    if code != 0 or not re.match(r"^\d+\.\d+\.\d+$", out.splitlines()[-1] if out else ""):
        return None
    return tuple(int(x) for x in out.splitlines()[-1].split("."))


def usable(v):
    return v is not None and PY_MIN <= v[:2] <= PY_MAX


def find_python():
    """The newest Python on this computer that the project's packages support, and every one found."""
    seen, found = set(), []
    names = [f"python3.{m}" for m in range(PY_MAX[1], PY_MIN[1] - 1, -1)] + ["python3", "python"]
    for n in names:
        exe = shutil.which(n)
        if not exe or Path(exe).resolve() in seen:
            continue
        seen.add(Path(exe).resolve())
        v = py_version(exe)
        if v:
            found.append((exe, v))
    good = sorted([f for f in found if usable(f[1])], key=lambda f: f[1], reverse=True)
    return (good[0] if good else None), found


PLACEHOLDER_NAMES = re.compile(r"(?i)^(model kit|sheena|test|user|your name|assistant|claude|copilot|codex|gemini|.*\b(smoke|dummy|placeholder)\b.*|sheena .*test.*)$")
# Addresses that belong to nobody (RFC 2606 and RFC 6761): a project set up for a test leaves one behind.
PLACEHOLDER_EMAILS = re.compile(r"(?i)(@|\.)(example\.(com|org|net)|[^@\s]*\.(invalid|example|test|localhost)|localhost|institution\.org)\s*$")


def clean_name(name):
    """A person's name as saved by an earlier project: "Nickhill Bhakta (via assistant)" gives "Nickhill Bhakta"; a
    placeholder ("Model kit", "assistant") gives ''."""
    n = re.sub(r"\s*\((via|by|with)\b[^)]*\)\s*$", "", name.strip(), flags=re.I).strip()
    return "" if not n or PLACEHOLDER_NAMES.match(n) else n


def earlier_identity(base=None):
    """The name and email of the most recently used earlier project on this computer that holds a person's name, and
    that project's name. Only a suggestion: the lead confirms it is theirs before it goes on saved versions."""
    base = Path(base) if base else GIT_DATA
    for cfg in sorted(base.glob("*.git/config"), key=lambda c: c.parent.stat().st_mtime, reverse=True):
        t = cfg.read_text(errors="replace")
        n, e = re.search(r"^\s*name\s*=\s*(.+)$", t, re.M), re.search(r"^\s*email\s*=\s*(.+)$", t, re.M)
        if n and e and not PLACEHOLDER_EMAILS.search(e.group(1).strip()) and clean_name(n.group(1)):
            return clean_name(n.group(1)), e.group(1).strip(), cfg.parent.name[:-4]
    return None


MODEL_FILES = (".trex", ".trea", ".R", ".r", ".Rmd", ".xlsm", ".xlsx", ".xls", ".py", ".m", ".tre")
# Enough on their own to call a folder a model's: a TreeAge tree, R code, a workbook with macros. A folder with nothing but
# Python files or plain workbooks beside them is listed only if a workbook is there too (a spreadsheet model); Python
# files alone are scripts (the source of a video, a benchmark), not a model.
MODEL_ALONE = (".trex", ".trea", ".tre", ".R", ".r", ".Rmd", ".xlsm", ".xlsx", ".xls")


def existing_models(base=None, depth=2):
    """Folders beside SHEENA that hold a model: projects made with SHEENA, and folders with a legacy model's files."""
    base = Path(base) if base else KIT.parent
    found = []

    def walk(d, level):
        try:
            kids = sorted(x for x in d.iterdir() if not x.name.startswith("."))
        except OSError:
            return
        for k in kids:
            if not k.is_dir() or k == KIT:
                continue
            if (k / "STATUS.md").exists() and (k / "tools" / "kit_common.py").exists():
                found.append({"folder": str(k.relative_to(base)), "kind": "SHEENA project", **project_status(k)})
                continue
            try:
                files = [f for f in k.rglob("*") if f.suffix in MODEL_FILES and len(f.relative_to(k).parts) <= 3][:50]
            except OSError:                              # a folder a cloud service cannot fetch (a timeout): left out, not a reason to stop the search
                continue
            if not any(f.suffix in MODEL_ALONE for f in files):
                files = []
            if files and level == depth:
                kinds = sorted({f.suffix.lower() for f in files})
                found.append({"folder": str(k.relative_to(base)), "kind": "model files (" + ", ".join(kinds) + ")"})
            elif level < depth:
                walk(k, level + 1)
    walk(base, 1)
    return found


def project_status(folder):
    """The model's name, route and gate reached, from a SHEENA project's STATUS.md (empty where not filled in)."""
    try:
        t = (Path(folder) / "STATUS.md").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    out = {}
    for key, label in (("model", r"Model\*\*[^:]*"), ("route", r"Route:\*\*"), ("gate", r"Gate reached:\*\*")):
        m = re.search(r"^- \*\*" + label + r":?\s*(.*)$", t, re.M)
        v = re.split(r"(?<=[a-z0-9)])[.;] |, then ", m.group(1).replace("**", "").strip())[0].strip() if m else ""
        if v and v.count("(") > v.count(")"):           # the phrase ended inside brackets: leave the bracket out
            v = v[:v.rfind("(")].rstrip(" ,;:")
        if v:
            if len(v) > 70:                             # the first phrase: a long note there is not needed here
                v = v[:67]
                if v.count("(") > v.count(")"):         # cut inside brackets: leave the bracket out
                    v = v[:v.rfind("(")]
                v = v[:v.rfind(" ")].rstrip(" ,;:(") + " ..." if " " in v else v + "..."
            out[key] = v
    return out


COMMON_WORDS = {"model", "models", "the", "of", "and", "for", "in", "a", "an", "on", "to", "with", "new", "old", "test", "audit",
                "update", "updated", "check", "kit", "project", "version", "draft", "dummy", "copy", "legacy", "sheena", "v1", "v2",
                "v3", "study", "analysis", "cost", "effectiveness", "simulation", "microsimulation", "markov"}


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", str(text).lower()) if len(w) > 2 and w not in COMMON_WORDS and not w.isdigit()}


def same_model(name, models):
    """The existing models whose name or folder shares a distinctive word with the new name (a disease, a drug, a place):
    possibly the same model, so the lead decides whether to continue that one instead of starting again."""
    mine = words(name)
    return [m for m in models if mine & words(m.get("model", "") + " " + Path(m["folder"]).name)]


def recommend_folder(name):
    """Projects go beside SHEENA, in a folder called Projects, one folder per project."""
    return KIT.parent / "Projects" / name


def preflight(name, route="new", folder=None):
    items = []

    def add(key, label, status, detail, value=None):
        items.append({"key": key, "item": label, "status": status, "detail": detail, "value": value})

    # Python
    best, found = find_python()
    uv = shutil.which("uv")
    if best:
        add("python", "Python", "ready", f"Python {'.'.join(map(str, best[1]))} at {best[0]}", best[0])
    elif uv:
        add("python", "Python", "will be set up", f"No Python {PY_MIN[0]}.{PY_MIN[1]} to {PY_MAX[0]}.{PY_MAX[1]} found; uv will "
            f"download Python {PY_MAX[0]}.{PY_MAX[1]} for this project", f"uv:{PY_MAX[0]}.{PY_MAX[1]}")
    else:
        have = ", ".join(f"{'.'.join(map(str, v))}" for _, v in found) or "none"
        add("python", "Python", "needs the lead", f"No Python {PY_MIN[0]}.{PY_MIN[1]} to {PY_MAX[0]}.{PY_MAX[1]} found (found: {have}). "
            "Install one from python.org, or ask the assistant to install uv, which brings its own Python", None)
    # folders
    folder = Path(folder).expanduser().resolve() if folder else recommend_folder(name)      # "Projects/X" is the folder under where this is run
    cloud = synced(folder)
    if folder.exists() and any(p.name != ".DS_Store" for p in folder.iterdir()):
        add("folder", "Project folder", "needs the lead", f"{folder} exists and is not empty; choose another name", str(folder))
    elif folder == KIT or KIT in folder.parents:
        add("folder", "Project folder", "needs the lead", f"{folder} is inside SHEENA; a project goes beside it", str(folder))
    else:
        where = f" (synchronised by {cloud}: fine for the project's files)" if cloud else ""
        add("folder", "Project folder", "will be set up", f"{folder}{where}", str(folder))
    env = ENVS / slug(name)
    add("env", "Python environment", "will be set up" if not env.exists() else "needs the lead",
        f"{env} (outside any synchronised folder)" if not env.exists() else f"{env} already exists; choose another name", str(env))
    gd = GIT_DATA / f"{folder.name}.git"
    gd_status = "needs the lead" if gd.exists() else "will be set up"
    add("git_data", "Version history (git data)", gd_status,
        (f"{gd}, outside {cloud}, with a one-line pointer in the project" if cloud else f"inside the project folder ({folder / '.git'})")
        if not gd.exists() else f"{gd} already exists; choose another name", str(gd) if cloud else str(folder / ".git"))
    # git
    if not shutil.which("git"):
        add("git", "git", "needs the lead", "git is not installed. On a Mac: run `xcode-select --install` (the assistant can start it)", None)
    else:
        _, ver = run(["git", "--version"])
        add("git", "git", "ready", ver, shutil.which("git"))
        _, uname = run(["git", "config", "--global", "user.name"])
        _, uemail = run(["git", "config", "--global", "user.email"])
        earlier = earlier_identity()
        if uname and uemail:
            add("git_identity", "Name and email on saved versions", "ready", f"{uname} <{uemail}> (this computer's git setting)", [uname, uemail])
        elif earlier:                                  # found in another project, so it may not be this lead's: asked, with it recommended
            add("git_identity", "Name and email on saved versions", "needs the lead",
                f"recommended: {earlier[0]} <{earlier[1]}>, as in the project \"{earlier[2]}\"; the lead confirms it is theirs "
                "or gives their own", list(earlier[:2]))
        else:
            add("git_identity", "Name and email on saved versions", "needs the lead",
                "git has no name and email on this computer; the lead gives the ones to put on saved versions", None)
    # disk
    try:
        free = shutil.disk_usage(ENVS.parent).free / 1e9
        add("disk", "Free disk space", "ready" if free >= MIN_FREE_GB else "needs the lead",
            f"{free:.0f} GB free" + ("" if free >= MIN_FREE_GB else f"; at least {MIN_FREE_GB} GB is wise"), round(free, 1))
    except OSError:
        pass
    # optional
    chrome = [p for p in ("/Applications/Google Chrome.app", "/Applications/Microsoft Edge.app") if Path(p).exists()] \
        or [shutil.which(n) for n in ("google-chrome", "chromium", "msedge", "chrome") if shutil.which(n)]
    add("browser", "Chrome or Edge (dashboard checks)", "ready" if chrome else "optional",
        chrome[0] if chrome else "not found; needed later only for the dashboard checks", chrome[0] if chrome else None)
    gh = shutil.which("gh")
    if gh:
        code, _ = run(["gh", "auth", "status"])
        add("github", "GitHub command line (website)", "ready" if code == 0 else "optional",
            "signed in" if code == 0 else "installed, not signed in; needed only if the dashboard goes on a website", gh)
    else:
        add("github", "GitHub command line (website)", "optional", "not installed; needed only if the dashboard goes on a website", None)
    if route in ("audit", "update"):
        r = shutil.which("Rscript")
        add("r", "R (to run a legacy R model unchanged)", "ready" if r else "optional",
            r or "not found; needed only if the legacy model is in R (playbooks/route-legacy.md, 'Running an old version of R')", r)
    models = existing_models()
    add("existing", "Models already beside SHEENA", "to consider",
        ("; ".join(f"{m['folder']} [{m['kind']}" + (f", route {m['route']}" if m.get("route") else "")
                   + (f", gate reached: {m['gate']}" if m.get("gate") else "") + "]" for m in models) if models else "none found")
        + ". Read their decision problems or descriptions before recommending a route", models)
    alike = same_model(name, models)
    if alike:
        def one(m):
            what = "a SHEENA " + (m.get("route") or "") + " project" if m["kind"] == "SHEENA project" else "a folder of " + m["kind"]
            return f"{m['folder']} ({what.replace('  ', ' ')}" + (f", gate reached: {m['gate']}" if m.get("gate") else "") + ")"
        add("same_model", "Possibly the same model already", "needs the lead",
            "; ".join(one(m) for m in alike) + ". Ask the lead whether to continue or update that one instead of starting "
            "again; a second project of the same model splits its record in two", alike)
    return {"name": name, "route": route, "items": items,
            "needs_lead": [i["key"] for i in items if i["status"] == "needs the lead"]}


def show(res):
    order = ("ready", "will be set up", "needs the lead", "optional", "to consider")
    print(f"Before setting up \"{res['name']}\" (route: {res['route']}). Nothing has been changed.\n")
    for st in order:
        rows = [i for i in res["items"] if i["status"] == st]
        if rows:
            print(st.upper())
            for i in rows:
                print(f"  {i['item']}: {i['detail']}")
            print()
    if res["needs_lead"]:
        print("To ask the lead: " + ", ".join(i["item"] for i in res["items"] if i["status"] == "needs the lead"))
    else:
        print("Nothing needs the lead except approving the recommendations above.")


def self_test():
    import tempfile
    fails = []

    def ok(cond, what):
        print(("ok    " if cond else "FAIL  ") + what)
        if not cond:
            fails.append(what)

    ok(slug("Hodgkin lymphoma: late effects (v2)") == "hodgkin-lymphoma-late-effects-v2", "slug of a name with punctuation")
    ok(slug("!!!") == "new-model", "slug of a name with no letters")
    ok(synced("/Users/x/Library/CloudStorage/OneDrive-Org/Projects/A") == "OneDrive", "OneDrive under CloudStorage named OneDrive")
    ok(synced("/Users/x/Library/CloudStorage/Other/A") == "a cloud service", "another service under CloudStorage found")
    ok(synced("/Users/x/Dropbox/A") == "Dropbox", "Dropbox found")
    ok(synced("/Users/x/Library/Mobile Documents/com~apple~CloudDocs/A") == "iCloud", "iCloud found")
    ok(synced("/Users/x/Work/A") == "", "an ordinary folder is not synchronised")
    here = os.getcwd()
    with tempfile.TemporaryDirectory() as box:
        (Path(box) / "OneDrive-Org" / "Kit").mkdir(parents=True)
        os.chdir(Path(box) / "OneDrive-Org" / "Kit")
        try:
            ok(synced("../Projects/New model") == "OneDrive", "a folder given from where the tool is run, and not yet made, is seen to be in a synchronised folder")
        finally:
            os.chdir(here)
    ok(usable((3, 9, 6)) and usable((3, 12, 1)), "3.9 and 3.12 usable")
    ok(not usable((3, 13, 0)) and not usable((3, 8, 10)) and not usable(None), "3.13, 3.8 and none not usable")
    ok(py_version(sys.executable) == tuple(sys.version_info[:3]), "the version of this Python read")
    with tempfile.TemporaryDirectory() as t:
        full = Path(t) / "Full"
        full.mkdir()
        (full / "x.txt").write_text("x")
        res = preflight("Full", folder=full)
        ok("folder" in res["needs_lead"], "a folder that is not empty needs the lead")
        res = preflight("Fresh", folder=Path(t) / "Fresh")
        f = [i for i in res["items"] if i["key"] == "folder"][0]
        ok(f["status"] == "will be set up", "a new folder will be set up")
        g = [i for i in res["items"] if i["key"] == "git_data"][0]
        ok(g["value"].endswith("Fresh/.git") or synced(t), "git data inside an unsynchronised project")
        inside = preflight("In", folder=KIT / "Projects" / "In")
        ok("folder" in inside["needs_lead"], "a folder inside SHEENA needs the lead")
        legacy = preflight("L", route="audit", folder=Path(t) / "L")
        ok(any(i["key"] == "r" for i in legacy["items"]), "R is looked for on a legacy route")
        ok(not any(i["key"] == "r" for i in res["items"]), "R is not looked for on a new model")
        ok(recommend_folder("M") == KIT.parent / "Projects" / "M", "the recommended folder is beside SHEENA")
        b = Path(t) / "B"
        (b / "Legacy" / "Old tree").mkdir(parents=True)
        (b / "Legacy" / "Old tree" / "model.trex").write_text("<x/>")
        (b / "Done" / "Proj" / "tools").mkdir(parents=True)
        (b / "Done" / "Proj" / "STATUS.md").write_text("x")
        (b / "Done" / "Proj" / "tools" / "kit_common.py").write_text("x")
        (b / "Notes").mkdir()
        (b / "Notes" / "a.txt").write_text("x")
        m = {x["folder"]: x["kind"] for x in existing_models(b)}
        ok(m.get("Legacy/Old tree", "").startswith("model files") and m.get("Done/Proj") == "SHEENA project" and len(m) == 2,
           "existing models found: a legacy folder and a SHEENA project, not a folder of notes")
        (b / "Done" / "Proj" / "STATUS.md").write_text("# Status\n- **Model** (the name used in text): Hodgkin lymphoma model (audit test)\n"
                                                       "- **Route:** audit\n- **Gate reached:** Gate 4 signed\n")
        ms = existing_models(b)
        pj = [x for x in ms if x["folder"] == "Done/Proj"][0]
        ok(pj.get("route") == "audit" and pj.get("gate") == "Gate 4 signed" and pj.get("model", "").startswith("Hodgkin"),
           "a SHEENA project's model, route and gate are read from its STATUS.md")
        ok([x["folder"] for x in same_model("Hodgkin lymphoma survivors", ms)] == ["Done/Proj"], "a project of the same disease is flagged")
        ok(same_model("Hemophilia B model", ms) == [] and same_model("New model (test)", ms) == [],
           "a different disease, or common words only, is not flagged")
        ids = Path(t) / "ids"
        for n, (nm, em) in enumerate((("Model kit", "kit@x.org"), ("A. Lead (via assistant)", "lead@x.org"))):
            (ids / f"P{n}.git").mkdir(parents=True)
            (ids / f"P{n}.git" / "config").write_text(f"[user]\n\tname = {nm}\n\temail = {em}\n")
        ok(earlier_identity(ids)[:2] == ("A. Lead", "lead@x.org"), "an earlier name is cleaned of '(via assistant)'; a placeholder name is skipped")
        ok(clean_name("Model kit") == "" and clean_name("Claude") == "" and clean_name("Jane Roe") == "Jane Roe", "placeholder names are not names")
        ok(clean_name("SHEENA smoke test") == "" and PLACEHOLDER_EMAILS.search("smoke-test@example.invalid") and PLACEHOLDER_EMAILS.search("name@institution.org")
           and PLACEHOLDER_EMAILS.search("a@example.com") and not PLACEHOLDER_EMAILS.search("jane.roe@stjude.org") and not PLACEHOLDER_EMAILS.search("x@myexample.com"),
           "a test's name and an address that belongs to nobody are not recommended for saved versions")
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", default="New model", help="what the model is called; used for the folder names")
    ap.add_argument("--route", default="new", choices=("audit", "update", "new"))
    ap.add_argument("--folder", help="a project folder other than the recommended one")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    res = preflight(a.name, a.route, a.folder)
    print(json.dumps(res, indent=2)) if a.json else show(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
