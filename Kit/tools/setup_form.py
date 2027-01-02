#!/usr/bin/env python3
"""The set-up choices as a page in the lead's browser, before the project exists (playbooks/0-start.md, step 2).

    python tools/setup_form.py open --name "NAME" --route new [--practice] [--why "what I found, in one or two sentences"]
                                    [--cluster "the cluster the lead's last project used"] [--no-browser]
    python tools/setup_form.py answers                 the lead's answers once they pressed Done, and the command that
                                                       makes the project from them
    python tools/setup_form.py keep "PROJECT FOLDER"   after the project is made: put the form and its answers in the
                                                       project (reports/forms/setup.*) and close the page (run from
                                                       the SHEENA folder or from the new project)
    python tools/setup_form.py stop                    close the page without keeping anything
    python tools/setup_form.py --self-test

Run it in the SHEENA folder (or in a project, to start the next one). The forms of tools/form.py belong to a project,
and at set-up there is none yet. So this makes a small folder of its own outside any synchronised folder
(in ~/.sheena/setup/), puts the form tool and one form in it, and opens that form: the same page as every later form,
with the recommendation chosen in each entry. What tools/preflight.py found (Python, git, disk space, the browser, the
folders it recommends) is in the form's introduction and its entries. To change a recommendation before the lead sees
the page, edit the file this prints and run `open` again.

If the page cannot be opened (no browser, the page is blocked on this computer), say so to the lead and show the same
choices as a table in your message, as playbooks/0-start.md describes: nothing else depends on this page.

Uses only the Python standard library.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
KIT = TOOLS.parent
# one place for each copy of SHEENA, so that set-ups started from two copies at once do not take each other's answers
# (SHEENA_SETUP_HOME names another folder, for a computer where the home folder may not be written to)
HOME = Path(os.environ.get("SHEENA_SETUP_HOME") or Path.home() / ".sheena" / "setup") / hashlib.sha256(str(KIT).encode("utf-8")).hexdigest()[:8]
ROUTES = {"new": "Build a new model", "audit": "Check an existing model (audit)", "update": "Update an existing model (audit, then change it)"}
REAL, PRACTICE = "A real analysis", "A practice project"
AGREEMENT = "My institution's agreement with the provider of the assistant software (say which in a comment)"
DATA_OK, DATA_PATIENT = "Published, aggregate or synthetic data only", "Patient-level data, with an approval (say which approval in the comment)"
RECORD = {"with": "Saved with each version", "beside": "Kept beside the versions, not in them, with its fingerprint in each version", "off": "Not kept (say why in a comment)"}


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "new-model"


def current(home):
    f = Path(home) / "current.txt"
    try:
        d = Path(f.read_text(encoding="utf-8").strip())
    except OSError:
        return None
    return d if d.is_dir() else None


def spec_for(pre, route, practice, why="", cluster=""):
    """The form, from what tools/preflight.py found."""
    by = {i["key"]: i for i in pre["items"]}
    ready = [i["item"].split(" (")[0] for i in pre["items"] if i["key"] in ("python", "git", "disk", "browser") and i["status"] == "ready"]
    other = [f"{i['item']}: {i['detail']}" for i in pre["items"] if i["key"] in ("python", "git", "disk", "browser") and i["status"] != "ready"]
    found = (", ".join(ready) + ": ready" if ready else "") + ("; " if ready and other else "") + "; ".join(other)      # one line: the detail is in preflight.json
    near = by.get("existing", {}).get("detail", "")     # models the check found beside SHEENA: the lead may mean one of them
    items = [
        {"key": "route", "label": "What you are doing", "type": "choice", "recommended": ROUTES[route],
         "options": [{"value": ROUTES["new"], "detail": "No existing model is to be checked or changed"},
                     {"value": ROUTES["audit"], "detail": "Does the old model do what its paper says, and can its results be reproduced? Nothing is changed"},
                     {"value": ROUTES["update"], "detail": "The same check first, then the corrections and changes you agree to"}],
         "help": (why or "Chosen from your first message.") + (f" Beside SHEENA I found: {near}. If one of these is the model you mean, or an earlier "
                                                              "project on it, say so in a comment." if near and near != "none found" else "")},
        {"key": "kind", "label": "Kind of project", "type": "choice", "recommended": PRACTICE if practice else REAL,
         "options": [{"value": REAL, "detail": "Its sources are searched for and checked, and its results may be used once you release them"},
                     {"value": PRACTICE, "detail": "Teaching, a test of the kit, or a first sketch to see whether a question is worth modelling. No search of "
                                                   "the literature is made, and everything it makes says \"Practice model, not for use\""}],
         "help": "A practice project can be made a real one later; the sources are then searched for, and Gates 2 and 3 confirmed with what is found."},
        {"key": "name", "label": "Name of the model, as readers will see it", "type": "text", "recommended": pre["name"],
         "help": "Used on every page a reader sees. You can change it later at Gate 1."},
        {"key": "folder", "label": "Project folder", "type": "text", "recommended": by["folder"]["value"],
         "help": "One folder for each project, beside your other projects, not inside SHEENA. " + by["folder"]["detail"]
                 + ". The software for it goes in " + by["env"]["detail"] + "; its version history " + by["git_data"]["detail"] + "."},
        {"key": "data", "label": "Data", "type": "choice", "recommended": DATA_OK, "options": [DATA_OK, DATA_PATIENT],
         "help": "With patient-level data, individual records are never shown or published, and the approval is recorded before any such file is opened."},
        {"key": "ai_agreement", "label": "Agreement for the AI assistant", "type": "choice", "other": True, "unsure": "Only you know under what terms you use the assistant software.",
         "options": [{"value": AGREEMENT, "detail": "For example your hospital's or university's enterprise agreement"},
                     {"value": "A personal or free account", "detail": "Then give the assistant nothing that is not public"},
                     {"value": "Not known yet", "detail": "Find out before anything that is not public is given to the assistant"}],
         "help": "Whatever the assistant reads is sent to the company that runs the AI model. The report on how AI was used, made when the work is released, "
                 "states the agreement that covers this; you are asked once, here."},
        {"key": "record", "label": "Record of our conversation", "type": "choice", "recommended": RECORD["with"],
         "options": [{"value": RECORD["with"], "detail": "The whole conversation (your messages, my replies, every command and its result), for anyone who later asks how the work was done"},
                     {"value": RECORD["beside"], "detail": "Choose this with patient-level data: a conversation holds whatever a command printed"},
                     RECORD["off"]],
         "help": "Separate from the activity log, which is always kept."},
        {"key": "website", "label": "Website for the dashboard", "type": "choice", "recommended": "Decide later, when the first dashboard exists",
         "options": ["Decide later, when the first dashboard exists", "Set up now (you make an empty GitHub repository)", "None: this project's dashboard stays on this computer"]},
        {"key": "cluster", "label": "Computing cluster for long runs", "type": "choice", "other": True,
         "recommended": cluster or "None: everything runs on this computer",
         "options": list(dict.fromkeys(["None: everything runs on this computer", "St. Jude HPC (guided, step by step)"] + ([cluster] if cluster else []))),
         "help": "You are asked again only if a run would take more than 4 hours. Many projects need no cluster."},
        {"key": "handlog", "label": "Hand-written log across projects", "type": "choice", "recommended": "No: the project's own activity log is enough",
         "options": ["No: the project's own activity log is enough", "Yes"]},
    ]
    if by.get("git_identity", {}).get("status") == "needs the lead":
        items[4:4] = [{"key": "git_name", "label": "Your name, as it goes on saved versions", "type": "text", "recommended": "",
                       "help": "This computer has no name set for saved versions. It is used for this project only."},
                      {"key": "git_email", "label": "Your email, as it goes on saved versions", "type": "text", "recommended": ""}]
    return {"id": "setup", "title": "Set up the project", "model": pre["name"],
            "intro": "Before I make anything: these are the choices for the new project, with my recommendation chosen in each but one, which only you "
                     "can answer (the agreement under which you use the AI assistant). Change what you want and press Done. Nothing is made until then. I checked this computer: " + found + ".",
            "after_done": "I will now make the project; this page then closes. To change an answer afterwards, tell me in the chat.",
            "next": "I will make the project folder, install the software (a few minutes) and run the first check, then go on to the first step. "
                    "The project keeps an activity log of every message, decision, check, run and save.",
            "items": items}


def make(home, pre, route, practice, why="", cluster=""):
    """Make the small folder that holds the form, and return it."""
    home = Path(home)
    home.mkdir(parents=True, exist_ok=True)
    d = home / slug(pre["name"])
    if d.exists():
        stop(home, d)
        shutil.rmtree(d, ignore_errors=True)
    (d / "tools").mkdir(parents=True)
    (d / "reports" / "forms").mkdir(parents=True)
    for f in ("form.py", "kit_common.py", "log.py"):
        shutil.copy2(TOOLS / f, d / "tools" / f)
    if (KIT / "design").is_dir():
        shutil.copytree(KIT / "design", d / "design")
    (d / "AGENTS.md").write_text("The set-up form of a SHEENA project that does not exist yet (tools/setup_form.py).\n", encoding="utf-8")
    (d / "STATUS.md").write_text(f"# Status\n\n- **Model** (the name used in text): {pre['name']}\n", encoding="utf-8")
    (d / "reports" / "forms" / "setup.json").write_text(json.dumps(spec_for(pre, route, practice, why, cluster), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (d / "preflight.json").write_text(json.dumps(pre, indent=1), encoding="utf-8")
    (home / "current.txt").write_text(str(d), encoding="utf-8")
    return d


def form_tool(d, *args):
    return subprocess.run([sys.executable, str(d / "tools" / "form.py"), *args], cwd=d, capture_output=True, text=True)


def open_page(d, browser=True):
    r = form_tool(d, "open", "setup", *([] if browser else ["--no-browser"]))
    return r.returncode == 0 and "/f/setup" in r.stdout, (r.stdout + r.stderr).strip()


def stop(home, d=None):
    d = d or current(home)
    if d and (d / "tools" / "form.py").exists():
        form_tool(d, "stop")
    return d


def read_answers(d):
    try:
        rec = json.loads((d / "reports" / "forms" / "setup.answers.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return rec if rec.get("done") else None


def command(d, rec):
    """The answers as the lines to show and enter in the log, and the command that makes the project."""
    pre = json.loads((d / "preflight.json").read_text(encoding="utf-8"))
    by = {i["key"]: i for i in pre["items"]}
    spec = json.loads((d / "reports" / "forms" / "setup.json").read_text(encoding="utf-8"))
    a = {k: (v.get("value") if isinstance(v, dict) else v) for k, v in rec["answers"].items()}
    lines = []
    for i in spec["items"]:
        v = rec["answers"].get(i["key"]) or {}
        lines.append(f"{i['label']}: {v.get('value', '')}" + (f" — comment: \"{v['comment']}\"" if v.get("comment") else ""))
    route = next((k for k, v in ROUTES.items() if v == a.get("route")), None)
    folder = (a.get("folder") or "").strip()
    q = lambda s: '"' + str(s).replace('"', '\\"') + '"'      # noqa: E731
    cmd = f"python tools/new_project.py {q(folder)} --route {route or 'ROUTE'} --name {q(a.get('name', ''))} --setup"
    if str(a.get("kind", "")).startswith(PRACTICE):
        cmd += " --practice"
    moved = folder != by["folder"]["value"]                # another folder: where its software and history go must be worked out again
    if not moved:
        cmd += f" --env {q(by['env']['value'])} --python {q(by['python']['value'])}"
        if by["git_data"]["value"] and not str(by["git_data"]["value"]).startswith(folder):
            cmd += f" --git-data {q(by['git_data']['value'])}"
    if a.get("git_name") and a.get("git_email"):
        cmd += f" --git-name {q(a['git_name'])} --git-email {q(a['git_email'])}"
    after = []
    if moved:
        after.append(f"The lead chose another folder: run python tools/preflight.py --name {q(a.get('name', ''))} --route {route} --folder {q(folder)} --json "
                     "and add --env, --python and --git-data from it to the command.")
    if not route:
        after.append("The route is not one of the three: ask the lead what they mean before making anything.")
    if a.get("record") == RECORD["beside"]:
        after.append("In the new project: python tools/transcript.py keep beside --why \"the lead's choice at set-up\" --by lead")
    elif str(a.get("record", "")).startswith("Not kept"):
        after.append("In the new project: python tools/transcript.py keep off --why \"...\" --by lead (the lead's reason, from the comment)")
    if str(a.get("data", "")).startswith("Patient-level") and a.get("record") == RECORD["with"]:
        after.append("The lead chose patient-level data and a conversation record saved with each version: say that the record holds whatever a "
                     "command prints, and ask again before the first save.")
    if str(a.get("data", "")).startswith("Patient-level"):
        after.append("Record the approval in decision-problem.md before any such file is opened.")
    if str(a.get("website", "")).startswith("Set up now"):
        after.append("Then playbooks/7-report.md, \"Putting the dashboard on a website\".")
    if not str(a.get("cluster", "")).startswith("None"):
        after.append("Enter the cluster under \"Computing\" in the new project's decision-problem.md.")
    after.append(f"Then: python tools/setup_form.py keep {q(folder)}   (the form and its answers go into the project; the page closes). "
                 "Enter the lead's first message and these answers in the project's log as its first prompts (playbooks/0-start.md, step 5).")
    return lines, cmd, after


def keep(home, project):
    d, project = current(home), Path(project)
    if not d:                                          # run from the new project, not from the SHEENA folder it was opened in: look in every copy's place
        for other in sorted(Path(home).parent.glob("*/current.txt")):
            cand = current(other.parent)
            rec = cand and read_answers(cand)
            folder = ((rec or {}).get("answers", {}).get("folder") or {}).get("value", "")
            if folder and Path(folder).expanduser().resolve() == project.expanduser().resolve():
                d, home = cand, other.parent
                break
    if not d:
        return "No set-up form is open."
    if not (project / "AGENTS.md").exists():
        return f"Not a project folder: {project}"
    forms = project / "reports" / "forms"
    forms.mkdir(parents=True, exist_ok=True)
    kept = []
    for f in (d / "reports" / "forms").glob("setup*.json"):
        shutil.copy2(f, forms / f.name)
        kept.append(f.name)
    stop(home, d)
    shutil.rmtree(d, ignore_errors=True)
    (Path(home) / "current.txt").unlink(missing_ok=True)
    try:
        Path(home).rmdir()                             # nothing is left behind in the home folder
    except OSError:
        pass
    return f"Kept in {forms}: {', '.join(sorted(kept))}. The set-up page is closed."


def preflight(name, route):
    r = subprocess.run([sys.executable, str(TOOLS / "preflight.py"), "--name", name, "--route", route, "--json"], cwd=KIT, capture_output=True, text=True)
    return json.loads(r.stdout)


# ---------------------------------------------------------------- self-test
def self_test():
    import urllib.request
    tmp = Path(tempfile.mkdtemp(prefix="sheena-setup-test-"))
    tests, d = [], None
    try:
        pre = {"name": "Toy model", "route": "new", "needs_lead": ["git_identity"], "items": [
            {"key": "python", "item": "Python", "status": "ready", "detail": "Python 3.12 at /usr/bin/python3", "value": "/usr/bin/python3"},
            {"key": "folder", "item": "Project folder", "status": "will be set up", "detail": "not synchronised", "value": str(tmp / "Projects" / "Toy model")},
            {"key": "env", "item": "Python environment", "status": "will be set up", "detail": str(tmp / "envs/toy-model"), "value": str(tmp / "envs/toy-model")},
            {"key": "git_data", "item": "Version history", "status": "will be set up", "detail": "inside the project folder", "value": str(tmp / "Projects" / "Toy model" / ".git")},
            {"key": "git", "item": "git", "status": "ready", "detail": "git 2.50", "value": "/usr/bin/git"},
            {"key": "git_identity", "item": "Name and email", "status": "needs the lead", "detail": "none set", "value": None},
            {"key": "disk", "item": "Free disk space", "status": "ready", "detail": "76 GB free", "value": "76"},
            {"key": "browser", "item": "Chrome or Edge", "status": "ready", "detail": "found", "value": "x"}]}
        d = make(tmp / "home", pre, "new", practice=True, why="No existing model of this question was found.")
        spec = json.loads((d / "reports/forms/setup.json").read_text())
        keys = [i["key"] for i in spec["items"]]
        tests.append(("the form holds every choice of set-up, with the name and email asked for only when the computer has none",
                      keys == ["route", "kind", "name", "folder", "git_name", "git_email", "data", "ai_agreement", "record", "website", "cluster", "handlog"]
                      and "recommended" not in next(i for i in spec["items"] if i["key"] == "ai_agreement")))
        tests.append(("each entry has its recommendation chosen: the route found, a practice project where asked, the folder the check recommends",
                      spec["items"][0]["recommended"] == ROUTES["new"] and spec["items"][1]["recommended"] == PRACTICE
                      and spec["items"][3]["recommended"].endswith("Toy model") and "Python, git, Free disk space, Chrome or Edge: ready" in spec["intro"] and "after_done" in spec))
        ok, said = open_page(d, browser=False)
        tests.append(("the page opens with the form tool every later form uses, before any project exists", ok and "ready at this address" in said))
        tests.append(("until the lead has pressed Done there are no answers", read_answers(d) is None))
        info = json.loads((d / "reports/forms/.server.json").read_text())
        page = urllib.request.urlopen(f"{info['base']}/f/setup?t={info['token']}").read().decode()
        tests.append(("the page shows the form", "Set up the project" in page and "Kind of project" in page))
        ans = {i["key"]: {"value": i.get("recommended", ""), "comment": ""} for i in spec["items"]}
        ans.update(ai_agreement={"value": AGREEMENT, "comment": "the hospital's enterprise agreement"},
                   git_name={"value": "A. Lead", "comment": ""}, git_email={"value": "a.lead@example.org", "comment": ""},
                   record={"value": RECORD["beside"], "comment": ""}, cluster={"value": "Our HPC", "comment": "ask IT"})
        req = urllib.request.Request(f"{info['base']}/save?id=setup&t={info['token']}", data=json.dumps({"answers": ans, "done": True}).encode(),
                                     headers={"Content-Type": "application/json"})
        sent = json.loads(urllib.request.urlopen(req).read())
        rec = read_answers(d)
        lines, cmd, after = command(d, rec) if rec else ([], "", [])
        tests.append(("the lead's Done reaches the tool, with each answer and comment", bool(sent.get("ok")) and "Computing cluster for long runs: Our HPC — comment: \"ask IT\"" in lines))
        tests.append(("the command that makes the project is built from the answers: the folder, the route, the name, a practice project, the software, the name on saved versions",
                      "--route new" in cmd and '--name "Toy model"' in cmd and "--practice" in cmd and "--setup" in cmd and "--env" in cmd
                      and '--git-name "A. Lead"' in cmd and "Toy model" in cmd.split("--route")[0]))
        tests.append(("what else the answers ask for is said: the conversation record kept beside, the cluster entered",
                      any("transcript.py keep beside" in x for x in after) and any("Computing" in x for x in after)))
        proj = tmp / "Projects" / "Toy model"
        proj.mkdir(parents=True)
        (proj / "AGENTS.md").write_text("x")
        out = keep(tmp / "place-of-another-copy", proj)      # asked from the new project, whose own copy of the tool has another place: found by the folder the lead chose
        tests.append(("after the project is made, the form and its answers are kept in it and the page is closed, also when asked from the new project",
                      (proj / "reports/forms/setup.json").exists() and (proj / "reports/forms/setup.answers.json").exists() and not d.exists()
                      and "closed" in out and current(tmp / "home") is None))
        d = None
    finally:
        if d:
            stop(tmp / "home", d)
        shutil.rmtree(tmp, ignore_errors=True)
    for name, ok in tests:
        print(("ok       " if ok else "PROBLEM  ") + name)
    good = all(ok for _, ok in tests)
    print("self-test:", "the set-up page is made, answered and kept as it should be" if good else "THE SELF-TEST FAILED")
    return 0 if good else 1


def main():
    if "--self-test" in sys.argv[1:]:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("open", "answers", "keep", "stop"))
    ap.add_argument("project", nargs="?")
    ap.add_argument("--name", default="New model")
    ap.add_argument("--route", default="new", choices=tuple(ROUTES))
    ap.add_argument("--practice", action="store_true")
    ap.add_argument("--why", default="")
    ap.add_argument("--cluster", default="")
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    if a.command == "open":
        d = current(HOME)
        fresh = not d or json.loads((d / "preflight.json").read_text(encoding="utf-8")).get("name") != a.name
        if fresh:
            d = make(HOME, preflight(a.name, a.route), a.route, a.practice, a.why, a.cluster)
        ok, said = open_page(d, not a.no_browser)
        if not ok:
            print("The set-up page could not be opened:\n  " + said.replace("\n", "\n  ") + "\nShow the lead the same choices as a table in your "
                  "message instead (playbooks/0-start.md, step 2), and say that the page could not be opened on this computer.")
            return 1
        print(said.split("\nAll forms")[0].replace("python tools/form.py status setup", "python tools/setup_form.py answers"))
        print(f"The form is this file: {d / 'reports/forms/setup.json'} (to change a recommendation, edit it and run open again).")
        print("When the lead has pressed Done: python tools/setup_form.py answers")
        return 0
    d = current(HOME)
    if a.command == "answers":
        rec = d and read_answers(d)
        if not rec:
            print("No answers yet: " + ("the lead has not pressed Done." if d else "no set-up form is open (python tools/setup_form.py open ...).")); return 1
        lines, cmd, after = command(d, rec)
        print("The lead's answers:\n  " + "\n  ".join(lines) + "\n\nMake the project:\n  " + cmd + ("\n\n" + "\n".join(after) if after else ""))
        return 0
    if a.command == "keep":
        if not a.project:
            print("Usage: python tools/setup_form.py keep \"PROJECT FOLDER\""); return 2
        print(keep(HOME, a.project)); return 0
    d = stop(HOME)
    if d:
        shutil.rmtree(d, ignore_errors=True)
        (HOME / "current.txt").unlink(missing_ok=True)
    print("The set-up page is closed." if d else "No set-up form is open.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
