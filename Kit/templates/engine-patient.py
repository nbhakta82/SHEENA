#!/usr/bin/env python3
"""A starter for a patient-level engine (a microsimulation in cycles). Copy it to engine/model.py and replace the
example with the model signed at Gate 2. See playbooks/4-build.md, step 1, and AGENTS.md, "How the engine is written".

What is here is the part of an engine that is the same in every project, working and tested, around a small example:
three states (Well, Ill, Dead), two strategies, one option. The example holds no clinical number: every value is read
by name from inputs/parameters.csv, and the engine refuses to run on a table that lacks one of them. The example is
there to be replaced, not adapted to: it is nobody's model.

Before anything else, read reports/structure.md and inputs/structure.csv beside this file and say to the lead where
the signed structure differs from what the starter assumes (below). Then replace, in this order:

    STATES       the states, in the order of their numbers in inputs/states.csv (the engine refuses if they differ)
    STRATEGIES   the strategies, each with what the compiled code needs to know about it
    USES         every value the engine reads, by its name in inputs/parameters.csv
    OPTIONS      each named option with a sentence saying what it does; all are off unless a run names them
    ONCE, PER_CYCLE   how many random numbers a patient draws at entry and in each cycle
    chances()    the chances, for one patient in one cycle, of each state at the cycle's end
    patient()    one patient from entry to death or the horizon: what is counted, and when
    COLUMNS      what is kept for each patient
    the last part of the file, "The example's own test": delete it; the project's checks take its place

Keep, inside patient(): every random number taken with draw(), never from `u` directly; bad(row) counted after each
call of chances(); and the two lines that end the cycle, which count a cycle that drew another number of numbers.

What stays as it is: each patient's own stream of random numbers; values read and replaced by name, with an unknown
name refused; scenarios from inputs/scenarios.csv; options by name; discounting; time within a cycle; every strategy
on the same simulated patients; the count of problems; the draws of the probabilistic analysis; the tables of results;
the run's row in the run log.

What the starter assumes, and the models it does not fit:
  - Time moves in cycles of one fixed length, and a patient is in one state in each cycle. A model in continuous time
    (each event at its own drawn time: a discrete-event simulation) needs another loop; only the plumbing here applies.
  - Patients do not affect one another. A queue for a scarce resource, or infection passing between people, cannot be
    simulated one patient at a time.
  - A patient's history is carried by variables inside patient() (time since an event, a count of events, a dose).
    That fits; write each as a variable beside `state`, as `became_ill` is.
  - A decision tree, or a model worked out from survival curves, is arithmetic: start from templates/engine-cohort.py.

Random numbers. Patient i has the stream numpy.random.default_rng([seed, i]): its own, whatever the number of patients
or of processor cores. Every strategy and scenario is run on the same seed, so they follow the same simulated patients.
patient() takes its numbers one at a time with draw(), in order, and every cycle draws exactly PER_CYCLE numbers
whether it needs them or not: that keeps two strategies reading the same number at the same moment, and a cycle that
draws another count is reported as a problem. Making the streams takes 7 to 9 seconds for each million patients on a
laptop (most of it in setting up each patient's generator), more than the simulation itself. The streams of a run
are kept while they fit in KEPT_NUMBERS, so the scenarios of a run and the draws of a probabilistic analysis on the
same patients make them once. The starter runs on one processor core. Since a patient's result does not depend on
the block it is simulated in, the blocks can be given to several cores without changing any number; do that when a
measurement says the time matters, and test it as step 2 says (the same result on one core and on all). Measure before
changing any of it (playbooks/4-build.md, step 3).

Problems. The engine counts chances that are not chances (below 0, above 1, not adding up to 1, not a number) and
patients who drew another count of random numbers than was set. A run from the command line that counts any writes
nothing and is not entered in the run log: its numbers are not results.

To hook the Kit's two checks to this engine (checks/full/, started from templates/own-stream-check.py and
templates/null-test-check.py), fill their TODOs with:

    from engine.model import run, streams_used
    def used(n, seed): return streams_used(n, seed)
    REFERENCE = lambda n, seed, length: np.array([np.random.default_rng([seed, i]).random(length) for i in range(n)])

    (a patient who has died stops drawing: the rest of that patient's row is "not a number", which the check reads so)

    def run_comparator(n, seed): return run("comparator", n, seed).patients
    def run_null(n, seed, off=()): return run("intervention", n, seed, settings={...}).patients    # the effect removed

    python engine/model.py --run base-v1 --patients 100000        every strategy; writes runs/base-v1/ and the run log
    python engine/model.py --run scenarios-v1 --patients 100000 --scenario "one,another,one+another"
                                                                  several scenarios in one run, one table of results
    python engine/model.py --run psa-v1 --patients 10000 --draws 1000
The run log calls a run with --draws probabilistic, one with --scenario scenarios, and any other the base case;
--analysis names another kind (one-way, diagnostic, other).
    python engine/model.py --self-test                            the example's own test (delete with the example)

Uses numpy and numba, and tools/kit_common.py.
"""
import argparse
import csv
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import kit_common as k  # noqa: E402

# ---------------------------------------------------------------- the example: replace with the signed model
STATES = ("Well", "Ill", "Dead")                    # in the order of `code` in inputs/states.csv, from 0
WELL, ILL, DEAD = range(len(STATES))
N_STATES = len(STATES)

STRATEGIES = {"comparator": 0, "intervention": 1}   # the number is what the compiled code is given (here: treated or not)
COMPARATOR = "comparator"                           # the strategy the others are compared with

USES = ("p_start_ill", "p_well_ill", "p_well_dead", "p_ill_well", "p_ill_dead", "rr_ill_treated",
        "c_well", "c_ill", "c_treatment", "c_becoming_ill", "u_well", "u_ill",
        "cycle_years", "horizon_years", "discount_costs", "discount_effects")
# Each name of USES, in capitals, is the place of its value in the row of values `v` the compiled code is given:
# v[P_WELL_ILL] is the value called p_well_ill in inputs/parameters.csv.
globals().update({name.upper(): i for i, name in enumerate(USES)})

OPTIONS = {"no_recovery": "A patient who is ill never returns to well: the chance of recovery is added to staying ill."}
globals().update({name.upper(): i for i, name in enumerate(OPTIONS)})

ONCE = 1                 # random numbers a patient draws once, at entry
PER_CYCLE = 1            # random numbers a patient draws in each cycle, always, used or not
WITHIN_CYCLE = "half-cycle"      # the lead's choice at Gate 2 (reports/structure.md, "Time within a cycle"): half-cycle, simpson or none
COLUMNS = ("cost", "qalys", "life_years", "became_ill", "end_state")       # kept for each patient, in the order patient() writes them
RESULTS = ("cost", "qalys", "life_years", "became_ill")                    # the columns whose averages are reported


@njit
def chances(state, cycle, v, treated, opt, row):
    """The chances, for a patient in `state` at the start of `cycle`, of each state at its end, written into `row`.
    The simulation calls this, and the checks call it directly (moves(), below). `cycle` is here for chances that
    change with age or with time; the example does not use it."""
    for j in range(N_STATES):
        row[j] = 0.0
    if state == WELL:
        row[ILL] = v[P_WELL_ILL] * v[RR_ILL_TREATED] if treated == 1 else v[P_WELL_ILL]  # noqa: F821
        row[DEAD] = v[P_WELL_DEAD]  # noqa: F821
        row[WELL] = 1.0 - row[ILL] - row[DEAD]
    elif state == ILL:
        row[DEAD] = v[P_ILL_DEAD]  # noqa: F821
        if opt[NO_RECOVERY] == 0:  # noqa: F821
            row[WELL] = v[P_ILL_WELL]  # noqa: F821
        row[ILL] = 1.0 - row[DEAD] - row[WELL]
    else:
        row[DEAD] = 1.0


@njit
def patient(u, seen, v, treated, opt, weight, d_cost, d_effect, n_cycles, row, at, out):
    """One patient from entry to death or the horizon. `u` is the patient's own stream. The patient's state is looked
    at n_cycles + 1 times, at the start and at the end of each cycle; what a state adds at each look is weighted by
    `weight` (time within a cycle) and discounted by `d_cost` and `d_effect`. Writes the patient's values into `out`, in
    the order of COLUMNS, and returns the number of problems."""
    at[0] = 0
    at[1] = 0
    problems = 0
    cost = 0.0
    qalys = 0.0
    life_years = 0.0
    became_ill = 0
    years = v[CYCLE_YEARS]  # noqa: F821
    if not (0.0 <= v[P_START_ILL] <= 1.0):  # noqa: F821
        problems += 1                                   # a chance at entry that is not a chance
    state = ILL if draw(u, at, seen) < v[P_START_ILL] else WELL  # noqa: F821
    for t in range(n_cycles + 1):
        if state == WELL:
            life_years += weight[t] * years
            qalys += weight[t] * years * d_effect[t] * v[U_WELL]  # noqa: F821
            cost += weight[t] * years * d_cost[t] * (v[C_WELL] + (v[C_TREATMENT] if treated == 1 else 0.0))  # noqa: F821
        elif state == ILL:
            life_years += weight[t] * years
            qalys += weight[t] * years * d_effect[t] * v[U_ILL]  # noqa: F821
            cost += weight[t] * years * d_cost[t] * v[C_ILL]  # noqa: F821
        if t == n_cycles or state == DEAD:
            break
        chances(state, t, v, treated, opt, row)
        problems += bad(row)
        new = pick(row, draw(u, at, seen))
        if state == WELL and new == ILL:                # an event: counted, and its cost paid as the cycle ends
            became_ill += 1
            cost += d_cost[t + 1] * v[C_BECOMING_ILL]  # noqa: F821
        state = new
        if at[0] != ONCE + (t + 1) * PER_CYCLE:
            problems += 1                               # the cycle drew another count of numbers than PER_CYCLE
    out[0] = cost
    out[1] = qalys
    out[2] = life_years
    out[3] = became_ill
    out[4] = state
    return problems


# ---------------------------------------------------------------- the same in every project
@njit
def draw(u, at, seen):
    """The patient's next random number. Each is handed out once, in the order of the stream. What is handed out is
    written into `seen` in the order of the asking, so that the check of the streams reads what the compiled code used
    and not what it was meant to use. Past the end of the stream it returns a number that is not a number, and the
    patient is counted as a problem. at[0] is the place in the stream, at[1] the number of numbers asked for."""
    i = at[0]
    at[0] = i + 1
    asked = at[1]
    at[1] = asked + 1
    if i >= u.shape[0]:
        return np.nan
    if asked < seen.shape[0]:
        seen[asked] = u[i]
    return u[i]


@njit
def pick(row, x):
    """The state the random number x chooses, each state with the chance `row` gives it."""
    total = 0.0
    last = 0
    for j in range(row.shape[0]):
        if row[j] > 0.0:
            total += row[j]
            last = j
            if x < total:
                return j
    return last


@njit
def bad(row):
    """1 if the chances are not chances: one below 0 or above 1, a total that is not 1 (to 1e-8), or one that is not a
    number. Written as what is sound, since every comparison with "not a number" is false."""
    total = 0.0
    for j in range(row.shape[0]):
        if not (0.0 <= row[j] <= 1.0):
            return 1
        total += row[j]
    return 0 if abs(total - 1.0) <= 1e-8 else 1


@njit
def simulate(streams, seen, record, v, treated, opt, weight, d_cost, d_effect, n_cycles, out):
    """Every patient of one block, one after another: fills `out` (one row for each patient, one column for each of
    COLUMNS) and returns the number of problems."""
    row = np.zeros(N_STATES)
    at = np.zeros(2, np.int64)
    problems = 0
    for i in range(streams.shape[0]):
        problems += patient(streams[i], seen[i if record == 1 else 0], v, treated, opt, weight, d_cost, d_effect, n_cycles, row, at, out[i])
        if at[0] > streams.shape[1]:
            problems += 1                               # the patient asked for more numbers than the stream holds
        elif at[1] < ONCE or (at[1] - ONCE) % PER_CYCLE != 0:
            problems += 1                               # the numbers asked for are not those of entry and of whole cycles
    return problems


BLOCK = 20_000           # patients simulated at a time, so the streams of a large run do not fill the memory
ENGINE_SETTINGS = {"within_cycle": k.WITHIN_CYCLE}     # settings a scenario may name that are not values of the table


class Run:
    """What one strategy gave: `patients` is {column: one value for each patient}, `problems` the count the engine
    reports (it must be 0), `values` the values it ran with, `used` the random numbers (only when asked for)."""

    def __init__(self, strategy, patients, problems, values, options, within_cycle, seed, used=None):
        self.strategy, self.patients, self.problems, self.values = strategy, patients, problems, values
        self.options, self.within_cycle, self.seed, self.used = options, within_cycle, seed, used
        self.n = len(patients[COLUMNS[0]])


def check_states():
    """The engine's states are those of inputs/states.csv, with the same numbers; refused otherwise."""
    with (ROOT / "inputs" / "states.csv").open(newline="", encoding="utf-8-sig") as f:
        table = {int(r["code"]): r["state"].strip() for r in csv.DictReader(f) if (r.get("code") or "").strip()}
    mine = dict(enumerate(STATES))
    if table != mine:
        raise ValueError(f"the engine's states are {mine} and inputs/states.csv has {table}: make them the same before a run")


def read_settings(scenario="", settings=None, options=(), drawn=None):
    """What a run is given, put together and checked: the values by name, the options switched on, and the method for
    time within a cycle. A scenario of inputs/scenarios.csv (or several joined by +) comes first; `settings` and
    `options` given to the run are added to it. `drawn` is one draw of the values (the probabilistic analysis): it takes
    the place of the table's values, and a scenario or a setting still replaces what it names. Refused: an unknown
    scenario, value or option."""
    over, on = ({}, set())
    if scenario:
        over, on = k.combine_scenarios(scenario, ROOT / "inputs" / "scenarios.csv")
    named = set(on) | set(options) | (k.scenario_options(scenario, ROOT / "inputs" / "scenarios.csv") if scenario else set())
    over.update(settings or {})
    on |= set(options)
    unknown = sorted(named - set(OPTIONS))             # switched on or off: a misspelt name set to off would pass unseen
    if unknown:
        raise KeyError(f"no option called {', '.join(unknown)}; the engine's options: {', '.join(OPTIONS) or 'none'}")
    within = str(over.pop("within_cycle", WITHIN_CYCLE))
    if within not in ENGINE_SETTINGS["within_cycle"]:
        raise ValueError(f"within_cycle is one of {', '.join(k.WITHIN_CYCLE)}, not {within!r}")
    values = k.parameter_values(USES, over, root=ROOT)          # refuses what is not known, whether or not there is a draw
    if drawn is not None:
        values = {name: (values[name] if name in over else drawn[name]) for name in USES}
    k.within_cycle_weights(horizon(values), within)    # refused here, before anything is run: a horizon or a method that cannot be
    return values, sorted(on), within


def horizon(values):
    """The number of cycles: the horizon divided by the length of a cycle, which must go into it a whole number of times."""
    n = values["horizon_years"] / values["cycle_years"]
    if abs(n - round(n)) > 1e-9 or n < 1:
        raise ValueError(f"the horizon ({values['horizon_years']} years) is not a whole number of cycles of {values['cycle_years']} years")
    return int(round(n))


KEPT = {}                        # the streams of the last runs, so that runs on the same patients do not make them again
KEPT_NUMBERS = 25_000_000        # the most random numbers kept (200 MB); a run whose streams do not fit keeps none


def streams(first, m, seed, length, keep=False):
    """The streams of patients first, first + 1, ... first + m - 1: one row for each, `length` numbers long. Nothing
    may write into what this returns: a block that is kept is handed out again."""
    key = (first, m, seed, length)
    if key in KEPT:
        return KEPT[key]
    out = np.empty((m, length))
    for j in range(m):
        out[j] = np.random.default_rng([seed, first + j]).random(length)
    if keep:
        while KEPT and sum(x.size for x in KEPT.values()) + out.size > KEPT_NUMBERS:
            KEPT.pop(next(iter(KEPT)))                  # the oldest goes first
        out.flags.writeable = False
        KEPT[key] = out
    return out


def arrays(values, on, within):
    """What the compiled code is given: the values in the order of USES, the options as 0 or 1, the weights of time
    within a cycle, the discount weights of costs and of effects, and the number of cycles."""
    n_cycles = horizon(values)
    return (np.array([values[name] for name in USES], dtype=np.float64),
            np.array([1 if name in on else 0 for name in OPTIONS] or [0], dtype=np.int64),
            np.array(k.within_cycle_weights(n_cycles, within), dtype=np.float64),
            np.array(k.discount_weights(n_cycles, values["cycle_years"], values["discount_costs"]), dtype=np.float64),
            np.array(k.discount_weights(n_cycles, values["cycle_years"], values["discount_effects"]), dtype=np.float64), n_cycles)


def run_all(strategies, n, seed, scenario="", settings=None, options=(), record=False, drawn=None):
    """Several strategies on the same n simulated patients: {strategy: Run}. The streams are made once and every
    strategy reads them. With record=True each Run also holds the random numbers its patients asked for, in the order
    of the asking, and "not a number" from where a patient stopped (for a few patients: it keeps them all in memory).
    `drawn` is one draw of the values, for the probabilistic analysis."""
    unknown = [s for s in strategies if s not in STRATEGIES]
    if unknown:
        raise KeyError(f"no strategy called {', '.join(unknown)}; the engine's strategies: {', '.join(STRATEGIES)}")
    check_states()
    values, on, within = read_settings(scenario, settings, options, drawn)
    v, opt, weight, d_cost, d_effect, n_cycles = arrays(values, on, within)
    length = ONCE + n_cycles * PER_CYCLE
    keep = n * length <= KEPT_NUMBERS
    out = {s: np.empty((n, len(COLUMNS))) for s in strategies}
    seen = {s: (np.full((n, length), np.nan) if record else None) for s in strategies}
    problems = dict.fromkeys(strategies, 0)
    spare = np.empty((1, length))
    for first in range(0, n, BLOCK):
        m = min(BLOCK, n - first)
        block = streams(first, m, seed, length, keep)
        for s in strategies:
            problems[s] += int(simulate(block, seen[s][first:first + m] if record else spare, 1 if record else 0, v, STRATEGIES[s], opt,
                                        weight, d_cost, d_effect, n_cycles, out[s][first:first + m]))
    return {s: Run(s, {c: out[s][:, j] for j, c in enumerate(COLUMNS)}, problems[s], values, on, within, seed, seen[s]) for s in strategies}


def run(strategy, n, seed, scenario="", settings=None, options=(), record=False, drawn=None):
    """One strategy on n simulated patients: a Run. settings={name: value} replaces values of the table for this run."""
    return run_all([strategy], n, seed, scenario, settings, options, record, drawn)[strategy]


def streams_used(n, seed, strategy=COMPARATOR, cycles=20):
    """For the check of the streams (templates/own-stream-check.py): the random numbers the first n patients asked for,
    in the order the compiled code took them: {"once": the numbers drawn at entry, "cycles": the numbers drawn in the
    first `cycles` cycles}. A patient who dies stops drawing: the rest of that row is "not a number". It is never filled
    from the stream, or the check would compare the stream with itself. The check needs some patients who drew every
    number: give fewer `cycles` where few patients live that long."""
    seen = run(strategy, n, seed, record=True).used
    return {"once": seen[:, :ONCE], "cycles": seen[:, ONCE:ONCE + cycles * PER_CYCLE]}


def moves(stay=False, **settings):
    """Every move the engine can make, as (from, to) in the names of inputs/states.csv: each move with a chance above
    zero in any cycle, for any strategy, with the options off and with each on. For the check that the engine's moves
    are exactly those of inputs/structure.csv (playbooks/4-build.md, step 2). stay=True includes staying in a state."""
    values, _, _ = read_settings(**settings)
    v = np.array([values[name] for name in USES], dtype=np.float64)
    row, found = np.zeros(N_STATES), set()
    switches = [[0] * max(len(OPTIONS), 1)] + [[1 if j == i else 0 for j in range(len(OPTIONS))] for i in range(len(OPTIONS))]
    for opt in switches:
        for treated in set(STRATEGIES.values()):
            for cycle in range(horizon(values)):
                for state in range(N_STATES):
                    chances(state, cycle, v, treated, np.array(opt, dtype=np.int64), row)
                    found |= {(STATES[state], STATES[j]) for j in range(N_STATES) if row[j] > 0 and (stay or j != state)}
    return found


def probabilistic(draws, patients, seed, scenario="", options=(), new_patients=False):
    """The probabilistic analysis: `draws` sets of values, each drawn from the distributions of inputs/parameters.csv
    (kit_common.draw_parameters) and given to every strategy on the same `patients` simulated patients. Returns one row
    for each draw and strategy, with the average of each column of RESULTS over the draw's patients, and the number of
    problems. A draw with a problem is not a result: when the count is above 0, none of the rows is to be used (a run
    from the command line then writes nothing). The same seed gives the same draws. Every draw follows the same patients unless new_patients=True (draw i then takes the seed plus i - 1): the
    chance error of the same patients is shared by all draws, shifting the mean and both limits together, and is
    reported beside the interval (playbooks/6-analyse.md, step 4, which also says how to choose the two numbers)."""
    rng = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(1,)))      # the draws' own stream, apart from every patient's
    rows, problems = [], 0
    for i in range(draws):
        drawn = k.draw_parameters(rng, USES, root=ROOT)
        runs = run_all(list(STRATEGIES), patients, seed + (i if new_patients else 0), scenario, options=options, drawn=drawn)
        for s, r in runs.items():
            problems += r.problems
            rows.append(dict(draw=i + 1, strategy=s, **{c: float(r.patients[c].mean()) for c in RESULTS}))
    return rows, problems


def over_draws(rows):
    """One row for each strategy over the draws: the average of each column of RESULTS, and the interval that holds 95%
    of the draws."""
    out = []
    for s in STRATEGIES:
        mine = [r for r in rows if r["strategy"] == s]
        row = {"strategy": s, "draws": len(mine)}
        for c in RESULTS:
            x = np.array([r[c] for r in mine])
            row.update({c: float(x.mean()), f"{c}_low": float(np.quantile(x, 0.025)), f"{c}_high": float(np.quantile(x, 0.975))})
        out.append(row)
    return out


def summary(runs):
    """One row for each strategy: the patients, and for each column of RESULTS its average and the chance error of the
    average (the standard error)."""
    rows = []
    for s, r in runs.items():
        row = {"strategy": s, "patients": r.n}
        for c in RESULTS:
            x = r.patients[c]
            row[c] = float(x.mean())
            row[f"{c}_se"] = float(x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 1 else 0.0
        rows.append(row)
    return rows


def increments(runs, comparator=COMPARATOR, unit="QALY"):
    """Each other strategy against the comparator, patient by patient: the difference in cost and in QALYs with its
    chance error (the strategies follow the same patients, so the error of the difference is that of the differences),
    and the result in words (kit_common.icer_text: "dominates", never a negative ratio). With three strategies or more,
    report the incremental analysis of kit_common.frontier as well (playbooks/6-analyse.md, "Incremental results")."""
    rows, base = [], runs[comparator].patients
    for s, r in runs.items():
        if s == comparator:
            continue
        dc, de = r.patients["cost"] - base["cost"], r.patients["qalys"] - base["qalys"]
        se = lambda d: float(d.std(ddof=1) / np.sqrt(len(d))) if len(d) > 1 else 0.0  # noqa: E731
        rows.append({"strategy": s, "against": comparator, "extra_cost": float(dc.mean()), "extra_cost_se": se(dc),
                     "extra_qalys": float(de.mean()), "extra_qalys_se": se(de), "result": k.icer_text(float(dc.mean()), float(de.mean()), unit)})
    return rows


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run every strategy on the same simulated patients and write the results.")
    ap.add_argument("--run", help="the run's name, with the version it is made from: base-v3")
    ap.add_argument("--patients", type=int)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--scenario", default="", help="a scenario of inputs/scenarios.csv; two joined by + are applied together; several separated by commas are each run")
    ap.add_argument("--options", default="", help="options switched on, separated by commas")
    ap.add_argument("--analysis", default="", choices=k.ANALYSES, help="the kind of run, for the run log, when it is not what --draws and --scenario say")
    ap.add_argument("--draws", type=int, default=0, help="the probabilistic analysis, with this many draws of --patients patients each")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--example-test", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.example_test:
        return example_test()
    try:
        return analysis(ap, a)
    except (KeyError, ValueError) as err:              # a name the engine does not know, a table it cannot run on
        print("Not run: " + str(err.args[0] if err.args else err))
        return 2


def analysis(ap, a):
    """The run the command line asked for."""
    if not a.run or not a.patients:
        ap.error("give the run a name and a number of patients: --run base-v1 --patients 100000")
    if not (ROOT / "inputs" / "parameters.csv").exists():
        print("This file runs from a project's engine/ folder: copy it to engine/model.py (playbooks/4-build.md).")
        return 2
    if k.RUN_LOG.exists():                             # before anything is run or written: a name used again would write over that run's tables
        with k.RUN_LOG.open(newline="", encoding="utf-8") as f:
            if any(r.get("run") == a.run for r in csv.DictReader(f)):
                raise ValueError(f"a run called {a.run!r} is in runs/run-log.csv already; give each run its own name ({a.run}-2), so that its tables are not written over")
    options = [x.strip() for x in a.options.split(",") if x.strip()]
    names = [x.strip() for x in a.scenario.split(",") if x.strip()] or [""]
    if a.draws and len(names) > 1:
        ap.error("the probabilistic analysis takes one scenario for each run")
    kind = a.analysis or ("probabilistic" if a.draws else "scenarios" if names != [""] else "base case")
    if kind == "base case" and (a.draws or names != [""]):
        raise ValueError("a base case has no scenario and no draws: leave --analysis out, and the run log will say what the run is")
    for name in names:                                 # every name, before anything is run: a wrong one would lose the runs made before it
        read_settings(name, options=options)
    folder = f"runs/{a.run}"
    t0 = time.time()
    if a.draws:
        rows, problems = probabilistic(a.draws, a.patients, a.seed, names[0], options)
        seconds = time.time() - t0
        if problems:
            return not_kept(problems, draws=True)
        k.expect_rows(len(rows), a.draws * len(STRATEGIES), "the draws of the probabilistic analysis")
        write(ROOT / folder / "draws.csv", rows)
        results = [dict(scenario=names[0] or "base case", **r) for r in over_draws(rows)]
        write(ROOT / folder / "results.csv", results)
        _, on, within = read_settings(names[0], options=options)
        k.record_run(a.run, kind, seconds, patients=a.patients, draws=a.draws, simulations=len(STRATEGIES), cores=1, strategy="; ".join(STRATEGIES),
                     settings=f"{names[0] or 'base case'}: options on: {', '.join(on) or 'none'}; time within a cycle: {within}; every draw on the same patients",
                     seed=a.seed, output_folder=folder, notes="engine problems 0")
        for r in results:
            print(f"{r['scenario']}, {r['strategy']}: cost {r['cost']:,.2f}, QALYs {r['qalys']:.4f} (averages of {a.draws:,} draws of {a.patients:,} patients)")
        print(f"{a.draws:,} draws of {a.patients:,} patients, {len(STRATEGIES)} strategies, {seconds:.1f} seconds; written to {folder}/; engine problems: 0")
        return 0
    rows, against, problems, said = [], [], 0, []
    for name in names:
        runs = run_all(list(STRATEGIES), a.patients, a.seed, name, options=options)
        problems += sum(r.problems for r in runs.values())
        rows += [dict(scenario=name or "base case", **r) for r in summary(runs)]
        if len(runs) > 1:
            against += [dict(scenario=name or "base case", **r) for r in increments(runs)]
        one = next(iter(runs.values()))
        said.append(f"{name or 'base case'}: options on: {', '.join(one.options) or 'none'}; time within a cycle: {one.within_cycle}")
    seconds = time.time() - t0
    if problems:
        return not_kept(problems)
    write(ROOT / folder / "results.csv", rows)
    if against:
        write(ROOT / folder / "increments.csv", against)
    k.record_run(a.run, kind, seconds, patients=a.patients, simulations=len(STRATEGIES) * len(names), cores=1, strategy="; ".join(STRATEGIES),
                 settings=" | ".join(said), seed=a.seed, output_folder=folder, notes="engine problems 0")
    for r in rows:
        print(f"{r['scenario']}, {r['strategy']}: cost {r['cost']:,.2f} (±{r['cost_se']:,.2f}), QALYs {r['qalys']:.4f} (±{r['qalys_se']:.4f})")
    print(f"{a.patients:,} patients, {len(STRATEGIES)} strategies, {len(names)} scenario{'s' if len(names) > 1 else ''}, {seconds:.1f} seconds; "
          f"written to {folder}/; engine problems: 0")
    return 0


def not_kept(problems, draws=False):
    """What a run from the command line says when the engine counted problems: its numbers are not results, so no table
    is written and no row is added to the run log."""
    print(f"PROBLEM: the engine counted {problems:,} problems: chances that are not chances (below 0, above 1, not adding up to 1, or not a "
          "number), or a patient who drew another count of random numbers than was set."
          + (" In a probabilistic analysis look first at chances that leave one state and are drawn apart: they can add up to more than 1 "
             "(playbooks/3-evidence.md, \"Probabilities that share a state\")." if draws else "")
          + " Nothing was written and the run is not in the run log: these are not results. Find the cause, then run again under the same name.")
    return 1


# ---------------------------------------------------------------- the example's own test: delete with the example
# Made-up numbers for the example, used only by this test. They stand for nothing.
EXAMPLE = {
    "inputs/states.csv": "code,state,legacy_name,strategy\n0,Well,,\n1,Ill,,\n2,Dead,,\n",
    "inputs/structure.csv": "from_state,to_state,driven_by,strategies\nWell,Ill,p_well_ill,\nWell,Dead,p_well_dead,\n"
                            "Ill,Well,p_ill_well,\nIll,Dead,p_ill_dead,\n",
    "inputs/scenarios.csv": "scenario,setting,value,reason,source\ncheap,c_treatment,100,test,made up\nstrict,option:no_recovery,on,test,made up\n"
                            "simpson,within_cycle,simpson,test,made up\nbroken,p_well_ill,0.99,test,made up\nmisspelt,option:no_recovry,off,test,made up\n",
    "inputs/parameters.csv": "name,label,group,value,unit,distribution,dist_p1,dist_p2\n" + "".join(f"{n},{n},example,{x},{u},{d},{a},{b}\n" for n, x, u, d, a, b in (
        ("p_start_ill", 0.2, "probability", "", "", ""), ("p_well_ill", 0.1, "probability", "beta", 10, 90), ("p_well_dead", 0.02, "probability", "", "", ""),
        ("p_ill_well", 0.05, "probability", "", "", ""), ("p_ill_dead", 0.15, "probability", "beta", 15, 85), ("rr_ill_treated", 0.6, "ratio", "lognormal", -0.5108, 0.1),
        ("c_well", 100, "cost", "", "", ""), ("c_ill", 2000, "cost", "gamma", 100, 20), ("c_treatment", 500, "cost", "", "", ""),
        ("c_becoming_ill", 3000, "cost", "", "", ""), ("u_well", 0.9, "utility", "", "", ""), ("u_ill", 0.6, "utility", "beta", 60, 40),
        ("cycle_years", 0.5, "years", "", "", ""), ("horizon_years", 20, "years", "", "", ""),
        ("discount_costs", 0.04, "rate per year", "", "", ""), ("discount_effects", 0.02, "rate per year", "", "", ""))),
}
NULL = {"rr_ill_treated": 1.0, "c_treatment": 0.0}      # the intervention taken away: no effect, no cost


def expected(values, treated, within):
    """What the example's averages must be, worked out without simulating: the shares in each state at each look,
    multiplied through. Written apart from the engine's own code, as arithmetic on a table of chances."""
    n = horizon(values)
    p_ill = values["p_well_ill"] * (values["rr_ill_treated"] if treated else 1.0)
    m = np.array([[1 - p_ill - values["p_well_dead"], p_ill, values["p_well_dead"]],
                  [values["p_ill_well"], 1 - values["p_ill_well"] - values["p_ill_dead"], values["p_ill_dead"]], [0, 0, 1.0]])
    share = np.array([1 - values["p_start_ill"], values["p_start_ill"], 0.0])
    w = k.within_cycle_weights(n, within)
    dc = k.discount_weights(n, values["cycle_years"], values["discount_costs"])
    de = k.discount_weights(n, values["cycle_years"], values["discount_effects"])
    cost = qalys = 0.0
    for t in range(n + 1):
        qalys += w[t] * values["cycle_years"] * de[t] * (share[0] * values["u_well"] + share[1] * values["u_ill"])
        cost += w[t] * values["cycle_years"] * dc[t] * (share[0] * (values["c_well"] + (values["c_treatment"] if treated else 0)) + share[1] * values["c_ill"])
        if t < n:
            cost += dc[t + 1] * share[0] * p_ill * values["c_becoming_ill"]
            share = share @ m
    return cost, qalys


def example_test():
    """Run inside a scratch project made by self_test(): the engine on the example's tables."""
    cases = []

    def ok(what, passed):
        cases.append(bool(passed))
        print(("ok       " if passed else "PROBLEM  ") + what)

    def refused(call):
        try:
            call()
        except (KeyError, ValueError) as err:
            return str(err)
        return ""

    def same(a, b):
        return all(np.array_equal(a.patients[c], b.patients[c]) for c in COLUMNS)

    def quiet(arguments):
        """A run from the command line: (its exit code, what it printed)."""
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = main(arguments)
        return code, said.getvalue()

    def in_log(run_name):
        with (ROOT / "runs" / "run-log.csv").open(newline="", encoding="utf-8") as f:
            return [r for r in csv.DictReader(f) if r["run"] == run_name]

    global BLOCK
    n, seed = 20_000, 11
    both = run_all(list(STRATEGIES), n, seed)
    comp, trt = both["comparator"], both["intervention"]
    ok("the engine reports no problems, and every patient ends in a state of the model",
       comp.problems == 0 and trt.problems == 0 and sum(int((comp.patients["end_state"] == s).sum()) for s in range(N_STATES)) == n)
    for name, r, treated in (("comparator", comp, False), ("intervention", trt, True)):
        for c, exact in zip(("cost", "qalys"), expected(r.values, treated, r.within_cycle)):
            x = r.patients[c]
            se = x.std(ddof=1) / np.sqrt(n)
            ok(f"{name}: the average {c} of {n:,} patients ({x.mean():,.4f}) is the value worked out without simulating ({exact:,.4f}) within chance error",
               abs(x.mean() - exact) < 4 * se)
    ok("the same seed gives the same patients; another seed gives others", same(comp, run("comparator", n, seed)) and not same(comp, run("comparator", n, seed + 1)))
    certain = {"p_start_ill": 0, "p_well_ill": 1, "p_well_dead": 0, "p_ill_well": 0, "p_ill_dead": 1, "rr_ill_treated": 1,
               "cycle_years": 1, "horizon_years": 2, "discount_costs": 0.05, "discount_effects": 0.02}
    sure = run_all(list(STRATEGIES), 50, seed, settings=certain)       # well for half a year, ill for a year from the end of year 1, then dead
    by_hand = {"comparator": (0.5 * 100 + 3000 / 1.05 + 2000 / 1.05, 0.5 * 0.9 + 0.6 / 1.02),
               "intervention": (0.5 * (100 + 500) + 3000 / 1.05 + 2000 / 1.05, 0.5 * 0.9 + 0.6 / 1.02)}
    ok("with every chance 0 or 1 each patient has exactly the cost and the QALYs worked out by hand: the move's cost paid as its cycle ends, "
       "costs and effects each discounted at their own rate",
       all(np.abs(sure[s].patients["cost"] - by_hand[s][0]).max() < 1e-9 and np.abs(sure[s].patients["qalys"] - by_hand[s][1]).max() < 1e-12
           and (sure[s].patients["life_years"] == 1.5).all() and (sure[s].patients["became_ill"] == 1).all() and (sure[s].patients["end_state"] == DEAD).all()
           and sure[s].problems == 0 for s in STRATEGIES))
    BLOCK, whole = 700, run("comparator", 2500, seed)
    KEPT.clear()
    parts = run("comparator", 2500, seed)              # four blocks, the last one short
    kept = run("comparator", 2500, seed)               # the same, from the streams kept
    BLOCK = 20_000
    ok("a patient's result does not depend on the block of patients it is simulated in, nor on whether the streams were kept",
       same(whole, parts) and same(parts, kept) and len(KEPT) >= 4)
    few = run("comparator", 150, seed)
    ok("a patient's result does not depend on how many patients are run", all(np.array_equal(few.patients[c], comp.patients[c][:150]) for c in COLUMNS))
    ok("with the intervention's effect and cost taken away it gives the comparator, patient by patient", same(comp, run("intervention", n, seed, settings=NULL)))
    ok("the intervention as it is differs from the comparator", not same(comp, trt))
    free = run("comparator", 2000, seed, settings={"c_well": 0, "c_ill": 0, "c_becoming_ill": 0})
    ok("costs of zero give a cost of zero", float(free.patients["cost"].max()) == 0.0)
    full = run("comparator", 2000, seed, settings={"u_well": 1, "u_ill": 1, "discount_effects": 0})
    ok("every utility at 1 and no discounting gives QALYs equal to life-years", np.allclose(full.patients["qalys"], full.patients["life_years"], rtol=0, atol=1e-9))
    alive = run("comparator", 2000, seed, settings={"p_well_dead": 0, "p_ill_dead": 0})
    ok("mortality of zero gives survival to the horizon", np.allclose(alive.patients["life_years"], alive.values["horizon_years"], rtol=0, atol=1e-9))
    plain, disc = run("comparator", 2000, seed, settings={"discount_costs": 0}), run("comparator", 2000, seed)
    ok("a discounted cost is never above the cost without discounting for any patient, and is below it on average",
       bool((disc.patients["cost"] <= plain.patients["cost"] + 1e-9).all()) and disc.patients["cost"].mean() < plain.patients["cost"].mean())
    strict = run("comparator", n, seed, options=["no_recovery"])
    ok("the option, switched on, changes the result; off, it is the base case",
       not same(comp, strict) and same(strict, run("comparator", n, seed, scenario="strict")) and strict.options == ["no_recovery"])
    never = {"p_start_ill": 0, "p_well_ill": 0}
    ok("the option changes nothing where nobody is ill", same(run("comparator", 2000, seed, settings=never), run("comparator", 2000, seed, settings=never, options=["no_recovery"])))
    cheap = run("intervention", 2000, seed, scenario="cheap")
    ok("a scenario of the table replaces the value it names, and two scenarios join",
       cheap.values["c_treatment"] == 100 and run("intervention", 200, seed, scenario="cheap+strict").options == ["no_recovery"])
    simpson = run("comparator", n, seed, scenario="simpson")
    exact = expected(simpson.values, False, "simpson")[1]
    ok("time within a cycle is a setting: Simpson's rule, and no correction, each give their own value",
       simpson.within_cycle == "simpson" and abs(simpson.patients["qalys"].mean() - exact) < 4 * simpson.patients["qalys"].std(ddof=1) / np.sqrt(n)
       and not same(comp, simpson) and not same(comp, run("comparator", n, seed, settings={"within_cycle": "none"})))
    ok("refused: an unknown option, an unknown value, an unknown scenario, an unknown strategy, an unknown method for time within a cycle",
       "no option called" in refused(lambda: run("comparator", 10, seed, options=["nope"]))
       and "no parameter called" in refused(lambda: run("comparator", 10, seed, settings={"p_nope": 1}))
       and "no scenario called" in refused(lambda: run("comparator", 10, seed, scenario="nope"))
       and "no strategy called" in refused(lambda: run("nope", 10, seed))
       and "within_cycle is one of" in refused(lambda: run("comparator", 10, seed, settings={"within_cycle": "life table"})))
    ok("refused: an option a scenario names that the engine does not have, though the scenario sets it to off; and a value that is not a number",
       "no option called no_recovry" in refused(lambda: run("comparator", 10, seed, scenario="misspelt"))
       and "not a number a model can run on" in refused(lambda: run("comparator", 10, seed, settings={"p_well_ill": float("nan")})))
    ok("refused: a horizon that is not a whole number of cycles", "whole number of cycles" in refused(lambda: run("comparator", 10, seed, settings={"horizon_years": 20.2})))
    wrong = run("comparator", 2000, seed, settings={"p_well_ill": 0.99})
    ok("chances that add up to more than 1 are counted as problems", wrong.problems > 0)
    ok("chances are sound only if each is from 0 to 1 and they add up to 1: one that is not a number, one below 0, and a total that is not 1 are each counted",
       bad(np.array([0.25, 0.75, 0.0])) == 0 and bad(np.array([np.nan, 0.5, 0.5])) == 1 and bad(np.array([0.5, 0.5, np.nan])) == 1
       and bad(np.array([-0.1, 0.6, 0.5])) == 1 and bad(np.array([0.5, 0.4, 0.0])) == 1)
    ok("a chance at entry that is not a chance is counted as a problem for every patient", run("comparator", 300, seed, settings={"p_start_ill": 1.5}).problems == 300)
    v, opt, weight, d_cost, d_effect, n_cycles = arrays(comp.values, [], comp.within_cycle)
    short = streams(0, 400, seed, ONCE + 4 * PER_CYCLE)
    over = simulate(short, np.empty((1, short.shape[1])), 0, v, 0, opt, weight, d_cost, d_effect, n_cycles, np.empty((400, len(COLUMNS))))
    lived = int((comp.patients["life_years"][:400] > 2.0).sum())           # alive after the fourth cycle of half a year: they ask for a fifth number
    ok(f"a patient who asks for more random numbers than the stream holds is counted as a problem ({over} of 400 patients on a stream of 4 cycles)",
       over == lived and 0 < over < 400)
    with (ROOT / "inputs" / "structure.csv").open(newline="", encoding="utf-8") as f:
        table = {(r["from_state"], r["to_state"]) for r in csv.DictReader(f)}
    ok("the moves the engine can make are exactly the moves of inputs/structure.csv", moves() == table)
    counted = run("comparator", 300, seed, settings={"within_cycle": "none"}, record=True)      # with no correction, life-years count the cycles begun
    asked = (~np.isnan(counted.used)).sum(axis=1)
    ref = np.array([np.random.default_rng([seed, i]).random(counted.used.shape[1]) for i in range(300)])
    drawn = ~np.isnan(counted.used)
    ok("the record of the numbers used holds what the compiled code asked for and no more: each patient's own stream in order, "
       "one number at entry and one for each cycle begun, and nothing after the patient has died",
       np.array_equal(counted.used[drawn], ref[drawn]) and np.array_equal(asked, ONCE + np.rint(counted.patients["life_years"] / 0.5).astype(int) * PER_CYCLE)
       and asked.min() < asked.max() == counted.used.shape[1] and not (drawn[:, 1:] & ~drawn[:, :-1]).any())
    u = streams_used(300, seed)
    ok("the check of the streams is given the numbers of entry and of the first 20 cycles, with no number where a patient had died",
       u["once"].shape == (300, ONCE) and u["cycles"].shape == (300, 20 * PER_CYCLE) and 30 <= int((~np.isnan(u["cycles"])).all(axis=1).sum()) < 300)
    import contextlib
    import io
    code = main(["--run", "example-v0", "--patients", "5000", "--seed", "3"])
    code_s = main(["--run", "example-scenarios-v0", "--patients", "2000", "--scenario", "cheap,strict,cheap+strict"])
    with (ROOT / "runs" / "example-scenarios-v0" / "results.csv").open(newline="", encoding="utf-8") as f:
        several = list(csv.DictReader(f))
    with (ROOT / "runs" / "run-log.csv").open(newline="", encoding="utf-8") as f:
        logged = [r for r in csv.DictReader(f) if r["run"] == "example-v0"]
    with (ROOT / "runs" / "example-v0" / "increments.csv").open(newline="", encoding="utf-8") as f:
        inc = list(csv.DictReader(f))
    ok("a run from the command line writes its results, the result in words, and its row of the run log",
       code == 0 and len(logged) == 1 and logged[0]["patients"] == "5000" and logged[0]["notes"].startswith("engine problems 0")
       and (ROOT / "runs/example-v0/results.csv").exists() and len(inc) == 1 and "per QALY gained" in inc[0]["result"])
    ok("several scenarios in one run give one table, a row for each scenario and strategy",
       code_s == 0 and [r["scenario"] for r in several] == ["cheap", "cheap", "strict", "strict", "cheap+strict", "cheap+strict"]
       and several[4]["cost"] == several[2]["cost"] and several[5]["cost"] != several[3]["cost"])      # the comparator has no treatment to make cheap
    ok("the run log says what each run is without being told: a base case, and scenarios",
       logged[0]["analysis"] == "base case" and in_log("example-scenarios-v0")[0]["analysis"] == "scenarios")
    code_b, said_b = quiet(["--run", "example-broken-v0", "--patients", "500", "--scenario", "cheap,broken"])
    ok("a run in which the engine counts problems writes nothing, is not entered in the run log, and says so",
       code_b == 1 and "Nothing was written" in said_b and not in_log("example-broken-v0") and not (ROOT / "runs/example-broken-v0").exists())
    code_b, said_b = quiet(["--run", "example-broken-psa-v0", "--patients", "200", "--draws", "5", "--scenario", "broken"])
    ok("the same for a probabilistic analysis with a problem in its draws",
       code_b == 1 and "Nothing was written" in said_b and not in_log("example-broken-psa-v0") and not (ROOT / "runs/example-broken-psa-v0").exists())
    code_b, said_b = quiet(["--run", "example-typo-v0", "--patients", "500", "--scenario", "cheap,nope"])
    ok("a list of scenarios with a name that does not exist is refused before any of them is run",
       code_b == 2 and "no scenario called 'nope'" in said_b and not (ROOT / "runs/example-typo-v0").exists())
    code_b, said_b = quiet(["--run", "example-mislabelled-v0", "--patients", "500", "--scenario", "cheap", "--analysis", "base case"])
    ok("a run of a scenario that is called a base case is refused", code_b == 2 and "a base case has no scenario" in said_b and not in_log("example-mislabelled-v0"))
    rows, problems = probabilistic(30, 2000, 5)
    again, _ = probabilistic(30, 2000, 5)
    KEPT.clear()
    remade, _ = probabilistic(30, 2000, 5)
    other, _ = probabilistic(30, 2000, 6)
    fresh, _ = probabilistic(30, 2000, 5, new_patients=True)
    ok("the probabilistic analysis: the same seed gives the same draws, with the streams kept or made again; another seed gives others; no draw has a problem",
       rows == again and rows == remade and rows != other and problems == 0 and len(rows) == 60)
    ok("new patients for each draw: the first draw is as before, every later one differs",
       fresh[:2] == rows[:2] and all(x != y for x, y in zip(fresh[2:], rows[2:])))
    one_draw = k.draw_parameters(np.random.default_rng(np.random.SeedSequence(5, spawn_key=(1,))), USES, root=ROOT)
    by_hand = run_all(list(STRATEGIES), 2000, 5, drawn=one_draw)
    ok("the first draw is a run of the engine on the first set of drawn values, and a scenario still replaces the value it names in a draw",
       all(abs(rows[j][c] - by_hand[s].patients[c].mean()) < 1e-12 for j, s in enumerate(STRATEGIES) for c in RESULTS)
       and one_draw["p_well_ill"] != 0.1 and one_draw["cycle_years"] == 0.5
       and run("intervention", 100, 5, scenario="cheap", drawn=one_draw).values["c_treatment"] == 100.0)
    code_p = main(["--run", "example-psa-v0", "--patients", "1000", "--draws", "40"])
    psa = in_log("example-psa-v0")
    with (ROOT / "runs" / "example-psa-v0" / "draws.csv").open(newline="", encoding="utf-8") as f:
        n_draws = len(list(csv.DictReader(f)))
    ok("the probabilistic analysis from the command line writes its draws, their summary, and its row of the run log (patients for each draw, draws, and strategies)",
       code_p == 0 and n_draws == 80 and len(psa) == 1 and psa[0]["draws"] == "40" and psa[0]["patients"] == "1000" and psa[0]["simulations"] == "2"
       and psa[0]["analysis"] == "probabilistic"
       and (ROOT / "runs/example-psa-v0/results.csv").read_text(encoding="utf-8").startswith("scenario,strategy,draws,cost,cost_low,cost_high"))
    code_r, said_r = quiet(["--run", "example-refused-v0", "--patients", "100", "--options", "nope"])
    ok("a run from the command line that names an unknown option is refused in a sentence, and leaves no row in the run log",
       code_r == 2 and said_r.startswith("Not run: no option called nope") and not in_log("example-refused-v0") and not (ROOT / "runs/example-refused-v0").exists())
    before = (ROOT / "runs/example-v0/results.csv").read_text(encoding="utf-8")
    code_again, said_again = quiet(["--run", "example-v0", "--patients", "50"])
    ok("a run's name used a second time is refused before anything is run, and the first run's tables are as they were",
       code_again == 2 and "is in runs/run-log.csv already" in said_again and (ROOT / "runs/example-v0/results.csv").read_text(encoding="utf-8") == before)
    table = (ROOT / "inputs" / "parameters.csv").read_text(encoding="utf-8")
    (ROOT / "inputs" / "parameters.csv").write_text("".join(x for x in table.splitlines(True) if not x.startswith("p_ill_dead,")), encoding="utf-8")
    ok("refused: a table of values that lacks one the engine reads", "no value called 'p_ill_dead'" in refused(lambda: run("comparator", 10, seed)))
    (ROOT / "inputs" / "parameters.csv").write_text(table, encoding="utf-8")
    (ROOT / "inputs" / "states.csv").write_text(EXAMPLE["inputs/states.csv"].replace("1,Ill", "1,Sick"), encoding="utf-8")
    ok("refused: states that are not those of inputs/states.csv", "make them the same" in refused(lambda: run("comparator", 10, seed)))
    (ROOT / "inputs" / "states.csv").write_text(EXAMPLE["inputs/states.csv"], encoding="utf-8")
    print(f"{sum(cases)} of {len(cases)} cases pass.")
    return 0 if all(cases) else 1


def scratch_project(engine_files):
    """A scratch project with the example's tables, the Kit's tools and the engine files given ({name in engine/: text})."""
    import shutil
    import tempfile
    d = Path(tempfile.mkdtemp(prefix="sheena-engine-"))
    shutil.copytree(ROOT / "tools", d / "tools", ignore=shutil.ignore_patterns("__pycache__", "publish"))
    for name, text in EXAMPLE.items():
        (d / name).parent.mkdir(parents=True, exist_ok=True)
        (d / name).write_text(text, encoding="utf-8")
    (d / "engine").mkdir()
    for name, text in engine_files.items():
        (d / "engine" / name).write_text(text, encoding="utf-8")
    return d


def self_test():
    """The example in a scratch project: its own cases, then the Kit's check of the streams and its null test, hooked
    to it as the header says, which must pass; and the same two checks on an engine with a fault, which must fail."""
    import shutil
    import subprocess
    me = Path(__file__).read_text(encoding="utf-8")
    d = scratch_project({"model.py": me})
    failed = []

    def step(what, command, expect=0, says=""):
        r = subprocess.run([sys.executable] + command, cwd=d, capture_output=True, text=True)
        good = r.returncode == expect and says in r.stdout       # a check that must fail must fail by its own verdict, not by stopping
        print(("ok       " if good else "PROBLEM  ") + what)
        if not good:
            failed.append(what)
            print("\n".join("    " + x for x in (r.stdout + r.stderr).strip().splitlines()[-12:]))
        return r

    try:
        r = step("the example's own cases", ["engine/model.py", "--example-test"])
        print("\n".join("    " + x for x in r.stdout.strip().splitlines() if x.startswith(("ok", "PROBLEM")) or "cases pass" in x))
        templates = ROOT / "templates"
        if not (templates / "own-stream-check.py").exists():
            print("skipped  the Kit's two checks (templates/ is not beside this file)")
        else:
            (d / "checks" / "full").mkdir(parents=True)
            stream = (templates / "own-stream-check.py").read_text(encoding="utf-8")
            stream = stream.replace('    raise NotImplementedError("fill in used() in checks/full/N_own_stream.py")',
                                    "    from engine.model import streams_used\n    return streams_used(n, seed)")
            stream = stream.replace("REFERENCE = None ", "REFERENCE = lambda n, seed, length: np.array([np.random.default_rng([seed, i]).random(length) for i in range(n)]) ")
            null = (templates / "null-test-check.py").read_text(encoding="utf-8")
            null = null.replace("N, SEED = 500_000, 2020", "N, SEED = 20_000, 2020").replace("KIND = None ", 'KIND = "same engine" ')
            null = null.replace("TOLERANCE = None ", 'TOLERANCE = "identical" ')
            null = null.replace('    raise NotImplementedError("fill in run_comparator in checks/full/N_null_test.py")',
                                '    from engine.model import run\n    return run("comparator", n, seed).patients')
            null = null.replace('    raise NotImplementedError("fill in run_null in checks/full/N_null_test.py")',
                                f'    from engine.model import run\n    return run("intervention", n, seed, settings={NULL!r}).patients')
            if "streams_used" not in stream or stream.count("REFERENCE = lambda") != 1 or null.count("from engine.model import run") != 2 or '"identical" ' not in null:
                failed.append("the Kit's check starters have changed: this test no longer fills them in")
                print("PROBLEM  " + failed[-1])
            (d / "checks/full/20_own_stream.py").write_text(stream, encoding="utf-8")
            (d / "checks/full/21_null_test.py").write_text(null, encoding="utf-8")
            step("the Kit's check of the streams passes on the engine as it is", ["checks/full/20_own_stream.py"])
            step("the Kit's null test passes on the engine as it is", ["checks/full/21_null_test.py"])
            shared = me.replace("np.random.default_rng([seed, first + j]).random(length)", "np.random.default_rng([seed, 0]).random(length)")
            twice = me.replace("    at[0] = i + 1\n", "    at[0] = i + (0 if i == 3 else 1)\n")
            leak = me.replace("row[DEAD] = v[P_WELL_DEAD]  # noqa: F821", "row[DEAD] = v[P_WELL_DEAD] * (1.0001 if treated == 1 else 1.0)  # noqa: F821")
            # the number drawn at entry used in every cycle, with the count that ends the cycle taken out too
            stale = me.replace("        new = pick(row, draw(u, at, seen))\n", "        new = pick(row, u[0])\n").replace(
                "        if at[0] != ONCE + (t + 1) * PER_CYCLE:\n            problems += 1", "        if False:\n            problems += 1")
            extra = me.replace("        new = pick(row, draw(u, at, seen))\n", "        draw(u, at, seen)\n        new = pick(row, draw(u, at, seen))\n")
            fewer = me.replace("        new = pick(row, draw(u, at, seen))\n", "        new = pick(row, draw(u, at, seen) if t != 2 else 0.5)\n")
            if (shared == me or twice == me or leak == me or extra == me or fewer == me or stale.count("pick(row, u[0])") != me.count("pick(row, u[0])") + 1
                    or stale.count("if False:") != me.count("if False:") + 1):
                failed.append("this test no longer puts its faults into the engine")
                print("PROBLEM  " + failed[-1])
            (d / "engine/model.py").write_text(shared, encoding="utf-8")
            step("it fails on an engine whose patients share one stream", ["checks/full/20_own_stream.py"], expect=1, says="share a stream")
            (d / "engine/model.py").write_text(twice, encoding="utf-8")
            step("it fails on an engine that uses a random number twice", ["checks/full/20_own_stream.py"], expect=1, says="used more than once")
            (d / "engine/model.py").write_text(stale, encoding="utf-8")
            step("it fails on an engine that uses the number drawn at entry in every cycle", ["checks/full/20_own_stream.py"], expect=1, says="no patient drew a number in the cycles")
            (d / "engine/model.py").write_text(extra, encoding="utf-8")
            step("a run of an engine whose cycle draws two numbers where one was set counts problems, and writes nothing",
                 ["engine/model.py", "--run", "faulty-v0", "--patients", "300"], expect=1, says="Nothing was written")
            (d / "engine/model.py").write_text(fewer, encoding="utf-8")
            step("and so does a run of an engine with a cycle that draws no number",
                 ["engine/model.py", "--run", "faulty-2-v0", "--patients", "300"], expect=1, says="Nothing was written")
            if (d / "runs/faulty-v0").exists() or (d / "runs/faulty-2-v0").exists():
                failed.append("the run with problems wrote its tables")
                print("PROBLEM  " + failed[-1])
            (d / "engine/model.py").write_text(leak, encoding="utf-8")
            step("the null test fails on an engine whose strategies differ where they should not", ["checks/full/21_null_test.py"], expect=1, says="FAIL")
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print("PASS" if not failed else f"FAIL: {len(failed)} problems")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
