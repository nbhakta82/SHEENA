#!/usr/bin/env python3
"""Two chats, one project: one holds the model's folders, the other works in a copy and carries its files back.

    python tools/side_copy.py held --by "model chat"   the chat that holds the folders says so before it changes them
    python tools/side_copy.py free --by "model chat"   ... and says when the other may carry files in
    python tools/side_copy.py state                    free (exit code 0), held (3) or unknown (4), by whom and when
    python tools/side_copy.py make                     the other chat: a copy under ~/ModelKit-work/ (--to FOLDER, --also PATH)
    python tools/side_copy.py changes [COPY]           what a carry would do; changes nothing
    python tools/side_copy.py carry [COPY]             carry the files changed in the copy back (--leave PATH, --by NAME)
    python tools/side_copy.py take [COPY] --file PATH  bring the project's PATH (a file or folder) into the copy
    python tools/side_copy.py --self-test

COPY may be left out inside a copy. --project FOLDER names the project where this tool is run from somewhere else.

The copy holds the last saved version, and the result files of the runs in use as they are now: the tables, and a
run's other files where together they are under OTHER_MB. No file of a run folder with a row for each patient is
copied, saved or not; in a project with patient-level data, no such data file anywhere and only tables from runs/.
`take --file PATH` adds a file or folder that was left out for its size. Changes to the project
that are not saved yet are not in the copy, apart from runs/. The copy has a throwaway version history of its own, no
shared history and no publishing, and side-copy.json records the fingerprint of every file as copied: the baseline.

A carry is all or nothing. It is refused if the project has changed, since the baseline, any file the copy changed
(unless the two are now the same). Every file is looked at again just before it is replaced, and if one cannot be
written the files already replaced are put back. Nothing in the project is ever deleted. What a project makes for itself (the
activity log, runs/, versions.csv, the built page, the record of the checks) is never carried.

Whether the folders are free is one line of JSON in work/folders.json of the project, never saved with versions:
it is about this computer, now. No line means unknown, and a carry waits for "free".

Uses only the Python standard library and git.
"""
import argparse
import contextlib
import csv
import datetime
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from history_sync import patient_level
from preflight import slug, synced
from results import KINDS, NOT_IN_USE, number, per_patient

ROOT = Path(__file__).resolve().parent.parent
ME = f'python "{Path(__file__).resolve()}"'     # in printed commands: an older project's copy may not hold the tool
RECORD = "side-copy.json"              # in the copy: the project it came from and the baseline
KEPT_ASIDE = "side-copy-kept"          # in the copy: what `take` replaced
STATE = "work/folders.json"            # in the project: held or free
RUN_MB = 200                           # a larger run table is left out
OTHER_MB = 200                         # a run's files that are not tables are copied only while together under this
DATA = (".csv", ".tsv", ".json", ".txt", ".parquet", ".feather", ".arrow", ".npz", ".npy", ".pkl", ".h5", ".db",
        ".xlsx", ".xls", ".rds", ".rdata", ".dta", ".sav")     # looked at for patient rows in a patient-level project
MADE_THERE = ("log/", "runs/", "work/", "history/", "releases/", "dist/", "checks/last-check.json", "versions.csv",
              "history.json", "publish.json", "reports/home.html", "reports/forms/.", RECORD, KEPT_ASIDE + "/")
EXIT = {"free": 0, "held": 3, "unknown": 4}


class Stop(Exception):
    """What the tool will not do, in words for the person."""


def git(folder, *args):
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    # --no-optional-locks: the other chat may be saving in the project at this moment
    return subprocess.run(["git", "--no-optional-locks", *args], cwd=folder, capture_output=True, env=env)


def out(folder, *args):
    r = git(folder, *args)
    if r.returncode != 0:
        raise Stop(f"git {args[0]} failed in {folder}: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout


def names(raw):
    return [x.decode("utf-8", "surrogateescape") for x in raw.split(b"\0") if x]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def inside(folder, rel):
    """`rel` as a clean path inside `folder`, or a refusal."""
    p = Path(rel)
    if p.is_absolute():
        try:
            p = p.resolve().relative_to(folder)
        except ValueError:
            raise Stop(f"{rel} is not inside {folder}")
    if not p.parts or ".." in p.parts or ".git" in p.parts:
        raise Stop(f"{rel} is not a file or folder inside {folder}")
    return p.as_posix()


def in_run_folder(rel):
    return rel.startswith("runs/") and rel.count("/") > 1


def under(rel, paths):
    return any(rel == p.rstrip("/") or rel.startswith(p.rstrip("/") + "/") for p in paths)


def write_whole(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".writing")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def page_of(project):
    try:
        return json.loads((project / "publish.json").read_text(encoding="utf-8")).get("page") or "reports/dashboard.html"
    except (OSError, ValueError, AttributeError):
        return "reports/dashboard.html"


# ---------------------------------------------------------------- held or free
def read_state(project):
    try:
        d = json.loads((project / STATE).read_text(encoding="utf-8"))
        if d.get("state") in ("held", "free"):
            return d
    except (OSError, ValueError, AttributeError):
        pass
    return {"state": "unknown", "by": "", "at": "", "note": ""}


def state_words(d):
    if d["state"] == "unknown":
        return "unknown  no chat has said whether the folders are free"
    return f"{d['state']}  said by {d['by']} at {d['at']}" + (f": {d['note']}" if d.get("note") else "")


def say(project, state, by, note="", force=False):
    if not (project / "tools").is_dir():
        raise Stop(f"{project} does not look like a project (no tools/ folder)")
    old = read_state(project)
    if old["state"] == "held" and old["by"] != by and not force:
        raise Stop(f"the folders are held by {old['by']} since {old['at']}; only that chat changes this. If that chat "
                   "is gone, ask the lead, then add --force")
    # projects whose .gitignore does not leave out work/ must still never save this line
    r = git(project, "rev-parse", "--git-path", "info/exclude")
    if r.returncode == 0:
        ex = Path(r.stdout.decode().strip())
        ex = ex if ex.is_absolute() else project / ex
        text = ex.read_text(encoding="utf-8") if ex.exists() else ""
        if STATE not in text.splitlines():
            ex.parent.mkdir(parents=True, exist_ok=True)
            ex.write_text(text + ("\n" if text and not text.endswith("\n") else "") + STATE + "\n", encoding="utf-8")
    d = {"state": state, "by": by, "at": now(), "note": " ".join(note.split())}
    write_whole(project / STATE, json.dumps(d) + "\n")
    print(state_words(d))


# ---------------------------------------------------------------- make
def run_files(project):
    """The result files of the runs in use to copy: ([path], [(path, why left out)])."""
    tables_only = patient_level(project)
    log = project / "runs" / "run-log.csv"
    take, left = [], []
    if not log.exists():
        return take, left
    with log.open(newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            folder = (r.get("output_folder") or "").strip()
            if (r.get("status") or "").strip().lower() in NOT_IN_USE or not folder:
                continue
            d = (project / folder).resolve()
            if project not in d.parents or not d.is_dir():
                continue
            others = []
            for p in sorted(x for x in d.rglob("*") if x.is_file() and not x.is_symlink() and x.name != ".DS_Store"):
                rel = p.relative_to(project).as_posix()
                if per_patient(p, number(r.get("patients")), number(r.get("draws"))):
                    left.append((rel, "a row for each patient"))
                elif p.suffix.lower() not in KINDS:
                    others.append((rel, p.stat().st_size))
                elif p.stat().st_size > RUN_MB * 1e6:
                    left.append((rel, f"a table larger than {RUN_MB} MB"))
                else:
                    take.append(rel)
            if tables_only:
                left += [(rel, "not a table, in a project with patient-level data") for rel, _ in others]
            elif sum(size for _, size in others) > OTHER_MB * 1e6:
                left += [(rel, f"not a table, in a run whose other files pass {OTHER_MB} MB") for rel, _ in others]
            else:
                take += [rel for rel, _ in others]
    return take, left


def run_counts(project):
    """{output folder: (patients, draws)} of every run in the run log, whatever its status."""
    log = project / "runs" / "run-log.csv"
    if not log.exists():
        return {}
    with log.open(newline="", encoding="utf-8-sig") as f:
        return {(r.get("output_folder") or "").strip().rstrip("/"): (number(r.get("patients")), number(r.get("draws")))
                for r in csv.DictReader(f) if (r.get("output_folder") or "").strip()}


def withheld(path, rel, patient_project, counts):
    """Why this file may not be in a copy, or "". Asked of every file, however it was chosen (saved version, run, --also,
    take): run folders in every project, and any data file in a project with patient-level data."""
    suffix = Path(rel).suffix.lower()
    if not rel.startswith("runs/") and not (patient_project and suffix in DATA):
        return ""
    if rel.startswith("runs/") and patient_project and suffix not in KINDS:
        return "not a table, in a project with patient-level data"
    patients, draws = next((n for folder, n in counts.items() if under(rel, [folder])), (0, 0))
    return "a row for each patient" if per_patient(path, patients, draws) else ""


def make(project, to=None, also=()):
    top = git(project, "rev-parse", "--show-toplevel")
    if top.returncode != 0 or Path(top.stdout.decode().strip()).resolve() != project:
        raise Stop(f"{project} has no version history that git can read here (a .git file may point to another computer: "
                   "see playbooks/several-computers.md)")
    r = git(project, "rev-parse", "--verify", "-q", "HEAD")
    if r.returncode != 0:
        raise Stop("there is no saved version yet: save first (tools/save.py)")
    commit = r.stdout.decode().strip()
    if to:
        dest = Path(to).expanduser().resolve()
    else:
        stem = Path.home() / "ModelKit-work" / slug(project.name) / f"side-{datetime.datetime.now():%Y%m%d-%H%M}"
        dest, n = stem, 1
        while dest.exists():
            n += 1
            dest = stem.with_name(f"{stem.name}-{n}")
        dest = dest.resolve()
    if synced(dest):
        raise Stop(f"{dest} is in a folder that {synced(dest)} synchronises: choose one outside it (--to)")
    if dest == project or project in dest.parents or dest in project.parents:
        raise Stop("the copy must be outside the project folder")
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        raise Stop(f"{dest} exists and is not empty")

    unsaved = set(names(out(project, "diff", "--name-only", "--no-renames", "-z", "HEAD")))
    new = names(out(project, "ls-files", "--others", "--exclude-standard", "-z"))
    files, skipped = {}, []                                # rel -> (bytes or the project's file, executable)
    for entry in names(out(project, "ls-tree", "-r", "-z", "--full-tree", "HEAD")):
        meta, rel = entry.split("\t", 1)
        mode, kind, blob = meta.split()
        if kind != "blob" or mode == "120000":
            skipped.append(rel)
            continue
        if rel in ("history.json", "publish.json") or rel.startswith("history/"):
            continue
        here = project / rel
        as_now = here.is_file() and (rel.startswith("runs/") or rel not in unsaved)     # the file itself keeps its line endings
        files[rel] = (here if as_now else out(project, "cat-file", "blob", blob), mode == "100755")
    for rel in ("runs/run-log.csv", "runs/kept.csv"):
        if (project / rel).is_file():
            files[rel] = (project / rel, False)
    take, left = run_files(project)
    left = dict(left)
    for rel in take:
        if rel.startswith("runs/") or rel not in files:
            files[rel] = (project / rel, False)
    for rel in left:                                       # left out stays left out, saved with a version or not
        files.pop(rel, None)
    for extra in also:
        rel = inside(project, extra)
        p = project / rel
        if under(rel, ("history", "history.json", "publish.json")) or not p.exists():
            raise Stop(f"--also {extra}: " + ("there is no such file in the project" if not p.exists() else "never copied"))
        for f in ([p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file() and x.name != ".DS_Store")):
            files[f.relative_to(project).as_posix()] = (f, False)

    dest.mkdir(parents=True, exist_ok=True)
    baseline = {}
    patient_project, counts = patient_level(project), run_counts(project)
    for rel, (src, executable) in sorted(files.items()):
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(src, bytes):                         # the saved version: looked at where it is written
            target.write_bytes(src)
        why = withheld(target if isinstance(src, bytes) else src, rel, patient_project, counts)
        if why:
            left[rel] = why
            target.unlink(missing_ok=True)
            continue
        left.pop(rel, None)                                # asked for with --also
        if not isinstance(src, bytes):
            shutil.copyfile(src, target)
        if executable:
            target.chmod(target.stat().st_mode | 0o111)
        baseline[rel] = sha(target)
    out(dest, "init", "-q")
    for key, val in (("core.autocrlf", "false"), ("user.name", "side copy"), ("user.email", "side-copy@localhost"),
                     ("commit.gpgsign", "false"), ("core.hooksPath", ".git/no-hooks")):
        out(dest, "config", key, val)
    exclude = dest / ".git" / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    exclude.write_text(f"{RECORD}\n{KEPT_ASIDE}/\npublish.json\nchecks/last-check.json\n", encoding="utf-8")
    # the run folders are never carried, and can be large: they stay out of the copy's history
    rels = sorted(r for r in baseline if not in_run_folder(r))
    for i in range(0, len(rels), 100):
        out(dest, "--literal-pathspecs", "add", "-f", "--", *rels[i:i + 100])
    out(dest, "commit", "-q", "--allow-empty", "--no-verify", "-m", f"baseline from {commit[:10]}")
    # after the baseline: the record of the last check (so that --changed there runs only what an edit can affect), and of
    # publish.json only where the page is written, so that nothing can be published from the copy
    added = {}
    if (project / "checks" / "last-check.json").is_file():
        (dest / "checks").mkdir(exist_ok=True)
        shutil.copyfile(project / "checks" / "last-check.json", dest / "checks" / "last-check.json")
        added["checks/last-check.json"] = sha(dest / "checks" / "last-check.json")
    if (project / "publish.json").is_file():
        write_whole(dest / "publish.json", json.dumps({"page": page_of(project)}) + "\n")
        added["publish.json"] = sha(dest / "publish.json")
    tags = [t for t in out(project, "tag", "--points-at", "HEAD").decode().split() if t[:1] == "v" and t[1:].isdigit()]
    version = max(tags, key=lambda t: int(t[1:]), default=commit[:10])
    write_whole(dest / RECORD, json.dumps({"project": str(project), "made": now(), "version": version, "commit": commit,
                                           "files": baseline, "added": added}, indent=1) + "\n")
    print(f"Copy made: {dest}\nIt holds saved version {version} and the result files of the runs in use ({len(baseline)} files).")
    missing = sorted(x for x in (unsaved | set(new)) if not under(x, ("runs", "log", "work")) and x not in (RECORD, "history.json", *left)
                     and (x not in baseline or not (project / x).is_file() or sha(project / x) != baseline[x]))
    if missing:
        print(f"NOTE  {len(missing)} file(s) changed in the project since that save are NOT in the copy as they are now: "
              + ", ".join(missing[:8]) + ("..." if len(missing) > 8 else "") + ". If the copy needs one as it is, make it again with --also PATH.")
    for why in sorted(set(left.values())):
        some = [f for f, w in left.items() if w == why]
        where = sorted({"/".join(f.split("/")[:2]) for f in some})
        print(f"NOTE  left out of the copy, {why}: {len(some)} file(s) in " + ", ".join(where[:10])
              + (f" and {len(where) - 10} more folders" if len(where) > 10 else ""))
    if left:
        print(f'      If the page reads one of them: {ME} take "{dest}" --file FILE-OR-FOLDER')
    if skipped:
        print("NOTE  links and submodules are not copied: " + ", ".join(skipped[:8]))
    if patient_project:
        print("NOTE  this project uses patient-level data: keep the copy on this computer, never put it on GitHub, and remove it when done")
    print("Work in the copy. Do not save or publish there, and write the activity log in the project, not in the copy.\n"
          f'When the folders are free: {ME} carry "{dest}"')
    return dest


# ---------------------------------------------------------------- changes, carry, take
def open_copy(copy, project=None):
    """(the copy, its record, the project it belongs to)."""
    copy = Path(copy).expanduser().resolve()
    try:
        record = json.loads((copy / RECORD).read_text(encoding="utf-8"))
        files, home = record["files"], Path(record["project"])
    except (OSError, ValueError, KeyError, TypeError):
        raise Stop(f"{copy} is not a copy made by this tool (no readable {RECORD})")
    for rel in files:
        if inside(copy, rel) != rel:
            raise Stop(f"{RECORD} names an unexpected path: {rel}")
    project = Path(project).resolve() if project else home.resolve()
    if not (project / "tools").is_dir():
        raise Stop(f"the project is not at {project}; name it with --project")
    return copy, record, project


def blocked(project, rel):
    """Why no file can be written at `rel` in the project, or ""."""
    at = project
    for part in Path(rel).parts[:-1]:
        at = at / part
        if at.is_symlink() and project not in at.resolve().parents:
            return f"{at.relative_to(project).as_posix()} is a link that leads out of the project"
        if at.exists() and not at.is_dir():
            return f"the project has a file where a folder is needed ({at.relative_to(project).as_posix()})"
    if (project / rel).is_symlink():
        return "the project has a link of this name"
    return "the project has a folder of this name" if (project / rel).is_dir() else ""


def survey(copy, record, project, leave=()):
    """What a carry would do with each file that differs from the baseline."""
    base, page = record["files"], page_of(project)
    found, links = {}, []
    for folder, dirs, fs in os.walk(copy):
        where = Path(folder)
        for d in [d for d in dirs if (where / d).is_symlink()]:
            links.append((where / d).relative_to(copy).as_posix())
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", ".venv", "venv", KEPT_ASIDE) and not (where / d).is_symlink()]
        for f in fs:
            p = where / f
            if f == ".DS_Store" or f.endswith(".pyc") or f == RECORD:
                continue
            rel = p.relative_to(copy).as_posix()
            if p.is_symlink():
                links.append(rel)
            elif not in_run_folder(rel):
                found[rel] = p
    fresh = [r for r in found if r not in base]
    ignored = set()
    if fresh and (copy / ".git").is_dir():
        r = subprocess.run(["git", "check-ignore", "-z", "--stdin"], cwd=copy, capture_output=True,
                           input="\0".join(fresh).encode("utf-8", "surrogateescape") + b"\0")
        ignored = set(names(r.stdout))
    s = {k: [] for k in ("carry", "same", "refused", "left", "stays", "ignored", "deleted", "links")}
    s["links"] = links
    for rel, p in sorted(found.items()):
        h, b = sha(p), base.get(rel)
        if h == b or h == record.get("added", {}).get(rel):
            continue
        if under(rel, [m for m in MADE_THERE if not m.endswith(".")] + [page]) or rel.startswith("reports/forms/."):
            s["stays"].append(rel)
        elif rel in ignored:
            s["ignored"].append(rel)
        elif under(rel, leave):
            s["left"].append(rel)
        else:
            cur = project / rel
            c = sha(cur) if cur.is_file() else None
            why = blocked(project, rel)
            if why:
                s["refused"].append((rel, why))
            elif c == h:
                s["same"].append((rel, h))
            elif c == b:
                s["carry"].append((rel, h))
            else:
                s["refused"].append((rel, "the project has since made a different file of this name" if b is None else
                                     "the project no longer has it" if c is None else "the project has changed it since the copy was made"))
    s["deleted"] = sorted(r for r in base if r not in found and r not in links and not under(r, ("runs", "log")))
    return s


def show(s):
    for rel, _ in s["carry"]:
        print(f"carry     {rel}")
    for rel, _ in s["same"]:
        print(f"same      {rel}  (the project already has it)")
    for rel, why in s["refused"]:
        print(f"REFUSED   {rel}: {why}")
    for key, words in (("left", "left out as asked"), ("stays", "not carried (a project makes these itself)"),
                       ("ignored", "not carried (.gitignore leaves it out)"), ("links", "not carried (a link)")):
        if s[key]:
            print(f"NOTE  {words}: " + ", ".join(s[key][:8]) + (f" and {len(s[key]) - 8} more" if len(s[key]) > 8 else ""))
    if any(r.startswith("log/") for r in s["stays"]):
        print("NOTE  the log was written in the copy: enter those lines again in the project with tools/log.py")
    for rel in s["deleted"]:
        print(f"NOTE  deleted or moved in the copy, NOT deleted in the project (do it by hand if meant): {rel}")
    if not any(s[k] for k in ("carry", "same", "refused")):
        print("Nothing to carry.")


def place(copy, project, base, changes):
    """Write all of `changes` ([(path, fingerprint)]) into the project, or none of them."""
    aside = copy / KEPT_ASIDE / f"before-carry-{datetime.datetime.now():%Y%m%d-%H%M%S-%f}"
    placed, made, rel = [], [], ""
    try:
        for rel, h in changes:
            target = project / rel
            for folder in reversed([x for x in target.parents if project in x.parents and not x.exists()]):
                folder.mkdir()
                made.append(folder)
            handle, name = tempfile.mkstemp(dir=target.parent, suffix=".carrying")
            os.close(handle)
            ready = Path(name)
            try:
                shutil.copyfile(copy / rel, ready)
                shutil.copymode(target if target.is_file() else copy / rel, ready)
                if sha(ready) != h:
                    raise Stop(f"{rel} changed in the copy while it was being carried")
                if target.is_file():
                    (aside / rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(target, aside / rel)
                # the last look, with nothing between it and the replacement
                if blocked(project, rel) or (sha(target) if target.is_file() else None) != base.get(rel):
                    raise Stop(f"{rel} changed in the project while files were being carried")
                os.replace(ready, target)
            finally:
                ready.unlink(missing_ok=True)
            placed.append((rel, h))
            if sha(target) != h:
                raise Stop(f"{rel} is not the same in the project and in the copy after carrying")
    except (Stop, OSError, KeyboardInterrupt) as e:
        stuck = []
        for done, h in reversed(placed):
            target = project / done
            try:
                if not target.is_file() or sha(target) != h:      # written again since: that is the other chat's, leave it
                    stuck.append(done)
                elif done in base:
                    shutil.copy2(aside / done, target)
                else:
                    target.unlink()
            except OSError:
                stuck.append(done)
        for folder in reversed(made):
            with contextlib.suppress(OSError):
                folder.rmdir()
        why = str(e) if isinstance(e, Stop) else f"{rel} could not be written ({type(e).__name__}: {e})"
        if stuck:
            raise Stop(f"{why}. NOT put back, look at them: {', '.join(stuck)} (what the project had is in {aside})")
        raise Stop(f"{why}. Nothing was carried: the project is as it was. Look, then run carry again")
    shutil.rmtree(aside, ignore_errors=True)


def carry(copy, project=None, leave=(), by=""):
    copy, record, project = open_copy(copy, project)
    said = read_state(project)
    if not (said["state"] == "free" or (said["state"] == "held" and by and said["by"] == by)):
        raise Stop(f"not carried: the folders are not free ({state_words(said)}). The chat that holds them runs "
                   f"`{ME} free --by NAME`; if no other chat works here, run that yourself")
    leave = [inside(copy, x) for x in leave]
    s = survey(copy, record, project, leave)
    show(s)
    if s["refused"]:
        print(f"Nothing was carried: {len(s['refused'])} file(s) refused. For each: "
              f'{ME} take "{copy}" --file PATH, make your change again on the project\'s version, then carry. '
              "Or leave it out with --leave PATH.")
        return 1
    place(copy, project, record["files"], s["carry"])
    done = s["same"] + s["carry"]
    record["files"].update(dict(done))                 # the new baseline, so that a second carry works
    write_whole(copy / RECORD, json.dumps(record, indent=1) + "\n")
    print(f"Carried {len(s['carry'])} file(s), each compared with its source.")
    if done:
        print(f"Next, in {project}:")
        steps = [f'{ME} held --by NAME   (while you finish, if another chat may resume)']
        if (project / "dashboard" / "build.py").exists():
            steps.append("python dashboard/build.py                  (rebuild the page; and whatever else is built from these files)")
        else:
            steps.append("rebuild whatever is built from these files")
        steps += ["python tools/check.py --changed", 'log what was done (tools/log.py), then save (tools/save.py --note "...")',
                  f"{ME} free --by NAME"]
        for i, step in enumerate(steps, 1):
            print(f"  {i}. {step}")
    return 0


def take(copy, files, project=None):
    copy, record, project = open_copy(copy, project)
    aside = copy / KEPT_ASIDE / datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    wanted = []
    for given in files:
        rel = inside(copy, given)
        if (project / rel).is_dir():               # a folder: every file of it, as the project has it now
            wanted += sorted(x.relative_to(project).as_posix() for x in (project / rel).rglob("*")
                             if x.is_file() and x.name != ".DS_Store")
        else:
            wanted.append(rel)
    patient_project, counts = patient_level(project), run_counts(project)
    for rel in list(wanted):
        why = withheld(project / rel, rel, patient_project, counts) if (project / rel).is_file() else ""
        if why:
            print(f"NOTE  {rel}: not brought in, {why}")
            wanted.remove(rel)
    for rel in wanted:
        mine, theirs = copy / rel, project / rel
        if under(rel, ("history", "history.json", "publish.json")):
            raise Stop(f"{rel} is never copied")
        if not mine.is_file() and not theirs.is_file():
            raise Stop(f"{rel} is in neither the copy nor the project")
        if mine.is_file() and theirs.is_file() and sha(mine) == sha(theirs):
            record["files"][rel] = sha(mine)
            continue
        if mine.is_file():
            (aside / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(mine, aside / rel)
        if theirs.is_file():
            mine.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(theirs, mine)
            record["files"][rel] = sha(mine)
            if not in_run_folder(rel):
                print(f"{rel}: the copy now has the project's version.")
        else:
            record["files"].pop(rel, None)
            mine.unlink()
            print(f"{rel}: the project no longer has it, so it is taken out of the copy.")
        if (aside / rel).is_file():
            print(f"  Yours is kept at {(aside / rel).relative_to(copy).as_posix()}; make your change again from it.")
    print(f"Brought in from the project: {len(wanted)} file(s).")
    write_whole(copy / RECORD, json.dumps(record, indent=1) + "\n")
    return 0


# ---------------------------------------------------------------- self-test
def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="sheena-side-copy-test-")).resolve()
    cases = []

    def ok(what, passed):
        cases.append(bool(passed))
        print(("ok       " if passed else "PROBLEM  ") + what)

    def quiet(fn, *a, **k):
        """(what it returned or the refusal, what it said)."""
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            try:
                got = fn(*a, **k)
            except Stop as e:
                got = e
        return got, said.getvalue()

    def put(root, rel, text):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)

    def read(root, rel):
        return (root / rel).read_text() if (root / rel).exists() else None
    try:
        if not shutil.which("git"):
            print("skipped  git is not installed")
            return 0
        p, c, gitdata = tmp / "A project's folder", tmp / "work" / "copy", tmp / "versions" / "p.git"
        p.mkdir(); gitdata.parent.mkdir()
        out(p, "init", "-q", f"--separate-git-dir={gitdata}")
        for key, val in (("user.name", "T"), ("user.email", "t@example.org"), ("core.autocrlf", "false")):
            out(p, "config", key, val)
        put(p, ".gitignore", "runs/*/\n!runs/run-log.csv\nchecks/last-check.json\n")      # an older project: work/ is not left out
        for rel in ("tools/x.py", "dashboard/build.py", "dashboard/template.html", "dashboard/notes.md", "engine/model.py",
                    "reports/dashboard.html", "log/activity.jsonl"):
            put(p, rel, f"saved {rel}\n")
        put(p, "publish.json", '{"page": "reports/dashboard.html", "repository": "someone/site"}\n')
        put(p, "history.json", '{"mode": "github"}\n')
        put(p, "runs/run-log.csv", "run,patients,draws,output_folder,status\n")
        put(p, "versions.csv", "version\nv1\n")
        out(p, "add", "-A"); out(p, "commit", "-qm", "v1"); out(p, "tag", "v1")
        put(p, "runs/run-log.csv", "run,patients,draws,output_folder,status\nbase,500,,runs/base,\nold,500,,runs/old,superseded\n")
        put(p, "runs/base/results.csv", "strategy,cost\nA,1\n")
        put(p, "runs/base/all-patients.csv", "id,cost\n1,2\n")
        put(p, "runs/base/searches/a.npz", "arrays\n")
        put(p, "runs/old/results.csv", "x\n1\n")
        put(p, "engine/model.py", "not saved yet\n")

        quiet(say, p, "held", "model chat")
        got, text = quiet(make, p, str(c))
        ok("a copy is made while the folders are held, from a project whose git data is elsewhere (.git is a file)",
           got == c and (p / ".git").is_file() and (c / ".git").is_dir())
        ok("it has the saved version, not the unsaved change, and says which file that is",
           read(c, "engine/model.py") == "saved engine/model.py\n" and "engine/model.py" in text)
        ok("it has the result files of the runs in use and the run log as it is now; no table of patients and no superseded run",
           read(c, "runs/base/results.csv") and read(c, "runs/base/searches/a.npz") and "base" in read(c, "runs/run-log.csv")
           and not (c / "runs/base/all-patients.csv").exists() and not (c / "runs/old").exists())
        ok("it cannot reach the shared history or publish: no history.json, and publish.json only says where the page is",
           not (c / "history.json").exists() and json.loads(read(c, "publish.json")) == {"page": "reports/dashboard.html"})
        ok("its own history holds the baseline, with nothing left uncommitted",
           git(c, "log", "--oneline").returncode == 0 and not git(c, "status", "--porcelain").stdout.strip())
        _, text = quiet(lambda: show(survey(c, open_copy(c)[1], p)))
        ok("a copy nothing was done in has nothing to carry and nothing to report", text.strip() == "Nothing to carry.")
        (p / "runs/base/later").mkdir()
        put(p, "runs/base/later/b.npz", "more\n")
        quiet(take, c, ["runs/base/later"])
        ok("take brings in a folder that was not in the copy", read(c, "runs/base/later/b.npz") == "more\n")
        got, _ = quiet(make, p, str(tmp / "OneDrive-x" / "copy"))
        ok("a copy inside a synchronised folder is refused", isinstance(got, Stop) and "synchronises" in str(got))
        got, _ = quiet(make, p, str(p / "work" / "copy"))
        ok("a copy inside the project is refused", isinstance(got, Stop))

        put(c, "dashboard/build.py", "new build\n")
        put(c, "dashboard/template.html", "new template\n")
        put(c, "dashboard/words.md", "a new file\n")
        put(c, "reports/dashboard.html", "built in the copy\n")
        put(c, "log/activity.jsonl", "written in the copy\n")
        put(c, "runs/base/results.csv", "strategy,cost\nA,9\n")
        (c / "dashboard/notes.md").unlink()
        got, _ = quiet(carry, c)
        ok("nothing is carried while another chat holds the folders", isinstance(got, Stop) and read(p, "dashboard/build.py").startswith("saved"))
        got, _ = quiet(say, p, "free", "page chat")
        ok("a chat cannot say free for the chat that holds them", isinstance(got, Stop) and read_state(p)["state"] == "held")
        quiet(say, p, "free", "model chat")
        ok("the line is one line of JSON that git never saves, even where .gitignore does not leave out work/",
           len(read(p, STATE).splitlines()) == 1 and json.loads(read(p, STATE))["state"] == "free"
           and b"folders.json" not in git(p, "status", "--porcelain", "-uall").stdout)

        put(p, "dashboard/template.html", "the other chat's change\n")                 # planted fault: the project changed it
        got, text = quiet(carry, c)
        ok("a file the project has changed since the copy is refused, and then nothing at all is carried",
           got == 1 and "REFUSED   dashboard/template.html" in text and read(p, "dashboard/template.html") == "the other chat's change\n"
           and read(p, "dashboard/build.py").startswith("saved") and not (p / "dashboard/words.md").exists())
        put(p, "dashboard/words.md", "the other chat's new file\n")
        got, text = quiet(carry, c)
        ok("a new file is refused where the project has since made a different one of that name",
           got == 1 and "REFUSED   dashboard/words.md" in text and read(p, "dashboard/words.md") == "the other chat's new file\n")
        (p / "dashboard/words.md").unlink()
        put(p, "dashboard/template.html", "new template\n")                            # the same as the copy's
        got, text = quiet(carry, c)
        ok("an identical file is allowed; the changed file and the new file are carried",
           got == 0 and "same      dashboard/template.html" in text and read(p, "dashboard/build.py") == "new build\n"
           and read(p, "dashboard/words.md") == "a new file\n" and "check.py --changed" in text)
        ok("the log, the runs and the built page are not carried, and a file deleted in the copy stays in the project",
           read(p, "log/activity.jsonl").startswith("saved") and read(p, "runs/base/results.csv").endswith("A,1\n")
           and read(p, "reports/dashboard.html").startswith("saved") and read(p, "dashboard/notes.md") is not None
           and "dashboard/notes.md" in text)

        put(p, "dashboard/build.py", "changed by the other chat\n")
        put(c, "dashboard/build.py", "second change\n")
        got, _ = quiet(carry, c)
        quiet(take, c, ["dashboard/build.py"])
        aside = list((c / KEPT_ASIDE).rglob("build.py"))
        ok("take brings the project's version into the copy and keeps the copy's own beside it",
           got == 1 and read(c, "dashboard/build.py") == "changed by the other chat\n" and aside and aside[0].read_text() == "second change\n")
        put(c, "dashboard/build.py", "both changes\n")
        got, _ = quiet(carry, c)
        ok("after take, the change made on the project's version is carried", got == 0 and read(p, "dashboard/build.py") == "both changes\n")
        put(c, "dashboard/build.py", "third\n")
        put(p, "dashboard/build.py", "fourth\n")
        got, _ = quiet(carry, c, leave=["dashboard/build.py"])
        ok("--leave keeps a refused file out and lets the rest be carried", got == 0 and read(p, "dashboard/build.py") == "fourth\n")
        (p / STATE).unlink()
        got, _ = quiet(carry, c)
        ok("with no word from any chat, nothing is carried", isinstance(got, Stop) and "unknown" in str(got))

        quiet(say, p, "free", "model chat")
        quiet(take, c, ["dashboard/build.py", "dashboard/template.html"])
        before = (read(p, "dashboard/build.py"), read(p, "dashboard/template.html"))
        put(c, "dashboard/build.py", "copy build\n")
        put(c, "dashboard/template.html", "copy template\n")
        copymode, replace = shutil.copymode, os.replace

        def edit_meanwhile(src, dst):                      # planted fault: the other chat writes after the comparison
            copymode(src, dst)
            if Path(dst).parent == p / "dashboard" and Path(src).name == "template.html":
                put(p, "dashboard/template.html", "written during the carry\n")
        shutil.copymode = edit_meanwhile
        try:
            got, _ = quiet(carry, c)
        finally:
            shutil.copymode = copymode
        ok("an edit made during a carry is not overwritten, and the file already replaced is put back",
           isinstance(got, Stop) and read(p, "dashboard/template.html") == "written during the carry\n"
           and read(p, "dashboard/build.py") == before[0] and not list(p.rglob("*.carrying")))

        put(p, "dashboard/template.html", before[1])
        put(c, "dashboard/new/deep.md", "new\n")

        def fail_last(src, dst):                           # planted fault: the last file cannot be written
            if Path(dst) == p / "dashboard" / "template.html":
                raise OSError("disk full")
            replace(src, dst)
        os.replace = fail_last
        try:
            got, _ = quiet(carry, c)
        finally:
            os.replace = replace
        ok("if a file cannot be written, the others are put back and new folders removed",
           isinstance(got, Stop) and read(p, "dashboard/build.py") == before[0] and not (p / "dashboard/new").exists()
           and not list(p.rglob("*.carrying")))

        put(p, "dashboard/new", "a file, where the copy has a folder\n")
        got, text = quiet(carry, c)
        ok("a file where a folder is needed is refused before anything is written",
           got == 1 and "REFUSED   dashboard/new/deep.md" in text and read(p, "dashboard/build.py") == before[0])

        q, d = tmp / "patients project", tmp / "work" / "patients copy"
        q.mkdir()
        out(q, "init", "-q")
        for key, val in (("user.name", "T"), ("user.email", "t@example.org")):
            out(q, "config", key, val)
        put(q, "decision-problem.md", "| Patient-level data used? | yes |\n")
        for rel in ("tools/x.py", "tools/engine-patient.py", "runs/old/patients.csv", "runs/old/ids.csv", "runs/old/a.npz",
                    "inputs/patient-records.csv"):
            put(q, rel, "patient_id,x\n1,2\n" if rel.endswith("ids.csv") else "x\n1\n")
        put(q, "runs/old/results.csv", "strategy,cost\nA,1\n")
        put(q, "runs/run-log.csv", "run,patients,draws,output_folder,status\nold,500,,runs/old,superseded\n")
        out(q, "add", "-A", "-f"); out(q, "commit", "-qm", "v1")
        put(q, "inputs/patient-records.csv", "x\n2\n")      # unsaved: would come from the saved version's bytes
        got, _ = quiet(make, q, str(d), also=["runs/old"])
        held = out(d, "ls-files").decode() if got == d else ""
        ok("a project with patient-level data: saved and --also files with patient rows are not in the copy or its history",
           got == d and not any((d / x).exists() for x in ("runs/old/patients.csv", "runs/old/ids.csv", "runs/old/a.npz",
                                                             "inputs/patient-records.csv"))
           and "patient-records" not in held and "patients.csv" not in held
           and (d / "runs/old/results.csv").exists() and (d / "tools/engine-patient.py").exists())
        quiet(take, d, ["runs/old", "inputs/patient-records.csv"])
        ok("take does not bring them in either", not (d / "runs/old/patients.csv").exists() and not (d / "inputs/patient-records.csv").exists())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"{sum(cases)} of {len(cases)} cases pass.")
    return 0 if all(cases) else 1


def main():
    if "--self-test" in sys.argv[1:]:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("make", "changes", "carry", "take", "held", "free", "state"))
    ap.add_argument("copy", nargs="?", help="the copy (for changes, carry, take)")
    ap.add_argument("--project"); ap.add_argument("--to"); ap.add_argument("--by", default=""); ap.add_argument("--note", default="")
    ap.add_argument("--also", action="append", default=[]); ap.add_argument("--leave", action="append", default=[])
    ap.add_argument("--file", action="append", default=[]); ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    in_copy = (ROOT / RECORD).exists()
    try:
        if a.command in ("changes", "carry", "take"):
            here = a.copy or (ROOT if in_copy else Path.cwd())
            if a.command == "carry":
                return carry(here, a.project, a.leave, a.by)
            if a.command == "take":
                if not a.file:
                    raise Stop("name the file: --file PATH")
                return take(here, a.file, a.project)
            copy, record, project = open_copy(here, a.project)
            print(f"Copy of {record.get('version')} made {record.get('made')}; folders: {state_words(read_state(project))}")
            show(survey(copy, record, project, [inside(copy, x) for x in a.leave]))
            return 0
        if a.copy:
            raise Stop(f"{a.command} takes no folder name; use --project or --to")
        project = Path(a.project).expanduser().resolve() if a.project else (open_copy(ROOT)[2] if in_copy else ROOT)
        if a.command == "make":
            make(project, a.to, a.also)
        elif a.command == "state":
            d = read_state(project)
            print(state_words(d))
            return EXIT[d["state"]]
        else:
            if not a.by.strip():
                raise Stop(f'say which chat: {a.command} --by "model chat"')
            say(project, a.command, a.by.strip(), a.note, a.force)
        return 0
    except Stop as e:
        print(f"PROBLEM: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
