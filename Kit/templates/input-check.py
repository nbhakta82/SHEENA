#!/usr/bin/env python3
"""Fast check of inputs/parameters.csv (playbooks/3-evidence.md, step 4). Placed by tools/new_project.py as
checks/fast/10_inputs.py; add the project's own rules at the end of rules().

Fails when: a name is used twice; a value is missing or not a number (for a row of the `table` group: not the name of
a file in inputs/; a row whose unit is `text` or `name` holds a setting in words, such as a product's name, and must
not be empty or carry a range or a distribution); a probability or utility is outside 0 to 1; a rate or a cost is negative; a ratio (hazard ratio,
relative risk, odds ratio) is not above zero; the range for the one-way analysis is not two numbers with low <= value
<= high; a unit is missing; the status is not one of the allowed ones; a row other than a placeholder has no source or
no quote; a confirmed row has no name or date; a distribution is not centred on its value (within 10%), has a number
that cannot be (a beta or gamma with a number at or below zero, a spread at or below zero), or can leave the range its
value must stay in (a normal for a probability or a utility; a normal, a beta or a uniform below zero for a cost or a
rate; a beta for a ratio); shares drawn together (the distribution `dirichlet`) have no weight above zero or no set
named, are alone in their set, do not add up to 1, or have a value that is not the share their weight gives. Prints how
many placeholders remain.

What kind of value a row holds is read from its unit, its group and its name, whichever says it: a cost is a row of the
group `costs`, or a unit that names a currency (US$ 2025, USD, EUR, INR ...) or starts with "cost", or a name that
starts with c_; a rate is a unit that starts with "rate" or a name that starts with r_; a ratio is a unit of "ratio",
"hazard ratio", "relative risk" or "odds ratio", or a name that starts with hr_, rr_ or or_.

    python checks/fast/10_inputs.py
    python checks/fast/10_inputs.py --self-test     shows each rule can fail
"""
import csv
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATUSES = {"proposed", "confirmed", "placeholder", "calibrated", "legacy"}
CURRENCY = re.compile(r"(\$|€|£|¥|₹|\b(usd|eur|gbp|inr|brl|cny|jpy|cad|aud|chf|zar|mxn|ngn|kes|int\$|i\$|dollars?|euros?|pounds?|rupees?)\b)", re.I)
RATIO_UNITS = ("ratio", "hazard ratio", "relative risk", "risk ratio", "rate ratio", "odds ratio")


def kind(r):
    """What the row holds, for the rules that depend on it: probability, utility, cost, rate, ratio, or "" (any number)."""
    unit, group, name = (r.get(k, "").strip().lower() for k in ("unit", "group", "name"))
    if unit in ("probability", "proportion", "share"):
        return "probability"
    if unit == "utility":
        return "utility"
    if unit in RATIO_UNITS or name.startswith(("hr_", "rr_", "or_")):
        return "ratio"
    if group in ("costs", "cost") or unit.startswith("cost") or CURRENCY.search(unit) or name.startswith("c_"):
        return "cost"
    if unit.startswith("rate") or name.startswith("r_"):
        return "rate"
    return ""


def rules(rows):
    problems, seen = [], set()
    for r in rows:
        n = r.get("name", "").strip() or "(no name)"
        if n in seen:
            problems.append(f"{n}: the name is used twice")
        seen.add(n)
        unit = r.get("unit", "").strip().lower()
        if r.get("group", "").strip() == "table":      # a table's value is its file in inputs/ (templates/parameters-columns.md)
            if not (ROOT / "inputs" / r.get("value", "").strip()).is_file():
                problems.append(f"{n}: the table {r.get('value', '')!r} is not a file in inputs/")
            v, unit = None, unit or "table"
        elif unit in ("text", "name"):                 # a setting in words (a product's name, a site): not a number, nothing to vary
            v = None
            if not r.get("value", "").strip():
                problems.append(f"{n}: a setting in words with no value")
            if any(r.get(c, "").strip() for c in ("low", "high", "dist_p1", "dist_p2")) or r.get("distribution", "").strip().lower() not in ("", "fixed"):
                problems.append(f"{n}: a setting in words (unit {unit}) has no range and no distribution")
        else:
            try:
                v = float(r.get("value", ""))
            except ValueError:
                if not r.get("value", "").strip() and r.get("status", "").strip() == "placeholder":
                    problems.append(f"{n}: a placeholder with no working value, so the model cannot run. The assistant supplies no "
                                    "number: ask the lead for the value to run with and the range to test (the Parameters dashboard does)")
                else:
                    problems.append(f"{n}: the value {r.get('value', '')!r} is not a number")
                v = None
        if not unit:
            problems.append(f"{n}: no unit")
        what = kind(r)
        if v is not None and what in ("probability", "utility") and not 0 <= v <= 1:
            problems.append(f"{n}: a {unit} of {v} is outside 0 to 1")
        if v is not None and (what in ("rate", "cost") or unit == "years") and v < 0:
            problems.append(f"{n}: a {what or unit} of {v} is negative")
        if v is not None and what == "ratio" and v <= 0:
            problems.append(f"{n}: a ratio of {v} is not above zero")
        problems += [f"{n}: {x}" for x in range_problems(r, v, what) + distribution_problems(r, what)]
        st = r.get("status", "").strip()
        if st not in STATUSES:
            problems.append(f"{n}: status {st!r} is not one of " + ", ".join(sorted(STATUSES)))
        if st not in ("placeholder", "") and not (r.get("source", "").strip() and r.get("quote", "").strip()):
            problems.append(f"{n}: status {st} but no source or no quote (a value with neither is a placeholder)")
        if st == "confirmed" and not (r.get("set_by", "").strip() and r.get("set_on", "").strip()):
            problems.append(f"{n}: confirmed with no name or date")
        c = centre(r)
        if v is not None and c is not None and abs(c - v) > 0.1 * max(abs(v), 1e-12):
            problems.append(f"{n}: its {r.get('distribution', '').strip()} is centred on {c:.4g}, not on the value {v:g}: "
                            "refit its two numbers to the value (or correct the value)")
    return problems + set_problems(rows)


def set_problems(rows):
    """Shares drawn together (distribution `dirichlet`; the weight in dist_p1, the set's name in dist_p2): each row has a
    weight above zero and a set; a set has at least two rows; its values add up to 1, the remainder included; and each
    value is the share its weight gives (within 10%, or 0.005)."""
    out, sets = [], {}
    for r in rows:
        if r.get("distribution", "").strip().lower() != "dirichlet":
            continue
        n, s = r.get("name", "").strip() or "(no name)", r.get("dist_p2", "").strip()
        try:
            a, v = float(r.get("dist_p1", "")), float(r.get("value", ""))
        except ValueError:
            out.append(f"{n}: a dirichlet row needs its weight (the count behind this share) as a number in dist_p1")
            continue
        if not s or a <= 0:
            out.append(f"{n}: a dirichlet row needs " + ("the name of its set in dist_p2, the same on every row drawn with it" if not s
                                                          else f"a weight above zero in dist_p1, not {a:g}"))
            continue
        sets.setdefault(s, []).append((n, a, v))
    for s, m in sets.items():
        names = ", ".join(x[0] for x in m)
        if len(m) < 2:
            out.append(f"set {s}: only {names} is in it. Shares drawn together are at least two rows, the remainder included")
            continue
        total, weight = sum(x[2] for x in m), sum(x[1] for x in m)
        if abs(total - 1) > 0.005:
            out.append(f"set {s}: the values of {names} add up to {total:.4g}, not 1. Every share belongs in the set, the remainder included")
        for n, a, v in m:
            if abs(a / weight - v) > max(0.1 * v, 0.005):
                out.append(f"{n}: in set {s} its weight gives a share of {a / weight:.4g}, not its value {v:g}: correct the weights or the value")
    return out


def range_problems(r, v, what=""):
    """The range for the one-way analysis: two numbers, low <= value <= high. An empty range is allowed (a fixed value)."""
    lo, hi = r.get("low", "").strip(), r.get("high", "").strip()
    if not lo and not hi:
        return []
    try:
        lo_, hi_ = float(lo), float(hi)
    except ValueError:
        return [f"the range for the one-way analysis ({lo!r} to {hi!r}) is not two numbers"]
    if lo_ > hi_:
        return [f"the range for the one-way analysis runs from {lo_:g} down to {hi_:g}: low and high are the wrong way round"]
    if v is not None and not lo_ <= v <= hi_:
        return [f"the value {v:g} is outside its own range for the one-way analysis ({lo_:g} to {hi_:g})"]
    if what in ("probability", "utility") and (lo_ < 0 or hi_ > 1):      # a range worked out as a share of the value can leave what the value can be
        return [f"the range for the one-way analysis ({lo_:g} to {hi_:g}) leaves 0 to 1, where a {what} must stay"]
    return []


def distribution_problems(r, what):
    """Numbers a distribution cannot have, and a distribution that can leave the range its value must stay in."""
    d = r.get("distribution", "").strip().lower()
    if d in ("", "fixed", "draws", "dirichlet") or r.get("group", "").strip() == "table":   # a table names the columns that hold its
        return []                                                                           # numbers; a set is tested whole (set_problems)
    try:
        a, b = float(r.get("dist_p1", "")), float(r.get("dist_p2", ""))
    except ValueError:
        if d == "uniform" and not (r.get("dist_p1", "").strip() or r.get("dist_p2", "").strip()) and r.get("low", "").strip() and r.get("high", "").strip():
            return [f"its uniform distribution has no bounds: low and high are the range of the one-way analysis; put the bounds of the draw in dist_p1 and "
                    f"dist_p2 (the same numbers, {r['low']} and {r['high']}, if the draw is to cover the range the lead gave)"]
        return [f"its {d} distribution needs two numbers in dist_p1 and dist_p2"]
    out = []
    if d in ("beta", "gamma") and (a <= 0 or b <= 0):
        out.append(f"a {d} distribution needs two numbers above zero, not {a:g} and {b:g}")
    if d in ("normal", "lognormal") and b <= 0:
        out.append(f"the spread of its {d} distribution is {b:g}: it must be above zero")
    if d == "uniform" and a > b:
        out.append(f"its uniform distribution runs from {a:g} down to {b:g}")
    if what in ("probability", "utility") and d in ("normal", "gamma", "lognormal"):
        out.append(f"a {d} distribution can give a {what} above 1" + (" or below 0" if d == "normal" else "")
                   + ": use a beta (or, for several shares that add up to 1, a dirichlet set: templates/parameters-columns.md)")
    if what in ("cost", "rate") and (d in ("normal", "beta") or (d == "uniform" and a < 0)):
        out.append(f"a {d} distribution " + ("can give a negative" if d != "beta" else "cannot go above 1, so it does not fit a")
                   + f" {what}: use a gamma or a lognormal")
    if what == "ratio" and d in ("normal", "beta"):
        out.append(f"a {d} distribution " + ("can give a ratio at or below zero" if d == "normal" else "cannot go above 1, so it does not fit a ratio")
                   + ": use a lognormal")
    return out


def centre(r):
    """Where the uncertainty distribution is centred: the gamma's mean (shape x scale), the lognormal's median (e to the
    mu), the beta's mean, the normal's mean. None when there is no distribution or it is of another kind."""
    d = r.get("distribution", "").strip().lower()
    try:
        a, b = float(r.get("dist_p1", "")), float(r.get("dist_p2", ""))
    except ValueError:
        return None
    if d == "gamma":
        return a * b
    if d == "lognormal":
        return math.exp(a)
    if d == "beta" and a + b > 0:
        return a / (a + b)
    if d == "normal":
        return a
    return None


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def self_test():
    good = {"name": "p", "value": "0.5", "unit": "probability", "status": "proposed", "source": "S1", "quote": "half", "set_by": "", "set_on": ""}
    cases = [({}, 0), ({"value": "1.5"}, 1), ({"value": "x"}, 1), ({"unit": ""}, 1), ({"status": "maybe"}, 1),
             ({"quote": ""}, 1), ({"status": "placeholder", "source": "", "quote": ""}, 0), ({"status": "confirmed"}, 1),
             ({"status": "placeholder", "source": "", "quote": "", "value": ""}, 1),
             ({"unit": "cost (USD)", "value": "-3"}, 1), ({"group": "table", "value": "no/such.csv", "unit": ""}, 1),
             ({"unit": "text", "value": "Product A"}, 0), ({"unit": "text", "value": ""}, 1), ({"unit": "text", "value": "Product A", "low": "1", "high": "2"}, 1),
             ({"distribution": "beta", "dist_p1": "5", "dist_p2": "5"}, 0), ({"distribution": "beta", "dist_p1": "2", "dist_p2": "8"}, 1),
             ({"unit": "cost (USD)", "value": "0.97", "distribution": "gamma", "dist_p1": "9", "dist_p2": "0.17"}, 1),
             ({"unit": "ratio", "value": "0.28", "distribution": "lognormal", "dist_p1": "-1.273", "dist_p2": "0.18"}, 0),
             # what a row holds is read from its unit, its group or its name, as the columns page writes them
             ({"unit": "US$ 2025", "value": "-3"}, 1), ({"unit": "INR 2026", "group": "costs", "value": "-3"}, 1),
             ({"name": "c_drug", "unit": "per course", "value": "-3"}, 1), ({"name": "r_relapse", "unit": "per year", "value": "-0.1"}, 1),
             ({"name": "hr_treated", "unit": "ratio", "value": "0"}, 1), ({"unit": "per year", "value": "-0.1"}, 0),
             # the range for the one-way analysis
             ({"low": "0.4", "high": "0.6"}, 0), ({"low": "0.6", "high": "0.4"}, 1), ({"low": "0.6", "high": "0.7"}, 1),
             ({"low": "about half", "high": "0.7"}, 1), ({"low": "0.4", "high": ""}, 1),
             # distributions that cannot be, or that can leave the range of the value
             ({"distribution": "beta", "dist_p1": "0", "dist_p2": "0"}, 1), ({"distribution": "normal", "dist_p1": "0.5", "dist_p2": "0.1"}, 1),
             ({"distribution": "lognormal", "dist_p1": "-0.693", "dist_p2": "0"}, 2),
             ({"unit": "US$ 2025", "value": "100", "distribution": "normal", "dist_p1": "100", "dist_p2": "20"}, 1),
             ({"unit": "US$ 2025", "value": "100", "distribution": "gamma", "dist_p1": "16", "dist_p2": "6.25"}, 0),
             ({"unit": "ratio", "value": "0.3", "distribution": "beta", "dist_p1": "3", "dist_p2": "7"}, 1),
             ({"distribution": "beta", "dist_p1": "five", "dist_p2": "5"}, 1)]
    fails = 0
    for change, expected in cases:
        got = len(rules([dict(good, **change)]))
        ok = got == expected
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'}  {change or 'a good row'}: {got} problem(s), expected {expected}")
    ok = len(rules([good, good])) == 1
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'}  a name used twice is found")
    share = lambda name, value, weight, s="split": dict(good, name=name, value=value, distribution="dirichlet", dist_p1=weight, dist_p2=s)   # noqa: E731
    sets = [("three shares drawn together, with weights that give their values", [share("p_a", "0.2", "20"), share("p_b", "0.3", "30"), share("p_c", "0.5", "50")], 0, ""),
            ("a set of one row", [share("p_a", "0.5", "20")], 1, "only p_a"),
            ("a set whose remainder is left out", [share("p_a", "0.2", "20"), share("p_b", "0.3", "30")], 3, "add up to 0.5"),
            ("a weight that does not give the value", [share("p_a", "0.2", "20"), share("p_b", "0.3", "30"), share("p_c", "0.5", "150")], 3, "its weight gives"),
            ("a row with no set named", [share("p_a", "0.2", "20"), share("p_b", "0.3", "30"), share("p_c", "0.5", "50", "")], 4, "the name of its set"),
            ("a weight that is not a number", [share("p_a", "0.5", "many"), share("p_b", "0.5", "30")], 2, "as a number in dist_p1"),
            ("two sets are kept apart", [share("p_a", "0.4", "4"), share("p_b", "0.6", "6"), share("q_a", "0.5", "9", "other"), share("q_b", "0.5", "9", "other")], 0, "")]
    for what, rows_, expected, words in sets:
        got = rules(rows_)
        ok = len(got) == expected and (not words or any(words in g for g in got))
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'}  {what}: {len(got)} problem(s), expected {expected}")
    print("all passed" if not fails else f"{fails} failed")
    return 1 if fails else 0


def main():
    if "--self-test" in sys.argv:
        return self_test()
    rows = read(ROOT / "inputs" / "parameters.csv")
    if not rows:
        print("inputs/parameters.csv has no rows yet: nothing to check.")
        return 0
    problems = rules(rows)
    for p in problems:
        print("FAIL  " + p)
    ph = [r["name"] for r in rows if r.get("status", "").strip() == "placeholder"]
    print(f"{len(rows)} inputs; {len(problems)} problem(s); {len(ph)} placeholder(s)" + (": " + ", ".join(ph) if ph else ""))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
