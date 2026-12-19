#!/usr/bin/env python3
"""Null test (extreme-value test): with the intervention removed, the model must return its comparator.

One copy of this file for each null test the lead has decided applies to the model (reports/null-tests.csv). Copy it to
checks/full/N_null_test.py and fill in the parts marked TODO. Where many tests differ only in a setting (seven tests
over eight sites), one script may run them all, if it keeps what a copy for each would give: a result for every test
by the name it has in reports/null-tests.csv, the tolerance of each as written before the first run, a failure of any
one failing the check, and a self-test that shows the script can fail. Read playbooks/5-verify.md, "The null test", first: which
null tests apply is decided before this file is written, and what to do when the model fails is as important as the test.

KIND says what the two sides are, and it is the `kind` of the row in reports/null-tests.csv:
    "same engine"          both sides are runs of this engine on the same patients (a strategy with the treatment never
                           given against the strategy without it; a scenario that changes nothing against the base case).
                           The tolerance must be "identical": any difference is a fact about the code.
    "outside comparator"   the comparator is not a run of this engine (a life table, a published curve). A difference is a
                           question of structure; the lead sets the tolerance.
    "identity"             the model at a limit against a value it must then give (every barrier removed against the
                           stated maximum; full access against the total). Usually "identical", with a ROUNDING if needed.
"Patient" below means one unit of the model's output: a simulated patient, or for a cohort or arithmetic model one cell
(a country and diagnosis, a cycle). For such a model set UNIT = "cell", so the output says "cells" and not "patients";
N and SEED are then not used by the model, and the output counts the cells that were compared.

The test runs the model with the intervention taken away (every exposure at zero, the risk factor at its reference level,
the effect of the strategy at zero, the treatment never given) and the comparator, on the SAME simulated patients and the
same random numbers, and compares them patient by patient. The tolerance is written in decisions.md before the first run
and is not changed to make the test pass. It takes one of three forms:

    TOLERANCE = 0.05               the mean difference in OUTCOME may be at most this (in the units of the outcome);
                                   other columns are reported, not tested
    TOLERANCE = {"cost": 1.0, "qalys": 0.001}     a limit on the mean difference for each column named
    TOLERANCE = "identical"        every column the two runs share must be equal for every patient. Equal means exactly
                                   equal, unless ROUNDING is set: the largest difference in one patient's value that
                                   still counts as equal (for sums added up in another order), written in decisions.md too

The two run functions return one value per patient: a numpy array (one outcome), or a dictionary of arrays, one for each
column the model writes (cost, QALYs, every counter). An engine started from templates/engine-patient.py or
templates/engine-cohort.py returns them in this form: the head of each file gives the lines that go here.

The size of the sample. A test that asks "is every patient identical?" finds a fault within the first few hundred
patients it touches, so it need not run on the whole base case: a smaller N makes the full check much shorter. But a
small sample may hold none of the events the test is about (no fatal bleed, nobody whose treatment wears off), and
then the test passes whether or not the model is right. So when N is made smaller, say what the test is about in
events() and how many of each the sample must hold in MIN_EVENTS. Measure each count on the sample before choosing N.
The test then fails, saying the sample is too small, when a count falls below its minimum; it never passes on an
empty sample. Show again that the test can fail on the smaller sample (playbooks/5-verify.md, "Smaller samples").

Audit of a legacy model. The test is run on the model as built, and a failure is a finding to report, not a fault to
correct (playbooks/route-legacy.md). A check that fails would stop every save, so write the result down in RECORDED once
it is known and entered in the findings register. From then on the check passes while the model still gives exactly
that recorded result, says each time that the null test itself does not pass, and fails if anything else differs or if
the recorded difference is gone. When the lead has a correction built, give the corrected model its own copy of this
check, without RECORDED. The same is done outside an audit when the lead decides to accept a result that does not pass:
the decision and its reason go in decisions.md and in reports/null-tests.csv, and the result goes in RECORDED.

    python checks/full/N_null_test.py              run the test; writes reports/validation/N_null_test.csv
    python checks/full/N_null_test.py --self-test  show that the test can fail (runs on a toy model, no project code)

Exit code 0 when the test passes, or when it fails exactly as recorded. 1 otherwise.
Uses only numpy.
"""
import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

N, SEED = 500_000, 2020
UNIT = "patient"             # what one value of the output stands for: "patient", or "cell" for a cohort or arithmetic model
ERR = "chance error" if UNIT == "patient" else "spread across cells, which are not independent draws:"
KIND = None                  # TODO: "same engine", "outside comparator" or "identity" (above), as in reports/null-tests.csv
TOLERANCE = None             # TODO: a number, a dictionary or "identical" (above); written in decisions.md before the first run
OUTCOME = "life expectancy"  # TODO: the main outcome, in words. For a dictionary of columns: the name of the main column
ROUNDING = 0.0               # with "identical": 0.0 means exactly equal; otherwise the largest difference per patient that counts as equal
RECORDED = None              # TODO, only for a legacy model as built, or a result the lead has decided to accept: that result, e.g.
#                              {"finding": 5, "differs": {"count_major_bleeds": -0.0219}, "within": 1e-9}
#                              the columns that fail and the mean difference (comparator minus model) of each


def run_comparator(n, seed):
    """TODO: the comparator, one value per patient (an array, or a dictionary of arrays). For a life table or a
    general-population run: the engine's own general-population strategy on the same patients."""
    raise NotImplementedError("fill in run_comparator in checks/full/N_null_test.py")


def run_null(n, seed, off=()):
    """TODO: the model with the intervention removed, on the same patients and seed as run_comparator, in the same form.
    `off` lists mechanisms switched off, for the decomposition below (for example "disease at entry", "new cardiac
    disease", "a calibration factor"); with off=() the model is as it is in the project."""
    raise NotImplementedError("fill in run_null in checks/full/N_null_test.py")


MIN_EVENTS = {}              # with a smaller N: the least number of each event the sample must hold, e.g. {"fatal major bleeds": 30}


def events(comparator, null):
    """Optional, with MIN_EVENTS: how many of each event this test is about the sample holds, counted from the two runs,
    for example {"fatal major bleeds": int(comparator["fatal_bleed"].sum())}. An event not returned counts as none."""
    return {}


def also_recorded(comparator, null):
    """Optional, with RECORDED: further facts about the recorded difference that must stay true (for example "the counter
    is 1 higher in exactly the patients who die of the event"). Return a list of problems in words; empty if all hold."""
    return []


# Optional: the mechanisms to switch off one at a time to show what a failing loss is made of (see the playbook).
MECHANISMS = []              # TODO, for example ["disease at entry", "new cardiac disease", "new second cancer"]


def columns(x, outcome):
    return {k: np.asarray(v, dtype=float) for k, v in x.items()} if isinstance(x, dict) else {outcome: np.asarray(x, dtype=float)}


def compare(comparator, null, outcome, rounding=0.0):
    """For each column the two runs share: how many patients differ, and the mean and standard error of comparator - null,
    worked out patient by patient (the two runs share patients)."""
    comp, nul = columns(comparator, outcome), columns(null, outcome)
    rows = []
    for name in comp:
        if name not in nul:
            continue
        d = comp[name] - nul[name]
        rows.append({"column": name, "patients": len(d), "patients_differing": int((np.abs(d) > rounding).sum() + np.isnan(d).sum()),
                     "mean_comparator": float(comp[name].mean()), "mean_intervention_removed": float(nul[name].mean()),
                     "mean_difference": float(d.mean()), "se_difference": float(d.std(ddof=1) / np.sqrt(len(d))) if len(d) > 1 else 0.0})
    only = sorted(set(comp) ^ set(nul))
    return rows, only


def failing(rows, tolerance, outcome):
    """The columns outside the tolerance, with the reason for each."""
    if tolerance == "identical":
        return {r["column"]: f"{r['patients_differing']} of {r['patients']} differ (mean difference {r['mean_difference']:+.6g})"
                for r in rows if r["patients_differing"]}
    limits = tolerance if isinstance(tolerance, dict) else {outcome: tolerance}
    by = {r["column"]: r for r in rows}
    out = {}
    for name, limit in limits.items():
        if name not in by:
            out[name] = "the runs do not report this column"
        elif abs(by[name]["mean_difference"]) > limit:
            out[name] = f"mean difference {by[name]['mean_difference']:+.6g} ({ERR} {by[name]['se_difference']:.3g}) is outside the tolerance of {limit}"
    return out


KINDS = ("same engine", "outside comparator", "identity")


def run(comparator_fn, null_fn, tolerance, mechanisms=(), n=N, seed=SEED, outcome=OUTCOME, recorded=None, also=None, write=None, rounding=0.0,
        kind="outside comparator", unit="patient", events_fn=None, min_events=None):
    if kind not in KINDS:
        print(f"PROBLEM: KIND is {kind!r}: set it to one of {', '.join(KINDS)}, as decided in reports/null-tests.csv")
        print("FAIL: 1 problems")
        return 1
    if kind == "same engine" and tolerance != "identical":
        print(f"PROBLEM: both sides are runs of the same engine, so the tolerance is \"identical\", not {tolerance!r}: "
              "a limit on an average cannot see a counter that is wrong in a few patients")
        print("FAIL: 1 problems")
        return 1
    comp, null = comparator_fn(n, seed), null_fn(n, seed)
    rows, only = compare(comp, null, outcome, rounding)
    by = {r["column"]: r for r in rows}
    for r in rows:
        if r["column"] == outcome or r["patients_differing"]:
            print(f"{r['column']}: comparator {r['mean_comparator']:.6g}, intervention removed {r['mean_intervention_removed']:.6g}; "
                  f"difference {r['mean_difference']:+.6g} ({ERR} {r['se_difference']:.3g}); {r['patients_differing']} of {r['patients']} {unit}s differ")
    sizes = sorted({r["patients"] for r in rows})     # counted from what the runs returned, not from N
    size = f"{sizes[0]:,} {unit}s" if len(sizes) == 1 else f"{sum(r['patients'] for r in rows):,} {unit}s in all ({sizes[0]:,} to {sizes[-1]:,} a column)"
    print(f"{len(rows)} columns compared on {size}; {sum(1 for r in rows if r['patients_differing'])} differ in at least one {unit}.")
    if write:
        Path(write).parent.mkdir(parents=True, exist_ok=True)
        with open(write, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["column"])
            w.writeheader(); w.writerows(rows)
    problems, short = [], []
    if min_events:                                  # a sample that holds too few of the events the test is about decides nothing
        held = (events_fn or (lambda a, b: {}))(comp, null)
        print("Events in the sample: " + "; ".join(f"{name} {int(held.get(name, 0)):,} (at least {least:,} needed)" for name, least in min_events.items()))
        short = [f"the sample holds {int(held.get(name, 0)):,} {name}, fewer than the {least:,} this test needs: it would pass whether or "
                 f"not the model is right. Use a larger sample (N is {n:,}) and measure the count again"
                 for name, least in min_events.items() if held.get(name, 0) < least]
    if only:
        problems.append("columns reported by one run and not the other: " + ", ".join(only))
    if tolerance is None:
        problems.append("TOLERANCE is not set: write it in decisions.md before the first run, then put it here")
        fails = {}
    else:
        fails = failing(rows, tolerance, outcome)
    if fails and mechanisms and outcome in by:      # what the loss is made of: one mechanism off at a time, same patients
        gap = by[outcome]["mean_difference"]
        print("What the difference is made of (the pieces overlap, so they do not add up exactly):")
        for m in mechanisms:
            r = {x["column"]: x for x in compare(comp, null_fn(n, seed, off=(m,)), outcome, rounding)[0]}[outcome]
            print(f"  with {m} switched off: {r['mean_difference']:+.6g} ({ERR} {r['se_difference']:.3g}); change {gap - r['mean_difference']:+.6g}")
    if recorded is None:
        problems += [f"the null test fails: {name}: {why}" for name, why in fails.items()]
        verdict = "The null test passes." if not fails and tolerance is not None else "The null test does not pass."
    else:
        within = recorded.get("within", 1e-9)
        expected = recorded.get("differs", {})
        print(f"The null test does not pass on the model as built (finding {recorded.get('finding', '?')}). "
              "Testing that the recorded result still holds:")
        for name in sorted(set(fails) | set(expected)):
            if name not in expected:
                problems.append(f"{name} now fails and is not in the recorded result: {fails[name]}")
            elif name not in fails:
                problems.append(f"{name} is recorded as failing and now passes: the engine or the inputs changed; if a correction was built, test the corrected model in its own check")
            elif abs(by[name]["mean_difference"] - expected[name]) > within:
                problems.append(f"{name}: recorded mean difference {expected[name]:+.6g}, now {by[name]['mean_difference']:+.6g}")
        problems += list((also or (lambda a, b: []))(comp, null))
        verdict = "The recorded result holds." if not problems else "The recorded result no longer holds."
    if short:
        problems += short
        if verdict in ("The null test passes.", "The recorded result holds."):
            verdict = "The null test is not decided: the sample is too small."
    for p in problems:
        print("PROBLEM:", p)
    print(verdict)
    print("PASS" if not problems else f"FAIL: {len(problems)} problems")
    return 0 if not problems else 1


def self_test():
    """Toy models with known answers: the test must pass where the model returns its comparator, fail where it does not,
    and, with a recorded result, pass only while exactly that result holds."""
    rng = np.random.default_rng

    def comparator(n, seed):
        return rng(seed).normal(80.0, 10.0, n)

    def returns_comparator(n, seed, off=()):
        return comparator(n, seed)                                   # the same patients: identical

    def loses_years(n, seed, off=()):
        x = comparator(n, seed).copy()
        if "disease" not in off:
            x -= 0.4                                                 # a loss that survives with no intervention
        return x

    def comparator_table(n, seed):
        g = rng(seed)
        return {"cost": g.gamma(2.0, 1000.0, n), "qalys": g.normal(20.0, 3.0, n), "bleeds": g.poisson(3.0, n).astype(float)}

    def same_table(n, seed, off=()):
        return comparator_table(n, seed)

    def one_counter_off(n, seed, off=()):                            # cost and QALYs equal; one counter 1 higher in some patients
        t = comparator_table(n, seed)
        t["bleeds"] = t["bleeds"] + (np.arange(n) % 50 == 0)
        return t

    def last_digits_off(n, seed, off=()):                            # every value differs by 1e-10
        return {k: v + 1e-10 for k, v in comparator_table(n, seed).items()}

    def cost_off_too(n, seed, off=()):
        t = one_counter_off(n, seed)
        t["cost"] = t["cost"] + 5.0
        return t
    n = 50_000
    rec = {"finding": 5, "differs": {"bleeds": -0.02}, "within": 1e-9}
    cases = [("a model that returns its comparator (must pass)", lambda: run(comparator, returns_comparator, 0.05, n=n), 0),
             ("a model that loses 0.4 years with no intervention (must fail; the decomposition finds the cause)",
              lambda: run(comparator, loses_years, 0.05, mechanisms=["disease"], n=n), 1),
             ("every column identical for every patient (must pass)", lambda: run(comparator_table, same_table, "identical", n=n, outcome="cost"), 0),
             ("averages agree but one counter differs in some patients, tolerance 'identical' (must fail)",
              lambda: run(comparator_table, one_counter_off, "identical", n=n, outcome="cost"), 1),
             ("every value differs by 1e-10, tolerance 'identical' (must fail: identical means exactly equal)",
              lambda: run(comparator_table, last_digits_off, "identical", n=n, outcome="cost"), 1),
             ("the same with a rounding of 1e-9 written down (must pass)",
              lambda: run(comparator_table, last_digits_off, "identical", n=n, outcome="cost", rounding=1e-9), 0),
             ("the same, with limits on the mean of cost and QALYs only (must pass: this tolerance cannot see the counter)",
              lambda: run(comparator_table, one_counter_off, {"cost": 1.0, "qalys": 0.001}, n=n, outcome="cost"), 0),
             ("legacy model: the counter differs exactly as recorded (must pass, and say the null test does not)",
              lambda: run(comparator_table, one_counter_off, "identical", n=n, outcome="cost", recorded=rec), 0),
             ("legacy model: something else differs as well (must fail)",
              lambda: run(comparator_table, cost_off_too, "identical", n=n, outcome="cost", recorded=rec), 1),
             ("legacy model: the recorded difference is gone (must fail)",
              lambda: run(comparator_table, same_table, "identical", n=n, outcome="cost", recorded=rec), 1),
             ("legacy model: a further recorded fact no longer holds (must fail)",
              lambda: run(comparator_table, one_counter_off, "identical", n=n, outcome="cost", recorded=rec, also=lambda a, b: ["planted"]), 1),
             ("no tolerance written down (must fail)", lambda: run(comparator, returns_comparator, None, n=n), 1),
             ("two runs of the same engine with a limit on the mean instead of 'identical' (must fail before anything is run)",
              lambda: run(comparator_table, one_counter_off, {"cost": 1.0}, n=n, outcome="cost", kind="same engine"), 1),
             ("two runs of the same engine, 'identical', every column equal (must pass)",
              lambda: run(comparator_table, same_table, "identical", n=n, outcome="cost", kind="same engine"), 0),
             ("the kind of null test not stated (must fail)", lambda: run(comparator, returns_comparator, 0.05, n=n, kind=None), 1),
             ("a smaller sample that holds enough of the event the test is about, every column identical (must pass)",
              lambda: run(comparator_table, same_table, "identical", n=2_000, outcome="cost", kind="same engine",
                          events_fn=lambda a, b: {"patients with 8 or more bleeds": int((a["bleeds"] >= 8).sum())}, min_events={"patients with 8 or more bleeds": 10}), 0),
             ("a sample too small to hold the event, every column identical (must fail: it would pass whatever the model did)",
              lambda: run(comparator_table, same_table, "identical", n=200, outcome="cost", kind="same engine",
                          events_fn=lambda a, b: {"patients with 8 or more bleeds": int((a["bleeds"] >= 8).sum())}, min_events={"patients with 8 or more bleeds": 10}), 1),
             ("the smaller sample still finds the planted fault (must fail)",
              lambda: run(comparator_table, one_counter_off, "identical", n=2_000, outcome="cost", kind="same engine",
                          events_fn=lambda a, b: {"patients with 8 or more bleeds": int((a["bleeds"] >= 8).sum())}, min_events={"patients with 8 or more bleeds": 10}), 1)]
    good = True
    for name, case, want in cases:
        print("---", name)
        got = case()
        good &= got == want
        if got != want:
            print(f"UNEXPECTED: exit code {got}, expected {want}")
    print("self-test:", "the test passes where it should and fails where it should" if good else "THE SELF-TEST FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    if "--self-test" in sys.argv[1:]:
        sys.exit(self_test())
    out = ROOT / "reports" / "validation" / (Path(__file__).stem + ".csv")
    sys.exit(run(run_comparator, run_null, TOLERANCE, MECHANISMS, recorded=RECORDED, also=also_recorded if RECORDED else None, write=out,
                 rounding=ROUNDING, kind=KIND, unit=UNIT, events_fn=events, min_events=MIN_EVENTS))
