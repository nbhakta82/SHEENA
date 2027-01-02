# Release

What is released, signed by the lead at Gate 5. The form fills the table and the signature.

<!-- For the assistant: playbooks/7-report.md says what each part is. The report on how AI was used is built from the
project's records once this page is signed (python tools/ai_use_report.py build). -->

## What is released

| What | Where in the files |
|---|---|
| The results workbook, checked by its second script | `reports/results.xlsx` |
| The methods text | `reports/methods/` |
| The record of the work | `log/activity-log.md` (verified), `decisions.md`, `versions.csv`, `runs/run-log.csv`, `reports/validation-report.md`, `reports/findings-register.csv` |
| The time report | `reports/time-report.md` |
| The report on how AI was used, built from the project's records once this page is signed | `reports/ai-use-report.md` |

## Gate 5 decisions

<!-- For the assistant (not shown on a page built from this file): the form (`reports/forms/gate5-release.json`, started
from `templates/forms/gate5-release.json`) has one entry for each row. What each row holds, and what the full check
then tests:

- **Analyses:** the analyses that are released, in the words base case, scenarios, one-way, probabilistic. Each needs a
  run in use in `runs/run-log.csv`.
- **Products:** what is handed over: results workbook, methods, dashboard, time report, record of the work. The
  workbook, the methods text and the dashboard must exist as files.
- **Not done:** everything not done, each with its reason. Nothing may be both released and not done.
- **Dashboard review:** who reviewed which version of the dashboard (the AI model, or the person), how many findings
  there were and what was done, and what is left for the lead; or that it was not reviewed, and why
  (`design/dashboard.md`, "Independent review by another AI"). Left out when the project has no dashboard.
- **AI models:** the lead confirms the AI models on record, or adds or corrects one.
- **Why AI was used**, **Data and the AI provider** and **Checks by people:** the lead's statements. Each begins as a
  starting text built from the project's records (`python tools/ai_use_report.py form` writes all four entries into
  the form), which the lead changes or signs; where the records cannot support a statement, the lead is asked. The
  report on how AI was used quotes all four and says of each whether the lead signed the starting text or words of
  their own; the full check fails a signed release with no such report, or with one built before the signature.
- **Funding** and **Conflicts of interest:** the lead's own words, asked as questions with nothing filled in.
- **Caution:** the sentence in the footer of every screen of the dashboard and on every saved picture, in the lead's
  words. The page reads it from here once Gate 5 is signed (so a release for quotation no longer says "not to be
  quoted" without an edit to the page). Left as it is, the dashboard keeps the caution it was built with.
- **Release:** "Yes" with the version the save after signing will have, or "No": signed as not yet released, and then
  nothing above is checked as released. The version released is the one the Release row names.
-->

| Item | Decision |
|---|---|
| Analyses | |
| Products | |
| Not done | |
| Dashboard review | |
| AI models | |
| Why AI was used | |
| Data and the AI provider | |
| Checks by people | |
| Funding | |
| Conflicts of interest | |
| Caution | |
| Release | |

## Signature

Approved by: ________  Date: ________
