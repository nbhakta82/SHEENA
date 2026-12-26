#!/usr/bin/env python3
"""Keep a project's saved versions the same on every computer the lead works on.

    python tools/history_sync.py setup --bundle                share the history as one file in the project folder
    python tools/history_sync.py setup --github OWNER/NAME     share it through a private GitHub repository
    python tools/history_sync.py pull      take versions saved on another computer (tools/log.py start runs it)
    python tools/history_sync.py check     before a save: refuse if another computer has saved versions not here
    python tools/history_sync.py push      after a save: share the new version (tools/save.py runs it)
    python tools/history_sync.py status
    python tools/history_sync.py survey             every SHEENA project beside the kit: history here? shared? in step?
    python tools/history_sync.py install FOLDER     put this tool and its hooks (save, session start) into a project
    python tools/history_sync.py --self-test

The order of work for linking projects, with the steps the lead does, is in playbooks/several-computers.md. A project made
from this draft of SHEENA or later holds the tool and its hooks already; `install` adds them to an older project.

Why. A project folder is usually synchronised (OneDrive), so its files reach every computer by themselves. Its version
history (git data) is kept outside the synchronised folder, because a synchronisation service damages a live git
folder; so each computer would otherwise have its own history, and two computers would number their versions apart.
This tool gives each project one shared copy of its history, set in `history.json` in the project folder:

  bundle   one file, history/versions.bundle, in the project folder, with history/versions.json beside it (its version,
           its SHA-256, the computer that wrote it and when). A single file is safe in a synchronised folder; nothing
           leaves the storage the project is already kept in. Required when the project holds patient-level data
           (decision-problem.md, "Patient-level data used?": yes).
  github   a private GitHub repository, one per project, under the lead's account or their group's. Refused for a project
           with patient-level data, and refused if the repository is public.

What it does. `pull` brings the shared versions into this computer's history without touching the project's files
(they arrive through the synchronisation service); on a computer that has no history yet it makes one from the shared
copy. If both computers saved different versions since they last met, it changes nothing and says so: the lead then
decides which to keep. `check` stops a save that would number a version another computer has already used. Each save
records the computer it was made on (a "Saved-on:" line in the version's message), so the start of a session can warn
when the other computer saved a few hours ago: one project is worked on in one place at a time.
Uses only the Python standard library and git.
"""
import argparse
import datetime
import getpass
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

# Inside a project (tools/history_sync.py) the project is the folder above tools/; run from the skill folder, it is the
# folder the command is run in.
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent if HERE.name == "tools" else Path.cwd().resolve()
DEFAULT_BASE = ROOT.parent          # survey's default; give another folder as `survey FOLDER`
REMOTE = "sheena-history"
RECENT_HOURS = 12


def host():
    r = subprocess.run(["scutil", "--get", "ComputerName"], capture_output=True, text=True) if sys.platform == "darwin" else None
    return (r.stdout.strip() if r and r.returncode == 0 else "") or socket.gethostname()


def git(root, *args, gitdir=None):
    cmd = ["git"] + (["--git-dir", str(gitdir), "--work-tree", str(root)] if gitdir else []) + list(args)
    return subprocess.run(cmd, cwd=root, capture_output=True, text=True, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))


def conf(root):
    p = root / "history.json"
    return json.loads(p.read_text()) if p.exists() else None


def gitdir_of(root):
    p = root / ".git"
    if p.is_dir():
        return p
    if p.is_file():
        m = re.match(r"gitdir:\s*(.+)", p.read_text().strip())
        return Path(m.group(1)) if m else None
    return None


def data_answer(root):
    p = root / "decision-problem.md"
    m = re.search(r"^\|\s*Patient-level data used\?\s*\|\s*([^|]*)\|", p.read_text(), re.M) if p.exists() else None
    return m.group(1).replace("*", "").replace("`", "").strip().lower() if m else ""


def patient_level(root):
    return data_answer(root).startswith("yes")


def data_flag(root):
    """yes / no / check / unknown. 'check': the answer is no but the data section names an exception or individual
    records. 'unknown': anything but a plain yes or no (no file, an empty cell, the template's "no / yes", "no answer
    yet"), which never counts as no. A plain no is "no" alone, or "no" followed by a comma, stop or bracket."""
    if patient_level(root):
        return "yes"
    answer = data_answer(root)
    if not re.fullmatch(r"no(\s*[.,;:(].*)?", answer) or re.search(r"\byes\b", answer):
        return "unknown"
    text = (root / "decision-problem.md").read_text().lower()
    return "check" if re.search(r"see (the )?exception|^#+ *exception|respondent-level|row per (survey )?respondent|records of (survey )?respondents", text, re.M) else "no"


def set_remote(root, c):
    url = f"https://github.com/{c['repository']}.git"
    now = git(root, "remote", "get-url", REMOTE)
    if now.returncode != 0:
        git(root, "remote", "add", REMOTE, url)
    elif now.stdout.strip() != url:
        git(root, "remote", "set-url", REMOTE, url)


def github_refusal(root, c):
    """Why this version may not go to GitHub now, or None. Looked at before every upload, not only at set-up."""
    flag = data_flag(root)
    if flag != "no" and not (flag == "check" and c.get("data_checked")):
        return {"yes": "decision-problem.md now says patient-level data is used",
                "check": "decision-problem.md names an exception or individual records that nobody has checked",
                "unknown": "decision-problem.md does not clearly answer \"Patient-level data used?\""}[flag]
    tok = token()
    if not tok:
        return "there is no GitHub sign-in on this computer"
    code, info = api("GET", f"/repos/{c['repository']}", tok)
    if code != 200:
        return f"GitHub did not confirm that {c['repository']} is private ({code})"
    return None if info.get("private") else f"{c['repository']} is public"


def branch(root):
    r = git(root, "symbolic-ref", "--short", "HEAD")
    return r.stdout.strip() if r.returncode == 0 else "main"


def head(root, ref="HEAD"):
    r = git(root, "rev-parse", "--verify", "-q", ref + "^{commit}")
    return r.stdout.strip() or None


def tag_of(root, sha):
    r = git(root, "tag", "--points-at", sha)
    tags = [t for t in r.stdout.split() if re.fullmatch(r"v\d+", t)]
    return max(tags, key=lambda t: int(t[1:])) if tags else sha[:7]


def saved_on(root, sha):
    """The computer and time of a saved version, from its message."""
    r = git(root, "log", "-1", "--format=%cI%n%B", sha)
    lines = r.stdout.splitlines()
    m = re.search(r"^Saved-on:\s*(.+)$", r.stdout, re.M)
    return (m.group(1).strip() if m else None), (lines[0] if lines else "")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def bundle_paths(root):
    return root / "history" / "versions.bundle", root / "history" / "versions.json"


def token():
    r = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n\n", capture_output=True, text=True,
                       cwd=Path.home(), env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
    fields = dict(line.split("=", 1) for line in r.stdout.splitlines() if "=" in line)
    return fields.get("password") if r.returncode == 0 else None


def api(method, path, tok, body=None):
    req = urllib.request.Request("https://api.github.com" + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"null")
    except OSError as e:
        return 0, {"message": str(e)}


def shared_branch(root, c):
    return c.get("branch") or branch(root)


def fetch(root, c, creating=False):
    """Bring the shared copy's versions into refs/remotes/sheena-history/. Returns (sha or None, message). `creating`:
    set-up is writing the shared copy for the first time; at any other time a missing or unreadable bundle is waited for."""
    b = shared_branch(root, c)
    if c["mode"] == "bundle":
        bundle, meta = bundle_paths(root)
        if creating and not meta.exists() and not bundle.exists():
            return None, "the shared history file has not been written yet"
        try:
            ready = sha256(bundle) == json.loads(meta.read_text()).get("sha256")
        except (OSError, ValueError):
            ready = False
        if not ready:
            return "syncing", ("the shared history file is not here whole (still arriving through the synchronisation service, or removed; "
                               "if it was removed on purpose, run setup again); try again in a minute")
        src = str(bundle)
    else:
        set_remote(root, c)
        src = REMOTE
    r = git(root, "fetch", src, f"+refs/heads/{b}:refs/remotes/{REMOTE}/{b}", "refs/tags/*:refs/tags/*")
    if r.returncode != 0:
        err = (r.stderr.strip().splitlines() or ["git fetch failed"])[-1]
        if "couldn't find remote ref" in r.stderr:
            if c["mode"] == "bundle":
                return "diverged", f"the shared history file holds no branch {b}"
            return None, "the shared repository is still empty"
        if "would clobber existing tag" in r.stderr or "rejected" in r.stderr:
            return "diverged", "the same version number was saved differently on two computers (" + err + ")"
        return "unreachable", "the shared history could not be read: " + err
    return head(root, f"refs/remotes/{REMOTE}/{b}"), ""


def relation(root, local, remote):
    if local == remote:
        return "same"
    if git(root, "merge-base", "--is-ancestor", local, remote).returncode == 0:
        return "behind"
    if git(root, "merge-base", "--is-ancestor", remote, local).returncode == 0:
        return "ahead"
    return "diverged"


def diverged_message(root, local, remote):
    base = git(root, "merge-base", local, remote).stdout.strip()
    here = [tag_of(root, s) for s in git(root, "rev-list", "--reverse", f"{base}..{local}").stdout.split()]
    there = [tag_of(root, s) for s in git(root, "rev-list", "--reverse", f"{base}..{remote}").stdout.split()]
    host_there, _ = saved_on(root, remote)
    return (f"PROBLEM  two computers saved different versions since {tag_of(root, base) if base else 'the start'}: "
            f"here {', '.join(here)}; on {host_there or 'the other computer'} {', '.join(there)}. Nothing was changed. "
            "Ask the lead which to keep; do not save until this is settled.")


def recent_note(root, sha):
    who, when = saved_on(root, sha)
    try:
        age = datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(when)
    except ValueError:
        return None
    if who and who != host() and age.total_seconds() < RECENT_HOURS * 3600:
        return (f"NOTE  the last version ({tag_of(root, sha)}) was saved on {who}, {int(age.total_seconds() // 3600)} h "
                f"{int(age.total_seconds() % 3600 // 60)} min ago. Do not work on this project on both computers at the same time.")
    return None


def restore(root, c, target):
    """This computer has no history for the project: make it from the shared copy, leaving the files as they are."""
    b = c.get("branch")
    if c["mode"] == "bundle":
        bundle, meta = bundle_paths(root)
        try:
            m = json.loads(meta.read_text())
            ready = sha256(bundle) == m.get("sha256")
        except (OSError, ValueError):
            ready = False
        if not ready:
            print("The shared history file is missing or still arriving; nothing was made. Try again in a minute.")
            return 1
        src, b = str(bundle), m.get("branch") or b
    else:
        src = f"https://github.com/{c['repository']}.git"
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        print(f"The history cannot be made at {target}: .git points to a folder this computer does not have (another user name?). "
              "Change the line in .git to a folder in your home folder, then start again."); return 1
    r = subprocess.run(["git", "clone", "-q", "--bare", src, str(target)], capture_output=True, text=True,
                       env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
    if r.returncode != 0:
        print("The history could not be made from the shared copy: " + r.stderr.strip()); return 1
    g = lambda *a: git(root, *a, gitdir=target)
    g("config", "core.bare", "false")
    if not b and c["mode"] == "bundle":                # a shared file written without its branch: the one at its version
        b = (g("for-each-ref", "--points-at", m.get("head", "HEAD"), "--format=%(refname:short)", "refs/heads").stdout.split() or [""])[0]
    if b:
        g("symbolic-ref", "HEAD", f"refs/heads/{b}")   # this computer's default branch may be named differently
    if head(root) is None:
        print(f"The history was made at {target}, but no saved version is its current one. Show this to the lead before anything "
              "else is done; nothing in the project was changed."); return 1
    g("remote", "remove", "origin")
    if c["mode"] == "github":
        g("remote", "add", REMOTE, src)
    g("reset", "-q")                                   # the index from the last version; the files are not touched
    name = g("log", "-1", "--format=%an").stdout.strip(); email = g("log", "-1", "--format=%ae").stdout.strip()
    if name and git(root, "config", "user.name").returncode != 0:
        g("config", "user.name", name); g("config", "user.email", email)
    sha = head(root)
    changed = len([x for x in git(root, "status", "--porcelain").stdout.splitlines() if x.strip()])
    print(f"History made on this computer from the shared copy: {tag_of(root, sha)} is the last saved version. "
          f"Files changed since it: {changed} (they came through the synchronisation service; not touched).")
    note = recent_note(root, sha)
    if note:
        print(note)
    return 0


def pull(root, c, quiet=False):
    target = gitdir_of(root)
    if target is None:
        print("This folder has no version history pointer (.git); see playbooks/0-start.md."); return 1
    if not target.exists():
        return restore(root, c, target)
    local = head(root)
    remote, msg = fetch(root, c)
    if remote is None:
        if not quiet:
            print("Shared history: " + msg + ".")
        return 0
    if remote == "syncing":
        print("PROBLEM  " + msg + ". Start again once it has arrived; do not work from the older history."); return 1
    if remote == "unreachable":
        print("NOTE  " + msg + ". Working with the history as it is on this computer.")
        return 0
    if remote == "diverged":
        print("PROBLEM  " + msg + ". Nothing was changed."); return 1
    rel = relation(root, local, remote) if local else "behind"
    if rel == "same":
        if not quiet:
            print(f"Shared history: in step ({tag_of(root, local)}).")
    elif rel == "behind":
        b = shared_branch(root, c)
        new = [tag_of(root, s) for s in git(root, "rev-list", "--reverse", f"{local}..{remote}" if local else remote).stdout.split()]
        git(root, "update-ref", f"refs/heads/{b}", remote, *([local] if local else []))
        git(root, "reset", "-q")                       # the index follows; the files came through the synchronisation service
        who, _ = saved_on(root, remote)
        changed = len([x for x in git(root, "status", "--porcelain").stdout.splitlines() if x.strip()])
        print(f"Shared history: took {', '.join(new)} saved on {who or 'another computer'}. Files changed since {tag_of(root, remote)}: "
              f"{changed}" + (" (if the other computer saved just now, the files may still be arriving: start again in a minute)." if changed else "."))
    elif rel == "ahead":
        print(f"Shared history: this computer has versions not yet shared ({tag_of(root, local)}); sharing them now.")
        return push(root, c)
    else:
        print(diverged_message(root, local, remote)); return 1
    note = recent_note(root, head(root))
    if note:
        print(note)
    return 0


def check(root, c):
    """Before a save: stop if the shared copy holds versions this computer does not."""
    local = head(root)
    remote, msg = fetch(root, c)
    if remote == "syncing":
        print("Not saved: " + msg + "."); return 1
    if remote in (None, "unreachable"):
        if remote is not None:
            print("NOTE  " + msg + ". Saving here; the version is shared at the next save or start.")
        return 0
    if remote == "diverged":
        print("Not saved: " + msg + "."); return 1
    rel = relation(root, local, remote)
    if rel == "behind":
        print(f"Not saved: another computer saved {tag_of(root, remote)} after the version this computer last had. "
              "Run: python tools/history_sync.py pull, check the files, then save."); return 1
    if rel == "diverged":
        print("Not saved: " + diverged_message(root, local, remote)); return 1
    return 0


def push(root, c, creating=False):
    b = shared_branch(root, c)
    local = head(root)
    if c["mode"] == "github":
        why = github_refusal(root, c)
        if why:
            print(f"NOTE  the version is saved here but was not shared: {why}. Nothing was sent to GitHub."); return 1
        set_remote(root, c)
        r = git(root, "push", "-q", "--tags", REMOTE, f"{b}:{b}")
        if r.returncode != 0:
            print(f"NOTE  the version is saved here but was not shared: {(r.stderr.strip().splitlines() or ['git push failed'])[-1]}. "
                  "It is shared at the next save or start (python tools/history_sync.py push)."); return 1
    else:
        remote, msg = fetch(root, c, creating)
        if remote == "syncing":
            print(f"NOTE  the version is saved here but was not shared: {msg}. It is shared at the next save or start."); return 1
        if remote == "diverged" or (remote not in (None, "unreachable") and relation(root, local, remote) in ("behind", "diverged")):
            print("NOTE  the version is saved here but was not shared: the shared history has versions this computer does not. "
                  "Run: python tools/history_sync.py pull"); return 1
        bundle, meta = bundle_paths(root)
        bundle.parent.mkdir(exist_ok=True)
        tmp = bundle.with_suffix(".bundle.tmp")
        r = git(root, "bundle", "create", str(tmp), "HEAD", "--branches", "--tags")
        if r.returncode != 0:
            print("NOTE  the shared history file could not be written: " + r.stderr.strip()); return 1
        digest, size = sha256(tmp), tmp.stat().st_size
        os.replace(tmp, bundle)
        # written last: another computer reads the file only when this record and the file agree
        meta.write_text(json.dumps({"version": tag_of(root, local), "head": local, "branch": b, "saved_on": host(),
                                    "written": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                                    "sha256": digest, "bytes": size}, indent=1) + "\n")
    print(f"Shared history: {tag_of(root, local)} shared ({'history/versions.bundle' if c['mode'] == 'bundle' else c['repository']}).")
    return 0


def setup(root, mode_bundle, repository):
    if gitdir_of(root) is None or head(root) is None:
        print("Set up version control and save a first version before sharing the history."); return 1
    if repository and patient_level(root):
        print("Not set up: this project holds patient-level data (decision-problem.md), so its history may not go to GitHub. "
              "Use: python tools/history_sync.py setup --bundle"); return 1
    if repository and data_flag(root) == "unknown":
        print("Not set up: decision-problem.md does not clearly answer \"Patient-level data used?\". Put the question to the lead, "
              "write the answer, then run this again, or share as one file: python tools/history_sync.py setup --bundle"); return 1
    if repository and data_flag(root) == "check" and "--data-checked" not in sys.argv:
        print("Not set up: decision-problem.md says no patient-level data but names an exception or individual records. "
              "Check that no file of individual records was ever saved in this project's history (git log --all --name-only), "
              "tell the lead what you found, and only then run this again with --data-checked."); return 1
    if not mode_bundle and not repository:
        print("Say where the shared history goes: --bundle (one file in the project folder; required with patient-level data) "
              "or --github OWNER/NAME (a private repository for this project)."); return 2
    if repository:
        repository = repository.replace("https://github.com/", "").removesuffix(".git").strip("/")
        tok = token()
        if not tok:
            print("No GitHub sign-in on this computer. Run: python3 tools/publish/setup.py --sign-in"); return 1
        code, info = api("GET", f"/repos/{repository}", tok)
        if code == 404:
            owner, name = repository.split("/")
            code_me, me = api("GET", "/user", tok)
            path = "/user/repos" if code_me == 200 and me.get("login", "").lower() == owner.lower() else f"/orgs/{owner}/repos"
            code, info = api("POST", path, tok, {"name": name, "private": True, "auto_init": False,
                                                 "description": "Version history of a SHEENA project (private; not a website)"})
            if code not in (200, 201):
                print(f"The repository {repository} does not exist and could not be made with this sign-in ({code}). Make it on github.com: "
                      "New repository, the name above, Private, nothing added; then give the sign-in access to it "
                      "(github.com/settings/personal-access-tokens, the token, Repository access, Contents read and write). Then run this again.")
                return 1
            print(f"Made the private repository {repository}.")
        elif code != 200:
            print(f"GitHub did not answer about {repository} ({code}: {(info or {}).get('message', '')})."); return 1
        if not info.get("private"):
            print(f"Not set up: {repository} is public. A project's history is never put in a public repository."); return 1
        if not info.get("permissions", {}).get("push"):
            print(f"The GitHub sign-in on this computer cannot write to {repository}. Give the token access to it, then run this again."); return 1
        c = {"mode": "github", "repository": info["full_name"]}
        if data_flag(root) == "check":
            c["data_checked"] = True
    else:
        c = {"mode": "bundle", "file": "history/versions.bundle"}
        gi = root / ".gitignore"
        text = gi.read_text() if gi.exists() else ""
        if not re.search(r"^/?history/\s*$", text, re.M):
            gi.write_text(text.rstrip("\n") + "\n# the shared copy of the version history (tools/history_sync.py); never saved inside itself\n/history/\n")
    c.update({"branch": branch(root), "set_up_on": datetime.date.today().isoformat(), "set_up_from": host()})
    (root / "history.json").write_text(json.dumps(c, indent=1) + "\n")
    print(f"Shared history set up: {'one file in the project folder, history/versions.bundle' if c['mode'] == 'bundle' else c['repository'] + ' (private)'}.")
    return push(root, c, creating=True)


def status(root, c):
    local = head(root)
    print(f"Mode: {c['mode']} ({c.get('repository') or c.get('file')}); this computer: {host()}")
    print(f"This computer's last version: {tag_of(root, local) if local else 'none'}")
    remote, msg = fetch(root, c)
    if remote in (None, "syncing", "unreachable", "diverged"):
        print("Shared copy: " + msg); return 0
    who, _ = saved_on(root, remote)
    print(f"Shared copy: {tag_of(root, remote)}, saved on {who or 'unknown'}; {relation(root, local, remote) if local else 'behind'}")
    return 0


HOOKS = {
    "tools/save.py": [
        ("""    ready, why = log_ready_for_save()
    if not ready:
        print(f"Not saved: {why}."); return 1
""", """    sync = ROOT / "tools" / "history_sync.py"
    shared = (ROOT / "history.json").exists() and sync.exists()
    if shared:                             # another computer may have saved since: never number a version it has used
        r = subprocess.run([sys.executable, str(sync), "check"], cwd=ROOT, capture_output=True, text=True)
        if r.stdout.strip() or r.stderr.strip():
            print((r.stdout + r.stderr).strip(), flush=True)
        if r.returncode != 0:
            print("Not saved: the shared history could not be checked (see above)."); return 1
""", "after"),
        ("""    r = git("commit", "-m", f"{version}: {a.note}")""", """    where = ""
    if shared:
        try:
            from history_sync import host  # the computer the version was saved on, read by tools/history_sync.py
            where = host()
        except Exception:                  # noqa: BLE001
            pass
    r = git("commit", "-m", f"{version}: {a.note}", *(["-m", f"Saved-on: {where}"] if where else []))""", "replace"),
        ("""    print(f"Saved {version}: {a.note}", flush=True)
""", """    if shared:                             # the new version to the project's shared history; a save is never undone for it
        r = subprocess.run([sys.executable, str(sync), "push"], cwd=ROOT, capture_output=True, text=True)
        print((r.stdout + r.stderr).strip(), flush=True)
""", "after"),
    ],
    "tools/log.py": [
        ("""        log_event("session", "", assistant=a.assistant""", """        if (ROOT / "history.json").exists() and (ROOT / "tools" / "history_sync.py").exists():  # before the log is added to
            r = subprocess.run([sys.executable, str(ROOT / "tools" / "history_sync.py"), "pull"], cwd=ROOT, capture_output=True, text=True)
            print((r.stdout + r.stderr).strip(), flush=True)
            if r.returncode != 0:
                return 1
""", "before"),
    ],
}


def install(project):
    """Copy this tool into a project and hook its save and session start. Changes nothing a second time."""
    project = Path(project).resolve()
    if not (project / "tools" / "save.py").exists() or not (project / "tools" / "log.py").exists():
        print(f"{project.name}: not a SHEENA project (no tools/save.py and tools/log.py)."); return 1
    if Path(__file__).resolve() != (project / "tools" / "history_sync.py").resolve():
        shutil.copy2(__file__, project / "tools" / "history_sync.py")
    problems = []
    for rel, edits in HOOKS.items():
        p = project / rel; t = p.read_text()
        if "history_sync" in t:
            continue
        for anchor, code, how in edits:
            if t.count(anchor) != 1:
                problems.append(f"{rel}: the place for the hook was not found (an older or changed SHEENA draft); hook it by hand as in the kit's copy")
                break
            t = (t.replace(anchor, anchor + code) if how == "after" else t.replace(anchor, code + anchor) if how == "before"
                 else t.replace(anchor, code))
        else:
            p.write_text(t)
    gi = project / ".gitignore"
    text = gi.read_text() if gi.exists() else ""
    if not re.search(r"^/?history/\s*$", text, re.M):
        gi.write_text(text.rstrip("\n") + "\n# the shared copy of the version history (tools/history_sync.py); never saved inside itself\n/history/\n")
    for line in problems:
        print(f"{project.name}: PROBLEM {line}")
    if not problems and conf(project):
        print(f"{project.name}: tool updated; already shared ({conf(project)['mode']}).")
    elif not problems:
        print(f"{project.name}: tool and hooks in place. Next, in the project: python tools/history_sync.py setup "
              + ("--bundle (it holds patient-level data)" if patient_level(project) else "--github OWNER/NAME (a private repository the lead makes)"))
    return 1 if problems else 0


def find_projects(base):
    """SHEENA projects in base and one or two levels below: a folder with tools/log.py and a version history pointer."""
    found = []
    for d in [base] + sorted(base.glob("*")) + sorted(base.glob("*/*")):
        if d.is_dir() and (d / "tools" / "log.py").exists() and (d / ".git").exists() and (d / "STATUS.md").exists():
            found.append(d)
    return found


def survey(base):
    rows = []
    for d in find_projects(base):
        target = gitdir_of(d)
        here = bool(target and target.exists())
        c = conf(d)
        state = "not shared"
        if c and here:
            local = head(d)
            remote, msg = fetch(d, c)
            state = (msg if remote in (None, "syncing", "unreachable", "diverged") else
                     f"{relation(d, local, remote)}, shared copy at {tag_of(d, remote)}") if local else "no version here"
        elif c:
            state = "shared; this computer has no history yet: the next session start makes it"
        mode = c["mode"] + (f" ({c['repository']})" if c.get("repository") else "") if c else "-"
        last = tag_of(d, head(d)) if here and head(d) else "-"
        tool = "yes" if (d / "tools" / "history_sync.py").exists() and "history_sync" in (d / "tools" / "save.py").read_text() else "no"
        rows.append((str(d.relative_to(base)), data_flag(d), "yes" if here else "NO", last, tool, mode, state))
    if not rows:
        print(f"No SHEENA projects found in {base}."); return 0
    print(f"This computer: {host()}. SHEENA projects in {base}:\n")
    print("| Project | Patient-level data | History on this computer | Last version here | Tool installed | Shared through | State |")
    print("|---|---|---|---|---|---|---|")
    for r in rows:
        print("| " + " | ".join(r) + " |")
    print("\nRule: a project with patient-level data is shared as one file in its own folder (--bundle), never on GitHub; "
          "others through a private GitHub repository of their own. See playbooks/several-computers.md.")
    return 0


def self_test():
    """Two computers share one project folder (as OneDrive does) and a bundle; each has its own git data."""
    tmp = Path(tempfile.mkdtemp())
    env = dict(os.environ, GIT_AUTHOR_NAME="T", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="T", GIT_COMMITTER_EMAIL="t@t")
    proj = tmp / "project"; (proj / "tools").mkdir(parents=True)
    shutil.copy2(__file__, proj / "tools" / "history_sync.py")
    (proj / "decision-problem.md").write_text("| Item | Entry |\n|---|---|\n| Patient-level data used? | yes |\n")
    mac1, mac2 = tmp / "mac1" / "p.git", tmp / "mac2" / "p.git"
    run = lambda *a: subprocess.run(list(a), cwd=proj, capture_output=True, text=True, env=env)
    tool = lambda *a: run(sys.executable, str(proj / "tools" / "history_sync.py"), *a)
    on = lambda gd: (proj / ".git").write_text(f"gitdir: {gd}\n")
    def save(v, text=None):
        (proj / "model.txt").write_text((text or v) + "\n")
        run("git", "add", "-A"); run("git", "commit", "-q", "-m", f"{v}: test", "-m", "Saved-on: test"); run("git", "tag", v)
    ok = True
    def expect(cond, what):
        nonlocal ok
        print(("ok      " if cond else "PROBLEM ") + what); ok = ok and cond
    mac1.parent.mkdir(); mac2.parent.mkdir()
    run("git", "init", "-q", "-b", "main", f"--separate-git-dir={mac1}"); save("v1")
    expect(tool("setup", "--github", "someone/x").returncode == 1, "GitHub is refused for a project with patient-level data")
    r = tool("setup", "--bundle"); expect(r.returncode == 0 and (proj / "history" / "versions.json").exists(), "setup --bundle writes the shared file")
    expect("/history/" in (proj / ".gitignore").read_text(), "the shared file is kept out of the versions")
    other_default = dict(env, GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="init.defaultBranch", GIT_CONFIG_VALUE_0="trunk")
    on(mac2); r = subprocess.run([sys.executable, str(proj / "tools" / "history_sync.py"), "pull"], cwd=proj, capture_output=True, text=True, env=other_default)
    expect(r.returncode == 0 and "made on this computer" in r.stdout and run("git", "rev-parse", "HEAD").returncode == 0,
           "a second computer, with another default branch, makes its history from the shared file")
    left = set(run("git", "status", "--porcelain").stdout.splitlines()) - {"?? history.json", "?? .gitignore"}
    expect(not left, "  and its files are unchanged against the last version (the two new settings files apart)")
    run("git", "add", "history.json", ".gitignore"); run("git", "commit", "-q", "-m", "v2: shared", "-m", "Saved-on: test"); run("git", "tag", "v2")
    expect(tool("push").returncode == 0, "the second computer saves v2 and shares it")
    on(mac1); expect(tool("check").returncode == 1, "the first computer may not save before taking v2")
    r = tool("pull"); expect(r.returncode == 0 and "took v2" in r.stdout, "the first computer takes v2")
    expect(run("git", "describe", "--tags").stdout.strip() == "v2" and run("git", "status", "--porcelain").stdout.strip() == "",
           "  and is then at v2 with nothing changed")
    save("v3", "made on the first computer")           # the first computer saves v3 and does not share it
    on(mac2); save("v3", "made on the second computer"); tool("push")                 # the second saves a different v3 and shares it
    on(mac1); before = run("git", "rev-parse", "HEAD").stdout
    r = tool("pull"); expect(r.returncode == 1 and "PROBLEM" in r.stdout, "two different v3s are reported, not merged")
    expect(run("git", "rev-parse", "HEAD").stdout == before, "  and nothing was changed")
    (proj / "history" / "versions.bundle").write_bytes(b"partial")
    on(mac2); r = tool("check"); expect(r.returncode == 1 and "still arriving" in r.stdout, "a partly synchronised file stops the save")
    r = tool("push"); expect(r.returncode == 1 and (proj / "history" / "versions.bundle").read_bytes() == b"partial",
                             "  and is not written over")
    expect(tool("pull").returncode == 1, "  and a session start stops until it has arrived")
    (proj / "history" / "versions.bundle").unlink(); (proj / "history" / "versions.json").unlink()
    r = tool("push"); expect(r.returncode == 1 and not (proj / "history" / "versions.bundle").exists(), "  a missing shared file is not made again by a save")
    answers = ("no / yes", "", None, "No answer yet", "No decision", "No (previously yes)")
    refused = []
    for i, answer in enumerate(answers):
        p = tmp / f"q{i}"; p.mkdir()
        if answer is not None:
            (p / "decision-problem.md").write_text(f"| Item | Entry |\n|---|---|\n| Patient-level data used? | {answer} |\n")
        refused.append(data_flag(p))
    (p / "decision-problem.md").write_text("| Item | Entry |\n|---|---|\n| Patient-level data used? | **No**, published data |\n")
    expect(refused == ["unknown"] * 6 and data_flag(p) == "no", "only a plain no counts as no patient data")
    other = tmp / "other"; (other / "tools").mkdir(parents=True)
    for rel, edits in HOOKS.items():
        (other / rel).write_text("".join(anchor for anchor, _, _ in edits))
    r = tool("install", str(other))
    expect(r.returncode == 0 and all("history_sync" in (other / rel).read_text() for rel in HOOKS), "install hooks save and session start")
    first = (other / "tools" / "save.py").read_text(); tool("install", str(other))
    expect((other / "tools" / "save.py").read_text() == first, "  and changes nothing a second time")
    shutil.rmtree(tmp, ignore_errors=True)
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    if "--self-test" in sys.argv[1:]:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("setup", "pull", "check", "push", "status", "survey", "install"))
    ap.add_argument("folder", nargs="?", default="")
    ap.add_argument("--bundle", action="store_true"); ap.add_argument("--github", default="")
    ap.add_argument("--quiet", action="store_true"); ap.add_argument("--data-checked", action="store_true")
    a = ap.parse_args()
    if a.command == "setup":
        return setup(ROOT, a.bundle, a.github)
    if a.command == "install":
        if not a.folder:
            print("Name the project folder: python tools/history_sync.py install FOLDER"); return 2
        return install(a.folder)
    if a.command == "survey":
        base = Path(a.folder).resolve() if a.folder else (DEFAULT_BASE or Path.cwd())
        return survey(base)
    c = conf(ROOT)
    if not c:
        if not a.quiet:
            print("This project's history is not shared between computers (no history.json). See playbooks/several-computers.md.")
        return 0
    return {"pull": lambda: pull(ROOT, c, a.quiet), "check": lambda: check(ROOT, c), "push": lambda: push(ROOT, c),
            "status": lambda: status(ROOT, c)}[a.command]()


if __name__ == "__main__":
    sys.exit(main())
