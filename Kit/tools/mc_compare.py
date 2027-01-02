#!/usr/bin/env python3
"""Compare two sets of simulated results, measure by measure, against Monte Carlo error.

    python tools/mc_compare.py REFERENCE NEW [--measures a,b,c] [--rename new=reference ...]
                               [--reference-skiprows N] [--threshold 3] [--adjust] [--out report.csv]

REFERENCE and NEW are tables with one row per simulated patient (CSV, Parquet or Excel).
For each measure: mean in each table, difference, and z = difference / standard error of the difference.
|z| below the threshold is consistent with chance. The last column is the smallest difference this comparison
could detect, as a percentage of the reference mean: agreement means little if that number is large.

With many measures, a few exceed |z| = 3 by chance alone (about 1 in 370). `--adjust` raises the threshold so that
the chance of any false alarm across all the measures compared is 1 in 100.

Exit code 0 if every measure agrees, 1 if any differs, 2 on a usage error. Needs pandas.
"""
import argparse
import sys
from pathlib import Path

from statistics import NormalDist

import numpy as np
import pandas as pd


def familywise_threshold(n_measures, chance=0.01):
    """The |z| to use when n_measures are compared, so that the chance of any false alarm among them is `chance`."""
    return NormalDist().inv_cdf(1.0 - chance / (2.0 * max(1, n_measures)))


def read(path, skiprows=0):
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix == ".parquet":
        d = pd.read_parquet(p)
    elif suffix in (".xlsx", ".xls"):
        d = pd.read_excel(p, skiprows=skiprows)
    else:
        d = pd.read_csv(p, skiprows=skiprows)
    d = d.rename(columns=lambda c: str(c).strip())
    return d.apply(pd.to_numeric, errors="coerce")


def compare(ref, new, measures, threshold):
    rows = []
    for m in measures:
        a, b = ref[m].dropna(), new[m].dropna()
        se = np.hypot(a.std(ddof=1) / np.sqrt(len(a)), b.std(ddof=1) / np.sqrt(len(b)))
        diff = b.mean() - a.mean()
        z = diff / se if se > 0 else (0.0 if diff == 0 else np.inf)
        rows.append({"measure": m, "reference": a.mean(), "new": b.mean(),
                     "difference %": 100 * diff / a.mean() if a.mean() else np.nan, "z": z,
                     "result": "differs" if abs(z) >= threshold else "agrees",
                     "detectable %": 100 * threshold * se / abs(a.mean()) if a.mean() else np.nan})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reference"); ap.add_argument("new")
    ap.add_argument("--measures", help="comma-separated column names (default: every numeric column in both tables)")
    ap.add_argument("--rename", nargs="*", default=[], metavar="NEW=REFERENCE", help="match a column of NEW to a column of REFERENCE")
    ap.add_argument("--reference-skiprows", type=int, default=0, help="rows to skip above the header of REFERENCE")
    ap.add_argument("--threshold", type=float, default=3.0)
    ap.add_argument("--adjust", action="store_true", help="set the threshold from the number of measures compared")
    ap.add_argument("--out", help="write the table to this CSV file")
    a = ap.parse_args()
    ref, new = read(a.reference, a.reference_skiprows), read(a.new)
    try:
        new = new.rename(columns=dict(pair.split("=", 1) for pair in a.rename))
    except ValueError:
        print("--rename takes pairs written NEW=REFERENCE"); return 2
    if a.measures:
        measures = [m.strip() for m in a.measures.split(",")]
        missing = [m for m in measures if m not in ref.columns or m not in new.columns]
        if missing:
            print("Not found in both tables: " + ", ".join(missing)); return 2
    else:
        measures = [c for c in ref.columns if c in new.columns and ref[c].notna().any() and new[c].notna().any()]
    if not measures:
        print("The two tables have no measures in common."); return 2
    if a.adjust:
        a.threshold = familywise_threshold(len(measures))
    res = compare(ref, new, measures, a.threshold)
    show = res.copy()
    for c in ("reference", "new"):
        show[c] = show[c].map(lambda x: f"{x:,.4f}" if abs(x) < 1000 else f"{x:,.0f}")
    for c in ("difference %", "z", "detectable %"):
        show[c] = show[c].round(2)
    print(f"reference: {len(ref):,} rows   new: {len(new):,} rows   threshold |z| = {a.threshold:g}")
    print(show.to_string(index=False))
    n_bad = int((res["result"] == "differs").sum())
    print(f"\n{len(res) - n_bad} of {len(res)} measures agree within Monte Carlo error; {n_bad} differ.")
    by_chance = len(res) * 2 * (1 - NormalDist().cdf(a.threshold))
    print(f"By chance alone, about {by_chance:.2g} of {len(res)} measures would exceed this threshold.")
    if a.out:
        res.to_csv(a.out, index=False)
    return 1 if n_bad else 0


if __name__ == "__main__":
    sys.exit(main())
