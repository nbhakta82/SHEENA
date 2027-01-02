#!/usr/bin/env python3
"""Open the finished results workbook and compare it with the files it came from (playbooks/7-report.md). A starter
from the kit; add the project's own recomputations to EXTRA_CHECKS.

    python reports/check_workbook.py               the check; exit 1 if anything differs
    python reports/check_workbook.py --show-fail   changes one number in a copy and shows that the check then fails

It checks that the workbook holds exactly the sheets reports/build_workbook.py would make now (a stale or missing run is
found), that every sheet matches its file cell by cell, and whatever EXTRA_CHECKS adds: figures recomputed from the raw
run files (for example percentiles from the draws, not from a summary file) and typed figures in the reports compared
with the results."""
import shutil, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_workbook as B


def same(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))
    return ("" if a is None else a) == ("" if b is None else b)


# Each function takes the open workbook (and the file's path) and returns a list of problems (empty if none). Example:
#   def base_case_from_raw(wb, path):
#       ...read runs/base/draws.csv, recompute the mean cost, compare with the sheet...
#
# For a cohort model's formula trace: openpyxl writes formulas but does not calculate them, so evaluate them with pycel
# (in the requirements) and compare with the engine, row by row in order (evaluating the last row first goes too deep):
#   def replica_matches_engine(wb, path, months=None):
#       from pycel import ExcelCompiler
#       xl = ExcelCompiler(filename=str(path))
#       ...for each row r: xl.evaluate(f"Trace!{column}{r}") against the engine's value for that cycle...
# pycel took 7 minutes for a trace of 130,000 formulas on a laptop; for --show-fail, change an input in a copy and
# evaluate the first few dozen cycles only. Opening the file in Excel and reading the saved values is the other way.
EXTRA_CHECKS = []


def check(path):
    from openpyxl import load_workbook
    wb, bad = load_workbook(path), []
    want = [s[0] for s in B.sheets()]
    have = [n for n in wb.sheetnames if n != "Notes"]
    if have[:len(want)] != want:
        bad.append(f"sheets: the workbook has {have}; the project now makes {want}. Build it again")
    for name, src, cols in B.sheets():
        if name not in wb.sheetnames:
            continue
        head, rows = B.read(src, cols) or ([], [])
        ws = wb[name]
        if len(rows) > B.MAX_ROWS:
            continue
        got = [list(r) for r in ws.iter_rows(min_row=3, values_only=True)]
        if len(got) != len(rows):
            bad.append(f"{name}: {len(got)} rows; {src} has {len(rows)}")
            continue
        for i, (g, w) in enumerate(zip(got, rows), start=3):
            for j, (a, b) in enumerate(zip(g, [B.num(v) for v in w])):
                if not same(a, b):
                    bad.append(f"{name}, row {i}, column {head[j]}: {a!r} in the workbook, {b!r} in {src}")
                    break
    for f in EXTRA_CHECKS:
        bad += f(wb, path)
    return bad


def show_fail(path):
    from openpyxl import load_workbook
    t = Path(tempfile.mkdtemp(prefix="sheena-workbook-fault-")) / "changed.xlsx"
    import atexit
    atexit.register(shutil.rmtree, t.parent, ignore_errors=True)       # the copy is scratch: gone when the check ends
    shutil.copy(path, t)
    wb = load_workbook(t)
    for ws in wb.worksheets[1:]:
        for row in ws.iter_rows(min_row=3):
            for c in row:
                if isinstance(c.value, (int, float)) and not isinstance(c.value, bool):
                    c.value = c.value + 1
                    wb.save(t)
                    bad = check(t)
                    print(f"Changed {ws.title}!{c.coordinate} in a copy: " + ("the check fails, as it should: " + bad[0] if bad else "THE CHECK DID NOT FAIL"))
                    return 0 if bad else 1
    print("No number in the workbook to change"); return 1


if __name__ == "__main__":
    p = B.OUT
    if not p.exists():
        sys.exit(f"No {p.relative_to(B.ROOT)}: build it first (python reports/build_workbook.py)")
    if "--show-fail" in sys.argv:
        sys.exit(show_fail(p))
    bad = check(p)
    print("The workbook matches the files it came from." if not bad else "\n".join(bad))
    sys.exit(1 if bad else 0)
