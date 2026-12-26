# Columns of reports/structure-sources.csv

The sources cited for the structure and the methods at Gate 2 (`playbooks/2-structure.md`). One row per source.

| Column | What goes in it |
|---|---|
| `n` | The number by which the review and the form cite it: S1, S2, … |
| `citation` | Authors, title, journal or body, year |
| `doi_or_url` | The DOI, or the address of the page it was checked at |
| `kind` | `methods guidance`, `systematic review`, `model of the same decision`, `other model`, `clinical guideline`, `preprint or grey literature` |
| `checked` | How it was checked to exist, and the date: `DOI resolved 2026-12-12`, `PubMed 2026-12-12`, or `not checked` |
| `cited_for` | What it supports, in a few words (for example: "a cohort model with a partitioned-survival comparison for CAR-T in r/r B-ALL") |
| `limits` | What makes it a weaker fit: another population, setting, price year, or a model type that differs |

A source marked `not checked` supports no recommendation until it is checked.
