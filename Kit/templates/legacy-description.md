# The model as built: a description of the legacy model

<!-- For the assistant: written at step 2 of playbooks/route-legacy.md. A value read from the legacy code is given with
the file and line it stands on, inside "(in the files: NAME.R:21)", which tools/legacy_files.py refs checks; the text
itself says what the code does in plain words (tools/plain.py). -->

In plain language, for the lead and the people who built the model to correct. It describes; it does not judge. What
looks wrong is a finding: it has a number in the findings register (in the files: `reports/findings-register.csv`) and
is mentioned here by that number.

A value read from the code of the model is given with the place it stands, after "in the files" (the file's name, a
colon and the line). The legacy
files are never edited, so the reference stays true. Counts and results come from the project's files, by script.

Model: ________  Version described (the version of record): ________  Date: ________

## 1. What the model is

The question it was built for, the population, the strategies, the outcomes, the type of model, the cycle length and
the time horizon. The publication or report it belongs to.

## 2. The versions held, and which is described here

Every copy of the code, the inputs and the outputs that was found, where, and its dates (in the files:
`reference/inventory.csv`). Which copies are identical. Which version produced the reported results and how that is
known, or that none held does.
<!-- For the assistant: playbooks/route-legacy.md, "Which version produced the published results". -->

## 3. How a run is set up

The scripts in the order they run, what each does, the settings a run takes (strategy, scenario, switches), the seed,
the number of patients, and the software and version it ran in. Where it ran and how long it took (in the files:
`reference/legacy-times.csv`, `reports/time-report.md`).

## 4. States and moves

The states, the moves between them and what drives each (in the files: `inputs/structure.csv`, `reports/structure-diagram.md`).
What each strategy changes.

## 5. Conventions

Cycle length; what happens in the first and last cycle; how age is counted and rounded; how competing risks are
combined; discounting (the formula as coded); half-cycle correction; how random numbers are drawn and in what order.

## 6. Inputs

Where each group of inputs is read from and how tables are built from them (in the files: `inputs/parameters.csv`, which
has every value with its line). Costs. Quality of life. Mortality. Anything calibrated, and to what.

## 7. What is written for each patient

Every tracker and output column, and what it counts.

## 8. How the results were turned into tables and figures

The summary scripts, their rules (weights, averages, intervals, rounding), and which table or figure each makes.

## 9. Which code produced which output

From the dates of the files and from running the code: which version of the code wrote which output files.

## 10. The publication against the code

Where the published inputs and results agree with this version and where they do not (in the files:
`reference/publication/published-inputs.csv`, `published-results.csv`).

## 11. What the reproduction showed

What was run, what matched, what did not (in the files: `reports/validation-report.md`, which has the detail).

## 12. Findings

The findings by number, each in a sentence, with a pointer to the register.

## 13. Not read, not run, not checked
