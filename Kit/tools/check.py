#!/usr/bin/env python3
"""Run the project's checks and remember which files passed.

    python tools/check.py            the fast checks (checks/fast/*.py)
    python tools/check.py --full     the fast and every full check, at full size; before Gate 4 is first signed and before Gate 5
    python tools/check.py --changed  the fast checks, and only the full checks that an edit since the last pass can affect; before a save
    python tools/check.py --gate     as --changed, but at full size; before a gate is signed again
    python tools/check.py --reads    what each full check is taken to read (checks/reads.json), and what --changed would run

Once Gate 5 is signed as a release, and while engine/ and inputs/ are as released, every mode but --full runs only two
silent checks: no file emptied or copied by a synchronised folder, and no field in the dashboard page that identifies a
person (kit_common.release_lock). Every save then publishes, and no gate or form is signed again.

--changed is what a save needs: it runs what an edit can affect and carries the rest. One fingerprint
covers the engine, the inputs, the checks, the reference results, the dashboard source and the methods source, so
otherwise every edit would send every long check round again. Each full check may declare, in checks/reads.json,
the tracked folders it reads:
    {"_side_by_side": 3,
     "checks/full/21_replay.py": ["engine", "inputs", "reference"],
     "checks/full/22_null_test.py": {"folders": ["engine", "inputs"], "quick": true}}
A check that is not listed counts as reading everything (the dashboard check does). Every passing full-level check
keeps the SHA-256 of each tracked file. --changed compares the files with that record and runs a full check if its own
file, its own entry in checks/reads.json or a file the checks share (anything in checks/ that is not itself a check)
changed, or a file changed in a folder it reads. For a declared check, a change in an inputs table to who confirmed a
value and when, or to its notes (set_by, set_on, notes, evidence_review, and status from proposed to confirmed), is not
a change: the model reads the values, and signing a gate should not send every check round again. The others are
carried over, each with the date of the pass it comes from, and the record says which were run and which carried;
tools/save.py accepts it and writes both numbers into versions.csv. A check carried on a wrong declaration is a check
not run: declare a folder whenever in doubt, and run --full before Gate 4 is first signed, before Gate 5 and before a
release. A dashboard check is also run again when the built page changed. The record keeps the fingerprint of the files
as the run began, so a change made while the checks ran must be checked again.

A check marked "quick" takes --quick (the same tests on a smaller sample). --changed passes it; --full and --gate do not,
and --gate runs again a check whose last pass was a quick one. "_side_by_side" in checks/reads.json lets that many
declared full checks run at once, longest first; each must write only its own files. Checks not declared run one at a time.

The full check runs the fast checks first and stops there if one fails, so that a long run is not spent on files that
already fail: a page built from result files and not rebuilt fails its fast check at once, and the full checks would
then be run again anyway. Rebuild such pages first (the project's builders), then run the full check.

Each check is a Python script that exits with code 0 when it passes and prints what it found.
The result is written to checks/last-check.json with a fingerprint of the engine, the inputs, the checks, the reference
results, the dashboard source and the methods source (kit_common.TRACKED), so tools/save.py can tell whether the files it
is about to save are the files that passed. Each run is also entered in the project's activity log (tools/log.py).

The full check also reads reports/null-tests.csv, the table of the null tests chosen for the model (playbooks/5-verify.md,
"Which null tests apply"). It fails if a decision there has nobody's name on it, if a null test was judged not to apply
without a reason, if a null test between two runs of the same engine has a tolerance other than "identical", or if a
check named there does not exist. It also fails if the signed release (reports/release.md) names an analysis
that has no run in use in runs/run-log.csv, a product whose file has not been made, or anything both as released and
as not done; while its Release row says no, nothing is checked as released. And it reads
reports/findings-register.csv: a status not in the list, a decision with nobody's name, or an open finding with no
owner fails it; a finding decided and not yet built is a note. Where the project has a legacy/ folder it checks every
file-and-line reference to the legacy code in the tables and reports (tools/legacy_files.py refs). After the checks have run it writes each null test's result into the table's `result` column from what its check
printed ("passes", "does not pass (finding N)"), so the result is read from the run and not typed.
It prints a note, and fails nothing, while no null test has been proposed, while a
proposal waits for the lead, or while a null test that applies has no check yet; and while a document signed in a form
(tools/form.py) has been edited since the lead signed it; while a dashboard has been built and has no independent
review on record (playbooks/review-dashboard.md); and while a signed gate is marked "needs review" because an
earlier gate was signed again with a change.

Every check, fast or full, also compares the size of each file with the last saved version (kit_common.emptied_files):
a file that held something and is now empty fails it, as does an activity log shorter than the one saved; a file under
a quarter of its saved size is a note. A synchronised folder can empty a file with no error, and most of a project's
files (reports/, log/) are in no folder the fingerprint covers. The full check fails too on a copy such a folder left
beside a file, in the fingerprinted folders and in log/ and reports/ ("activity 2.jsonl").

    python tools/check.py --self-test    shows that the reading of that table can fail

Uses only the Python standard library.
"""
import csv
import datetime
import hashlib
import json
import os
import subprocess
import sys
import time

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from kit_common import (ROOT, STAMP, PUBLISH, Running, busy_lines, check_reads, checks_to_run, dashboard_review_notes, file_hashes, practice_project, fingerprint, log_by_tool, null_test_notes, null_test_results, page_path, read_stamp, release_problems,
                        findings_notes, signed_document_notes, needs_review_notes, form_news, conflict_copies, decision_table_problems, ai_report_problems, emptied_files, starter_notes, structure_picture_notes, status_page_notes, tool_hashes, unconfirmed_decisions,
                        reads_entry, side_by_side, release_lock, page_identifiers, out_of_date_signatures, gate5_record)


def page_state():
    """One SHA-256 of what a dashboard check looks at: the built page, the run log, the record of results with the files
    and reports it names, and the validation reports."""
    files = [page_path(), ROOT / "runs/run-log.csv", ROOT / "reports/results-of-record.csv", *sorted((ROOT / "reports").glob("validation*.md"))]
    record = ROOT / "reports/results-of-record.csv"
    if record.exists():
        with record.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                for name in ((r.get("record") or "").strip(), (r.get("report") or "").strip()):
                    p = ROOT / name
                    if name and p.is_file():
                        files.append(p)
                    elif name and p.is_dir():
                        files += sorted(x for x in p.rglob("*.csv") if x.is_file())
    h = hashlib.sha256()
    for p in files:
        h.update(str(p).encode())
        h.update(p.read_bytes() if p.is_file() else b"-")
    return h.hexdigest()


def released_check(lock, prev):
    """The model is released and its engine and inputs are as released: only two silent checks, of files a synchronised
    folder emptied or copied, and of fields in the page that would identify a person (kit_common.release_lock)."""
    lost, smaller = emptied_files()
    lost += conflict_copies()
    page = page_path()
    found = page_identifiers(page)
    for p in lost:
        print(f"FAIL  {p}")
    if found:
        print(f"FAIL  {page.relative_to(ROOT)} holds a field that identifies a person ({', '.join(found)}): take it out")
    for n in smaller:
        print(f"NOTE  {n}")
    rec5 = gate5_record()[1]
    unmade = bool(rec5) and "model_sha" in rec5["signed"] and not rec5["signed"].get("made")
    if unmade:
        print("FAIL  Gate 5 is signed and the release is not made: python tools/release.py")
    results = [{"check": "no file emptied or copied by a synchronised folder", "passed": not lost, "seconds": 0.0},
               {"check": "no field in the page identifies a person", "passed": not found, "seconds": 0.0}]
    if unmade:
        results.append({"check": "the release is made (tools/release.py)", "passed": False, "seconds": 0.0})
    passed = not lost and not found and not unmade
    STAMP.parent.mkdir(exist_ok=True)
    STAMP.write_text(json.dumps({"when": datetime.datetime.now().isoformat(timespec="seconds"), "level": "full", "passed": passed,
                                 "fingerprint": fingerprint(), "page_sha256": hashlib.sha256(page.read_bytes()).hexdigest() if page.is_file() else None,
                                 "tools": tool_hashes(), "results": results, "baseline": prev.get("baseline"), "released": lock["version"]}, indent=1))
    log_by_tool("check", level="full", passed=passed, n_passed=sum(x["passed"] for x in results), n_checks=len(results),
                failed=[x["check"] for x in results if not x["passed"]], fingerprint=fingerprint()[:16])
    print(f"\n{'Released' if passed else 'Released, and a problem above'}: {lock['version']}. The engine and inputs are as released, "
          "so no model or page check runs and no gate or form is signed again. python tools/check.py --full runs every check anyway.")
    return 0 if passed else 1


def main():
    if "-h" in sys.argv[1:] or "--help" in sys.argv[1:]:
        print(__doc__)
        return 0
    args = sys.argv[1:]
    lock = None if "--full" in args else release_lock()
    if lock is not None and not lock["changed"]:
        if "--reads" in args:
            print(f"Released ({lock['version']}) and the engine and inputs are as released: no check would run but the two silent ones.")
            return 0
        return released_check(lock, read_stamp() or {})
    if lock is not None:
        print(f"NOTE  the engine or inputs changed since the release {lock['version']} ({', '.join(lock['changed'][:5])}"
              f"{' ...' if len(lock['changed']) > 5 else ''}): check what changed, then sign Gate 5 again (python tools/form.py list)")
    changed_mode = "--changed" in args or "--reads" in args or "--gate" in args
    full = "--full" in args or changed_mode
    full_size = "--full" in args or "--gate" in args
    folders = ["fast", "full"] if full else ["fast"]
    scripts = [p for f in folders for p in sorted((ROOT / "checks" / f).glob("*.py"))]
    if not scripts:
        print("There are no checks yet (checks/fast/ and checks/full/ are empty). Nothing was run.")
        return 0
    prev = read_stamp() or {}
    baseline = prev.get("baseline")
    carried = {}
    full_names = [p.relative_to(ROOT).as_posix() for p in scripts if p.parent.name == "full"]
    reads, problems = check_reads(full_names) if full else ({}, [])
    if problems and not changed_mode:                  # a full run does not depend on the file: say so and go on
        for x in problems:
            print(f"NOTE  {x}")
        reads = {}
    if changed_mode:
        for x in problems:
            print(f"PROBLEM  {x}")
        if problems:
            print("Nothing is carried while checks/reads.json has a problem. Correct it, or run: python tools/check.py --full")
            return 1
        to_run, carried, changed = checks_to_run(full_names, baseline, file_hashes(), reads, tool_hashes(),
                                                 now_material=file_hashes(material=True), full_size=full_size)
        if not baseline:
            print("No full pass is on record on this computer, so every check is run.")
        elif changed:
            print(f"Changed since the full pass of {baseline['when']}: {', '.join(changed[:6])}" + (f" and {len(changed) - 6} more" if len(changed) > 6 else ""))
        else:
            print(f"Nothing has changed since the full pass of {baseline['when']}.")
        if baseline and "--reads" not in args:
            for s_, why in to_run.items():             # why each full check runs again, so that a long one is not a surprise
                print(f"RUNS  {s_}: {why}")
        if "--reads" in args:
            for s in full_names:
                ex = sorted(getattr(reads[s], "except_files", ())) if reads[s] is not None else []
                print(f"  {s}: reads {', '.join(sorted(reads[s])) if reads[s] is not None else 'everything (not listed in checks/reads.json)'}"
                      + (f" except {', '.join(ex)}" if ex else "") + (" (has a quick version)" if getattr(reads[s], "quick", False) else "") + "; "
                      + (f"would run: {to_run[s]}" if s in to_run else f"would be carried from {carried[s]}"))
            unlisted = [s for s in full_names if reads[s] is None]
            if unlisted:
                print(f"NOTE  {len(unlisted)} of {len(full_names)} full checks declare nothing, so any change to a tracked file runs them again: "
                      + ", ".join(unlisted))
            return 0
    results, printed = [], {}
    for line in form_news():                           # a form the lead finished or signed that the assistant has not read
        print(f"NOTE  {line}")
    if full:                                           # what else is using the computer: the long checks will take longer
        for line in busy_lines():
            print(f"NOTE  {line}. The long checks will take longer.")
    mark = Running("the full check") if full else None      # tells other projects' sessions on this computer that it is running
    if mark:
        mark.__enter__()
    page = page_path()
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None      # noqa: E731
    if (baseline or {}).get("page") != page_state():      # a changed page or result is never passed on an earlier check of it
        carried = {s: w for s, w in carried.items() if "dashboard" not in Path(s).name}
    started = (fingerprint(), file_hashes(), tool_hashes(), sha(page), file_hashes(material=True)) if full else None      # what the checks are run on
    quick_before = set((baseline or {}).get("quick", []))

    def run_check(p, env=None):
        rel = p.relative_to(ROOT).as_posix()
        quick = changed_mode and not full_size and getattr(reads.get(rel), "quick", False)
        t0 = time.time()
        r = subprocess.run([sys.executable, str(p)] + (["--quick"] if quick else []), cwd=ROOT, capture_output=True, text=True, env=env)
        return p, rel, r, quick, round(time.time() - t0, 1)

    def took(p, rel, r, quick, seconds):
        ok = r.returncode == 0
        printed[rel] = r.stdout
        results.append(dict({"check": str(p.relative_to(ROOT)), "passed": ok, "seconds": seconds}, **({"quick": True} if quick else {})))
        print(f"{'PASS' if ok else 'FAIL'}  {p.relative_to(ROOT)}  ({seconds} s{', quick version' if quick else ''})", flush=True)
        if not ok:
            said = (r.stdout + r.stderr).strip().splitlines()
            print("      " + "\n      ".join(said[-15:]))
            if len(said) > 15:                         # the cause is often above the last lines (the top of an error)
                print(f"      (the last 15 of {len(said)} lines; for all of it: python {rel})")

    later = []
    for p in scripts:
        rel = p.relative_to(ROOT).as_posix()
        fast_ok = all(x["passed"] for x in results if "/fast/" in x["check"].replace("\\", "/") or not x["check"].startswith("checks"))
        if rel in carried and fast_ok:
            results.append(dict({"check": str(p.relative_to(ROOT)), "passed": True, "seconds": 0.0, "carried_from": carried[rel]},
                                **({"quick": True} if rel in quick_before else {})))
            print(f"CARRIED  {p.relative_to(ROOT)}  (passed {carried[rel]}; nothing it reads has changed)")
            continue
        if full and p.parent.name == "full":
            if not fast_ok:                            # a full check that failed does not stop the full checks after it
                n_full = sum(1 for q in scripts if q.parent.name == "full")
                print(f"STOP  a fast check failed, so {'the full check was' if n_full == 1 else f'the {n_full} full checks were'} not run. Fix it first; if it is a page built "
                      "from result files, rebuild the page (the project's builder), then run the full check again.")
                results.append({"check": "checks/full (not run: a fast check failed)", "passed": False, "seconds": 0.0})
                later = []
                break
            later.append(p)
            continue
        took(*run_check(p))
    # full checks that declare what they read may run side by side (longest first, from the last run's times); the
    # others, which read everything, run one at a time after them
    jobs = side_by_side()
    together = [p for p in later if jobs > 1 and reads.get(p.relative_to(ROOT).as_posix()) is not None]
    if len(together) > 1:
        seconds = {Path(x["check"]).as_posix(): x.get("seconds", 0) for x in prev.get("results", [])}
        together.sort(key=lambda p: -seconds.get(p.relative_to(ROOT).as_posix(), 0))
        threads = str(max(1, (os.cpu_count() or 2) // jobs))
        env = dict(os.environ, **{v: os.environ.get(v, threads) for v in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS")})
        print(f"Running {len(together)} checks side by side, up to {jobs} at a time ({threads} threads each).", flush=True)
        with ThreadPoolExecutor(jobs) as pool:
            for done in as_completed([pool.submit(run_check, p, env) for p in together]):
                took(*done.result())
    else:
        together = []
    for p in later:
        if p not in together:
            took(*run_check(p))
    order = [p.relative_to(ROOT).as_posix() for p in scripts]
    results.sort(key=lambda x: order.index(Path(x["check"]).as_posix()) if Path(x["check"]).as_posix() in order else len(order))
    lost, smaller = emptied_files()                    # every check, fast or full: a file a synchronised folder emptied is found at the next step
    for p in lost:
        results.append({"check": "files emptied since the last saved version", "passed": False, "seconds": 0.0})
        print(f"FAIL  {p}")
    for n in smaller:
        print(f"NOTE  {n}")
    for n in status_page_notes():
        print(f"NOTE  {n}")
    if full:
        for p in release_problems():
            results.append({"check": "reports/release.md", "passed": False, "seconds": 0.0})
            print(f"FAIL  reports/release.md: {p}")
        for p in ai_report_problems():               # a signed release has its report on how AI was used, built from the release as signed
            results.append({"check": "reports/ai-use-report.md", "passed": False, "seconds": 0.0})
            print(f"FAIL  {p}")
        fp, fn = findings_notes()
        for n in fn:
            print(f"NOTE  {n}")
        for p in fp:
            results.append({"check": "reports/findings-register.csv", "passed": False, "seconds": 0.0})
            print(f"FAIL  reports/findings-register.csv: {p}")
        for p in conflict_copies():                  # "build 2.py" beside "build.py": the next run may use the older one
            results.append({"check": "copies left by a synchronised folder", "passed": False, "seconds": 0.0})
            print(f"FAIL  {p}")
        for p in decision_table_problems():
            results.append({"check": "decisions.md", "passed": False, "seconds": 0.0})
            print(f"FAIL  {p}")
        if (ROOT / "legacy").is_dir():               # references to lines of the legacy code must point to what they say
            from legacy_files import reference_problems
            ref_problems, n_refs, n_quotes = reference_problems(ROOT)
            for p in ref_problems:
                results.append({"check": "references to the legacy code", "passed": False, "seconds": 0.0})
                print(f"FAIL  reference to the legacy code: {p}")
            if not ref_problems:                     # said, so that a reader of the check sees it ran and on how much
                print(f"PASS  references to the legacy files: {n_refs} reference{'s' if n_refs != 1 else ''} to a file and line"
                      + (f", {n_quotes} with the words quoted," if n_quotes else "") + " point to what they say"
                      if n_refs else "NOTE  references to the legacy files: none found in the tables and reports, so none was checked "
                                     "(tools/legacy_files.py refs)")
        stale = signed_document_notes() + needs_review_notes()
        if practice_project():
            print("NOTE  a practice project (decision-problem.md, \"Kind of project\"): no search of the literature is made, and everything it makes "
                  "says \"Practice model, not for use\"")
        waiting = unconfirmed_decisions()
        if waiting:                                  # a choice of the assistant's stands until the lead confirms it (AGENTS.md)
            print(f"NOTE  decisions.md: {len(waiting)} decision{'s' if len(waiting) != 1 else ''} still to be confirmed by the lead (line "
                  + ", ".join(str(n) for n, _ in waiting[:8]) + ("..." if len(waiting) > 8 else "") + "). When the lead confirms one, add "
                  "\"Confirmed by the lead (DATE): their words\" to its row")
        for n in stale + dashboard_review_notes() + starter_notes() + structure_picture_notes():      # a dashboard check kept from an older starter lacks the newer tests
            print(f"NOTE  {n}")
        if out_of_date_signatures() and PUBLISH.exists():
            print("NOTE  a save will keep the version but will not publish its dashboard: " + "; ".join(out_of_date_signatures()))
        for c in null_test_results(printed):         # the result column is read from the checks' output, never typed
            print(f"NOTE  reports/null-tests.csv: result written from its check: {c}")
        problems, notes = null_test_notes()
        for n in notes:
            print(f"NOTE  {n}")
        for p in problems:
            results.append({"check": "reports/null-tests.csv", "passed": False, "seconds": 0.0})
            print(f"FAIL  reports/null-tests.csv: {p}")
    if mark:
        mark.__exit__()
    passed = all(x["passed"] for x in results)
    STAMP.parent.mkdir(exist_ok=True)
    checked = started[0] if started else fingerprint()
    page_checked = started[3] if started else sha(page)
    if full and (checked != fingerprint() or page_checked != sha(page) or started[2] != tool_hashes()):
        print("NOTE  files or the page changed while the checks ran; they must be checked again: python tools/check.py --changed")
    keep_full = (not full and passed and prev.get("level") == "full" and prev.get("passed")
                 and prev.get("fingerprint") == checked)
    when = datetime.datetime.now().isoformat(timespec="seconds")
    n_carried = sum(1 for x in results if x.get("carried_from"))
    # The page's SHA-256 lets tools/publish.py publish only the exact page this check saw.
    if keep_full:     # a passing fast check on the same files leaves the full check's record, so a save still goes through
        prev["fast_after"] = when
        STAMP.write_text(json.dumps(prev, indent=1))
    else:
        if full and passed:    # the record --changed compares with: each tracked file, and when each full check last passed
            baseline = {"when": when, "files": started[1], "tools": started[2], "page": page_state(),
                        "material": started[4], "reads": {s: reads_entry(reads.get(s)) for s in full_names},
                        "quick": [Path(x["check"]).as_posix() for x in results if x.get("quick")],
                        "checks": {Path(x["check"]).as_posix(): x.get("carried_from") or when for x in results
                                   if Path(x["check"]).as_posix().startswith("checks/full/")}}
        STAMP.write_text(json.dumps({"when": when, "level": "full" if full else "fast",
                                     "passed": passed, "fingerprint": checked,
                                     "page_sha256": page_checked, "tools": started[2] if started else None,
                                     "results": results, "baseline": baseline}, indent=1))     # a fast or failed check keeps the last pass's record
    n_ok = sum(x["passed"] for x in results)
    log_by_tool("check", level="full" if full else "fast", passed=passed, n_passed=n_ok, n_checks=len(results),
                failed=[x["check"] for x in results if not x["passed"]], fingerprint=fingerprint()[:16],
                carried=n_carried if changed_mode else None)
    how = "full" if full else "fast"
    n_quick = sum(1 for x in results if x.get("quick"))
    if n_carried or n_quick:
        how = "full" + (f": {len(results) - n_carried} run" if n_carried else "") \
              + (f", {n_carried} carried from {oldest_pass(results)}" if n_carried else "") \
              + (f"{', ' if n_carried else ': '}{n_quick} as quick versions" if n_quick else "")
    print(f"\n{n_ok} of {len(results)} checks passed ({how}).")
    return 0 if passed else 1


def oldest_pass(results):
    """The date of the oldest pass among the checks that were carried over."""
    return min(str(x["carried_from"])[:10] for x in results if x.get("carried_from"))


def self_test():
    """The table of null tests is read as the pages say: what fails the check, what is only a note."""
    import shutil
    import tempfile
    from pathlib import Path
    head = "id,null,kind,compared_with,tolerance,recommendation,recommendation_reason,applies,decided_by,decided_on,check,result,finding,note"
    tmp = Path(tempfile.mkdtemp(prefix="sheena-check-test-"))
    try:
        (tmp / "reports").mkdir(); (tmp / "engine").mkdir(); (tmp / "checks" / "full").mkdir(parents=True)
        (tmp / "checks" / "full" / "20_null_test.py").write_text("")
        table = tmp / "reports" / "null-tests.csv"

        def read(*rows):
            table.write_text("\n".join((head,) + rows) + "\n")
            return null_test_notes(table, tmp)
        tests = []
        tests.append(("a project without the table gets no problem and no note", null_test_notes(tmp / "none.csv", tmp) == ([], [])))
        p, n = read()
        tests.append(("an empty table and no engine yet: nothing said", (p, n) == ([], [])))
        (tmp / "engine" / "model.py").write_text("")
        p, n = read()
        tests.append(("an empty table once there is an engine: a note, not a failure", not p and len(n) == 1 and "no null test has been proposed" in n[0]))
        p, n = read("N1,treatment never given,same engine,the strategy without it,identical,apply,same engine both sides,,,,,,,")
        tests.append(("a proposal the lead has not decided: a note", not p and len(n) == 1 and "waits for the lead" in n[0]))
        p, n = read("N1,treatment never given,same engine,the strategy without it,identical,apply,x,yes,,,,,,")
        tests.append(("marked as applying with nobody's name: fails", len(p) == 1 and "decided_by" in p[0]))
        p, n = read("N1,treatment never given,same engine,the strategy without it,identical,apply,x,yes,assistant (to be confirmed),2026-01-01,,,,")
        tests.append(("the assistant's own choice: a note that it waits for the lead", not p and any("confirmation" in x for x in n)))
        p, n = read("N1,treatment never given,same engine,the strategy without it,identical,apply,x,yes,lead,2026-01-01,,,,")
        tests.append(("decided to apply, no check yet: a note", not p and n == ["null test N1 applies and has no check yet"]))
        p, n = read("N1,treatment never given,same engine,the strategy without it,identical,apply,x,yes,lead,2026-01-01,checks/full/21_missing.py,,,")
        tests.append(("a check that is named and does not exist: fails", len(p) == 1 and "does not exist" in p[0]))
        p, n = read("N1,treatment never given,same engine,the strategy without it,identical,apply,x,yes,lead,2026-01-01,checks/full/20_null_test.py,does not pass (finding 5),5,")
        tests.append(("decided, checked, result written: nothing to say", (p, n) == ([], [])))
        p, n = read("N1,treatment never given,same engine,the strategy without it,mean within 0.05,apply,x,yes,lead,2026-01-01,checks/full/20_null_test.py,passes,,")
        tests.append(("two runs of the same engine with a tolerance on the mean: fails", len(p) == 1 and "identical" in p[0]))
        p, n = read("N2,no exposure against the life table,outside comparator,the life table,mean within 0.05 years,apply,x,yes,lead,2026-01-01,checks/full/20_null_test.py,passes,,")
        tests.append(("a comparator outside the model may have a tolerance on the mean", (p, n) == ([], [])))
        p, n = read("N3,no exposure against the life table,outside comparator,the life table,,does not apply,,no,lead,2026-01-01,,,,")
        tests.append(("judged not to apply with no reason: fails", len(p) == 1 and "no reason" in p[0]))
        p, n = read("N3,no exposure against the life table,outside comparator,the life table,,does not apply,the model has no comparator outside it,no,lead,2026-01-01,,,,")
        tests.append(("judged not to apply, with a reason and the lead's name: accepted", (p, n) == ([], [])))
        p, n = read("N4,x,some other kind,y,identical,apply,x,maybe,lead,2026-01-01,,,,")
        tests.append(("a word other than yes or no in `applies`: fails", len(p) == 1 and "applies" in p[0]))
        tests += changed_tests(tmp / "changed")
        for name, ok in tests:
            print(("ok       " if ok else "PROBLEM  ") + name)
        good = all(ok for _, ok in tests)
        print("self-test:", "the table of null tests is read, and --changed runs what an edit can affect, as they should" if good else "THE SELF-TEST FAILED")
        return 0 if good else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def changed_tests(p):
    """--changed in a scratch project of one fast check and three full checks: two declare what they read (engine,
    inputs, reference), the third (the dashboard's) is not listed and so reads everything. Each check writes its name
    into ran.txt, so what was run can be read back."""
    import shutil
    here = Path(__file__).resolve().parent
    for d in ("tools", "checks/fast", "checks/full", "engine", "inputs", "dashboard", "reports/methods"):
        (p / d).mkdir(parents=True)
    for f in ("kit_common.py", "check.py", "save.py"):
        shutil.copy(here / f, p / "tools" / f)
    body = "import sys, pathlib\nr = pathlib.Path(__file__).resolve().parents[2]\n(r / 'ran.txt').open('a').write(pathlib.Path(__file__).stem + ('+quick' if '--quick' in sys.argv else '') + '\\n')\nsys.exit(1 if (r / 'engine' / 'broken').exists() and 'engine' in pathlib.Path(__file__).stem else 0)\n"
    names = {"fast": ["10_inputs"], "full": ["20_engine_replay", "21_engine_null", "30_dashboard"]}
    for level, stems in names.items():
        for s in stems:
            (p / "checks" / level / f"{s}.py").write_text(body)
    (p / "checks/reads.json").write_text(json.dumps({"_note": "what each check reads", "checks/full/20_engine_replay.py": ["engine", "inputs", "reference"],
                                                     "checks/full/21_engine_null.py": ["engine", "inputs"]}))
    (p / "engine/model.py").write_text("x = 1\n"); (p / "inputs/parameters.csv").write_text("name,value\na,1\n")
    (p / "dashboard/build.py").write_text("page = 1\n"); (p / "reports/methods/methods.md").write_text("Methods.\n")

    def run(*args):
        (p / "ran.txt").write_text("")
        r = subprocess.run([sys.executable, str(p / "tools/check.py"), *args], cwd=p, capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr, sorted((p / "ran.txt").read_text().split())

    def stamp():
        return json.loads((p / "checks/last-check.json").read_text())

    everything, t = ["10_inputs", "20_engine_replay", "21_engine_null", "30_dashboard"], []
    code, out, ran = run("--changed")
    t.append(("--changed with no pass on record runs every check and says so", code == 0 and ran == everything and "No full pass is on record" in out))
    code, out, ran = run("--changed")
    t.append(("nothing changed: the fast checks run, every full check is carried, and the record is a passing full check",
              code == 0 and ran == ["10_inputs"] and out.count("CARRIED") == 3 and stamp()["level"] == "full" and stamp()["passed"]
              and "3 carried from" in out))
    first = stamp()["baseline"]["checks"]["checks/full/20_engine_replay.py"]
    (p / "dashboard/build.py").write_text("page = 2\n")
    code, out, ran = run("--changed")
    s = stamp()
    t.append(("an edit to the page runs the fast checks and the dashboard check only; the engine checks keep the date of their own pass",
              code == 0 and ran == ["10_inputs", "30_dashboard"] and s["baseline"]["checks"]["checks/full/20_engine_replay.py"] == first
              and [x.get("carried_from") for x in s["results"]].count(first) == 2))
    sys.path.insert(0, str(p / "tools"))
    t.append(("the record carries the fingerprint of the files as they now are, so a save is accepted",
              subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, 'tools'); import kit_common as k, json; "
                              "print(k.fingerprint() == json.load(open('checks/last-check.json'))['fingerprint'])"], cwd=p, capture_output=True, text=True).stdout.strip() == "True"))
    (p / "reports/methods/methods.md").write_text("Methods, edited.\n")
    code, out, ran = run()
    code, out, ran = run("--changed")
    t.append(("a fast check in between does not lose the record: after an edit to the methods text only the dashboard check runs again",
              code == 0 and ran == ["10_inputs", "30_dashboard"]))
    (p / "engine/model.py").write_text("x = 2\n")
    code, out, ran = run("--changed")
    t.append(("an edit to the engine runs every check", code == 0 and ran == everything))
    (p / "inputs/parameters.csv").write_text("name,value\na,2\n")
    code, out, ran = run("--reads")
    t.append(("--reads runs nothing and says what would run and why", ran == [] and "would run: inputs/parameters.csv changed" in out and "everything (not listed" in out))
    t.append(("--reads names the checks that declare nothing", "1 of 3 full checks declare nothing" in out and out.rstrip().endswith("checks/full/30_dashboard.py")))
    run("--changed")
    (p / "reports").mkdir(exist_ok=True)
    (p / "reports/dashboard.html").write_text("<p>changed</p>")
    code, out, ran = run("--changed")
    t.append(("a changed page runs the dashboard check again", ran == ["10_inputs", "30_dashboard"]))
    code, out, ran = run("--changed")
    (p / "checks/full/21_engine_null.py").write_text(body + "# edited\n")
    code, out, ran = run("--changed")
    t.append(("an edit to one check runs that check and the one that reads everything; the other is carried",
              code == 0 and ran == ["10_inputs", "21_engine_null", "30_dashboard"]))
    (p / "checks/common.py").write_text("shared = 1\n")
    code, out, ran = run("--changed")
    t.append(("a file the checks share runs every check", code == 0 and ran == everything))
    (p / "engine/broken").write_text("")
    code, out, ran = run("--changed")
    kept = stamp()["baseline"]["when"]
    t.append(("a failing check is a failed full check, and the record of the last pass is kept", code == 1 and not stamp()["passed"] and kept))
    (p / "engine/broken").unlink()
    code, out, ran = run("--changed")
    t.append(("with the engine back as it was when it passed, its checks are carried again (the files equal those of the pass)",
              code == 0 and ran == ["10_inputs"] and stamp()["passed"] and out.count("CARRIED") == 3))
    (p / "checks/reads.json").write_text(json.dumps({"checks/full/20_engine_replay.py": ["engine", "inptus"]}))
    code, out, ran = run("--changed")
    t.append(("a folder misspelt in checks/reads.json is refused, and nothing is run or carried", code == 1 and ran == [] and "inptus is not a tracked folder" in out))
    (p / "checks/reads.json").write_text(json.dumps({"checks/full/20_engine_replay.py": ["engine", "inputs", "reference"]}))
    code, out, ran = run("--changed")
    t.append(("a change to checks/reads.json runs only the checks whose entry in it changed", code == 0 and ran == ["10_inputs", "21_engine_null"]))
    code, out, ran = run("--full")
    t.append(("--full runs every check whatever has changed, and carries none", code == 0 and ran == everything and "CARRIED" not in out))
    (p / "engine/broken").write_text("")
    code, out, ran = run("--full")
    t.append(("a full check that fails does not stop the full checks after it, and is not called a fast check",
              code == 1 and ran == everything and "a fast check failed" not in out))
    (p / "engine/broken").unlink()
    # a file a check reads in a folder but does not use (LMIC hemophilia project, 16 Dec 2026)
    (p / "engine/psa.py").write_text("y = 1\n")
    (p / "checks/reads.json").write_text(json.dumps({"checks/full/20_engine_replay.py": {"folders": ["engine", "inputs", "reference"], "except": ["engine/psa.py"]},
                                                     "checks/full/21_engine_null.py": ["engine", "inputs"]}))
    code, out, ran = run("--full")
    (p / "engine/psa.py").write_text("y = 2\n")
    code, out, ran = run("--changed")
    t.append(("an edit to a file a check names as not used leaves that check carried, and runs the checks that read it",
              code == 0 and ran == ["10_inputs", "21_engine_null", "30_dashboard"]))
    (p / "engine/model.py").write_text("x = 3\n")
    code, out, ran = run("--changed")
    t.append(("an edit to any other file of the folder still runs it", code == 0 and ran == everything))
    (p / "checks/reads.json").write_text(json.dumps({"checks/full/20_engine_replay.py": {"folders": ["engine"], "except": ["inputs/parameters.csv"]}}))
    code, out, ran = run("--changed")
    t.append(("an excepted file outside the folders the check reads is refused, and nothing is run", code == 1 and ran == [] and "must exist in a folder the check reads" in out))
    # a move to a newer draft: only the checks that use a kit tool that changed run again
    (p / "checks/reads.json").write_text(json.dumps({"checks/full/20_engine_replay.py": ["engine", "inputs", "reference"], "checks/full/21_engine_null.py": ["engine", "inputs"],
                                                     "checks/full/30_dashboard.py": ["dashboard"]}))
    (p / "tools/helper_tool.py").write_text("X = 1\n")
    (p / "checks/full/21_engine_null.py").write_text("import sys\nsys.path.insert(0, 'tools')\nimport kit_common as k\n" + body)
    (p / "checks/full/30_dashboard.py").write_text("import sys\nsys.path.insert(0, 'tools')\nfrom helper_tool import X\n" + body)
    code, out, ran = run("--full")
    (p / "tools/save.py").write_text((p / "tools/save.py").read_text() + "\n# a newer draft\n")
    code, out, ran = run("--changed")
    t.append(("a newer draft's tool that no check uses changes nothing: every full check is carried", code == 0 and ran == ["10_inputs"]))
    (p / "tools/helper_tool.py").write_text("X = 2\n")
    code, out, ran = run("--changed")
    t.append(("a tool that one check imports changed: that check runs again, the others are carried",
              code == 0 and ran == ["10_inputs", "30_dashboard"] and "helper_tool.py it uses changed" in out))
    s = stamp(); s["baseline"].pop("tools"); (p / "checks/last-check.json").write_text(json.dumps(s))
    code, out, ran = run("--changed")
    t.append(("a pass recorded before tools were kept runs every check that imports a tool, and carries the one that imports none",
              code == 0 and ran == ["10_inputs", "21_engine_null", "30_dashboard"] and "kept no record of the kit's tools" in out))
    # fewer and shorter runs (25 Dec 2026): confirmations, quick versions, checks side by side
    for s in names["full"]:
        (p / "checks/full" / f"{s}.py").write_text(body)
    (p / "checks/reads.json").write_text(json.dumps({"checks/full/20_engine_replay.py": ["engine", "inputs"], "checks/full/21_engine_null.py": ["engine", "inputs"]}))
    table = "name,value,status,set_by,set_on,notes\na,2,{},{},,\n"
    (p / "inputs/parameters.csv").write_text(table.format("proposed", ""))
    code, out, ran = run("--full")
    (p / "inputs/parameters.csv").write_text(table.format("confirmed", "Jane"))
    code, out, ran = run("--changed")
    t.append(("confirming a value runs no check that declares what it reads; the one that reads everything runs", code == 0 and ran == ["10_inputs", "30_dashboard"]))
    (p / "inputs/parameters.csv").write_text(table.format("confirmed", "Jane").replace("a,2,", "a,3,"))
    code, out, ran = run("--changed")
    t.append(("a changed value still runs every check that reads the table", code == 0 and ran == everything))
    (p / "checks/reads.json").write_text(json.dumps({"checks/full/20_engine_replay.py": ["engine", "inputs"],
                                                     "checks/full/21_engine_null.py": {"folders": ["engine", "inputs"], "quick": True}}))
    code, out, ran = run("--changed")
    t.append(("a check with a quick version runs it under --changed, and the record says so",
              code == 0 and ran == ["10_inputs", "21_engine_null+quick"] and "1 as quick versions" in out and stamp()["baseline"]["quick"] == ["checks/full/21_engine_null.py"]))
    code, out, ran = run("--gate")
    t.append(("--gate runs at full size a check whose last pass was a quick one, and carries the rest",
              code == 0 and ran == ["10_inputs", "21_engine_null"] and stamp()["baseline"]["quick"] == []))
    (p / "checks/reads.json").write_text(json.dumps({"_side_by_side": 2, "checks/full/20_engine_replay.py": ["engine", "inputs"],
                                                     "checks/full/21_engine_null.py": {"folders": ["engine", "inputs"], "quick": True}}))
    (p / "engine/model.py").write_text("x = 4\n")
    code, out, ran = run("--full")
    t.append(("checks side by side all run at full size, and are recorded in their usual order",
              code == 0 and ran == everything and "side by side" in out
              and [Path(x["check"]).stem for x in stamp()["results"] if "full" in x["check"]] == names["full"]))
    (p / "engine/broken").write_text("")
    code, out, ran = run("--full")
    t.append(("a check that fails beside another still fails the run", code == 1 and not stamp()["passed"]))
    (p / "engine/broken").unlink()
    # released (28 Dec 2026): while engine and inputs are as released, only two silent checks
    k_hashes = subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, 'tools'); import kit_common as k; print(json.dumps(k.model_hashes()))"],
                              cwd=p, capture_output=True, text=True).stdout
    (p / "reports/forms").mkdir(parents=True, exist_ok=True)
    (p / "reports/forms/g5.json").write_text(json.dumps({"id": "g5", "gate": 5, "title": "Release"}))
    (p / "reports/forms/g5.answers.json").write_text(json.dumps({"signed": {"version": 1, "by": "A", "model_sha": json.loads(k_hashes), "made": "yes"}}))
    (p / "reports/release.md").write_text("| Release | Yes: release as v2 |\n\nApproved by: A. Lead  Date: x\n")
    (p / "dashboard/build.py").write_text("page = 3\n")
    code, out, ran = run("--changed")
    t.append(("released and the model unchanged: no check script runs, and the record passes for saving",
              code == 0 and ran == [] and stamp()["passed"] and stamp()["level"] == "full" and stamp()["released"] == "v2"))
    (p / "reports/dashboard.html").write_text('<script>[{"patient_id": 1}]</script>')
    code, out, ran = run("--changed")
    t.append(("a field in the page that identifies a person fails, released or not", code == 1 and ran == [] and "patient_id" in out))
    (p / "reports/dashboard.html").write_text("<p>page</p>")
    code, out, ran = run("--full")
    t.append(("--full still runs every check after a release", ran == everything))
    (p / "engine/model.py").write_text("x = 5\n")
    code, out, ran = run("--changed")
    t.append(("an engine changed since the release: the checks run again and Gate 5 is named", "sign Gate 5 again" in out and "20_engine_replay" in " ".join(ran)))
    # a Gate 5 signature on a model no full pass covers locks nothing until the checks pass
    now_sha = subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, 'tools'); import kit_common as k; print(json.dumps(k.model_hashes()))"],
                             cwd=p, capture_output=True, text=True).stdout
    (p / "reports/forms/g5.answers.json").write_text(json.dumps({"signed": {"version": 2, "by": "A", "model_sha": json.loads(now_sha), "made": "yes"}}))
    (p / "checks/last-check.json").unlink()
    code, out, ran = run("--changed")
    t.append(("signed on a model no full pass covers: every check runs, and nothing is locked", [x.split("+")[0] for x in ran] == everything))
    r = json.loads((p / "reports/forms/g5.answers.json").read_text()); r["signed"]["checked"] = True
    (p / "reports/forms/g5.answers.json").write_text(json.dumps(r))
    code, out, ran = run("--changed")
    t.append(("a model marked checked at its release is locked on a computer with no record of the pass", code == 0 and ran == []))
    return t


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv[1:] else main())
