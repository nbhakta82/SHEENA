#!/usr/bin/env python3
"""Build the results workbook, reports/results.xlsx, from the project's files: every figure read, none typed
(playbooks/7-report.md, "Results workbook"). A starter from the kit; change the settings below for the project.

    python reports/build_workbook.py

Sheets, in order: Notes; Parameters (inputs/parameters.csv); one sheet for each table (.csv) in the output folder of
each run in runs/run-log.csv that is in use; Run log (every run with the version it was made from); Scenarios; Null tests; Findings. Each sheet's first row names the file it
was read from. Check the finished file with reports/check_workbook.py.

Only .csv files that lie directly in a run's output folder become sheets. A run that wrote Parquet files, or files in
subfolders, or whose summary tables are made by a script into reports/, gives no sheet: the Notes sheet names every
such run, so the gap shows. Add each summary table to OTHER_SHEETS as (sheet name, file, columns or None): the base
case and the summary of the probabilistic analysis must be in the workbook.

A table with one row for each simulated patient is left out (a file named for patients, or with as many rows as the
run had patients), and the Notes sheet names it: a workbook is passed on, and records of individual patients, simulated
or not, are not what it is for. Set PATIENT_FILES = True only where the lead has agreed to them.

A cohort model also needs a live-formula replica of the trace that recalculates from the inputs, tested against the
engine. Write it in replica(wb) below; until then the Notes sheet says it is not built.

A sheet of incremental results takes its words from kit_common.icer_text: "dominates" where a strategy costs less and
gives more, never a negative ratio (playbooks/6-analyse.md, "Incremental results")."""
import csv, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import kit_common as k

# ---------------------------------------------------------------- settings for the project
OUT = ROOT / "reports" / "results.xlsx"
PARAMETER_COLUMNS = ["name", "label", "value", "unit", "distribution", "dist_p1", "dist_p2", "low", "high", "source", "status", "notes"]
COHORT = None                 # a cohort model gets a formula replica of the trace (playbooks/7-report.md); a patient-level model does
                              # not. None: worked out from the run log (a run in use with a number of patients is patient-level); or True, False
NOT_DONE = []                 # each step not done, with its reason, as the lead agreed: "Probabilistic analysis: ..."
PATIENT_FILES = False         # True only if the lead agreed that the workbook may hold one row for each simulated patient
MAX_ROWS = 50_000             # a run file longer than this (the draws of a probabilistic analysis) is summarised, not copied
OTHER_SHEETS = [("Run log", "runs/run-log.csv", None), ("Scenarios", "inputs/scenarios.csv", None), ("Null tests", "reports/null-tests.csv", None),
                ("Findings", "reports/findings-register.csv", None)]


def replica(wb):
    """Add the live-formula replica of the cohort trace to the workbook. Return a line saying what it covers (for example
    "current practice in India, every month of the horizon"), which goes on the Notes sheet; False while it is not built.

    How: a sheet of the numeric inputs (one cell each), the tables the engine reads (a life table), and a sheet "Trace"
    with one row per cycle and one column per state, each cell a formula of the row above and the inputs, ending in a
    column the engine also reports (for example the share alive). Write the formulas from the engine's rules, not from
    its output. With tunnel states, one strategy and one country can be enough when the others use the same rules;
    say which in the line returned, and the lead agrees it at Gate 5. reports/check_workbook.py tests it against the
    engine (replica_matches_engine)."""
    return False
# ---------------------------------------------------------------- end of settings


def stands(r):
    return (r.get("status") or "").strip().lower() not in k.RUN_STATUSES


def read(path, cols=None):
    p = ROOT / path
    if not p.exists() or not p.stat().st_size:
        return None
    with p.open(newline="", encoding="utf-8") as f:
        rd = csv.DictReader(f)
        rows = list(rd)
        head = [c for c in (cols or rd.fieldnames or []) if c in (rd.fieldnames or [])]
    return head, [[r.get(c, "") for c in head] for r in rows]


def num(v):
    """A number where the text is one, so Excel can compute with it; the text otherwise. "nan" and "inf" stay text: Excel
    has no such number, the workbook would show an empty cell, and the check of the workbook would then fail on it."""
    if not isinstance(v, str) or not v.strip():
        return v
    try:
        x = int(v) if v.strip().lstrip("-").isdigit() else float(v)
    except ValueError:
        return v
    return x if x == x and x not in (float("inf"), float("-inf")) else v


def sheets():
    """The list of (sheet name, source file, columns) the workbook holds; reports/check_workbook.py uses the same list."""
    out = [("Parameters", "inputs/parameters.csv", PARAMETER_COLUMNS)]
    seen = set()
    for r in csv.DictReader((ROOT / "runs/run-log.csv").open(encoding="utf-8")):
        folder = (r.get("output_folder") or "").strip().rstrip("/")
        if not stands(r) or not folder or not (ROOT / folder).is_dir():
            continue
        files = sorted(f for f in (ROOT / folder).glob("*.csv") if f"{folder}/{f.name}" not in seen and (PATIENT_FILES or not per_patient(f, r)))
        for f in files:                                 # every table the run wrote (results, draws, convergence, ...)
            seen.add(f"{folder}/{f.name}")
            name = r["run"] if len(files) == 1 or f.stem == "results" else f"{r['run']} {f.stem}"
            out.append((name, f"{folder}/{f.name}", None))
    out += [s for s in OTHER_SHEETS if (ROOT / s[1]).exists()]
    return [(n, src, cols) for n, (_, src, cols) in zip(sheet_names([s[0] for s in out]), out)]


def cohort():
    """Whether the model is a cohort model: the COHORT setting, or, left at None, no run in use with a number of patients."""
    if COHORT is not None:
        return COHORT
    log = ROOT / "runs/run-log.csv"
    runs = [r for r in csv.DictReader(log.open(encoding="utf-8")) if stands(r)] if log.exists() else []
    return not any(re.fullmatch(r"[\d,.]+", (r.get("patients") or "").strip()) for r in runs)


def other_files():
    """Files in the output folders of the runs in use that are not .csv tables (Parquet files of patients, pictures): not
    in the workbook, and said so on the Notes sheet."""
    out = []
    for r in csv.DictReader((ROOT / "runs/run-log.csv").open(encoding="utf-8")):
        folder = (r.get("output_folder") or "").strip().rstrip("/")
        if stands(r) and folder and (ROOT / folder).is_dir():
            out += [f"{folder}/{f.name}" for f in sorted((ROOT / folder).iterdir()) if f.is_file() and f.suffix.lower() != ".csv" and f"{folder}/{f.name}" not in out]
    return out


def tidy(wb):
    """Make each sheet readable as it opens: columns as wide as what they hold (up to a limit, longer text wrapped), the
    heading row kept in view, and a filter on it."""
    from openpyxl.styles import Alignment
    from openpyxl.utils import get_column_letter
    for ws in wb.worksheets:
        notes = ws.title == "Notes"
        widths = {}
        for row in ws.iter_rows(min_row=1 if notes else 2):
            for c in row:
                if c.value is not None:
                    widths[c.column] = max(widths.get(c.column, 0), len(str(c.value)))
        for col, w in widths.items():
            ws.column_dimensions[get_column_letter(col)].width = 110 if notes else min(max(w + 2, 8), 60)
        for row in ws.iter_rows(min_row=1 if notes else 3):
            for c in row:
                if isinstance(c.value, str) and len(c.value) > (110 if notes else 60):
                    c.alignment = Alignment(wrap_text=True, vertical="top")
        if not notes and ws.max_row >= 2 and ws.max_column >= 1 and not any(isinstance(c.value, str) and str(c.value).startswith("=") for c in ws[3] if ws.max_row >= 3):
            ws.freeze_panes = "A3"
            ws.auto_filter.ref = f"A2:{get_column_letter(ws.max_column)}{ws.max_row}"


def per_patient(f, r):
    """A table with one row for each simulated patient: named so, or with as many rows as the run had patients (or
    that number for each strategy)."""
    if re.search(r"patient|individual|person", f.stem, re.I):
        return True
    try:
        n = int(float((r.get("patients") or "0").replace(",", "")))
    except ValueError:
        return False
    if n < 100:
        return False
    with f.open(encoding="utf-8", errors="replace") as h:
        rows = sum(1 for _ in h) - 1
    return rows >= n and rows % n == 0


def patient_files():
    """The tables left out because they hold one row for each simulated patient, for the Notes sheet."""
    out = []
    for r in csv.DictReader((ROOT / "runs/run-log.csv").open(encoding="utf-8")):
        folder = (r.get("output_folder") or "").strip().rstrip("/")
        if stands(r) and folder and (ROOT / folder).is_dir():
            out += [f"{folder}/{f.name}" for f in sorted((ROOT / folder).glob("*.csv")) if per_patient(f, r) and f"{folder}/{f.name}" not in out]
    return [] if PATIENT_FILES else out


def runs_without_sheet():
    """The runs in use that gave no sheet: no .csv lies directly in their output folder (Parquet files, subfolders, or
    a summary made into reports/ by a script). Named in the Notes, unless OTHER_SHEETS holds a table for the run."""
    out, named = [], " ".join(str(s[0]) + " " + str(s[1]) for s in OTHER_SHEETS)
    for r in csv.DictReader((ROOT / "runs/run-log.csv").open(encoding="utf-8")):
        folder = (r.get("output_folder") or "").strip().rstrip("/")
        kind = (r.get("analysis") or "").strip().lower()      # a timing, a pilot or a convergence run is not a result: it needs no sheet
        if stands(r) and kind in ("", "base case", "scenarios", "one-way", "probabilistic") and r["run"] not in named \
                and not (folder and (ROOT / folder).is_dir() and any((ROOT / folder).glob("*.csv"))):
            out.append(r["run"])
    return out


def sheet_names(names):
    """Excel allows 31 characters in a sheet's name. A name of a run and one of its tables ("psa-pilot-20x100K-job1
    draw-000") is cut in the run's name, so the table's name, which tells the sheets of one run apart, stays whole.
    A name still taken after that is cut shorter and numbered, so no sheet replaces another."""
    taken, out = set(), []
    for name in names:
        run, _, table = name.rpartition(" ")
        short, n = (name if len(name) <= 31 or not run or len(table) > 24 else f"{run[:30 - len(table)]} {table}")[:31], 1
        while short.lower() in taken:                   # Excel does not tell capitals apart in sheet names
            n += 1
            short = f"{name[:31 - len(str(n)) - 1]} {n}"
        taken.add(short.lower())
        out.append(short)
    return out


def build():
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook()
    notes = wb.active; notes.title = "Notes"
    P = read("inputs/parameters.csv") or ([], [])
    status = P[0].index("status") if "status" in P[0] else None
    placeholders = sum(1 for r in P[1] if status is not None and r[status].strip().lower() == "placeholder")
    lines = ([f"{k.PRACTICE.upper()}: built for teaching, as a test or as a first sketch; no search of the literature was made"] if k.practice_project() else []) + [
             f"Results workbook: {k.model_name()}", f"Built on {k.now()[:10]} by reports/build_workbook.py. Each sheet of results comes from the run it names, made from the version in that run's "
             "row of the run log (sheet Run log, or runs/run-log.csv); the project then stood at " + k.current_version(),
             f"Placeholders among the inputs: {placeholders}" + (" (results that depend on them are not final)" if placeholders else "")]
    sc = ROOT / "inputs" / "scenarios.csv"               # a scenario's value with no source is a placeholder too
    ph_sc = sorted({f"{r['scenario']} ({r['setting']})" for r in csv.DictReader(sc.open(encoding="utf-8"))
                    if (r.get("source") or "").strip().lower().startswith("placeholder")}) if sc.exists() and sc.stat().st_size else []
    if ph_sc:
        lines.append(f"Placeholder values in scenarios: {', '.join(ph_sc)} (the results of these scenarios are not final)")
    bare = runs_without_sheet()
    if bare:
        lines.append(f"No sheet for {len(bare)} run{'s' if len(bare) > 1 else ''} in use, whose output folder holds no .csv table directly: "
                     f"{', '.join(bare[:12])}{' and others' if len(bare) > 12 else ''}. Their summary tables belong in OTHER_SHEETS (reports/build_workbook.py).")
        print(f"NOTE  {len(bare)} run(s) in use gave no sheet (no .csv directly in the output folder): {', '.join(bare[:12])}. "
              "Add their summary tables to OTHER_SHEETS.")
    kept_out = patient_files()
    if kept_out:
        lines.append(f"Left out: {len(kept_out)} table{'s' if len(kept_out) > 1 else ''} with one row for each simulated patient "
                     f"({', '.join(kept_out[:8])}{' and others' if len(kept_out) > 8 else ''}). Their summaries belong in the workbook; the rows do not, "
                     "unless the lead agrees (PATIENT_FILES in reports/build_workbook.py).")
        print(f"NOTE  {len(kept_out)} table(s) with one row for each simulated patient were left out of the workbook: {', '.join(kept_out[:8])}")
    small = []
    for name, src, cols in sheets():
        got = read(src, cols)
        if got is None:
            continue
        head, rows = got
        ws = wb.create_sheet(name)
        ws.append([f"From {src}"])
        ws.append(head)
        for c in ws[2]:
            c.font = Font(bold=True)
        if len(rows) > MAX_ROWS:
            ws.append([f"{len(rows):,} rows: too many to copy; summarise them in a sheet of their own"])
            small.append(name)
            continue
        for r in rows:
            ws.append([num(v) for v in r])
    extra = other_files()
    if extra:
        lines.append(f"Not in the workbook: {len(extra)} file{'s' if len(extra) > 1 else ''} of the runs that {'are' if len(extra) > 1 else 'is'} not a .csv table "
                     f"({', '.join(extra[:8])}{' and others' if len(extra) > 8 else ''}).")
    built = replica(wb) if cohort() else None
    if cohort() and not built:
        lines.append("Not built: the live-formula replica of the cohort trace (playbooks/7-report.md, item 1).")
    elif cohort():
        lines.append("Formula trace (sheets Inputs, Life table or others, Trace): " + (built if isinstance(built, str) else
                     "see replica() in reports/build_workbook.py") + ". Change an input and the trace recalculates.")
    lines += [f"Not done: {x}" for x in NOT_DONE]
    lines += [f"Summarised, not copied: {x}" for x in small]
    for x in lines:
        notes.append([x])
    tidy(wb)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    return OUT


if __name__ == "__main__":
    print(f"Wrote {build().relative_to(ROOT)}. Check it: python reports/check_workbook.py")
