#!/usr/bin/env python3
"""Mark a run in runs/run-log.csv as superseded or as a comparison only. Rows are never deleted.

    python tools/runs.py supersede RUN --by NEW_RUN --reason "why the run is replaced"     (--by "none yet" until there is one)
    python tools/runs.py comparison-only RUN --reason "what it was compared with"
    python tools/runs.py correct RUN COLUMN VALUE --why "what was wrong and how the right value is known"
    python tools/runs.py busy RUN --why "what else was using the computer"       the results stand; the time is not the engine's own
    python tools/runs.py list                    the runs with their status
    python tools/runs.py --self-test

A superseded run stays in the log with `superseded` in its `status` column, the run that replaces it in `superseded_by`,
and the reason, dated, in its notes; the change is entered in the activity log. tools/time_report.py leaves such runs
out. A run marked already, a replacement that is not in the log, or a missing reason is refused
(kit_common.mark_run; playbooks/6-analyse.md, "Runs come from a saved version").

`correct` is for a value that was recorded wrongly (the cores of one cluster job where a hundred jobs ran; a time in the
wrong unit): the row keeps its place, the old value goes into its notes with the date and the reason, and the change is
entered in the activity log. Never edit the run log by hand. The run's name, status, notes, date and version are not
corrected this way (kit_common.correct_run).
Uses only the Python standard library.
"""
import argparse
import csv
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="sheena-runs-test-"))
    try:
        (tmp / "tools").mkdir()
        (tmp / "runs").mkdir()
        for name in ("kit_common.py", "runs.py"):
            shutil.copy(Path(__file__).resolve().parent / name, tmp / "tools" / name)
        (tmp / "STATUS.md").write_text("# Status\n")
        (tmp / "runs" / "run-log.csv").write_text("run,date,version,notes\nold-run,2026-12-01,v3,first try\nnew-run,2026-12-02,v4,\nother,2026-12-02,v4,\n")

        def run(*args):
            return subprocess.run([sys.executable, str(tmp / "tools" / "runs.py"), *args], cwd=tmp, capture_output=True, text=True)

        def rows():
            return {r["run"]: r for r in csv.DictReader((tmp / "runs" / "run-log.csv").open())}
        tests = [("a reason is required", run("supersede", "old-run", "--by", "new-run", "--reason", " ").returncode != 0),
                 ("an unknown run is refused", run("supersede", "nope", "--by", "new-run", "--reason", "x").returncode != 0),
                 ("a replacement not in the log is refused", run("supersede", "old-run", "--by", "nope", "--reason", "x").returncode != 0),
                 ("a run cannot replace itself", run("supersede", "old-run", "--by", "old-run", "--reason", "x").returncode != 0),
                 ("nothing was changed by the refused calls", all(not r.get("status") for r in rows().values()))]
        ok = run("supersede", "old-run", "--by", "new-run", "--reason", "engine fault fixed in v4").returncode == 0
        r = rows()
        tests += [("a run is marked superseded with its replacement and the reason", ok and r["old-run"]["status"] == "superseded"
                   and r["old-run"]["superseded_by"] == "new-run" and "engine fault fixed in v4" in r["old-run"]["notes"]
                   and "first try" in r["old-run"]["notes"]),
                  ("no row is removed and the other rows are untouched", len(r) == 3 and not r["new-run"].get("status")),
                  ("a run marked already is refused", run("supersede", "old-run", "--by", "other", "--reason", "again").returncode != 0),
                  ("comparison only needs no replacement", run("comparison-only", "other", "--reason", "timing only").returncode == 0
                   and rows()["other"]["status"] == "comparison only"),
                  ("list shows the statuses", "superseded" in run("list").stdout)]
        tests.append(("a replacement may be 'none yet'", run("supersede", "new-run", "--by", "none yet", "--reason", "found wrong").returncode == 0
                      and rows()["new-run"]["superseded_by"] == "none yet"))
        with (tmp / "runs" / "run-log.csv").open("a") as f:
            f.write("fixed-run,2026-12-03,v5,\n")
        tests.append(("and is filled in later", run("supersede", "new-run", "--by", "fixed-run", "--reason", "rerun after the fix").returncode == 0
                      and rows()["new-run"]["superseded_by"] == "fixed-run"))
        (tmp / "runs" / "run-log.csv").write_text("run,date,version,notes,cores,seconds\npsa,2026-12-01,v3,cluster run,8,1700\n")
        tests += [("correct: a reason is required", run("correct", "psa", "jobs", "100", "--why", " ").returncode != 0),
                  ("correct: an unknown column is refused", run("correct", "psa", "coers", "8", "--why", "x").returncode != 0),
                  ("correct: the status is not changed this way", run("correct", "psa", "status", "superseded", "--why", "x").returncode != 0),
                  ("correct: the value it has already is refused", run("correct", "psa", "cores", "8", "--why", "x").returncode != 0)]
        ok = run("correct", "psa", "jobs", "100", "--why", "100 jobs of 8 cores ran; the log held the cores of one").returncode == 0
        r = rows()["psa"]
        tests.append(("correct: a column the older log lacked is added, the value written, and the old value and the reason kept in the notes",
                      ok and r["jobs"] == "100" and "jobs corrected on" in r["notes"] and "from empty to 100" in r["notes"] and "cluster run" in r["notes"] and r["cores"] == "8"))
        ok = run("correct", "psa", "seconds", "1740", "--why", "the time on the clock, not job seconds").returncode == 0
        r = rows()["psa"]
        tests.append(("correct: a second correction keeps the first", ok and r["seconds"] == "1740" and "from 1700 to 1740" in r["notes"] and "from empty to 100" in r["notes"]))
        for name, passed in tests:
            print(("ok       " if passed else "PROBLEM  ") + name)
        bad = sum(not p for _, p in tests)
        print(f"{len(tests) - bad} of {len(tests)} cases pass.")
        return 0 if bad == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    if "--self-test" in sys.argv[1:]:
        return self_test()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import kit_common as k
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("supersede"); s.add_argument("run"); s.add_argument("--by", required=True); s.add_argument("--reason", required=True)
    c = sp.add_parser("comparison-only"); c.add_argument("run"); c.add_argument("--reason", required=True)
    sp.add_parser("list")
    x = sp.add_parser("correct"); x.add_argument("run"); x.add_argument("column"); x.add_argument("value"); x.add_argument("--why", required=True)
    b = sp.add_parser("busy"); b.add_argument("run"); b.add_argument("--why", required=True)
    a = ap.parse_args()
    if a.cmd == "list":
        if not k.RUN_LOG.exists():
            print("No run log yet."); return 0
        for r in csv.DictReader(k.RUN_LOG.open(newline="", encoding="utf-8")):
            st = (r.get("status") or "").strip()
            print(f"{r['run']:40} {r.get('version', ''):12} {st or 'in use'}" + (f" (by {r['superseded_by']})" if r.get("superseded_by") else ""))
        return 0
    try:
        if a.cmd == "busy":
            k.busy_run(a.run, a.why)
            print(f"{a.run}: its results stand; its time is marked as measured on a busy computer and is left out of the engine's rate where a quiet run exists.")
            return 0
        if a.cmd == "correct":
            k.correct_run(a.run, a.column, a.value, a.why)
            print(f"Corrected {a.column} of {a.run} to {a.value}; the old value is in the row's notes.")
            return 0
        if a.cmd == "supersede":
            k.mark_run(a.run, "superseded", a.by, a.reason)
        else:
            k.mark_run(a.run, "comparison only", "", a.reason)
    except ValueError as err:
        print(f"Not changed: {err}")
        return 2
    print(f"{a.run}: marked {'superseded by ' + a.by if a.cmd == 'supersede' else 'comparison only'}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
