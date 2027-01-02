# Validation report

Prepared with SHEENA.

Model: ________  Version: ________  Date: ________

Each row is filled in from a result file, named in the row. "Not done" is an acceptable entry, with the reason.

| Step | What was done | Result | Result file | Not checked, and why |
|---|---|---|---|---|
| 1 Face validity | | | | |
| 2 Inputs | | | | |
| 3 Code | | | | |
| 3b Null tests (`reports/null-tests.csv`): each one considered; whether the lead decided it applies, and the reason if not; the result of each that applies, whether or not it passed; what the lead decided about any that did not | | | | |
| 4 Reproduction of the legacy model | | | | |
| 5 Calibration | | | | |
| 6 External validation | | | | |
| 7 Convergence | | | | |

## Differences found and how each was resolved

For a legacy model the full list is the findings register (in the files: `reports/findings-register.csv`). Give the
counts by status here and list the findings that change results most.

| Difference | Effect on cost | Effect on outcome | Decision | Decided by |
|---|---|---|---|---|
| | | | | |

## Model as built and corrected model

For a legacy model with corrections: which checks prove the engine reproduces the model as built (every correction
off), which check tests the corrections, and which results in this report belong to each.

## Independent review

Reviewer (person, or AI model and date; who chose it; what it was given; whether it could run commands): ________

Findings and what was done about each (every one: shown not to hold, fixed and now checked, decided by the lead at
Gate 4, or not done and why):
<!-- For the assistant: playbooks/5-verify.md, "Review findings before the gate". -->

## Limits

What this validation cannot show:

## Gate 4 decisions

<!-- For the assistant (not shown on a page built from this file):
Filled in when the lead signs the Gate 4 form (`reports/forms/gate4-validation.json`, whose `target` is this file).
Before opening the form, add one row here for each entry of the form that has a `row`, with the same label;
`tools/form.py` will not open a form whose rows are missing. If this report is built by a script, the script writes these rows and the
signature from the signed record (`reports/forms/gate4-validation.answers.json`), not by hand (`AGENTS.md`). Once signed,
the script prints no date and no version at the top (the signature line and `sign-off.md` carry them): a line that
changes with every build, or with the next signature, makes the page read as edited after signing.
-->

| Item | Decision |
|---|---|
| The report | |
| Legacy model reproduced | |
| Review of the results by people | |
| Independent review | |
| Findings of the review left to the lead | |
| Steps not done, and the lead's view | |

## Signature

Approved by: ________  Date: ________
