#!/usr/bin/env python3
"""Time report: how long the legacy model took, how long the rebuilt engine takes, and what that means for the next analyses.

    python tools/time_report.py                 writes reports/time-report.md from the project's files
    python tools/time_report.py computer        this computer in one line
    python tools/time_report.py joblog FILE [FILE ...] [--analysis "base case"] [--software "R 3.5.1"] [--patients 500000]
                                                [--draws N] [--simulations N] [--jobs N] [--add]
                                                reads the times a cluster scheduler wrote at the top of each job's output
                                                (LSF: CPU time, run time, most memory). A file often holds several tries of
                                                a job: failed starts, small test runs, then the run that was kept. --add puts
                                                the last completed try of each job into reference/legacy-times.csv (--every:
                                                all completed tries); without --add they are only shown.
    python tools/time_report.py --self-test

What the report is made from:
  reference/legacy-times.csv   the legacy model: one row for each timed piece (templates/times-columns.md). Filled from
                               job logs, the authors' notes, the dates of the output files, or a run of the legacy code
                               in this project. Each row says how the time is known.
  runs/run-log.csv             the rebuilt engine: every analysis with its time, written by the script that ran it
                               (kit_common.record_run). Runs marked superseded or comparison only are left out.
  log/activity.jsonl           runs through tools/awake.py, with the most memory each held (long: over 4 hours).

Times are compared per million simulated patients (patients x draws x simulations), so that runs of different sizes can
be set side by side. That assumes time grows with the number of simulated patients. The legacy model and the rebuilt
engine usually ran on different computers; the report says where each run was made.
tools/save.py rebuilds the report at each save. Uses only the Python standard library.
"""
import argparse
import csv
import re
import statistics
import os
import sys
from pathlib import Path

from kit_common import ANALYSES, ROOT, RUN_LOG, computer, model_name, read_log

LEGACY = ROOT / "reference" / "legacy-times.csv"
REPORT = ROOT / "reports" / "time-report.md"
LEGACY_COLUMNS = ("analysis", "what", "software", "where_run", "patients", "draws", "simulations", "jobs", "wall_seconds",
                  "cpu_seconds", "memory_gb", "status", "source", "how_known", "note")
LEFT_OUT = ("superseded", "comparison only")
TOO_SHORT = 0.05          # seconds: a run recorded as shorter than this gives no rate (a rate from 0.0 s says any analysis takes no time)


def stands(row):
    """Does this run-log row count? Not if its status says superseded or comparison only. A log made before the status
    column existed may say SUPERSEDED in its notes; that is honoured too."""
    status = (row.get("status") or "").strip().lower()
    return status not in LEFT_OUT and not (not status and "SUPERSEDED" in (row.get("notes") or ""))


def num(x):
    try:
        v = float(str(x).replace(",", "").strip())
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def dur(seconds):
    if seconds is None:
        return ""
    s = float(seconds)
    if s < 0.1:
        return "under 0.1 s"
    if s < 60:
        return f"{s:.1f} s" if s < 10 else f"{s:.0f} s"
    if s < 3600:
        return f"{int(s // 60)} min {int(s % 60)} s"
    if s < 48 * 3600:
        return f"{int(s // 3600)} h {int(s % 3600 // 60)} min"
    return f"{s / 86400:.1f} days"


def short_command(text, most=90):
    """A command for a table: the folders taken off each path, so that the script and its settings can be read (two runs
    of the same Python from a long folder otherwise look alike), and what is left cut at the end, not the start."""
    parts = text.replace("\\", "/").split()
    words = []
    for i, w in enumerate(parts):
        nxt = parts[i + 1] if i + 1 < len(parts) else ""
        if "/" in w and "/" in nxt and not nxt.startswith(("/", "-")):      # a folder name with a space in it: the path goes on in the next word
            continue
        words.append(w if w.startswith("-") else w.rstrip("/").rsplit("/", 1)[-1])
    out = " ".join(words)
    return out if len(out) <= most else out[:most - 1] + "…"


def big(x):
    return "" if x is None else f"{x:,.0f}"


def rate(x):
    """Seconds per million simulated patients, written with enough figures to compare."""
    if x is None:
        return ""
    return f"{x:,.0f}" if x >= 100 else f"{x:.1f}" if x >= 1 else f"{x:.3f}"


def simulated(row):
    """Patients x draws x simulations in one run or job; None if the number of patients is not recorded."""
    p = num(row.get("patients"))
    if not p:
        return None
    return p * (num(row.get("draws")) or 1) * (num(row.get("simulations")) or 1)


def infer(row):
    """The kind of analysis of a run-log row: its `analysis` column, or, for an older log, from its purpose."""
    a = (row.get("analysis") or "").strip().lower()
    if a in ANALYSES:
        return a
    p = " ".join((row.get("purpose") or "", row.get("run") or "")).lower()
    if num(row.get("draws")) or any(w in p for w in ("psa", "probabilistic")):
        return "probabilistic"
    for words, kind in ((("replay",), "replay"), (("diagnos",), "diagnostic"), (("own random", "own-stream", "own stream", "averages"), "comparison"),
                        (("one-way", "one way", "sensitivity"), "one-way"), (("scenario", "plan", "correction"), "scenarios"), (("base",), "base case")):
        if any(w in p for w in words):
            return kind
    return "other"


def read(path):
    try:
        with path.open(newline="", encoding="utf-8") as f:
            return [r for r in csv.DictReader(f) if any((v or "").strip() for v in r.values())]
    except OSError:
        return []


# ---------------------------------------------------------------- scheduler job logs
def parse_lsf(text, source):
    """The jobs reported in one LSF output file. A file can hold several: each try of the job adds a report."""
    jobs = []
    for block in re.split(r"(?m)^Sender: LSF System", text)[1:]:
        m = re.search(r"Subject: Job (\d+): <([^>]*)> in cluster <([^>]*)> (\w+)", block)
        if not m:
            continue
        get = lambda pattern: (re.search(pattern, block) or [None, None])[1]      # noqa: E731
        started = get(r"(?m)^Started at (.+?)\.?\s*$")
        size = re.search(r"(?m)^Sample size:\s*([\d.]+)\s*([KkMm]?)\s*$", block)
        patients = ""
        if size:
            patients = int(float(size.group(1)) * {"": 1, "k": 1e3, "m": 1e6}[size.group(2).lower()])
        mem = num(get(r"Max Memory\s*:\s*([\d.]+)\s*MB"))
        jobs.append({"what": m.group(2), "where_run": f"cluster {m.group(3)} (LSF)", "status": "completed" if m.group(4) == "Done" else "failed",
                     "wall_seconds": get(r"Run time\s*:\s*([\d.]+)\s*sec") or "", "cpu_seconds": get(r"CPU time\s*:\s*([\d.]+)\s*sec") or "",
                     "memory_gb": f"{mem / 1024:.2f}" if mem is not None else "", "patients": patients,
                     "source": f"{source}, job {m.group(1)}" + (f", started {started}" if started else ""), "how_known": "job log"})
    return jobs


def joblog(a):
    found = []
    for name in a.files:
        p = Path(name)
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError as err:
            print(f"{name}: not read ({err})")
            continue
        jobs = parse_lsf(text, p.name)
        last = {}
        for i, j in enumerate(jobs):                       # the last completed try of each job name in this file
            if j["status"] == "completed":
                last[j["what"]] = i
        for i, j in enumerate(jobs):
            j["kept"] = j["status"] == "completed" and (a.every or last.get(j["what"]) == i)
        if not jobs:
            print(f"{name}: no LSF job report found. For another scheduler, enter the times in reference/legacy-times.csv by hand.")
        found += jobs
    for j in found:
        j.update({"analysis": a.analysis or "", "software": a.software or "", "draws": a.draws or "", "simulations": a.simulations or "",
                  "jobs": a.jobs or 1, "note": ""})
        if a.patients:
            j["patients"] = a.patients
        print(f"{'KEPT' if j['kept'] else '    '} {j['status']:9s} {j['what']}: run time {dur(num(j['wall_seconds']))}, CPU time {dur(num(j['cpu_seconds']))}, "
              f"most memory {j['memory_gb'] or '?'} GB, patients {j['patients'] or 'not stated'} ({j['source']})")
    completed = sum(1 for j in found if j["status"] == "completed")
    done = [j for j in found if j["kept"]]
    print(f"{len(found)} job reports in {len(a.files)} files: {completed} completed, {len(found) - completed} failed or stopped. "
          f"Kept: {len(done)} ({'every completed try' if a.every else 'the last completed try of each job'}).")
    if a.add and done:
        if not a.analysis or a.analysis not in ANALYSES:
            print(f"Not added: say which analysis these jobs belong to, --analysis one of {', '.join(ANALYSES)}.")
            return 2
        LEGACY.parent.mkdir(parents=True, exist_ok=True)
        new = not LEGACY.exists() or not LEGACY.stat().st_size
        same = lambda r: tuple(str(r.get(k) or "").strip() for k in ("what", "source", "wall_seconds", "cpu_seconds"))      # noqa: E731
        held = set() if new else {same(r) for r in csv.DictReader(LEGACY.open(newline="", encoding="utf-8"))}
        again = [j for j in done if same(j) in held]
        if again:                                          # the same report read twice is one job, not two
            print(f"Not added again: {len(again)} of these jobs are in {LEGACY.relative_to(ROOT)} already (same job, log and times). To change "
                  "what was recorded for one (its analysis, its simulations), edit its row there.")
            done = [j for j in done if same(j) not in held]
            if not done:
                return 0
        with LEGACY.open("a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=LEGACY_COLUMNS, extrasaction="ignore")
            if new:
                w.writeheader()
            w.writerows(done)
        print(f"Added {len(done)} jobs to {LEGACY.relative_to(ROOT)}. Read the rows: each stands for one job. If they are a sample of a "
              f"larger analysis, set `jobs` on each row to the analysis's jobs divided by {len(done)} (decimals are fine), so the rows add "
              "up to the whole analysis, and say in `note` how many logs were read. Remove a row that was a test run.")
    return 0


# ---------------------------------------------------------------- the report
def md_table(head, rows):
    cell = lambda v: " ".join(str(v if v is not None else "").replace("|", "/").split())      # noqa: E731
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(cell(v) for v in r) + " |" for r in rows]


def methods_sentence(runs):
    """One paragraph the methods text can quote as it stands (reports/methods/build_methods.py reads it): the time of the
    latest base case and probabilistic runs, with their size and computer."""
    parts = []
    for kind in ("base case", "probabilistic"):
        rs = [r for r in runs if infer(r) == kind]
        if not rs:
            continue
        r = rs[-1]
        size = []
        if num(r.get("patients")):
            size.append(f"{big(num(r.get('patients')))} patients")
        if num(r.get("draws")):
            size.append(f"{big(num(r.get('draws')))} draws")
        if num(r.get("simulations")):
            size.append(f"{big(num(r.get('simulations')))} simulations")
        cores, jobs, job_s = num(r.get("cores")), num(r.get("jobs")), num(r.get("job_seconds"))
        if jobs and jobs > 1:                       # a run split into jobs: say how many, and the run time of the jobs added up
            used = (f"{big(jobs)} jobs" + (f" of {big(cores)} core{'s' if cores != 1 else ''} each" if cores else "") + " on "
                    + (r.get("computer") or "a computer not recorded") + (f" ({dur(job_s)} of job time in all)" if job_s else ""))
        else:
            used = (f"{big(cores)} core{'s' if cores != 1 else ''} of " if cores else "") + (r.get("computer") or "a computer not recorded")
        parts.append(f"The {kind} ({', '.join(size) or 'size not recorded'}) took {dur(num(r.get('seconds')))} on the clock"
                     + f" from version {r.get('version') or 'not recorded'}, using {used}.")
    if not any(infer(r) == "probabilistic" for r in runs):
        parts.append("No probabilistic analysis is recorded.")
    return " ".join(parts) if parts else "No analysis of the engine is recorded with its time yet."


def build(quiet=False):
    legacy = [r for r in read(LEGACY) if (r.get("status") or "").strip().lower() not in ("failed",)]
    # a row whose analysis is "none" says that no time of the legacy model is on record, and why (its note)
    none_why = [((r.get("note") or "").strip() or "no reason given") + (f" ({r['source'].strip()})" if (r.get("source") or "").strip() else "")
                for r in legacy if (r.get("analysis") or "").strip().lower() == "none"]
    legacy = [r for r in legacy if (r.get("analysis") or "").strip().lower() != "none"]
    runs_all = read(RUN_LOG)
    runs = [r for r in runs_all if stands(r) and num(r.get("seconds")) is not None]
    left_out = [r for r in runs_all if not stands(r)]
    long_runs = [e for e in read_log() if e.get("kind") == "run"]
    if not legacy and not runs and not long_runs:
        if not quiet:
            print("Nothing to report yet: no legacy times (reference/legacy-times.csv), no analyses in runs/run-log.csv, no long runs.")
        return 0
    out = [f"# Time report: {model_name()}", "",
           "How long the legacy model took, how long the rebuilt engine takes, and what that means for the analyses to come.",
           "Made by `python tools/time_report.py` from `reference/legacy-times.csv`, `runs/run-log.csv` and the activity log; do not edit this page.", "",
           "- **Simulated patients** in a run are its patients times its draws times its simulations (strategies or scenarios).",
           "- **Per million** is seconds for each million simulated patients, so that runs of different sizes can be compared. It assumes time grows with the number of simulated patients; a small run carries its start-up time and looks slower than it is.",
           "- **CPU time** is processor time added over all cores; **run time** is time on the clock.",
           "- Each legacy time says how it is known. A time worked out by scaling a smaller run is an estimate, not a measurement.",
           "- Where the legacy model and the rebuilt engine ran on different computers, the ratio between them is a guide to the size of the difference, not a benchmark. Each table says where its runs were made."]

    # ---- the legacy model
    out += ["", "## The legacy model", ""]
    legacy_rate = {}
    if not legacy and none_why:
        out.append("No time of the legacy model is on record: " + "; ".join(none_why) + ". The engine's times below stand on their own.")
    elif not legacy:
        out.append("No times of the legacy model are recorded. A project that builds a new model has none, and this section stays empty. "
                   "For an audit or a rebuild, where to look for them: `playbooks/route-legacy.md`, \"How long the legacy model took\"; "
                   "if there are none to find, say so in a row of `reference/legacy-times.csv` whose `analysis` is `none`, with the reason in its `note`.")
    else:
        rows = []
        for r in legacy:
            sim, cpu, wall = simulated(r), num(r.get("cpu_seconds")), num(r.get("wall_seconds"))
            per = (cpu if cpu is not None else wall)
            per = per / sim * 1e6 if per is not None and sim else None
            if per is not None:
                legacy_rate.setdefault((r.get("analysis") or "other").strip().lower(), []).append((per, cpu is not None))
            rows.append([r.get("analysis"), r.get("what"), r.get("software"), r.get("where_run"), big(num(r.get("patients"))), big(num(r.get("draws"))),
                         big(num(r.get("simulations"))), big(num(r.get("jobs")) or 1), dur(wall), dur(cpu), r.get("memory_gb"),
                         rate(per) + ("" if per is None or cpu is not None else " (run time)"), r.get("how_known"), r.get("source"), r.get("note")])
        out += md_table(["Analysis", "What", "Software", "Where it ran", "Patients", "Draws", "Simulations", "Jobs like this", "Run time of one job",
                         "CPU time of one job", "Most memory (GB)", "CPU seconds per million", "How it is known", "Source", "Note"], rows)
        odd = sorted({(r.get("analysis") or "").strip() for r in legacy if (r.get("analysis") or "").strip().lower() not in ANALYSES})
        if odd:
            words = ", ".join(f'"{w}"' if w else "(empty)" for w in odd)
            out += ["", f"**Not set side by side:** rows whose analysis is written {words}. Use one of: {', '.join(ANALYSES)} (`templates/times-columns.md`)."]
            if not quiet:
                print(f"Legacy rows with an analysis that is not one of the known words ({words}) cannot be set side by side with the engine.")
        out += ["", "**The whole of each legacy analysis** (each row's time multiplied by its number of jobs):", ""]
        totals = []
        for kind in sorted({(r.get("analysis") or "other").strip().lower() for r in legacy}):
            rs = [r for r in legacy if (r.get("analysis") or "other").strip().lower() == kind]
            jobs = sum(num(r.get("jobs")) or 1 for r in rs)
            cpu = [num(r.get("cpu_seconds")) * (num(r.get("jobs")) or 1) for r in rs if num(r.get("cpu_seconds")) is not None]
            wall = [num(r.get("wall_seconds")) * (num(r.get("jobs")) or 1) for r in rs if num(r.get("wall_seconds")) is not None]
            sims = [simulated(r) * (num(r.get("jobs")) or 1) for r in rs if simulated(r)]
            mem = [num(r.get("memory_gb")) for r in rs if num(r.get("memory_gb")) is not None]
            totals.append([kind, big(jobs), big(sum(sims)) if sims else "not recorded", dur(sum(cpu)) if cpu else "", dur(sum(wall)) if wall else "",
                           f"{max(mem):.1f}" if mem else ""])
        out += md_table(["Analysis", "Jobs", "Simulated patients", "CPU time in all", "Run time if one job ran after another", "Most memory of one job (GB)"], totals)

    # ---- the rebuilt engine
    out += ["", "## The rebuilt engine", ""]
    engine_rate, engine_best, too_short, busy_rate, only_busy = {}, {}, False, {}, []
    if not runs:
        out.append("No analysis of the rebuilt engine is recorded in `runs/run-log.csv` with its time.")
    else:
        rows, assumed = [], False
        for r in runs:
            kind, sim, sec, cores = infer(r), simulated(r), num(r.get("seconds")), num(r.get("cores"))
            timed = sec is not None and sec >= TOO_SHORT
            too_short = too_short or (sec is not None and not timed)
            per = sec / sim * 1e6 if sim and timed else None
            jobs, job_s = num(r.get("jobs")), num(r.get("job_seconds"))
            # core seconds per million: for a run split into jobs, the jobs' run time added up times the cores of one job
            # (or, where that time was not recorded, the time on the clock times every core: an upper limit)
            core_per = (None if not (sim and cores and per is not None) else job_s * cores / sim * 1e6 if job_s else per * cores * (jobs or 1))
            how_cores = ("the run time of its jobs added up, times the cores of a job" if job_s else
                         "its time on the clock times the cores of all its jobs (an upper limit: the jobs may not all have run at once)" if jobs and jobs > 1
                         else "its time on the clock times its cores")
            star = ""
            if sim and not num(r.get("simulations")):
                star, assumed = "*", True
            was_busy = "computer busy" in (r.get("notes") or "")
            if per is not None and was_busy:           # timed while other work held the computer: shown, and kept out of the rate if a quiet run exists
                busy_rate.setdefault(kind, []).append((sim, per, cores, r, core_per, how_cores))
            elif per is not None:
                engine_rate.setdefault(kind, []).append((per, cores))
                if kind not in engine_best or sim >= engine_best[kind][0]:      # the largest run; among equals, the latest
                    engine_best[kind] = (sim, per, cores, r.get("computer") or "", r.get("run"), kind, core_per, how_cores)
            rows.append([r.get("run"), kind, r.get("version"), big(num(r.get("patients"))), big(num(r.get("draws"))), big(num(r.get("simulations"))) + star,
                         dur(sec), (big(cores) + (f" in each of {big(jobs)} jobs" if jobs and jobs > 1 else "")) if cores else "not recorded",
                         (rate(per) + (" (computer busy)" if was_busy else "")) if timed or not sim else "too short to give a rate", r.get("computer") or "not recorded"])
        for kind, items in busy_rate.items():          # a kind of analysis timed only on a busy computer: its rate is used, and said to be too high
            if kind not in engine_rate:
                engine_rate[kind] = [(per, cores) for _, per, cores, *_ in items]
                sim, per, cores, r, core_per, how_cores = max(items, key=lambda x: x[0])
                engine_best[kind] = (sim, per, cores, r.get("computer") or "", r.get("run"), kind, core_per, how_cores)
                only_busy.append(kind)
        out += md_table(["Run", "Analysis", "Version", "Patients", "Draws", "Simulations", "Time on the clock", "Cores used", "Seconds per million", "Computer"], rows)
        guessed = sum(1 for r in runs if (r.get("analysis") or "").strip().lower() not in ANALYSES)
        if guessed:
            out += ["", f"The kind of analysis was worked out from the name and purpose of {guessed} runs whose `analysis` column is empty; it may be wrong for some. "
                    "New runs state it (`templates/times-columns.md`)."]
        if too_short:
            out += ["", f"A run recorded as shorter than {TOO_SHORT} s gives no rate and no estimate is scaled from it: its time is start-up and "
                    "rounding. Time a run large enough to take a second or more before reading an estimate here."]
        if assumed:
            out += ["", "\\* The number of simulations in the run is not recorded and is taken as 1. If the run held several strategies or scenarios, its seconds per million are too high by that factor."]
        out += ["", "**By kind of analysis:**", ""]
        summary = []
        for kind in [k for k in ANALYSES if k in engine_rate or any(infer(r) == k for r in runs)]:
            rs = [r for r in runs if infer(r) == kind]
            pers = [p for p, _ in engine_rate.get(kind, [])]
            summary.append([kind, len(rs), dur(sum(num(r.get("seconds")) for r in rs)), rate(statistics.median(pers)) if pers else "",
                            engine_best[kind][4] if kind in engine_best else ""])
        out += md_table(["Analysis", "Runs", "Time in all", "Seconds per million (middle run)", "Largest run"], summary)
        if left_out:
            out += ["", f"Left out: {len(left_out)} runs marked superseded or comparison only in the run log."]
        busy = [r.get("run") for r in runs if "computer busy" in (r.get("notes") or "")]
        if busy:
            out += ["", f"Other work was using the computer during {len(busy)} run{'s' if len(busy) != 1 else ''} ({', '.join(busy)}): their results stand and "
                    "their times are longer than the engine needs. They are left out of the rates above"
                    + (f", except for {', '.join(only_busy)}, where no run was timed on a quiet computer: that rate is too high, and estimates scaled from it are upper limits"
                       if only_busy else "") + ". Mark such a run with `python tools/runs.py busy RUN --why \"...\"`."]

    # ---- long runs
    if long_runs:
        try:
            from kit_common import LONG_RUN_HOURS
        except ImportError:
            LONG_RUN_HOURS = 4
        out += ["", "## Runs through the keep-awake wrapper", "",
                f"Every command run through `tools/awake.py`. A run is long when it took more than {LONG_RUN_HOURS} hours.", ""]
        out += md_table(["When", "Command", "Time on the clock", "Long", "Most memory (GB)", "Ended with code"],
                        [[e["time"][:16].replace("T", " "), "`" + short_command(e.get("text") or "") + "`", dur(num(e.get("seconds"))),
                          "yes" if (num(e.get("seconds")) or 0) > LONG_RUN_HOURS * 3600 else "no", e.get("peak_memory_gb", ""), e.get("exit_code", "")]
                         for e in long_runs])

    # ---- side by side
    both = [k for k in ANALYSES if k in legacy_rate] if engine_best else []
    largest = max(engine_best.values(), key=lambda v: v[0]) if engine_best else None
    if both:
        out += ["", "## Side by side", "",
                "For the same amount of work: the legacy model's seconds per million simulated patients against the rebuilt engine's.", ""]
        rows = []
        for kind in both:
            lr = statistics.median([p for p, _ in legacy_rate[kind]])
            is_cpu = all(c for _, c in legacy_rate[kind])
            sim, er, cores, comp, name, used_kind, core_rate, how_cores = engine_best.get(kind) or largest
            if used_kind != kind:
                name = f"{name} (a {used_kind} run; no {kind} run of the rebuilt engine is recorded)"
            if not (core_rate if (core_rate and is_cpu) else er):
                continue
            ratio = lr / (core_rate if (core_rate and is_cpu) else er)
            basis = f"CPU time against the engine's {how_cores}" if (core_rate and is_cpu) else \
                    "against the engine's time on the clock (cores not recorded, or the legacy time is run time)"
            rows.append([kind, rate(lr) + (" CPU" if is_cpu else " run time"), rate(er), big(cores) if cores else "not recorded",
                         times(ratio, er * sim / 1e6), basis, name])
        out += md_table(["Analysis", "Legacy: seconds per million", "Rebuilt engine: seconds per million, on the clock", "Cores", "Legacy divided by rebuilt", "Compared how", "Engine run used"], rows)

    # ---- going forward
    out += ["", "## What it means for the analyses to come", ""]
    per_sim = [(num(r.get("seconds")) / (num(r.get("simulations")) * (num(r.get("draws")) or 1)), r) for r in runs
               if (num(r.get("seconds")) or 0) >= TOO_SHORT and num(r.get("simulations")) and not num(r.get("patients"))]
    if not engine_best and per_sim:                    # a cohort model: no patients, so time goes by simulation
        # The run with the most simulations gives the rate: a run of a few simulations is mostly start-up and the
        # writing of its files, and scaling it up overstates a large analysis many times over.
        sec, r = max(per_sim, key=lambda x: (num(x[1].get("simulations")) * (num(x[1].get("draws")) or 1), -x[0]))
        size = num(r.get("simulations")) * (num(r.get("draws")) or 1)
        bases = [x for _, x in per_sim if infer(x) == "base case"]
        n = num((bases[-1] if bases else r).get("simulations"))
        small = size < 100
        out.append(f"The engine follows a cohort, not patients, so time is counted per simulation (one strategy in one scenario): "
                   f"{sec:.2g} s each, from run {r.get('run')} ({big(size)} simulations, the largest recorded; "
                   "a probabilistic run counts each draw of each strategy). An analysis of N simulations takes about N times that: "
                   f"for example, a probabilistic analysis of 1,000 draws of {big(n)} simulations "
                   f"({'as many as the base case' if bases else 'as many as that run'}) about {dur(sec * 1000 * n)} on one core."
                   + (" That run is small, so most of its time is start-up: read the estimate as an upper limit until a larger run is recorded." if small else ""))
    elif not engine_best:
        out.append("No rate of the rebuilt engine is known yet (a run needs its time and its number of patients, or for a cohort model its "
                   "number of simulations). Time a small run first (`playbooks/4-build.md`, step 3)."
                   + (f" The runs recorded so far took under {TOO_SHORT} s each, too short to scale from: no estimate is given, rather than one "
                      "that says any analysis takes no time. Time a run of a second or more." if too_short or any(
                          num(r.get("seconds")) is not None and num(r.get("seconds")) < TOO_SHORT for r in runs) else ""))
    else:
        base = engine_best.get("base case") or largest
        psa = engine_best.get("probabilistic")
        base_label = f"base case rate ({base[4]})" if base[5] == "base case" else f"rate of {base[4]}, a {base[5]} run; no base case run is recorded yet"
        out += [f"Estimates by scaling the largest recorded run of each kind (among equals, the latest). Not measured. Computer of that run: {base[3] or 'not recorded'}"
                + (f", {big(base[2])} cores used" if base[2] else "") + f". This computer: {computer()}.", ""]
        from kit_common import LONG_RUN_HOURS, LONG_RUN_HOURS_UPPER
        flag = lambda secs: (f"yes: put the choice to the lead before it starts" if secs > LONG_RUN_HOURS * 3600 else "no")
        est = [["Base case: 1,000,000 patients, one strategy", "1,000,000", base[1], base_label],
               ["Base case: 1,000,000 patients, ten strategies or scenarios", "10,000,000", base[1] * 10, base_label]]
        pr = psa or base
        label = f"probabilistic rate ({pr[4]})" if psa else f"{base_label}; no probabilistic run is recorded yet"
        est += [["Probabilistic analysis: 1,000 draws of 100,000 patients, one strategy", "100,000,000", pr[1] * 100, label],
                ["Probabilistic analysis: 1,000 draws of 100,000 patients, ten strategies or scenarios", "1,000,000,000", pr[1] * 1000, label]]
        for kind in sorted({(r.get("analysis") or "other").strip().lower() for r in legacy}):
            sims = [simulated(r) * (num(r.get("jobs")) or 1) for r in legacy if (r.get("analysis") or "other").strip().lower() == kind and simulated(r)]
            if sims:
                use = engine_best.get(kind) or (pr if kind == "probabilistic" else base)
                est.append([f"The legacy {kind} analysis at the size recorded for it", big(sum(sims)), use[1] * sum(sims) / 1e6, f"rate of {use[4]} ({use[5]})"])
        rows = [[a, n, dur(secs), flag(secs), f] for a, n, secs, f in est]
        out += md_table(["Analysis", "Simulated patients", "Estimated time on the clock", f"Over {LONG_RUN_HOURS} hours?", "From"], rows)
        out += ["", f"An estimate over {LONG_RUN_HOURS} hours on the computer that would run it (the lead set the point at {LONG_RUN_HOURS} to "
                f"{LONG_RUN_HOURS_UPPER} hours) goes to the lead before the work starts: run it here, on a cluster (`tools/cluster.py`), or "
                "smaller (`playbooks/6-analyse.md`, \"Long runs\"). The estimates assume the computer of the run they scale."]
        mem = [num(e.get("peak_memory_gb")) for e in long_runs if num(e.get("peak_memory_gb")) is not None]
        out += ["", "Memory: " + (f"the most a run through `tools/awake.py` held was {max(mem):.2f} GB." if mem else
                                 "no long run has been recorded through `tools/awake.py`, so the memory the engine needs is not known from the log.")]
        out += ["", "Choose the number of patients and draws from the convergence check, not from the time (`playbooks/6-analyse.md`). "
                "If an estimate here is longer than the lead accepts, see \"Long runs\" on that page."]
    out += ["", "## For the methods text", "", methods_sentence(runs)]
    page = "\n".join(out) + "\n"
    if not legacy and not none_why:                    # a new model has no legacy model: its engine is not a rebuilt one
        page = page.replace("How long the legacy model took, how long the rebuilt engine takes", "How long the engine takes").replace("rebuilt engine", "engine")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(page, encoding="utf-8")
    if not quiet:
        print(f"Wrote {REPORT.relative_to(ROOT)}: {len(legacy)} legacy times{' (none on record: ' + '; '.join(none_why) + ')' if none_why and not legacy else ''}, {len(runs)} analyses of the rebuilt engine, "
              f"{len(long_runs)} run{'s' if len(long_runs) != 1 else ''} through the keep-awake wrapper.")
    return 0


# ---------------------------------------------------------------- self-test
LSF_EXAMPLE = """Sender: LSF System <lsfadmin@node3>
Subject: Job 1000: <sim_OD> in cluster <a_cluster> Done

Job <sim_OD> was submitted from host <node0> by user <someone> in cluster <a_cluster> at Wed Dec 30 08:50:00 2020.
Started at Wed Dec 30 08:50:01 2020.
Successfully completed.

Resource usage summary:

    CPU time :                                   200.00 sec.
    Max Memory :                                 170 MB
    Run time :                                   201 sec.

Sample size: 1K
Sender: LSF System <lsfadmin@node1>
Subject: Job 1001: <sim_OD> in cluster <a_cluster> Exited

Job <sim_OD> was submitted from host <node0> by user <someone> in cluster <a_cluster> at Wed Dec 30 08:58:42 2020.
Started at Wed Dec 30 08:58:43 2020.
Exited with exit code 1.

Resource usage summary:

    CPU time :                                   1.64 sec.
    Max Memory :                                 58 MB
    Run time :                                   2 sec.
Sender: LSF System <lsfadmin@node2>
Subject: Job 1002: <sim_OD> in cluster <a_cluster> Done

Job <sim_OD> was submitted from host <node0> by user <someone> in cluster <a_cluster> at Wed Dec 30 09:04:59 2020.
Started at Wed Dec 30 09:05:00 2020.
Successfully completed.

Resource usage summary:

    CPU time :                                   20000.00 sec.
    Max Memory :                                 2048 MB
    Run time :                                   19000 sec.

Sample size: 500K
"""


def times(ratio, engine_seconds):
    """The ratio in words. A run of a few seconds cannot be timed well (the run log keeps tenths of a second, and a short
    run is mostly start-up), so its ratio is given to two figures and says so."""
    if engine_seconds < 5 and ratio >= 10:
        import math
        r = round(ratio, 1 - int(math.floor(math.log10(ratio))))
        return f"about {r:,.0f} times (the engine's run took {engine_seconds:.1f} s: too short to time well)"
    return f"{ratio:,.0f} times" if ratio >= 10 else f"{ratio:.1f} times"


def self_test():
    os.environ["SHEENA_NO_BUSY_NOTE"] = "1"            # the made-up runs of this test carry no note about this computer
    import shutil
    import subprocess
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="sheena-time-test-"))
    try:
        (tmp / "tools").mkdir()
        for name in ("kit_common.py", "time_report.py", "log.py"):
            shutil.copy(Path(__file__).resolve().parent / name, tmp / "tools" / name)
        (tmp / "job.out").write_text(LSF_EXAMPLE)

        def run(*args):
            return subprocess.run([sys.executable, str(tmp / "tools" / "time_report.py"), *args], cwd=tmp, capture_output=True, text=True)
        tests = []
        r = run()
        tests.append(("with nothing recorded, it says so and writes no report", r.returncode == 0 and "Nothing to report" in r.stdout and not (tmp / "reports/time-report.md").exists()))
        r = run("joblog", "job.out", "--add")
        tests.append(("jobs are not added without the kind of analysis", r.returncode == 2 and not (tmp / "reference/legacy-times.csv").exists()))
        r = run("joblog", "job.out", "--analysis", "base case", "--software", "R 3.5.1", "--add")
        rows = read(tmp / "reference/legacy-times.csv")
        tests.append(("of three tries in the file (a small test run, a failed start, the full run) only the last completed one is kept",
                      r.returncode == 0 and len(rows) == 1 and rows[0]["cpu_seconds"] == "20000.00"))
        r = run("joblog", "job.out", "--analysis", "base case", "--software", "R 3.5.1", "--simulations", "2", "--add")
        tests.append(("the same job report added a second time is refused, not counted twice",
                      "Not added again" in r.stdout and len(read(tmp / "reference/legacy-times.csv")) == 1))
        tests.append(("its run time, memory and number of patients are read; no user name is kept",
                      rows and rows[0]["wall_seconds"] == "19000" and rows[0]["memory_gb"] == "2.00" and rows[0]["patients"] == "500000" and "someone" not in str(rows)))
        code = ("import sys; sys.path.insert(0, 'tools'); import kit_common as k\n"
                "k.record_run('base-500K', 'base case', 20.0, patients=500000, simulations=1, cores=8)\n"
                "k.record_run('base-old', 'base case', 99.0, patients=500000, simulations=1, cores=8)\n"
                "k.record_run('psa-1000x100K', 'probabilistic', 2000.0, patients=100000, draws=1000, simulations=1, cores=8)\n")
        subprocess.run([sys.executable, "-c", code], cwd=tmp, capture_output=True, text=True)
        log_rows = read(tmp / "runs/run-log.csv")
        tests.append(("record_run writes each analysis with the date, the version and the computer", len(log_rows) == 3 and all(r["computer"] and r["date"] for r in log_rows)))
        text = (tmp / "runs/run-log.csv").read_text().splitlines()
        text[2] = text[2].replace(",,,base case,", ",superseded,base-500K,base case,", 1)
        (tmp / "runs/run-log.csv").write_text("\n".join(text) + "\n")
        r = run()
        page = (tmp / "reports/time-report.md").read_text() if (tmp / "reports/time-report.md").exists() else ""
        tests.append(("the report is written", r.returncode == 0 and "## The legacy model" in page and "## The rebuilt engine" in page))
        tests.append(("a sentence for the methods text names the base case's time and computer",
                      "## For the methods text" in page and "The base case (500,000 patients" in page.split("## For the methods text")[1]))
        tests.append(("legacy: 20,000 CPU seconds for 500,000 patients is 40,000 per million", "| 40,000 |" in page))
        tests.append(("engine: 20 s for 500,000 patients is 40.0 per million; the superseded run is left out", "| 40.0 |" in page and "base-old" not in page and "Left out: 1 run" in page))
        tests.append(("side by side: 40,000 against 40.0 on 8 cores is 125 times", "| 125 times |" in page))
        # a run split into jobs on a cluster: 100 jobs of 8 cores, 36 minutes on the clock, 50 hours of job time in all
        code2 = ("import sys; sys.path.insert(0, 'tools'); import kit_common as k\n"
                 "k.record_run('psa-cluster', 'base case', 2160.0, patients=200000000, simulations=1, cores=8, jobs=100, job_seconds=180000, computer_name='cluster: node')\n")
        subprocess.run([sys.executable, "-c", code2], cwd=tmp, capture_output=True, text=True)
        run()
        cl = (tmp / "reports/time-report.md").read_text()
        tests.append(("a run split into jobs says so: 8 cores in each of 100 jobs, and the methods sentence names the jobs and their time in all",
                      "| 8 in each of 100 jobs |" in cl and "using 100 jobs of 8 cores each on cluster: node (2.1 days of job time in all)" in cl.split("## For the methods text")[1]))
        # core seconds per million: 180,000 s of job time x 8 cores / 200 million = 7,200; the legacy 40,000 is 5.6 times that.
        # The clock time times 8 cores (86 per million) would have said 463 times.
        tests.append(("side by side, its core time is the jobs' run time times the cores of a job: 5.6 times, not 463",
                      "the run time of its jobs added up, times the cores of a job" in cl and "| 5.6 times |" in cl and "463 times" not in cl))
        text = (tmp / "runs/run-log.csv").read_text().splitlines()
        (tmp / "runs/run-log.csv").write_text("\n".join(x for x in text if not x.startswith("psa-cluster,")) + "\n")
        run()
        tests.append(("a ratio from an engine run of under 5 seconds is given to two figures and says so",
                      times(23162.4, 0.4).startswith("about 23,000 times (") and times(125.2, 40.0) == "125 times" and times(3.24, 0.4) == "3.2 times"))
        tests.append(("going forward: the legacy base case at its recorded size (500,000 simulated patients) is estimated at 20 s",
                      "| The legacy base case analysis at the size recorded for it | 500,000 | 20 s |" in page))
        old = (tmp / "runs/run-log.csv").read_text().splitlines()
        (tmp / "runs/run-log.csv").write_text("\n".join(old[:1] + [old[1].replace("base-500K", "base-noted").replace(",20.0,,,", ",77.0,,SUPERSEDED: wrong stream,", 1)] + old[1:]) + "\n")
        run()
        page2 = (tmp / "reports/time-report.md").read_text()
        tests.append(("a run marked SUPERSEDED in its notes, in a log without a status, is left out too", "base-noted" not in page2 and "Left out: 2 runs" in page2))
        tests.append(("going forward: 1,000 draws of 100,000 patients at the probabilistic rate is 33 min 20 s", "| 100,000,000 | 33 min 20 s |" in page))
        line = lambda key: next((l for l in page.splitlines() if l.startswith("| Probabilistic") and f"| {key} |" in l), "")
        tests.append(("an estimate under 4 hours is not flagged (33 min 20 s)", "| no |" in line("100,000,000")))
        tests.append(("an estimate over 4 hours is flagged for the lead (ten strategies, 5 h 33 min)", "yes: put the choice to the lead" in line("1,000,000,000")))
        c2 = Path(tempfile.mkdtemp(prefix="sheena-time-cohort-"))
        (c2 / "tools").mkdir()
        for name in ("kit_common.py", "time_report.py", "log.py"):
            shutil.copy(Path(__file__).resolve().parent / name, c2 / "tools" / name)
        subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, 'tools'); import kit_common as k\n"
                        "k.record_run('base', 'base case', 0.3, patients='cohort', simulations=6, cores=1)\n"
                        "k.record_run('psa', 'probabilistic', 27.0, patients='cohort', draws=100, simulations=6, cores=1)\n"],
                       cwd=c2, capture_output=True, text=True)
        subprocess.run([sys.executable, str(c2 / "tools" / "time_report.py")], cwd=c2, capture_output=True, text=True)
        cp = (c2 / "reports/time-report.md").read_text() if (c2 / "reports/time-report.md").exists() else ""
        tests.append(("a cohort model's probabilistic run is timed per draw of each strategy (27 s / 600 = 0.045 s, not 4.5 s)",
                      "4.5 s each" not in cp and "0.045 s each, from run psa (600 simulations, the largest recorded" in cp
                      and "The probabilistic (100 draws, 6 simulations) took 27 s" in cp))
        tests.append(("a cohort model's estimate scales its largest run, not a small run that is mostly start-up (4 min 30 s, not 5 min)",
                      "about 4 min 30 s on one core" in cp and "upper limit" not in cp))
        tests.append(("a new model's report speaks of the engine, not of a rebuilt engine", "rebuilt engine" not in cp and "## The engine" in cp))
        log2 = (c2 / "runs/run-log.csv").read_text().splitlines()
        cols2 = log2[0].split(",")
        quiet = dict(zip(cols2, [""] * len(cols2)), run="base-quiet", analysis="base case", patients="1000000", simulations="1", seconds="20", cores="1")
        loud = dict(quiet, run="base-loud", seconds="60")
        (c2 / "runs/run-log.csv").write_text("\n".join(log2 + [",".join(str(x[c]) for c in cols2) for x in (quiet, loud)]) + "\n")
        shutil.copy(Path(__file__).resolve().parent / "runs.py", c2 / "tools" / "runs.py")
        rb = subprocess.run([sys.executable, str(c2 / "tools" / "runs.py"), "busy", "base-loud", "--why", "another project's run held the computer"], cwd=c2, capture_output=True, text=True)
        subprocess.run([sys.executable, str(c2 / "tools" / "time_report.py")], cwd=c2, capture_output=True, text=True)
        cb = (c2 / "reports/time-report.md").read_text()
        row_loud = next((x for x in cb.splitlines() if x.startswith("| base-loud")), "")
        tests.append(("a run marked as timed on a busy computer is shown as such, its results stand, and its time is left out of the engine's rate",
                      rb.returncode == 0 and "(computer busy)" in row_loud and "Other work was using the computer during 1 run (base-loud)" in cb
                      and (lambda kind: kind.endswith("| base-quiet |") and "60.0" not in kind and "20.0" in kind)(next((x for x in cb.splitlines() if x.startswith("| base case |")), ""))))
        (c2 / "reference").mkdir(exist_ok=True)
        (c2 / "reference/legacy-times.csv").write_text("analysis,what,wall_seconds,status,source,how_known,note\nnone,,,,the lead 15 Dec,,the TreeAge files hold no run and no author kept a time\n")
        rn = subprocess.run([sys.executable, str(c2 / "tools" / "time_report.py")], cwd=c2, capture_output=True, text=True)
        cn = (c2 / "reports/time-report.md").read_text()
        tests.append(("a legacy model with no time on record says so, with the reason, and is still a rebuilt engine",
                      "No time of the legacy model is on record: the TreeAge files hold no run and no author kept a time (the lead 15 Dec)" in cn
                      and "## The rebuilt engine" in cn and "0 legacy times (none on record" in rn.stdout))
        shutil.rmtree(c2, ignore_errors=True)
        for kind, lines_ in (("patients", "k.record_run('tiny', 'base case', 0.0019, patients=10000, simulations=2, cores=1)\n"),
                             ("cohort", "k.record_run('tiny', 'base case', 0.0019, patients='cohort', simulations=2, cores=1)\n")):
            c3 = Path(tempfile.mkdtemp(prefix="sheena-time-short-"))
            (c3 / "tools").mkdir(); (c3 / "reference").mkdir()
            for name in ("kit_common.py", "time_report.py", "log.py"):
                shutil.copy(Path(__file__).resolve().parent / name, c3 / "tools" / name)
            shutil.copy(tmp / "reference/legacy-times.csv", c3 / "reference/legacy-times.csv")
            subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, 'tools'); import kit_common as k\n" + lines_], cwd=c3, capture_output=True, text=True)
            r3 = subprocess.run([sys.executable, str(c3 / "tools" / "time_report.py")], cwd=c3, capture_output=True, text=True)
            sp = (c3 / "reports/time-report.md").read_text() if (c3 / "reports/time-report.md").exists() else ""
            tests.append((f"a run too short to time ({kind}) gives a report with no rate and no estimate scaled from it, not a crash or 'under 0.1 s' for any analysis",
                          r3.returncode == 0 and "too short to scale from" in sp and "| Base case: 1,000,000 patients" not in sp and "1,000 draws of" not in sp
                          and "0.0019" in (c3 / "runs/run-log.csv").read_text()))
            shutil.rmtree(c3, ignore_errors=True)
        for name, ok in tests:
            print(("ok       " if ok else "PROBLEM  ") + name)
        good = all(ok for _, ok in tests)
        if not good:
            print(page)
        print("self-test:", "times are read, left out and compared as they should be" if good else "THE SELF-TEST FAILED")
        return 0 if good else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    if "--self-test" in sys.argv[1:]:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", default="build", choices=("build", "computer", "joblog"))
    ap.add_argument("files", nargs="*")
    ap.add_argument("--quiet", action="store_true")
    for flag in ("analysis", "software", "patients", "draws", "simulations", "jobs"):
        ap.add_argument("--" + flag)
    ap.add_argument("--add", action="store_true")
    ap.add_argument("--every", action="store_true")
    a = ap.parse_args()
    if a.command == "computer":
        print(computer()); return 0
    if a.command == "joblog":
        if not a.files:
            print("Name the job output files: python tools/time_report.py joblog FILE [FILE ...]"); return 2
        return joblog(a)
    return build(a.quiet)


if __name__ == "__main__":
    sys.exit(main())
