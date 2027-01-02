#!/usr/bin/env python3
"""A starter for a cohort engine (a state-transition model worked out as arithmetic on the shares of a cohort). Copy
it to engine/model.py and replace the example with the model signed at Gate 2. See playbooks/4-build.md, step 1, and
AGENTS.md, "How the engine is written".

What is here is the part of an engine that is the same in every project, working and tested, around a small example:
three states (Well, Ill, Dead), two strategies, one option. The example holds no clinical number: every value is read
by name from inputs/parameters.csv, and the engine refuses to run on a table that lacks one of them. The example is
there to be replaced, not adapted to: it is nobody's model.

Before anything else, read reports/structure.md and inputs/structure.csv beside this file and say to the lead where
the signed structure differs from what the starter assumes (below). Then replace, in this order:

    STATES       the states, in the order of their numbers in inputs/states.csv (the engine refuses if they differ)
    STRATEGIES   the strategies
    USES         every value the engine reads, by its name in inputs/parameters.csv
    OPTIONS      each named option with a sentence saying what it does; all are off unless a run names them
    start()      the shares of the cohort in each state at entry
    matrix()     the chances, in one cycle, of each move
    rewards()    what a year in each state costs and is worth, and what each move costs once
    the last part of the file, "The example's own test": delete it; the project's checks take its place

What stays as it is: values read and replaced by name, with an unknown name refused; scenarios from
inputs/scenarios.csv; options by name; discounting; time within a cycle; the count of problems; the draws of the
probabilistic analysis; the tables of results; the run's row in the run log.

What the starter assumes, and the models it does not fit:
  - The cohort moves between states in cycles of one fixed length, and the chances of a cycle depend on the state and
    the cycle only. A history that matters (time since an event, the number of events so far) needs a state for each
    step of it (tunnel states), which fits; where there are too many, the model is patient-level
    (templates/engine-patient.py).
  - A model read from survival curves (the share alive, the share free of progression) has no table of chances:
    replace trace() with the curves; the rest applies.
  - A decision tree has no cycles: it is arithmetic on the branches, and only the plumbing here applies.
  - Infection passing between people makes the chances depend on the shares: matrix() must then be given them.

A cohort model has no simulated patients and no random numbers outside the probabilistic analysis: the checks of
seeds, of cores and of each patient's own stream do not apply. Say so in one line of the first script in checks/fast/
(playbooks/4-build.md, step 2).

To hook the Kit's null test to this engine (checks/full/, started from templates/null-test-check.py), set UNIT = "cell"
and fill its TODOs with (one cell is one look at the cohort):

    from engine.model import run
    def run_comparator(n, seed): return run("comparator").cells
    def run_null(n, seed, off=()): return run("intervention", settings={...}).cells        # the effect removed

    python engine/model.py --run base-v1                       every strategy; writes runs/base-v1/ and the run log
    python engine/model.py --run scenarios-v1 --scenario "one,another,one+another"
                                                               several scenarios in one run, one table of results
    python engine/model.py --run psa-v1 --draws 1000 --seed 1
The run log calls a run with --draws probabilistic, one with --scenario scenarios, and any other the base case;
--analysis names another kind (one-way, diagnostic, other).

Problems. The engine counts chances that are not chances (below 0, above 1, not adding up to 1, not a number), in the
shares at entry and in every cycle. A run from the command line that counts any writes nothing and is not entered in
the run log: its numbers are not results.
    python engine/model.py --self-test                         the example's own test (delete with the example)

Uses numpy, and tools/kit_common.py.
"""
import argparse
import csv
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import kit_common as k  # noqa: E402

# ---------------------------------------------------------------- the example: replace with the signed model
STATES = ("Well", "Ill", "Dead")                    # in the order of `code` in inputs/states.csv, from 0
WELL, ILL, DEAD = range(len(STATES))

STRATEGIES = ("comparator", "intervention")
COMPARATOR = "comparator"                           # the strategy the others are compared with

USES = ("p_start_ill", "p_well_ill", "p_well_dead", "p_ill_well", "p_ill_dead", "rr_ill_treated",
        "c_well", "c_ill", "c_treatment", "c_becoming_ill", "u_well", "u_ill",
        "cycle_years", "horizon_years", "discount_costs", "discount_effects")

OPTIONS = {"no_recovery": "The ill never return to well: the chance of recovery is added to staying ill."}

WITHIN_CYCLE = "half-cycle"      # the lead's choice at Gate 2 (reports/structure.md, "Time within a cycle"): half-cycle, simpson or none
RESULTS = ("cost", "qalys", "life_years", "became_ill")


def start(v):
    """The shares of the cohort in each state at entry."""
    return np.array([1.0 - v["p_start_ill"], v["p_start_ill"], 0.0])


def matrix(cycle, v, strategy, on):
    """The chances of one cycle: row = the state at its start, column = the state at its end. The engine calls this, and
    the checks call it directly (moves(), below). `cycle` is here for chances that change with age or with time; the
    example does not use it. `on` holds the names of the options switched on."""
    m = np.zeros((len(STATES), len(STATES)))
    m[WELL, ILL] = v["p_well_ill"] * (v["rr_ill_treated"] if strategy == "intervention" else 1.0)
    m[WELL, DEAD] = v["p_well_dead"]
    m[WELL, WELL] = 1.0 - m[WELL, ILL] - m[WELL, DEAD]
    m[ILL, DEAD] = v["p_ill_dead"]
    m[ILL, WELL] = 0.0 if "no_recovery" in on else v["p_ill_well"]
    m[ILL, ILL] = 1.0 - m[ILL, DEAD] - m[ILL, WELL]
    m[DEAD, DEAD] = 1.0
    return m


def rewards(v, strategy):
    """What the states and the moves bring: (cost of a year in each state, QALYs of a year in each state, life-years of
    a year in each state, the cost paid once for each move, the events counted for each move)."""
    treatment = v["c_treatment"] if strategy == "intervention" else 0.0
    cost = np.array([v["c_well"] + treatment, v["c_ill"], 0.0])
    qalys = np.array([v["u_well"], v["u_ill"], 0.0])
    alive = np.array([1.0, 1.0, 0.0])
    once = np.zeros((len(STATES), len(STATES)))
    once[WELL, ILL] = v["c_becoming_ill"]
    counted = np.zeros((len(STATES), len(STATES)))
    counted[WELL, ILL] = 1.0                           # became_ill
    return cost, qalys, alive, once, counted


# ---------------------------------------------------------------- the same in every project
class Run:
    """What one strategy gave. `trace` holds the shares in each state at each look (the start, and the end of each
    cycle); `cells` is {column: one value for each look}, which add up to `totals` ({column: value}); `problems` is the
    count the engine reports (it must be 0); `values` the values it ran with."""

    def __init__(self, strategy, trace, cells, problems, values, options, within_cycle):
        self.strategy, self.trace, self.cells, self.problems, self.values = strategy, trace, cells, problems, values
        self.options, self.within_cycle = options, within_cycle
        self.totals = {c: float(x.sum()) for c, x in cells.items()}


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
    if within not in k.WITHIN_CYCLE:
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


def bad(m):
    """The rows of a table of chances that are not chances: one below 0 or above 1, a total that is not 1 (to 1e-8), or
    one that is not a number. Written as what is sound, since every comparison with "not a number" is false."""
    m = np.atleast_2d(m)
    sound = ((m >= 0) & (m <= 1)).all(axis=1) & (np.abs(m.sum(axis=1) - 1.0) <= 1e-8)
    return int((~sound).sum())


def trace(values, strategy, on):
    """The shares of the cohort in each state at each look, the moves made in each cycle (the share of the cohort that
    made each), and the number of problems."""
    n = horizon(values)
    shares = np.zeros((n + 1, len(STATES)))
    made = np.zeros((n, len(STATES), len(STATES)))
    shares[0] = start(values)
    problems = bad(shares[0])                          # the shares at entry are chances too
    for t in range(n):
        m = matrix(t, values, strategy, on)
        problems += bad(m)
        made[t] = shares[t][:, None] * m
        shares[t + 1] = made[t].sum(axis=0)
    return shares, made, problems


def run(strategy, scenario="", settings=None, options=(), drawn=None):
    """One strategy: a Run. settings={name: value} replaces values of the table for this run."""
    if strategy not in STRATEGIES:
        raise KeyError(f"no strategy called {strategy}; the engine's strategies: {', '.join(STRATEGIES)}")
    check_states()
    values, on, within = read_settings(scenario, settings, options, drawn)
    n, years = horizon(values), values["cycle_years"]
    shares, made, problems = trace(values, strategy, on)
    weight = np.array(k.within_cycle_weights(n, within))
    d_cost = np.array(k.discount_weights(n, years, values["discount_costs"]))
    d_effect = np.array(k.discount_weights(n, years, values["discount_effects"]))
    cost, qalys, alive, once, counted = rewards(values, strategy)
    paid = np.concatenate([[0.0], (made * once).sum(axis=(1, 2)) * d_cost[1:]])       # a move's cost is paid as its cycle ends
    cells = {"cost": weight * years * d_cost * (shares @ cost) + paid,
             "qalys": weight * years * d_effect * (shares @ qalys),
             "life_years": weight * years * (shares @ alive),
             "became_ill": np.concatenate([[0.0], (made * counted).sum(axis=(1, 2))])}
    return Run(strategy, shares, cells, problems, values, on, within)


def run_all(strategies=STRATEGIES, scenario="", settings=None, options=(), drawn=None):
    return {s: run(s, scenario, settings, options, drawn) for s in strategies}


def moves(stay=False, **settings):
    """Every move the engine can make, as (from, to) in the names of inputs/states.csv: each move with a chance above
    zero in any cycle, for any strategy, with the options off and with each on. For the check that the engine's moves
    are exactly those of inputs/structure.csv (playbooks/4-build.md, step 2). stay=True includes staying in a state."""
    values, _, _ = read_settings(**settings)
    found = set()
    for on in [[]] + [[name] for name in OPTIONS]:
        for strategy in STRATEGIES:
            for cycle in range(horizon(values)):
                m = matrix(cycle, values, strategy, on)
                found |= {(STATES[i], STATES[j]) for i in range(len(STATES)) for j in range(len(STATES)) if m[i, j] > 0 and (stay or i != j)}
    return found


def summary(runs):
    """One row for each strategy, with each column of RESULTS."""
    return [dict(strategy=s, **{c: r.totals[c] for c in RESULTS}) for s, r in runs.items()]


def increments(runs, comparator=COMPARATOR, unit="QALY"):
    """Each other strategy against the comparator: the difference in cost and in QALYs, and the result in words
    (kit_common.icer_text: "dominates", never a negative ratio). With three strategies or more, report the incremental
    analysis of kit_common.frontier as well (playbooks/6-analyse.md, "Incremental results")."""
    base = runs[comparator].totals
    return [{"strategy": s, "against": comparator, "extra_cost": r.totals["cost"] - base["cost"], "extra_qalys": r.totals["qalys"] - base["qalys"],
             "result": k.icer_text(r.totals["cost"] - base["cost"], r.totals["qalys"] - base["qalys"], unit)}
            for s, r in runs.items() if s != comparator]


def probabilistic(draws, seed, scenario="", options=()):
    """The probabilistic analysis: `draws` sets of values, each drawn from the distributions of inputs/parameters.csv
    (kit_common.draw_parameters) and given to every strategy, so the strategies of one draw share its values. Returns
    one row for each draw and strategy, and the number of problems. A draw with a problem is not a result: when the
    count is above 0, none of the rows is to be used (a run from the command line then writes nothing). The same seed
    gives the same draws."""
    rng = np.random.default_rng(seed)
    rows, problems = [], 0
    for i in range(draws):
        drawn = k.draw_parameters(rng, USES, root=ROOT)
        for s, r in run_all(STRATEGIES, scenario, options=options, drawn=drawn).items():
            problems += r.problems
            rows.append(dict(draw=i + 1, strategy=s, **{c: r.totals[c] for c in RESULTS}))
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


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run every strategy and write the results.")
    ap.add_argument("--run", help="the run's name, with the version it is made from: base-v3")
    ap.add_argument("--scenario", default="", help="a scenario of inputs/scenarios.csv; two joined by + are applied together; several separated by commas are each run")
    ap.add_argument("--options", default="", help="options switched on, separated by commas")
    ap.add_argument("--analysis", default="", choices=k.ANALYSES, help="the kind of run, for the run log, when it is not what --draws and --scenario say")
    ap.add_argument("--draws", type=int, default=0, help="the probabilistic analysis, with this many draws")
    ap.add_argument("--seed", type=int, default=1, help="the seed of the draws")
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
    if not a.run:
        ap.error("give the run a name: --run base-v1")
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
    said = []
    for name in names:                                 # every name, before anything is run or written
        _, on, within = read_settings(name, options=options)
        said.append(f"{name or 'base case'}: options on: {', '.join(on) or 'none'}; time within a cycle: {within}")
    folder = f"runs/{a.run}"
    t0 = time.time()
    results, against, traces, draws, problems = [], [], {}, [], 0
    for name in names:
        label = name or "base case"
        if a.draws:
            draws, problems = probabilistic(a.draws, a.seed, name, options)
            k.expect_rows(len(draws), a.draws * len(STRATEGIES), "the draws of the probabilistic analysis")
            results += [dict(scenario=label, **r) for r in over_draws(draws)]
            continue
        runs = run_all(STRATEGIES, name, options=options)
        problems += sum(r.problems for r in runs.values())
        results += [dict(scenario=label, **r) for r in summary(runs)]
        if len(runs) > 1:
            against += [dict(scenario=label, **r) for r in increments(runs)]
        for s, r in runs.items():
            traces[f"trace-{s}.csv" if len(names) == 1 else f"trace-{name.replace('+', '_')}-{s}.csv"] = [
                dict(cycle=t, years=t * r.values["cycle_years"], **{state: r.trace[t, j] for j, state in enumerate(STATES)}) for t in range(len(r.trace))]
    seconds = time.time() - t0
    if problems:                                       # nothing is written before this: the numbers of such a run are not results
        print(f"PROBLEM: the engine counted {problems:,} problems: chances that are not chances (below 0, above 1, not adding up to 1, or not a number)."
              + (" In a probabilistic analysis look first at chances that leave one state and are drawn apart: they can add up to more than 1 "
                 "(playbooks/3-evidence.md, \"Probabilities that share a state\")." if a.draws else "")
              + " Nothing was written and the run is not in the run log: these are not results. Find the cause, then run again under the same name.")
        return 1
    for name, rows in traces.items():
        write(ROOT / folder / name, rows)
    if draws:
        write(ROOT / folder / "draws.csv", draws)
    write(ROOT / folder / "results.csv", results)
    if against:
        write(ROOT / folder / "increments.csv", against)
    k.record_run(a.run, kind, seconds, draws=a.draws or "", simulations=len(STRATEGIES) * len(names), cores=1, strategy="; ".join(STRATEGIES),
                 settings=" | ".join(said), seed=a.seed if a.draws else "", output_folder=folder,
                 notes="engine problems 0; a cohort model: no simulated patients")
    for r in results:
        print(f"{r['scenario']}, {r['strategy']}: cost {r['cost']:,.2f}, QALYs {r['qalys']:.4f}" + (f" (averages of {a.draws:,} draws)" if a.draws else ""))
    print(f"{len(STRATEGIES)} strategies, {len(names)} scenario{'s' if len(names) > 1 else ''}, {seconds:.2f} seconds; written to {folder}/; engine problems: 0")
    return 0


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
        return all(np.array_equal(a.cells[c], b.cells[c]) for c in RESULTS)

    def quiet(arguments):
        """A run from the command line: (its exit code, what it printed)."""
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = main(arguments)
        return code, said.getvalue()

    def in_log(run_name):
        with (ROOT / "runs" / "run-log.csv").open(newline="", encoding="utf-8") as f:
            return [r for r in csv.DictReader(f) if r["run"] == run_name]

    comp, trt = run("comparator"), run("intervention")
    ok("the engine reports no problems, and at every look the shares of the cohort add up to 1",
       comp.problems == 0 and trt.problems == 0 and np.allclose(comp.trace.sum(axis=1), 1.0, rtol=0, atol=1e-12))
    one = run("intervention", settings={"cycle_years": 1, "horizon_years": 1, "within_cycle": "none"})
    by_hand_cost = 0.8 * (100 + 500) + 0.2 * 2000 + 0.8 * 0.1 * 0.6 * 3000 / 1.04      # a year in each state, and those who became ill, a year on
    by_hand_qalys = 0.8 * 0.9 + 0.2 * 0.6
    ok(f"one cycle of one year gives the cost ({one.totals['cost']:,.4f}) and the QALYs ({one.totals['qalys']:.4f}) worked out by hand",
       abs(one.totals["cost"] - by_hand_cost) < 1e-9 and abs(one.totals["qalys"] - by_hand_qalys) < 1e-12 and abs(one.totals["became_ill"] - 0.048) < 1e-12)
    two = run("comparator", settings={"cycle_years": 1, "horizon_years": 2, "discount_effects": 0})
    after = 0.8 * 0.88 + 0.2 * 0.05, 0.8 * 0.1 + 0.2 * 0.8                             # well and ill after one year
    later = after[0] * 0.88 + after[1] * 0.05, after[0] * 0.1 + after[1] * 0.8         # and after two
    ok("two cycles with the half-cycle correction give the life-years worked out by hand: half of the first and of the last look, the whole of the one between",
       abs(two.totals["life_years"] - (0.5 * 1.0 + sum(after) + 0.5 * sum(later))) < 1e-12)
    rated = run("comparator", settings={"cycle_years": 1, "horizon_years": 2})          # costs discounted at 4% a year, effects at 2%
    ok("two cycles give the cost and the QALYs worked out by hand: each look discounted at the rate of its own kind, the cost of becoming ill paid as its cycle ends",
       abs(rated.totals["cost"] - (0.5 * (0.8 * 100 + 0.2 * 2000) + (after[0] * 100 + after[1] * 2000) / 1.04 + 0.5 * (later[0] * 100 + later[1] * 2000) / 1.04 ** 2
                                    + 0.8 * 0.1 * 3000 / 1.04 + after[0] * 0.1 * 3000 / 1.04 ** 2)) < 1e-9
       and abs(rated.totals["qalys"] - (0.5 * (0.8 * 0.9 + 0.2 * 0.6) + (after[0] * 0.9 + after[1] * 0.6) / 1.02 + 0.5 * (later[0] * 0.9 + later[1] * 0.6) / 1.02 ** 2)) < 1e-12)
    ok("the same run twice gives the same result, value for value", same(comp, run("comparator")))
    ok("with the intervention's effect and cost taken away it gives the comparator, look by look", same(comp, run("intervention", settings=NULL)))
    ok("the intervention as it is differs from the comparator", not same(comp, trt))
    ok("costs of zero give a cost of zero", run("comparator", settings={"c_well": 0, "c_ill": 0, "c_becoming_ill": 0}).totals["cost"] == 0.0)
    full = run("comparator", settings={"u_well": 1, "u_ill": 1, "discount_effects": 0})
    ok("every utility at 1 and no discounting gives QALYs equal to life-years", abs(full.totals["qalys"] - full.totals["life_years"]) < 1e-12)
    alive = run("comparator", settings={"p_well_dead": 0, "p_ill_dead": 0})
    ok("mortality of zero gives survival to the horizon", abs(alive.totals["life_years"] - alive.values["horizon_years"]) < 1e-9)
    ok("a discounted cost is below the cost without discounting", comp.totals["cost"] < run("comparator", settings={"discount_costs": 0}).totals["cost"])
    strict = run("comparator", options=["no_recovery"])
    ok("the option, switched on, changes the result; off, it is the base case",
       not same(comp, strict) and same(strict, run("comparator", scenario="strict")) and strict.options == ["no_recovery"])
    never = {"p_start_ill": 0, "p_well_ill": 0}
    ok("the option changes nothing where nobody is ill", same(run("comparator", settings=never), run("comparator", settings=never, options=["no_recovery"])))
    ok("a scenario of the table replaces the value it names, and two scenarios join",
       run("intervention", scenario="cheap").values["c_treatment"] == 100 and run("intervention", scenario="cheap+strict").options == ["no_recovery"])
    simpson, none = run("comparator", scenario="simpson"), run("comparator", settings={"within_cycle": "none"})
    ok("time within a cycle is a setting: with no correction each cycle counts as it starts, and the half-cycle correction takes half of the first look and adds half of the last",
       simpson.within_cycle == "simpson" and simpson.totals["qalys"] != comp.totals["qalys"]
       and abs(comp.totals["life_years"] - (none.totals["life_years"] - 0.5 * 0.5 * 1.0 + 0.5 * 0.5 * comp.trace[-1, :2].sum())) < 1e-12)
    ok("refused: an unknown option, an unknown value, an unknown scenario, an unknown strategy, an unknown method for time within a cycle",
       "no option called" in refused(lambda: run("comparator", options=["nope"]))
       and "no parameter called" in refused(lambda: run("comparator", settings={"p_nope": 1}))
       and "no scenario called" in refused(lambda: run("comparator", scenario="nope"))
       and "no strategy called" in refused(lambda: run("nope"))
       and "within_cycle is one of" in refused(lambda: run("comparator", settings={"within_cycle": "life table"})))
    ok("refused: an option a scenario names that the engine does not have, though the scenario sets it to off; and a value that is not a number",
       "no option called no_recovry" in refused(lambda: run("comparator", scenario="misspelt"))
       and "not a number a model can run on" in refused(lambda: run("comparator", settings={"p_well_ill": float("nan")})))
    ok("refused: a horizon that is not a whole number of cycles", "whole number of cycles" in refused(lambda: run("comparator", settings={"horizon_years": 20.2})))
    ok("chances that add up to more than 1 are counted as problems", run("comparator", settings={"p_well_ill": 0.99}).problems > 0)
    ok("chances are sound only if each is from 0 to 1 and they add up to 1: one that is not a number, one below 0, and a total that is not 1 are each counted",
       bad(np.array([0.25, 0.75, 0.0])) == 0 and bad(np.array([[np.nan, 0.5, 0.5], [0.5, 0.5, np.nan], [-0.1, 0.6, 0.5], [0.5, 0.4, 0.0], [1.0, 0.0, 0.0]])) == 4)
    ok("shares at entry that are not chances are counted as a problem", run("comparator", settings={"p_start_ill": 1.5}).problems == 1)
    with (ROOT / "inputs" / "structure.csv").open(newline="", encoding="utf-8") as f:
        table = {(r["from_state"], r["to_state"]) for r in csv.DictReader(f)}
    ok("the moves the engine can make are exactly the moves of inputs/structure.csv", moves() == table)
    rows, problems = probabilistic(400, 5)
    again, _ = probabilistic(400, 5)
    other, _ = probabilistic(400, 6)
    mean = over_draws(rows)[0]
    ok("the probabilistic analysis: the same seed gives the same draws, another seed others, and no draw has a problem", rows == again and rows != other and problems == 0)
    ok(f"the average over the draws ({mean['qalys']:.3f} QALYs) is near the base case ({comp.totals['qalys']:.3f}), inside the interval of the draws",
       mean["qalys_low"] < comp.totals["qalys"] < mean["qalys_high"] and abs(mean["qalys"] - comp.totals["qalys"]) < 0.25)
    first = k.draw_parameters(np.random.default_rng(5), USES, root=ROOT)                # the first set of values the analysis draws with this seed
    by_hand = run_all(STRATEGIES, drawn=first)
    ok("in a draw the strategies share one set of values: the first draw is a run of every strategy on the first set drawn",
       first["p_well_ill"] != 0.1 and first["cycle_years"] == 0.5 and all(rows[j][c] == by_hand[s].totals[c] for j, s in enumerate(STRATEGIES) for c in RESULTS))
    ok("a scenario still replaces the value it names in a draw", run("intervention", scenario="cheap", drawn=first).values["c_treatment"] == 100.0
       and run("intervention", drawn=first).values["c_treatment"] == 500.0 and len({r["cost"] for r in probabilistic(50, 5, scenario="cheap")[0]}) == 100)
    import contextlib
    import io
    code = main(["--run", "example-v0"])
    code2 = main(["--run", "example-psa-v0", "--draws", "200", "--seed", "2"])
    code_s = main(["--run", "example-scenarios-v0", "--scenario", "cheap,strict,cheap+strict"])
    with (ROOT / "runs" / "example-scenarios-v0" / "results.csv").open(newline="", encoding="utf-8") as f:
        several = list(csv.DictReader(f))
    with (ROOT / "runs" / "run-log.csv").open(newline="", encoding="utf-8") as f:
        logged = {r["run"]: r for r in csv.DictReader(f)}
    with (ROOT / "runs" / "example-v0" / "increments.csv").open(newline="", encoding="utf-8") as f:
        inc = list(csv.DictReader(f))
    with (ROOT / "runs" / "example-psa-v0" / "draws.csv").open(newline="", encoding="utf-8") as f:
        n_draws = len(list(csv.DictReader(f)))
    ok("runs from the command line write their results, the trace, the draws, the result in words, and their rows of the run log, with no number of patients",
       code == 0 and code2 == 0 and logged["example-v0"]["patients"] == "" and logged["example-psa-v0"]["draws"] == "200" and logged["example-psa-v0"]["simulations"] == "2" and n_draws == 400
       and (ROOT / "runs/example-v0/trace-comparator.csv").exists() and len(inc) == 1 and "per QALY gained" in inc[0]["result"])
    ok("several scenarios in one run give one table, a row for each scenario and strategy, and a trace for each",
       code_s == 0 and [r["scenario"] for r in several] == ["cheap", "cheap", "strict", "strict", "cheap+strict", "cheap+strict"]
       and several[4]["cost"] == several[2]["cost"] and several[5]["cost"] != several[3]["cost"]       # the comparator has no treatment to make cheap
       and (ROOT / "runs/example-scenarios-v0/trace-cheap_strict-intervention.csv").exists())
    ok("the run log says what each run is without being told: a base case, scenarios, a probabilistic analysis",
       [in_log(x)[0]["analysis"] for x in ("example-v0", "example-scenarios-v0", "example-psa-v0")] == ["base case", "scenarios", "probabilistic"])
    code_r, said_r = quiet(["--run", "example-refused-v0", "--scenario", "cheap,nope"])
    ok("a list of scenarios with a name that does not exist is refused in a sentence before anything is written, and leaves no row in the run log",
       code_r == 2 and said_r.startswith("Not run: no scenario called 'nope'") and not (ROOT / "runs/example-refused-v0").exists() and not in_log("example-refused-v0"))
    code_b, said_b = quiet(["--run", "example-broken-v0", "--scenario", "cheap,broken"])
    ok("a run in which the engine counts problems writes nothing, is not entered in the run log, and says so",
       code_b == 1 and "Nothing was written" in said_b and not in_log("example-broken-v0") and not (ROOT / "runs/example-broken-v0").exists())
    code_b, said_b = quiet(["--run", "example-broken-psa-v0", "--draws", "5", "--scenario", "broken"])
    ok("the same for a probabilistic analysis with a problem in its draws",
       code_b == 1 and "Nothing was written" in said_b and not in_log("example-broken-psa-v0") and not (ROOT / "runs/example-broken-psa-v0").exists())
    code_b, said_b = quiet(["--run", "example-mislabelled-v0", "--scenario", "cheap", "--analysis", "base case"])
    ok("a run of a scenario that is called a base case is refused", code_b == 2 and "a base case has no scenario" in said_b and not in_log("example-mislabelled-v0"))
    before = (ROOT / "runs/example-v0/results.csv").read_text(encoding="utf-8")
    code_again, said_again = quiet(["--run", "example-v0", "--scenario", "cheap"])
    ok("a run's name used a second time is refused before anything is run, and the first run's tables are as they were",
       code_again == 2 and "is in runs/run-log.csv already" in said_again and (ROOT / "runs/example-v0/results.csv").read_text(encoding="utf-8") == before)
    patient_level = ROOT / "engine" / "patient.py"
    try:
        import numba  # noqa: F401
        have = patient_level.exists()
    except ImportError:
        have = False
    if not have:
        print("skipped  the comparison with the patient-level starter (it is not beside this file, or numba is not installed)")
    else:
        import importlib.util
        spec = importlib.util.spec_from_file_location("patient_level", patient_level)
        pl = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pl)
        n = 40_000
        for s, r in pl.run_all(["comparator", "intervention"], n, 17).items():
            for c in RESULTS:
                x = r.patients[c]
                exact = (comp if s == "comparator" else trt).totals[c]
                ok(f"{s}: the patient-level starter's average {c} over {n:,} patients ({x.mean():,.4f}) is this engine's value ({exact:,.4f}) within chance error",
                   abs(x.mean() - exact) < 4 * x.std(ddof=1) / np.sqrt(n))
    table = (ROOT / "inputs" / "parameters.csv").read_text(encoding="utf-8")
    (ROOT / "inputs" / "parameters.csv").write_text("".join(x for x in table.splitlines(True) if not x.startswith("p_ill_dead,")), encoding="utf-8")
    ok("refused: a table of values that lacks one the engine reads", "no value called 'p_ill_dead'" in refused(lambda: run("comparator")))
    (ROOT / "inputs" / "parameters.csv").write_text(table, encoding="utf-8")
    (ROOT / "inputs" / "states.csv").write_text(EXAMPLE["inputs/states.csv"].replace("1,Ill", "1,Sick"), encoding="utf-8")
    ok("refused: states that are not those of inputs/states.csv", "make them the same" in refused(lambda: run("comparator")))
    (ROOT / "inputs" / "states.csv").write_text(EXAMPLE["inputs/states.csv"], encoding="utf-8")
    print(f"{sum(cases)} of {len(cases)} cases pass.")
    return 0 if all(cases) else 1


def self_test():
    """The example in a scratch project: its own cases (with the patient-level starter beside it, if the Kit has it),
    then the Kit's null test, hooked to it as the header says, which must pass; and the same test on an engine with a
    fault, which must fail."""
    import shutil
    import subprocess
    import tempfile
    me = Path(__file__).read_text(encoding="utf-8")
    d = Path(tempfile.mkdtemp(prefix="sheena-engine-"))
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
        shutil.copytree(ROOT / "tools", d / "tools", ignore=shutil.ignore_patterns("__pycache__", "publish"))
        for name, text in EXAMPLE.items():
            (d / name).parent.mkdir(parents=True, exist_ok=True)
            (d / name).write_text(text, encoding="utf-8")
        (d / "engine").mkdir()
        (d / "engine" / "model.py").write_text(me, encoding="utf-8")
        templates = ROOT / "templates"
        if (templates / "engine-patient.py").exists():
            shutil.copy2(templates / "engine-patient.py", d / "engine" / "patient.py")
        r = step("the example's own cases", ["engine/model.py", "--example-test"])
        print("\n".join("    " + x for x in r.stdout.strip().splitlines() if x.startswith(("ok", "PROBLEM", "skipped")) or "cases pass" in x))
        if not (templates / "null-test-check.py").exists():
            print("skipped  the Kit's null test (templates/ is not beside this file)")
        else:
            (d / "checks" / "full").mkdir(parents=True)
            null = (templates / "null-test-check.py").read_text(encoding="utf-8")
            null = null.replace('UNIT = "patient" ', 'UNIT = "cell" ').replace("KIND = None ", 'KIND = "same engine" ').replace("TOLERANCE = None ", 'TOLERANCE = "identical" ')
            null = null.replace('    raise NotImplementedError("fill in run_comparator in checks/full/N_null_test.py")',
                                '    from engine.model import run\n    return run("comparator").cells')
            null = null.replace('    raise NotImplementedError("fill in run_null in checks/full/N_null_test.py")',
                                f'    from engine.model import run\n    return run("intervention", settings={NULL!r}).cells')
            if null.count("from engine.model import run") != 2 or '"identical" ' not in null or 'UNIT = "cell" ' not in null:
                failed.append("the Kit's null-test starter has changed: this test no longer fills it in")
                print("PROBLEM  " + failed[-1])
            (d / "checks/full/21_null_test.py").write_text(null, encoding="utf-8")
            step("the Kit's null test passes on the engine as it is, cell by cell", ["checks/full/21_null_test.py"], says="cells")
            leak = me.replace('    m[WELL, DEAD] = v["p_well_dead"]\n', '    m[WELL, DEAD] = v["p_well_dead"] * (1.0001 if strategy == "intervention" else 1.0)\n')
            if leak == me:
                failed.append("this test no longer puts its fault into the engine")
                print("PROBLEM  " + failed[-1])
            (d / "engine/model.py").write_text(leak, encoding="utf-8")
            step("the null test fails on an engine whose strategies differ where they should not", ["checks/full/21_null_test.py"], expect=1, says="FAIL")
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print("PASS" if not failed else f"FAIL: {len(failed)} problems")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
