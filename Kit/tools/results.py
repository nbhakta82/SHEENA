#!/usr/bin/env python3
"""Keep the small result tables of the runs in use inside each saved version.

    python tools/results.py             what the next save would keep and leave out, and why (changes nothing)
    python tools/results.py keep        mark the tables for the next save and write runs/kept.csv (tools/save.py does this)
    python tools/results.py --self-test

Why. The folders of runs (runs/RUN/) are left out of version control, because a run can write files of many gigabytes.
A saved version then held the engine, the inputs, the run log and the pages built from the results, and not the
tables those pages were built from: on another computer, or after the folder was lost, the dashboard and the workbook
of a version could not be built again or compared with their tables without running everything again. So at each save
the small tables of the runs in use are saved with the version, where they are: a copy of the version taken anywhere
has them in runs/RUN/, and the builds read them as they always did.

What is kept: for each run of runs/run-log.csv that stands (not superseded, not a comparison only) and whose output
folder is inside runs/, each file that is a table or a small record (.csv, .tsv, .json, .txt, .md) of no more than
LIMIT_MB megabytes, until the tables of the project together reach TOTAL_MB.

A run that adds more than MANY_FILES files is named in the line the save prints (one run of a probabilistic analysis
added 2,100 files, a summary for each draw and a record for each job): have its script write one table with a row for
each draw, and the single files into a folder that is not the run's output folder.

What is never kept: a table with one row for each simulated patient (named so, or with a column that numbers the
patients, or with as many rows as the run had patients), whatever its size; any other kind of file (Parquet, arrays,
pictures: pictures for readers belong in reports/); a file over the limit. Each file left out is listed with its
reason, and nothing about it is lost: it stays in its folder on this computer.

runs/kept.csv, written whole at each save and saved with the version, lists every file of the runs in use: kept or
not, its size, its SHA-256 fingerprint, and the reason if it was left out. A reader of a version sees there what the
version holds and what stayed behind. A file kept once and later left out (it grew, or its run was found to hold a
row for each patient) is taken out of the versions that follow; a run that is superseded keeps the tables saved with
earlier versions and gets no new ones.

Uses only the Python standard library and git.
"""
import csv
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN_LOG = ROOT / "runs" / "run-log.csv"
KEPT = ROOT / "runs" / "kept.csv"
KINDS = (".csv", ".tsv", ".json", ".txt", ".md")
LIMIT_MB = 5                 # the largest file kept
TOTAL_MB = 100               # the most kept for the project as it stands
MANY_FILES = 200             # a run that adds more files than this to a version is named: a file for each draw belongs in one table
NOT_IN_USE = ("superseded", "comparison only")
PATIENT_NAME = re.compile(r"patient|individual|person", re.I)
PATIENT_COLUMN = re.compile(r"^(patient|patient_?(id|no|number|index)|person(_?id)?|individual(_?id)?|subject(_?id)?|pid)$", re.I)
COLUMNS = ("run", "file", "kept", "bytes", "sha256", "reason")


def number(text):
    try:
        return int(float(str(text or "0").replace(",", "")))
    except ValueError:
        return 0


def per_patient(path, patients=0, draws=0):
    """Why a table is taken to hold one row for each simulated patient, or "" if it is not: its name says so, a column
    numbers the patients, or it has as many rows as the run had patients (or that number for each strategy). A table
    of the draws of a probabilistic analysis is not one: it has a column `draw` and a few rows for each draw."""
    if PATIENT_NAME.search(path.stem):
        return "its name says it holds patients"
    if path.suffix.lower() not in (".csv", ".tsv"):
        return ""
    with path.open(encoding="utf-8-sig", errors="replace", newline="") as f:
        head = next(csv.reader(f, delimiter="\t" if path.suffix.lower() == ".tsv" else ","), [])
        rows = sum(1 for line in f if line.strip())
    names = [h.strip() for h in head]
    if any(PATIENT_COLUMN.match(h) for h in names):
        return "a column numbers the patients"
    if "draw" in [h.lower() for h in names] and draws and rows % draws == 0 and rows // draws <= 50:
        return ""
    if patients >= 100 and rows >= patients and rows % patients == 0:
        return f"it has a row for each of the run's {patients:,} patients"
    return ""


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def plan(root=ROOT):
    """Every file of the runs in use, as rows of runs/kept.csv: kept or not, with the reason if not."""
    log = root / "runs" / "run-log.csv"
    if not log.exists():
        return []
    with log.open(newline="", encoding="utf-8-sig") as f:
        runs = [r for r in csv.DictReader(f) if (r.get("status") or "").strip().lower() not in NOT_IN_USE]
    rows, seen, total = [], set(), 0
    for r in runs:
        folder = (r.get("output_folder") or "").strip().rstrip("/")
        d = (root / folder).resolve() if folder else None
        if not d or not d.is_dir() or (root / "runs").resolve() not in d.parents:
            continue                                   # no folder, or one outside runs/ (reports/ is saved as it is)
        for p in sorted(x for x in d.rglob("*") if x.is_file() and x.name != ".DS_Store"):
            rel = p.relative_to(root.resolve()).as_posix()
            if rel in seen:
                continue
            seen.add(rel)
            size = p.stat().st_size
            if p.suffix.lower() not in KINDS:
                why = f"not a table ({p.suffix or 'no ending'}): it stays on the computer that made it"
            else:
                why = per_patient(p, number(r.get("patients")), number(r.get("draws")))
                why = why and f"one row for each patient ({why}): never saved with a version"
                if not why and size > LIMIT_MB * 1e6:
                    why = f"larger than {LIMIT_MB} MB"
                if not why and total + size > TOTAL_MB * 1e6:
                    why = f"the tables kept would pass {TOTAL_MB} MB together"
            if not why:
                total += size
            rows.append({"run": r.get("run", ""), "file": rel, "kept": "no" if why else "yes", "bytes": size, "sha256": "" if why else sha(p), "reason": why})     # a file left out is listed by name and size: reading it whole at every save took 60 GB in one project
    return rows


def say(rows):
    """One line for the save, or for a look."""
    kept = [r for r in rows if r["kept"] == "yes"]
    out = [r for r in rows if r["kept"] == "no"]
    if not rows:
        return "Result tables: no run in use has files in runs/ yet."
    size = sum(r["bytes"] for r in kept)
    text = (f"Result tables kept with the version: {len(kept)} file{'s' if len(kept) != 1 else ''} of {len({r['run'] for r in kept})} "
            f"run{'s' if len({r['run'] for r in kept}) != 1 else ''} ({size / 1e6:.1f} MB)" if kept else "Result tables kept with the version: none")
    if out:
        patients = sum("each patient" in r["reason"] for r in out)
        large = sum("larger than" in r["reason"] or "would pass" in r["reason"] for r in out)
        other = len(out) - patients - large
        parts = [f"{patients} with a row for each patient" if patients else "", f"{large} too large" if large else "", f"{other} not tables" if other else ""]
        text += f"; left out: {len(out)} ({', '.join(x for x in parts if x)})"
    many = sorted(((sum(r["run"] == run for r in kept), run) for run in {r["run"] for r in kept}), reverse=True)
    if many and many[0][0] > MANY_FILES:               # a file for every draw or every job: thousands of small files in each version
        n, run = many[0]
        text += (f". Run {run} alone adds {n:,} files: a run that writes a file for each draw or each job should also write one table "
                 "with a row for each (and keep the single files out of the folder that is saved), so that a version holds a few tables, not thousands of files")
    return text + ". The list: runs/kept.csv"


def keep(root=ROOT):
    """Write runs/kept.csv and tell git which tables go into the next version. Returns the rows. Never stops a save:
    a project without git, or without runs, is left as it is."""
    rows = plan(root)
    if not rows and not (root / "runs" / "kept.csv").exists():
        return rows
    (root / "runs").mkdir(exist_ok=True)
    with (root / "runs" / "kept.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)

    def git(*args):
        return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if git("rev-parse", "--is-inside-work-tree").returncode != 0:
        return rows
    yes = [r["file"] for r in rows if r["kept"] == "yes"]
    no = {r["file"] for r in rows if r["kept"] == "no"}
    for i in range(0, len(yes), 200):                  # the folders of runs are ignored: these files are added by name
        git("add", "-f", "--", *yes[i:i + 200])
    was = [x for x in git("ls-files", "--", "runs").stdout.splitlines() if x in no]
    for i in range(0, len(was), 200):                  # kept once, left out now: out of the versions that follow, and still on this computer
        git("rm", "--cached", "-q", "--", *was[i:i + 200])
    return rows


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="sheena-results-test-"))
    cases = []

    def ok(what, passed):
        cases.append(bool(passed))
        print(("ok       " if passed else "PROBLEM  ") + what)

    def git(*args, cwd=None):
        return subprocess.run(["git", *args], cwd=cwd or tmp, capture_output=True, text=True)

    def tracked(cwd=None):
        return set(git("ls-files", cwd=cwd).stdout.splitlines())
    try:
        (tmp / "runs").mkdir()
        (tmp / ".gitignore").write_text("runs/*/\n!runs/run-log.csv\n")
        log = ["run,patients,draws,output_folder,status", "base-v1,500,,runs/base-v1,", "psa-v1,500,500,runs/psa-v1,", "old-v1,500,,runs/old-v1,superseded",
               "cmp-v1,500,,runs/cmp-v1,comparison only", "rep-v1,,,reports/tables,", "gone-v1,500,,runs/gone-v1,"]
        (tmp / "runs" / "run-log.csv").write_text("\n".join(log) + "\n")
        for d in ("runs/base-v1/parts", "runs/psa-v1", "runs/old-v1", "runs/cmp-v1", "reports/tables"):
            (tmp / d).mkdir(parents=True)
        (tmp / "runs/base-v1/results.csv").write_text("strategy,cost,qalys\nA,100,1.5\nB,150,1.7\n")
        (tmp / "runs/base-v1/parts/trace-A.csv").write_text("cycle,Well,Dead\n0,1,0\n1,0.9,0.1\n")
        (tmp / "runs/base-v1/summary.json").write_text('{"n": 500}')
        (tmp / "runs/base-v1/all-patients.csv").write_text("x,cost\n1,2\n")
        (tmp / "runs/base-v1/outcomes.csv").write_text("strategy,cost\n" + "A,1\n" * 500 + "B,2\n" * 500)
        (tmp / "runs/base-v1/ids.csv").write_text("patient_id,cost\n1,2\n3,4\n")
        (tmp / "runs/base-v1/streams.parquet").write_bytes(b"PAR1" + b"\0" * 100)
        (tmp / "runs/base-v1/big.csv").write_text("draw,x\n" + "1,2\n" * 1_500_001)
        (tmp / "runs/psa-v1/draws.csv").write_text("draw,strategy,cost\n" + "".join(f"{i},A,1\n{i},B,2\n" for i in range(1, 501)))
        (tmp / "runs/old-v1/results.csv").write_text("strategy,cost\nA,1\n")
        (tmp / "runs/cmp-v1/results.csv").write_text("strategy,cost\nA,1\n")
        (tmp / "reports/tables/results.csv").write_text("strategy,cost\nA,1\n")
        rows = {r["file"]: r for r in plan(tmp)}
        ok("the summary tables of a run in use are kept, in its folder and in folders inside it",
           all(rows[f]["kept"] == "yes" for f in ("runs/base-v1/results.csv", "runs/base-v1/parts/trace-A.csv", "runs/base-v1/summary.json")))
        ok("a table of patients is never kept: one named so, one with a column that numbers the patients, one with a row for each patient of each strategy",
           all(rows[f]["kept"] == "no" and "never saved" in rows[f]["reason"] for f in ("runs/base-v1/all-patients.csv", "runs/base-v1/ids.csv", "runs/base-v1/outcomes.csv")))
        ok("the draws of a probabilistic analysis are kept, though there are as many of them as patients", rows["runs/psa-v1/draws.csv"]["kept"] == "yes")
        ok("a file that is not a table, and a table over the limit, are left out, each with its reason",
           "not a table" in rows["runs/base-v1/streams.parquet"]["reason"] and "larger than" in rows["runs/base-v1/big.csv"]["reason"])
        ok("a run that is superseded, a comparison only, a run that wrote outside runs/, and a run whose folder is gone give no rows",
           not any(f.startswith(("runs/old-v1", "runs/cmp-v1", "reports/", "runs/gone-v1")) for f in rows))
        ok("each row has the file's size and fingerprint", rows["runs/base-v1/summary.json"]["bytes"] == 10
           and rows["runs/base-v1/summary.json"]["sha256"] == hashlib.sha256(b'{"n": 500}').hexdigest())
        ok("a file that is left out is listed by name and size, and is not read to take its fingerprint (60 GB at every save in one project)",
           rows["runs/base-v1/big.csv"]["sha256"] == "" and rows["runs/base-v1/big.csv"]["bytes"] > 1_000_000 and rows["runs/base-v1/results.csv"]["sha256"] != "")
        ok("a look says how many are kept and why the others are not", "kept with the version: 4 files of 2 runs" in say(list(rows.values()))
           and "left out: 5 (3 with a row for each patient, 1 too large, 1 not tables)" in say(list(rows.values())))
        ok("without git the list is still written", len(keep(tmp)) == 9 and (tmp / "runs/kept.csv").exists())
        if not shutil.which("git"):
            print("skipped  the cases that save a version (git is not installed)")
        else:
            git("init", "-q"); git("config", "user.name", "T"); git("config", "user.email", "t@example.org")
            keep(tmp); git("add", "-A"); git("commit", "-qm", "v1"); git("tag", "v1")
            ok("a save holds the tables kept, the list, and nothing that was left out",
               tracked() == {".gitignore", "runs/run-log.csv", "runs/kept.csv", "reports/tables/results.csv", "runs/base-v1/results.csv",
                             "runs/base-v1/parts/trace-A.csv", "runs/base-v1/summary.json", "runs/psa-v1/draws.csv"})
            copy = Path(tempfile.mkdtemp(prefix="sheena-results-copy-"))
            git("clone", "-q", str(tmp), str(copy), cwd=tmp.parent)
            with (copy / "runs/kept.csv").open(newline="") as f:
                listed = list(csv.DictReader(f))
            ok("a copy of the version taken elsewhere has every table the list says was kept, with the fingerprint listed, and none of the others",
               all((copy / r["file"]).exists() and sha(copy / r["file"]) == r["sha256"] for r in listed if r["kept"] == "yes")
               and not any((copy / r["file"]).exists() for r in listed if r["kept"] == "no") and sum(r["kept"] == "yes" for r in listed) == 4)
            shutil.rmtree(copy, ignore_errors=True)
            (tmp / "runs/base-v1/results.csv").write_text("strategy,cost,qalys\nA,101,1.5\nB,150,1.7\n")
            (tmp / "runs/base-v1/summary.json").write_text("x" * 6_000_000)
            (tmp / "runs/run-log.csv").write_text("\n".join(log).replace("psa-v1,500,500,runs/psa-v1,", "psa-v1,500,500,runs/psa-v1,superseded") + "\n")
            (tmp / "runs/psa-v1/draws.csv").write_text("draw,strategy,cost\n1,A,1\n")
            keep(tmp); git("add", "-A"); git("commit", "-qm", "v2")
            ok("at the next save a table that changed is saved as it now is, and one that grew past the limit is taken out and stays on the computer",
               "A,101" in git("show", "HEAD:runs/base-v1/results.csv").stdout and "runs/base-v1/summary.json" not in tracked() and (tmp / "runs/base-v1/summary.json").exists())
            ok("the tables of a run superseded since are still in the version, as they were kept, and are not in the list",
               "runs/psa-v1/draws.csv" in tracked() and "psa-v1" not in (tmp / "runs/kept.csv").read_text())
            ok("the earlier version still holds what it was saved with", "A,100" in git("show", "v1:runs/base-v1/results.csv").stdout
               and '{"n": 500}' in git("show", "v1:runs/base-v1/summary.json").stdout)
        empty = Path(tempfile.mkdtemp(prefix="sheena-results-none-"))
        ok("a project with no runs writes no list and says so", keep(empty) == [] and not (empty / "runs").exists() and "no run in use" in say([]))
        shutil.rmtree(empty, ignore_errors=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    rows_many = [{"run": "psa", "file": f"runs/psa/draw-{i}.csv", "kept": "yes", "bytes": 10, "sha256": "", "reason": ""} for i in range(MANY_FILES + 1)] \
        + [{"run": "base", "file": "runs/base/results.csv", "kept": "yes", "bytes": 10, "sha256": "", "reason": ""}]
    ok("a run that adds hundreds of files to a version is named, with what to do; a run with a few is not",
       f"Run psa alone adds {MANY_FILES + 1:,} files" in say(rows_many) and "alone adds" not in say(rows_many[-3:]))
    print(f"{sum(cases)} of {len(cases)} cases pass.")
    return 0 if all(cases) else 1


def main():
    args = sys.argv[1:]
    if "--self-test" in args:
        return self_test()
    if args and args[0] == "keep":
        print(say(keep()))
        return 0
    if args:
        print(__doc__)
        return 2
    rows = plan()
    for r in rows:
        print(f"{'keep      ' if r['kept'] == 'yes' else 'leave out '} {r['file']}  ({r['bytes'] / 1e6:.2f} MB)" + (f"  {r['reason']}" if r["reason"] else ""))
    print(say(rows).replace("kept with the version", "the next save would keep").replace(". The list: runs/kept.csv", "."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
