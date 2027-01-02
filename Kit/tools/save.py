#!/usr/bin/env python3
"""Save a numbered version of the project, only if exactly these files passed the full check.

    python tools/save.py --note "what changed and why"
    python tools/save.py --note "..." --publish-decided "who decided, when, in what words"
    python tools/save.py --note "..." --no-publish     save without publishing: the website keeps the last published version
    python tools/save.py --list

The full check may be `python tools/check.py --changed`, which runs only the checks an edit can affect and carries the
others over from the pass they come from; versions.csv then says "N of N passed, full: R run, C carried from DATE".

A save is a git commit with a tag (v1, v2, ...) and a line in versions.csv. To go back to a version:
git checkout vN. Files listed in .gitignore (environments, large run outputs) are not saved, with one exception: the
small result tables of the runs in use are saved with the version, where they are, so that a copy of the version can
build its dashboard and workbook again; a table with a row for each patient is never among them (tools/results.py,
which lists what was kept and what was left out in runs/kept.csv).
A save is refused while a file that held something in the last saved version is empty, the activity log is shorter than
the one saved, or a synchronised folder has left a copy beside a file in a fingerprinted folder, log/ or reports/
(kit_common.emptied_files, conflict_copies): these are in no fingerprint, so the full check's pass does not cover them.
A save is refused while the activity log (tools/log.py) does not hold the lead's prompt and what was done or decided
since the last save, so the record of the work is saved with the work. A decision by the lead (a gate signed, an
approval) is enough on its own. The page to read, log/activity-log.md, the time report,
reports/time-report.md, and the project's home page, reports/home.html (tools/home.py), are rebuilt at each save.
If the project has a publish.json, the saved version's dashboard is then published (tools/publish.py). It is held back
only by what tools/publish.py names: before the release, a gate marked for a fundamental change and not yet signed
again; after it, an engine or input changed since the release, until Gate 5 is signed again. The version is saved
either way. If the lead decides to publish anyway, --publish-decided records the decision in the lead's words (activity
log and decisions.md) with the version; the same holds for a first upload made without a review by another AI.
Uses only the Python standard library and git.
"""
import argparse
import csv
import datetime
import json
import subprocess
import sys

from kit_common import (ROOT, PUBLISH, STAMP, conflict_copies, emptied_files, fingerprint, log_by_tool, log_ready_for_save,
                        out_of_date_signatures, read_stamp, record_publish_decision, tool_hashes)

LOG = ROOT / "versions.csv"


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--note"); ap.add_argument("--list", action="store_true")
    ap.add_argument("--no-publish", action="store_true", help="save the version and leave the website as it is")
    ap.add_argument("--publish-decided", default="")
    a = ap.parse_args()
    if a.list:
        print(LOG.read_text() if LOG.exists() else "No versions saved yet.")
        return 0
    if not a.note or len(a.note.split()) < 3:        # the note is what a reader of versions.csv sees, and it cannot be changed later
        print('A save needs a note of at least three words saying what this version holds: '
              'python tools/save.py --note "what changed and why"'); return 2
    if (ROOT / "side-copy.json").exists():
        print("Not saved: this is a side copy (tools/side_copy.py). Carry the files back and save in the project."); return 2
    if git("rev-parse", "--is-inside-work-tree").returncode != 0:
        print('This folder is not under version control yet. See playbooks/0-start.md, "Set up the software".'); return 2
    stamp = read_stamp()
    if not stamp or not stamp.get("passed") or stamp.get("level") != "full":
        print("Not saved: no passing check of the longer checks is on record for these files. Run: python tools/check.py --changed "
              "(it runs what an edit can affect; --full runs everything)"); return 1
    if stamp.get("fingerprint") != fingerprint() or (stamp.get("tools") and stamp["tools"] != tool_hashes()):
        print("Not saved: the engine, inputs, checks or tools changed after the last check. Run: python tools/check.py --changed"); return 1
    # what the fingerprint cannot see: a file in reports/ or log/ that a synchronised folder emptied, or a copy it left
    lost, smaller = emptied_files()
    lost += conflict_copies()
    if lost:
        print("Not saved: " + "\n           ".join(lost)); return 1
    for n in smaller:
        print(f"NOTE  {n}")
    ready, why = log_ready_for_save()
    if not ready:
        print(f"Not saved: {why}."); return 1
    sync = ROOT / "tools" / "history_sync.py"
    shared = (ROOT / "history.json").exists() and sync.exists()
    if shared:                             # another computer may have saved since: never number a version it has used
        r = subprocess.run([sys.executable, str(sync), "check"], cwd=ROOT, capture_output=True, text=True)
        if r.stdout.strip() or r.stderr.strip():
            print((r.stdout + r.stderr).strip(), flush=True)
        if r.returncode != 0:
            print("Not saved: the shared history could not be checked (see above)."); return 1
    tags = [t for t in git("tag", "--list", "v*").stdout.split() if t[1:].isdigit()]
    listed = []
    if LOG.exists():                       # a version committed but not tagged keeps its number: never give it out twice
        with LOG.open(newline="") as f:
            listed = [r.get("version", "") for r in csv.DictReader(f)]
    version = f"v{max([int(t[1:]) for t in tags + listed if t[1:].isdigit()], default=0) + 1}"
    checks = f"{sum(r['passed'] for r in stamp['results'])} of {len(stamp['results'])} passed, full"
    carried = [str(r["carried_from"])[:10] for r in stamp["results"] if r.get("carried_from")]
    quick = sum(1 for r in stamp["results"] if r.get("quick"))
    if carried:                            # tools/check.py --changed: say how many were run and how old the oldest carried pass is
        checks += f": {len(stamp['results']) - len(carried)} run, {len(carried)} carried from {min(carried)}"
    if quick:
        checks += f"{', ' if carried else ': '}{quick} as quick versions"
    if stamp.get("released"):              # tools/check.py after a release: only its two silent checks
        checks = f"released {stamp['released']}: {sum(r['passed'] for r in stamp['results'])} of {len(stamp['results'])} passed (files and identifiers)"
    new = not LOG.exists()
    before = None if new else LOG.read_text()
    with LOG.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["version", "saved", "note", "checks"])
        w.writerow([version, datetime.datetime.now().isoformat(timespec="minutes"), a.note, checks])
    stale = out_of_date_signatures() if PUBLISH.exists() else []
    decided = a.publish_decided if len(a.publish_decided.split()) >= 3 else ""
    if stale and decided:                  # recorded before the commit, so the version holds the decision it was published under
        record_publish_decision(version, decided, stale)
    entry = log_by_tool("save", a.note, version=version, checks=checks, fingerprint=stamp["fingerprint"][:16],
                        published=PUBLISH.exists() and not a.no_publish and (not stale or bool(decided)))
    for tool in (("log.py", "build"), ("time_report.py", "build", "--quiet")):      # the pages to read, saved with the version
        subprocess.run([sys.executable, str(ROOT / "tools" / tool[0]), *tool[1:]], cwd=ROOT, capture_output=True)
    # the conversation itself, as the assistant software recorded it (tools/transcript.py): saved with the version, or kept
    # beside it with its fingerprint. A save is never refused for it: what could not be exported is said, not hidden.
    if (ROOT / "tools" / "transcript.py").exists():
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "transcript.py"), "export", "--quiet", "--version", version], cwd=ROOT, capture_output=True, text=True)
        print((r.stdout.strip() or "NOTE  the conversation record was not exported: " + (r.stderr.strip().splitlines() or ["tools/transcript.py gave no output"])[-1]), flush=True)
    # the small result tables of the runs in use, saved where they are; what is left out is listed (tools/results.py).
    # A save is never refused for it.
    if (ROOT / "tools" / "results.py").exists():
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "results.py"), "keep"], cwd=ROOT, capture_output=True, text=True)
        print((r.stdout.strip() or "NOTE  the result tables were not looked at: " + (r.stderr.strip().splitlines() or ["tools/results.py gave no output"])[-1]), flush=True)
    # the project's home page: one file that links the dashboard, the workbook, the methods and the record, and shows
    # what was signed in each form (tools/home.py). Built last, so it lists what this version holds.
    if (ROOT / "tools" / "home.py").exists():
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "home.py"), "--quiet", "--version", version], cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            print("NOTE  the project's home page was not built: " + (r.stderr.strip().splitlines() or ["tools/home.py gave no output"])[-1], flush=True)
    added = git("add", "-A")
    where = ""
    if shared:
        try:
            from history_sync import host  # the computer the version was saved on, read by tools/history_sync.py
            where = host()
        except Exception:                  # noqa: BLE001
            pass
    r = git("commit", "-m", f"{version}: {a.note}", *(["-m", f"Saved-on: {where}"] if where else [])) if added.returncode == 0 else added
    if r.returncode != 0:                  # nothing was saved: take the version back out of versions.csv and say so in the log
        if before is None:
            LOG.unlink()
        else:
            LOG.write_text(before)
        if entry:
            log_by_tool("correct", f"{version} was not saved: git could not commit", of=entry["n"])
            subprocess.run([sys.executable, str(ROOT / "tools" / "log.py"), "build"], cwd=ROOT, capture_output=True)
        print("Not saved: git could not commit. If git asks who you are, set a name and an email for this project "
              "(git config user.name ..., git config user.email ...).\n" + (r.stdout + r.stderr).strip()); return 1
    tagged = git("tag", version)
    if tagged.returncode != 0:
        print(f"Committed, but not tagged {version}: {tagged.stderr.strip()}\nNot counted as saved. Give the commit its tag once the "
              f"cause is fixed (git tag {version}), then carry on."); return 1
    split = [c for c in conflict_copies() if c.startswith("log/")]
    if split:                              # a synchronised folder can split the log while the save writes it: say so now, not at the next save
        print("NOTE  " + "\n      ".join(split), flush=True)
    stamp["saved_as"] = version          # tells tools/publish.py which version these checked files were saved as
    STAMP.write_text(json.dumps(stamp, indent=1))
    print(f"Saved {version}: {a.note}", flush=True)
    if shared:                             # the new version to the project's shared history; a save is never undone for it
        r = subprocess.run([sys.executable, str(sync), "push"], cwd=ROOT, capture_output=True, text=True)
        print((r.stdout + r.stderr).strip(), flush=True)
    if PUBLISH.exists() and a.no_publish:
        print("Saved without publishing: the website keeps the last published version. Publish when the lead wants: python tools/publish.py")
    elif PUBLISH.exists():
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "publish.py")] + (["--decided", decided] if decided else []), cwd=ROOT)
        if r.returncode != 0:
            print(f"{version} is saved, but its dashboard was not published (see above).")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
