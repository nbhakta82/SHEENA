#!/usr/bin/env python3
"""Check the model's structure table for the mistakes a reviewer would find by reading the diagram slowly.

    python tools/check_structure.py [inputs/structure.csv] [--states inputs/states.csv] [--out reports/structure-checks.md]
                                    [--strategies "A; B"]
    python tools/check_structure.py --self-test

It reads the table that tools/draw_structure.py draws (from_state, to_state, driven_by, strategies) and, for each
strategy, reports the points below. The strategies are those named in the table's rows; a row with no strategy applies
to all of them. A strategy whose moves are all shared (often the comparator) is named in no row: give every strategy
with --strategies, or it is not checked. A state whose only move is to itself (Dead to Dead, written out so that the
table matches a matrix of probabilities) is an end state.

  problems      a state no patient can reach from where they start (a state no move enters, else the table's
                first state; two or more states that no move enters are each taken as a start, and pointed out); a state patients enter but can never leave except by staying for ever
                in a loop; a move listed twice; a move with nothing that drives it; a state in one table and not the other
  to consider   a state with no move to death (do patients there face no risk of dying?); an end state that is not
                death (patients stop being followed: is that intended?); a state that patients leave by one move only
                (a tunnel or a step that could be merged?); a strategy whose moves are the same as another's
Exit code 1 if there is a problem. These checks are mechanical; the clinical and modelling review is the assistant's and
the experts' (playbooks/2-structure.md). Uses only the Python standard library.
"""
import argparse
import csv
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEATH = re.compile(r"\b(death|dead|died|dies)\b", re.I)


def read(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        raw = list(csv.DictReader(f))
    bad = [n for n, r in enumerate(raw, 2) if None in r]
    if bad:
        raise SystemExit(f"{path}: row {', '.join(map(str, bad))} has more cells than the header. Put text that holds a comma in double quotes.")
    return [{k.strip(): (v or "").strip() for k, v in r.items()} for r in raw]


def split(s):
    return [x.strip() for x in (s or "").split(";") if x.strip()]


def check(rows, states_rows=None, strategies=None):
    rows = [r for r in rows if r.get("from_state") and r.get("to_state")]
    given = list(strategies or [])
    strategies = list(given)
    for r in rows:
        for s in split(r.get("strategies")):
            if s not in strategies:
                strategies.append(s)
    problems, consider = [], []
    by_strategy = {}                                   # a point to consider -> the strategies it holds for, in order
    seen = {}
    for n, r in enumerate(rows, 2):
        key = (r["from_state"], r["to_state"], r.get("strategies", ""))
        if key in seen:
            problems.append(f"Row {n} repeats row {seen[key]}: {r['from_state']} → {r['to_state']}.")
        seen.setdefault(key, n)
        if not r.get("driven_by"):
            problems.append(f"Row {n}, {r['from_state']} → {r['to_state']}: nothing says what drives the move.")
        if r["from_state"] == r["to_state"]:
            consider.append(f"Row {n}: {r['from_state']} → itself. Staying is implied by the model; list it only if it is a real event.")
    if strategies and not given and any(not split(r.get("strategies")) for r in rows):
        consider.append(f"Strategies checked: {'; '.join(strategies)}, those named in the table; the rows with no strategy apply to each of them. "
            "A strategy whose moves are all shared (often the comparator) is named in no row, so it is not checked: "
            'give every strategy, --strategies "A; B".')
    named = {s for r in rows for s in (r["from_state"], r["to_state"])}
    if states_rows:                                # an empty or missing list of states is not compared
        listed = {r.get("state", "") for r in states_rows if r.get("state")}
        for s in sorted(named - listed):
            problems.append(f"{s} is in the structure but not in the list of states.")
        for s in sorted(listed - named):
            problems.append(f"{s} is in the list of states but in no move.")
    moves_by = {}
    for name in strategies or [""]:
        sel = [r for r in rows if not name or not split(r.get("strategies")) or name in split(r["strategies"])]
        tag = f"{name}: " if name else ""
        out = {}
        for r in sel:
            out.setdefault(r["from_state"], set()).add(r["to_state"])
        sts = {s for r in sel for s in (r["from_state"], r["to_state"])}
        starts = sts - {r["to_state"] for r in sel if r["to_state"] != r["from_state"]}
        if not starts and sel:                         # patients can return to where they start: the table's first state
            starts = {sel[0]["from_state"]}
        if len(starts) > 1:                            # no move enters any of them: each is taken as a place patients start, which may not be meant
            consider.append(f"{tag}no move enters {', '.join(sorted(starts))}: each is taken as a state patients start in. "
                            "If patients do not start in one of them, a move into it is missing and nobody can reach it.")
        reach, todo = set(starts), list(starts)
        while todo:
            for t in out.get(todo.pop(), ()):
                if t not in reach:
                    reach.add(t)
                    todo.append(t)
        for s in sorted(sts - reach):
            problems.append(f"{tag}{s} cannot be reached from where patients start ({'; '.join(sorted(starts))}).")
        ends = {s for s in sts if not (out.get(s, set()) - {s})}      # no move, or only the move to itself
        for s in sorted(sts - ends):
            can, todo = set(), [s]
            while todo:
                for t in out.get(todo.pop(), ()):
                    if t not in can:
                        can.add(t)
                        todo.append(t)
            if not (can & ends):
                problems.append(f"{tag}patients who enter {s} can never reach an end state: they move round a loop for ever.")
        deaths = {s for s in sts if DEATH.search(s)}
        note = lambda text: by_strategy.setdefault(text, []).append(name)      # noqa: E731
        if deaths:
            none = [s for s in sorted(sts - ends) if not (out.get(s, set()) & deaths)]
            if none:                                   # one line for all of them: a tree's branches would otherwise fill the page
                note(f"{'; '.join(none)}: no move to death ({'; '.join(sorted(deaths))}). That is right for a branch of a decision "
                     "tree, which patients pass through at once. For a state patients spend time in: do they face no risk of "
                     "dying there, from the disease or anything else?")
        else:
            note("no state is named as death. If patients can die, add it; if the model ends at an event, say so in the assumptions.")
        for s in sorted(ends - deaths):
            note(f"{s} is an end state that is not death: patients stop being followed there. Is that intended, or do they still face other risks (background mortality, late effects)?")
        for s in sorted(sts - ends):
            if len(out[s] - deaths - {s}) == 1 and len(out[s] - {s}) <= 2:
                note(f"{s} is left by one move only (besides death). Is it a step with its own costs, outcomes or time, or could it be merged with {sorted(out[s] - deaths - {s})[0]}?")
        moves_by[name] = frozenset((r["from_state"], r["to_state"]) for r in sel)
    names = list(moves_by)
    for text, where in by_strategy.items():            # said once, with the strategies it holds for
        head = "" if where == [""] else ("Every strategy: " if len(where) == len(names) and len(names) > 1 else "; ".join(where) + ": ")
        consider.append(head + text)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if moves_by[a] == moves_by[b]:
                consider.append(f"{a} and {b} have the same moves. That is right if they differ only in their numbers (costs, risks, timing); the difference must then be in the inputs.")
    return problems, consider


def report(problems, consider, src):
    lines = ["# Structure checks", "", f"Checked by `tools/check_structure.py` from `{src}`. Mechanical checks only; the clinical and modelling review is separate.", ""]
    lines += ["## Problems", ""] + ([f"- {p}" for p in problems] or ["None."]) + [""]
    lines += ["## To consider", ""] + ([f"- {c}" for c in consider] or ["Nothing."]) + [""]
    return "\n".join(lines)


def self_test():
    fails = []

    def ok(cond, what):
        print(("ok    " if cond else "FAIL  ") + what)
        if not cond:
            fails.append(what)
    H = "from_state,to_state,driven_by,strategies\n"
    good = H + ("Well,Sick,illness,\nWell,Death,other causes,\nSick,Well,recovery,\nSick,Death,disease,\n")
    p, c = check(list(csv.DictReader(good.splitlines())))
    ok(not p and not any("no move to death" in x for x in c), "a sound structure has no problems")
    bad = H + ("Well,Sick,illness,\nWell,Sick,illness,\nSick,Relapse,,\nRelapse,Sick,relapse,\nOrphan,Well,x,\nWell,Death,other causes,\n"
               "Well,Cured,cure,A\n")
    p, c = check(list(csv.DictReader(bad.splitlines())), [{"state": s} for s in ("Well", "Sick", "Relapse", "Death", "Cured", "Ghost")])
    txt = "\n".join(p + c)
    ok("repeats row 2" in txt, "a repeated move is found")
    ok("nothing says what drives" in txt, "a move with no driver is found")
    ok("can never reach an end state" in txt and "Sick" in txt, "a loop with no way out is found")
    ok("Orphan is in the structure but not in the list" in txt and "Ghost is in the list of states but in no move" in txt,
       "states missing from either table are found")
    ok("Cured is an end state that is not death" in txt, "an end state other than death is questioned")
    ok("Sick: no move to death (Death)" in txt, "a state with no risk of death is questioned")
    tree = H + "Start,Screened,accepts,A; B\nStart,Not screened,declines,A; B; None\nScreened,Well,negative,A; B\nNot screened,Well,no disease,A; B; None\nWell,Dead,other causes,A; B; None\n"
    _, c = check(list(csv.DictReader(tree.splitlines())))
    ok(sum("no move to death" in x for x in c) == 2 and any(x.startswith("A; B: Not screened; Screened; Start: no move to death") for x in c)
       and any(x.startswith("None: Not screened; Start: no move to death") for x in c),
       "the branches of a tree with no move to death are one line for the strategies that share them, not one line each")
    absorbing = H + "Well,Sick,illness,\nWell,Dead,other causes,\nSick,Sick,stays ill,\nSick,Dead,disease,\nDead,Dead,stays dead,\n"
    p, c = check(list(csv.DictReader(absorbing.splitlines())))
    ok(not p and not any("Sick is left by one move" in x or "Dead is left" in x for x in c), "a state whose only move is to itself (Dead to Dead) is an end state, and no state is to be merged with itself")
    shared = H + "Well,Sick,illness,\nSick,Dead,disease,\nSick,Cured,treatment,Screening\n"
    _, c = check(list(csv.DictReader(shared.splitlines())))
    _, c2 = check(list(csv.DictReader(shared.splitlines())), None, ["Screening", "No screening"])
    ok(any("named in no row" in x for x in c) and not any("named in no row" in x for x in c2) and any(x.startswith("Screening: Cured is an end state") for x in c2),
       "a comparator whose moves are all shared is pointed out, and is checked once every strategy is given")
    unreach = H + "Start,Death,x,\nIsland,Island2,y,\nIsland2,Island,z,\n"
    p, _ = check(list(csv.DictReader(unreach.splitlines())))
    ok(any("cannot be reached" in x for x in p) or any("can never reach" in x for x in p), "states no patient can reach are found")
    orphan = H + "Well,Sick,x,\nSick,Dead,y,\nWell,Dead,z,\nDamaged joint,Dead,w,\n"
    _, c = check(list(csv.DictReader(orphan.splitlines())))
    _, c0 = check(list(csv.DictReader((H + "Well,Sick,x,\nSick,Dead,y,\n").splitlines())))
    ok(any("no move enters Damaged joint, Well" in x for x in c) and not any("no move enters" in x for x in c0),
       "a second state that no move enters is pointed out: patients start there, or a move is missing")
    twins = H + "Ref,Tx,x,A; B\nTx,Death,y,A; B\n"
    _, c = check(list(csv.DictReader(twins.splitlines())))
    ok(any("A and B have the same moves" in x for x in c), "two strategies with the same moves are pointed out")
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "s.csv"
        f.write_text(bad)
        ok(main_([str(f), "--out", str(Path(t) / "r.md")]) == 1 and "## Problems" in (Path(t) / "r.md").read_text(),
           "a problem gives exit code 1 and the report is written")
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}")
    return 1 if fails else 0


def main_(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("structure", nargs="?", default=str(ROOT / "inputs" / "structure.csv"))
    ap.add_argument("--states", default=None)
    ap.add_argument("--strategies", default="", help="every strategy of the model, separated by ';' (needed when one has no row of its own)")
    ap.add_argument("--out", default=str(ROOT / "reports" / "structure-checks.md"))
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    src = Path(a.structure)
    if not src.exists():
        print(f"Not found: {src}"); return 2
    st = Path(a.states) if a.states else src.parent / "states.csv"
    problems, consider = check(read(src), read(st) if st.exists() else None, split(a.strategies))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(report(problems, consider, src.name), encoding="utf-8")
    for p in problems:
        print("PROBLEM   " + p)
    for c in consider:
        print("CONSIDER  " + c)
    print(f"{len(problems)} problems, {len(consider)} to consider. Written: {a.out}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main_(sys.argv[1:]))
