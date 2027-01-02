# Status of SHEENA

SHEENA: Simulation support for Health economics Evidence to Enable New Analyses for health interventions and policy.

Draft 0.42, 31 December 2026. (The draft after 0.41: the same three links in a strip above the header of every dashboard, and no "Copy link" button, at the lead's request. Draft 0.41, 31 December 2026, was the draft after 0.40: a board's own color in two styles, at the lead's request. Draft 0.40, 30 December 2026, was the draft after 0.39: dates on public pages are written month, day, year, at the lead's request. Draft 0.39, 30 December 2026, was the draft after 0.38: the look of a site that gathers other work, the Observatory's colors in the palette, and American spelling on public pages, at the lead's request. Draft 0.38, 30 December 2026, was the draft after 0.37: new dashboards take the look of the lead's St. Jude Global Observatory, at his request. Draft 0.37, 29 December 2026, was the draft after 0.36: the pages a reader meets say what the last drafts changed, at the lead's request. Draft 0.36, 28 December 2026, was the draft after 0.35: every report for the lead is a PDF and a web page opened in the browser, at the lead's request. Draft 0.35, 28 December 2026, was the draft after 0.34: signing Gate 5 closes the project, gates are signed once, and later questions go in the chat, at the lead's request. Draft 0.34, 25 December 2026, was the draft after 0.33: it cuts repeated checks and reviews, at the lead's request, without dropping the full run before a result is first signed or released. Draft 0.33, 24 December 2026, was the draft after 0.32: it fixes the form's "Explain this one to me first", which reached nobody, and takes the older requests and new rules the lead chose on 24 December. Draft 0.32, 23 December 2026, was the draft after 0.31: it takes in points 121 to 129 of what the Global Childhood Cancer project found on 22 and 23 December, the two items the lead had booked for this draft, and three additions the lead chose on 23 December. Draft 0.31, 22 December 2026, was the draft after 0.30: it takes in what the fit chat and the dashboard chat of the Global Childhood Cancer project found on 20 to 22 December, with the lead's answers of 22 December. Draft 0.30, 21 December 2026, was the draft after 0.29: it takes in what the fit chat of the Global Childhood Cancer project found on 20 December about checks that gate a cluster run, and the lead's decisions of 21 December on it. Drafts 0.14 to 0.31 were made by an AI assistant: 0.14 during an end-to-end test, which the lead decided to keep; 0.15 at the lead's request, from the hemophilia B audit's proposals; 0.16 from two independent end-to-end tests by another AI model and the lead's request for a record of the whole conversation. 0.17 holds six decisions the lead took on what those tests left open. 0.18 holds the lead's three decisions on what the second pair of tests left open (starters for the other forms, starter engines, result tables in each version) and a clearer form page, asked for by the lead. 0.19 holds what the LMIC hemophilia project met, a surer way for the assistant to learn that a form is finished, a home page for each project, and the correction of the panel shown at signing. 0.20 puts the structure and its values into every project's dashboard as a view of its own, at the lead's request. 0.21 takes up the points three overnight sessions of two projects entered in the development log (T-59 to T-62). 0.22 adds a report on how AI was used, built from each project's records once Gate 5 is signed and set against ELEVATE-GenAI and NICE's draft AI methods for evidence framework, at the lead's request. 0.23 holds the lead's decisions on that report: starting texts for the lead's statements at Gate 5, and a view on how AI was used in every dashboard. 0.24 finishes them with the lead's answers on their wording: no claim about licensed material, who reviewed the results asked at Gate 4, the agreement for the AI assistant asked at set-up. 0.25 brings in what two projects reported about the kit (the Global Childhood Cancer project and the hemophilia B project), among them the lead's own words that form entries had become hard to understand: an entry about the model is now written in three plain parts, with what each choice costs to run beside it. 0.26 holds two rules the lead asked for in his own words: questions to anyone are in plain language, as the forms are, and questions to a colleague go as an editable PDF to answer in. 0.27 holds the lead's five requests of 17 December (plain words in everything a person reads; a faster kit; checks layered as in software, with a full check only where a signature rests on results; one rule for every review by a second AI model; a diagram of the whole process) and what three projects reported overnight. 0.28 holds the lead's requests of 17 December, 11:48: a review by a second AI before a dashboard first goes on a public website (from what the LMIC hemophilia project met), every figure and page in the house style, and a skill that says what that style is. 0.29 holds what three projects reported after 0.28, with the lead's six decisions of 18 December: the dashboard starter takes up what the hemophilia B pages proved, a released version stays the one on the website, and a helper on another model may look at pictures. 0.30 moves the cluster's gate from the whole full check to the checks the analysis rests on. 0.31 adds more information and an example to form entries, earlier forms folded away, a long text view for the Methods, the dashboard's tab order, and what the two chats' reviews taught about methods text. 0.32 stops the repeating of checks, adds tests of data sources and of recommended values, splits and shrinks cluster runs, gives each chat its own session number, shows the planned AI models, shares version history between computers, sets rules for a team, and has the assistant recommend a new chat with the words that start it. The lead has not reviewed the changes one by one.)

## Changes since draft 0.1

From rebuilding a second legacy model (Hodgkin lymphoma late effects, R) by following SHEENA page by page.

| Change | Where |
|---|---|
| Reproduction now starts by running the legacy code unchanged, then replaying it patient by patient with its own random numbers, then comparing averages, then comparing the reporting | `playbooks/route-legacy.md`, `playbooks/5-verify.md`, `AGENTS.md` |
| New tool: R's random numbers reproduced in Python | `tools/r_random.py` |
| Comparing many measures: a threshold set for the number compared (`--adjust`) | `tools/mc_compare.py`, `playbooks/5-verify.md` |
| New parameter status `legacy` and distribution type `draws` | `templates/parameters-columns.md` |
| New folder `reference/` and table `inputs/states.csv` | `AGENTS.md`, `playbooks/4-build.md` |
| How to write the check that the engine equals the structure table | `playbooks/4-build.md` |
| Strategies follow the same simulated patients by default | `AGENTS.md`, `playbooks/4-build.md` |
| Git data outside a synchronised folder: the command | `playbooks/0-start.md` |
| The record of the last check is kept out of version control, and check result files hold nothing that changes from run to run, so re-running the checks leaves the project unchanged | `templates/gitignore` |
| More things to look for in a legacy model | `playbooks/route-legacy.md` |
| From the independent review of the Hodgkin example: standard errors when strategies share patients; sizing and reporting a probabilistic analysis; runs come from a saved version; replaced values must take effect or fail; say what each test can and cannot see; reviewers plant errors in a copy | `playbooks/6-analyse.md`, `5-verify.md`, `4-build.md`, `review.md`, `AGENTS.md` |

## Changes since draft 0.2

From completing the Hodgkin audit against the original 2020 output files and building its dashboard.

| Change | Where |
|---|---|
| How a dashboard is built, checked and kept from going stale; display only or recalculate; views for patient-level models | `design/dashboard.md` |
| The fingerprint now also covers `reference/` and `dashboard/` | `tools/kit_common.py`, `AGENTS.md` |
| R's random numbers before version 3.6 | `tools/r_random.py` |
| Replay the original output files at full size where they exist; collect slides, workbooks and guidelines; more things to look for | `playbooks/route-legacy.md` |

## Added after draft 0.3

| Change | Where |
|---|---|
| Putting the dashboard on a website: each saved and checked version is published as a numbered copy and uploaded to the project's own GitHub Pages repository, keeping the newest five, as for the CHEMO dashboards. Each project names its own repository; no account is assumed | `tools/publish.py`, `tools/publish/`, `templates/publish.json`, `playbooks/7-report.md`, `playbooks/0-start.md`, `AGENTS.md` |
| `tools/check.py` records the SHA-256 of the dashboard page; `tools/save.py` records the version it saved and then publishes | `tools/check.py`, `tools/save.py`, `tools/kit_common.py` |
| `releases/` and `dist/` are kept out of version control | `templates/gitignore` |

## Changes in draft 0.4

From the Hodgkin work after draft 0.3: the corrections, the methods section, the website review and versions 9 to 14
of that project. The pages and templates changed. In the tools only two descriptions were corrected; what the tools do
is unchanged.

| Change | Where |
|---|---|
| Findings register: every finding about a legacy model is a numbered row with a status (`open`, `decided`, `corrected`, `resolved`, `accepted`), its measured effect and the decision | `templates/findings-register.csv`, `templates/findings-register-columns.md`, `playbooks/route-legacy.md`, `playbooks/0-start.md`, `AGENTS.md` |
| Corrections to a legacy model are named options in the same engine, off by default; each is tested and measured alone and together; the corrected model is what a reader is shown and the model as built stays in the audit view | `playbooks/route-legacy.md` ("After the audit"), with the engine side in `playbooks/4-build.md` and `AGENTS.md`, the checks in `playbooks/5-verify.md` and the analyses in `playbooks/6-analyse.md` |
| The caution is said once, in the footer bar. Each view says once, in the side panel, which run its results come from and which open findings they depend on. This replaces the earlier rule of a caution strip on every chart | `design/dashboard.md` (the full rule), `AGENTS.md`; wording brought into line in `design/reference-dashboards.md`, `playbooks/3-evidence.md`, `playbooks/6-analyse.md` |
| The footer shows the version number, and the check fails on any other number | `design/dashboard.md` |
| One model version on every view; no "model version" setting for the reader | `design/dashboard.md` |
| The settings panel: the scenario and its values, read-only on audited views, sliders on the live view; a setting that does not apply is not shown; audited and live results on separate views | `design/dashboard.md` |
| No individual records in a page, even with an approved exception to use them in the engine: a summary table instead, and a check that searches the page | `AGENTS.md`, `design/dashboard.md`; reminders in `playbooks/7-report.md`, `playbooks/0-start.md`, `templates/decision-problem.md` |
| What the dashboard check tests, as one table, including phone width (390 px) and tests of what the controls do; test named things, not counts | `design/dashboard.md` (the table), `playbooks/5-verify.md` (when a check must change) |
| The methods section: one copy built from the project's files and shown in the dashboard; three layers (the model in one page, how it works, the decision register with where to change each decision and what it moves) and folded reference tables; states what the scenarios assume; the build stops if the text no longer fits the inputs | `playbooks/7-report.md`, `design/dashboard.md` |
| Picking up and leaving off: find out what is real at the start; do not re-run an analysis that is current; keep `STATUS.md` true, including what is not yet saved; save when work is done and checked | `AGENTS.md`, `templates/STATUS.md`, `playbooks/6-analyse.md` |
| After a save that publishes, confirm the website serves the saved page; where the upload runs | `playbooks/7-report.md`; one line in `AGENTS.md` |
| Sources with terms: licence notices that restrict AI use, logins and paywalls; cite values, do not copy text; say when a value could not be verified; check what group a source describes | `playbooks/3-evidence.md`; the rule in short in `AGENTS.md`; a row in `templates/decision-problem.md` |
| Several decisions go to the lead as one form with the recommendation selected | `AGENTS.md`, `playbooks/route-legacy.md` |
| The name of the model in text that readers see; a development log of every prompt, decision and analysis | `playbooks/0-start.md`, `templates/development-log.md`; the name also in `templates/decision-problem.md` and `AGENTS.md` |
| More things to look for in a legacy model: conversion factors without a source, values applied to a wider group, scenarios never run, settings left from testing, headline inputs that changed between versions, original outputs too large to copy | `playbooks/route-legacy.md` |
| Review: two more points for the independent reviewer (corrections; what a reader is shown) | `playbooks/review.md` |
| The fingerprint also covers `reports/methods/` (the tool already did this; the pages and the tools' own descriptions now say so) | `AGENTS.md`, `design/dashboard.md`, `tools/check.py`, `tools/kit_common.py` |
| When the engine changes: two saves, with the analyses run from the first | `playbooks/6-analyse.md` |
| Which gates apply to an audit, and to corrections after it; which legacy version is the default when two differ; one name for "all decided corrections" | `playbooks/route-legacy.md` |
| The full check must run without files kept outside the project | `design/dashboard.md` |
| Points found by a fresh reader given only this folder and corrected: the full check before a save; the `legacy` status; where the lead signs; the version label just after a save; a table of states (`templates/states.csv`); what a page that only displays results needs | `AGENTS.md`, `playbooks/3-evidence.md`, `playbooks/4-build.md`, `playbooks/0-start.md`, `design/dashboard.md` |

## Tested

| Item | How |
|---|---|
| `tools/awake.py` | Run on macOS: the computer is held awake, a nested call does not stack, the command's exit code is passed on. Used for a 100,000-patient R run and for the uncertainty analyses of the Hodgkin example |
| `tools/mc_compare.py` | Run on the hemophilia B legacy outputs (R against TreeAge, and the Python port against R) and, with `--adjust` logic, on 207 measures of the Hodgkin example |
| `tools/check.py`, `tools/save.py` | Run in a scratch project and in the Hodgkin project: empty project, save refused without a full check, passing check and save, save refused after a change |
| `tools/draw_structure.py` | Run on hemophilia B (three strategies) and Hodgkin (two strategies); every line of the output checked for form |
| `tools/r_random.py` | Regenerated the patient profiles and random numbers saved by 91 R runs of the Hodgkin model; the replayed engine then matched R on all 910,000 patients |
| Reading TreeAge files without TreeAge | Structure, variables, trackers, tables and distributions extracted from two `.trex` files as text |
| The engine conventions in `AGENTS.md` | Used for hemophilia B (three strategies) and Hodgkin (general population and 16 scenarios) |
| `playbooks/0-start.md`, `route-legacy.md`, `4-build.md`, `5-verify.md`, and the analysis part of `6-analyse.md` | Followed for the Hodgkin example as a full project: folders, inputs with sources, structure table, engine, eight checks, validation report, independent review, save, base case, dose-reduction plans and probabilistic analysis |
| The check that the engine's moves equal `inputs/structure.csv` | Written and run for the Hodgkin example |
| Independent review by a fresh AI session with `playbooks/review.md` | Done for the Hodgkin example. It confirmed the engine and found nine points in the reporting and the write-up, all since addressed |
| The probabilistic analysis guidance (number of patients per draw from a pilot) | Used for the Hodgkin example: 1,000 draws |
| Instruction to study the two reference dashboards before building one | Written in `design/reference-dashboards.md`, `AGENTS.md` and `playbooks/7-report.md` after the first Hodgkin dashboard was built without it. Not yet tried by an assistant starting fresh |
| Dashboard built from the engine's results, in the CHEMO look, with a browser check | Done for the Hodgkin example: 9 tabs including a live "What if?" tab. From its v13 the check reports 18 views opened in Chrome and 548 numbers on screen compared with the data (its development log, H-36) |
| Findings register | Done for the Hodgkin example: 26 findings (11 corrected, 8 resolved, 4 accepted, 3 open), counted from its `reports/findings-register.csv` when this page was written. That register has three columns (n, status, note); the kit's template has more |
| Corrections as named options, off by default | Done for the Hodgkin example: its check 12 tests each correction against a hand calculation or an exact property, and the reproduction checks still pass with every option off (12 of 12 checks at its v13 and v14, from its log) |
| The caution once in the footer, run labels once per view, the version number in the footer | Done for the Hodgkin example and tested in its check 10 (its log, H-29, H-34, H-35). The version test was shown to fail with a wrong number |
| No individual records in a published page | Done for the Hodgkin example: a summary table of 67 groups replaces 667 records; its check found 0 matches in the page as built and 667 when the records were copied back in (its log, H-24) |
| The settings panel with read-only values and live sliders, and tests of what the controls do | Done for the Hodgkin example at v13 (its log, H-36) |
| The methods section in three layers, built from the project's files and shown inside the dashboard, with a build that stops when the text no longer fits the inputs | Done for the Hodgkin example (its log, H-30, H-37). The guard was tested by changing one dose in memory |
| Checking the website after a save | Done for the Hodgkin example at v13: the website served a page with the same SHA-256 as the saved page about three minutes after the save (its log, H-36) |
| A fresh reader's test of this draft | Done on 10 December: an AI session given only this folder answered 18 situations taken from the Hodgkin work; all 18 had an answer in the pages. It listed 12 contradictions, 19 ambiguities and 8 loose references; the ones acted on are in the table of changes above, the rest are below |
| Replay of original output files made with R 3.5.1 | Done for the Hodgkin example: 61 original runs, 30.5 million simulated patients, none differ |
| Git data kept outside a synchronised folder | Done for the Hodgkin example: the project sits in a synchronised folder with a one-line `.git` file pointing to the data elsewhere; check and save were run from there |
| `tools/publish.py` and the save that publishes | Run in a scratch project: published after a passing full check and save; refused with no page, with a page changed after the check, with a page built from other files, and with a full check that was not saved; publishing the same version again changes nothing |
| `tools/publish/sync.sh` and `tidy.py` | Run in a scratch project against a local copy of a repository: uploads the new version, keeps the newest commits (README kept), refuses a file that does not match `release.json`, does nothing when nothing changed, moves older numbered copies to the archive with a list |
| `tools/publish/setup.py` and the upload under launchd | Done for the Hodgkin example on macOS with OneDrive: the repository and the account's sign-in checked, the launchd agent installed, v11 uploaded by the agent, and the website opened in a browser (its file has the same SHA-256 as v11). The stored fine-grained token first had to be given access to the new repository, and Pages had to be switched on by hand because the token may not do it |

## Not tested

| Item | Why |
|---|---|
| Draft 0.4 used on a project | The pages were written from the Hodgkin project's files, decisions and log, and read by a fresh AI session (above). No project has yet been started or continued with them. The checks of the Hodgkin project were not re-run when this draft was written, and the Hodgkin project still carries the draft 0.3 pages |
| Points from the first fresh reader still open | No starter dashboard in SHEENA: `design/dashboard.md` describes `dashboard/build.py` and `dashboard/template.html` and points to the Hodgkin project, which a project started from this folder alone does not have. (Closed in draft 0.8: a template for `reports/legacy-description.md`, a `requirements.txt`, and what `python` means in these pages) |
| The phone-width test inside the dashboard check | In the Hodgkin example the 390 px width was checked by screenshots, not by its check 10 |
| The findings-register template with its full set of columns | The Hodgkin register has three columns. The hemophilia B project's register was not compared with the template when draft 0.8 was written |
| A cost-effectiveness model with corrections | The Hodgkin example reports life expectancy and QALYs only. Costs, one-way sensitivity analysis and the cost views are still untried (below) |
| The automatic upload on the computer used in the evening of 10 December | `tools/publish/setup.py --status` reported "not set up" there; the Hodgkin page reached its website through the synchronised `dist/` folder and another computer (its log, H-36) |
| `tools/awake.py` on Linux and Windows | No such computer was available |
| How the diagrams look when displayed | The text was produced and checked; the rendered pictures have not been looked at |
| The playbooks for a new model (1-question, 2-structure, 3-evidence, 6-analyse, 7-report) and the five gates with a lead signing | Both examples are audits of legacy models; no gate has been signed yet |
| Environment set-up with uv | uv was not installed on the computer used |
| One-way sensitivity analysis and value-of-information guidance | Not needed for the two audits |
| `tools/r_random.py` for `rbinom` and other distributions not listed in its description | `runif`, `sample`, `rdunif`, `rnorm`, `rgamma`, `rbeta` and weighted `sample` are covered from draft 0.8 (below). Others have not been needed |
| A browser copy of the engine for a second model | The one built for the Hodgkin example ("What if?" tab, `dashboard/sim.js`, check 11) works; its parity code is specific to that model and has not been written a second time |
| A map view, and cost views | No multi-country or costed model yet |
| Playwright with its own downloaded browser | The download was blocked by the network used; the check ran with the computer's Chrome |
| Use with assistants other than the one that drafted it | Not tried |
| Publishing on Windows or Linux | The automatic upload uses macOS launchd; elsewhere the file is uploaded by hand |
| `setup.py --sign-in` with a new token, and an organisation's repository | The Hodgkin example used a sign-in already stored on the Mac and a personal repository |
| Moving older releases out of OneDrive when run by launchd | Tested on ordinary folders; the first move in OneDrive will happen after the sixth published version |

## Changes in draft 0.5

From the Hodgkin work on 10 and 11 December: a survivor given no treatment still lost 6.8 years against the general
population (finding 27 of that project). Documentation and templates only; what the tools do is unchanged.

| Change | Where |
|---|---|
| The null test (extreme-value test): with the intervention removed, the model must return its comparator. When to run it, how, what to do when the model fails (switch one mechanism off at a time, tabulate events by age against the comparator), the four causes found in the Hodgkin example, the approaches (explain only; second measure; model only the excess; coherent background with calibration; re-estimate as an excess over a reference group), and how to calibrate to meet it without tuning to pass | `playbooks/5-verify.md` ("The null test"; ladder step 3b), `AGENTS.md` ("Run the null test") |
| A check template for the null test, with a self-test on a toy model that shows it passes and fails where it should | `templates/null-test-check.py` |
| Ask at Gate 2 where the comparator is and whether it is a run of the same model | `playbooks/2-structure.md` |
| For a legacy model, run the null test on the model as built and report it as a finding | `playbooks/route-legacy.md` |
| The null test is a row of the validation report, and is reported with the results | `templates/validation-report.md`, `playbooks/6-analyse.md` |
| The audit view shows the null test and what each structure gives | `design/dashboard.md` |

## Changes in draft 0.6

From the Hodgkin work later on 11 December: making the null-test correction the default, a report from the lead that a
setting did not seem to change the data, and a summary for the author of the legacy model. Pages only.

| Change | Where |
|---|---|
| Every setting shown must change something visible on its view; a view with no settings says so; fixed cards beside cards that follow a setting get a header saying so and the card that follows the setting is named; say what a setting applies to (for example a discount rate that applies to QALYs only). The dashboard check tests this on every view | `design/dashboard.md` (settings panel and the table of tests) |
| When an option becomes the default: what to move, what to re-run and what to reuse, notes on older run-log rows, a scan for stale wording, counts from the register by script, the decision recorded the same day | `playbooks/route-legacy.md` |
| A summary for the author of the legacy model: contents, built by a script from the run files, checked by a second script that recomputes from the raw files, and the pages looked at as they will be read | `playbooks/7-report.md`; pointer in `playbooks/route-legacy.md` |
| Numbers in text come from files; counts of findings by status come from the register | `AGENTS.md` |

## Added after draft 0.6

| Change | Where |
|---|---|
| A view that compares the reader's own strategies: named strategies, the same simulated patients, differences with chance error against a chosen reference, agreement with audited scenarios, storage and links with every value checked, a cap, uncertainty on demand; and what the dashboard check tests for it | `design/dashboard.md` (new section and a row in the table of tests) |
| A figure that needs a finer level than the saved run holds: run again with the same seed and make the build stop unless the new run reproduces the saved one | `design/dashboard.md` (settings panel section) |

| A dashboard audit: every view at three widths, every chart measured for text that is cut off, overlapped or crossed by a line; phone layout rules; spell out codes | `design/dashboard.md` (new rules, a row in the table of tests) |

## Added in draft 0.7

From the layout and text audit of the Hodgkin dashboard (its v25 to v27) and a check of this kit against that project.

| Change | Where |
|---|---|
| A tool that measures every chart of any dashboard page for text cut off, text on text, a line or curve through a number, and sideways scrolling, at three widths; with a self-test on a clean and a flawed toy page | `tools/check_dashboard_layout.py` |
| How to audit a finished page: look at every view at three widths, measure the charts, read the text for truth against the run files, read it as the lead would, try extreme values, repeat on the published page | `design/dashboard.md` ("Auditing a finished page") |
| A test row for the footer mark (the small "Built with SHEENA" mark exactly once at the end of the footer bar) | `design/dashboard.md` (table of tests); the Hodgkin dashboard now shows it and its check 10 tests it |
| After writing a record, read it back | `AGENTS.md` ("Picking up and leaving off") |
| The project copy of these pages was brought level with this folder, including the name SHEENA and the brand files | the Hodgkin project's `AGENTS.md`, `README.md`, `design/`, `playbooks/`, `templates/`, `tools/` |

Tested: the tool's `--self-test` (finds the four faults of the flawed page and nothing on the clean one); the tool on the Hodgkin page
at v26 (nothing found at 1440 and 390 px) and on its saved v24 page (34 problems found at 390 px, all of which the audit had found by
other means). Not tested: the tool on a dashboard that is not the Hodgkin one, on Firefox or Safari, or on a page whose charts are
not SVG.

Tested in the Hodgkin project at its v22 to v24 (its log, H-45 to H-47): each test of the compare view was shown to fail
on a planted fault. Not tested: a compare view written for a second model.

Tested in the Hodgkin project at its v18 to v20 (its log, H-43 onwards): the settings test was written after a browser probe found an
Overview scenario selector that changed nothing, and passes on the fixed page (it was not run against the old page); the summary was built and checked by the two scripts named
in its `reports/`. Not tested: these pages followed by a project started from this folder.

## Changes in draft 0.8

From the first project started from this folder alone (hemophilia B, an audit), which listed twenty points where these
pages fell short; from the lead's request that every project keep a full record of the work by itself; and from the
lead's request for a report of computing times.

### The twenty points

| # | Where the pages fell short | What changed | Where |
|---|---|---|---|
| 1, 4 | Where the project folder goes; whether the whole of SHEENA or only the templates is copied | A project is a copy of the whole of SHEENA with its own files beside it. One command makes it, puts the forms in place and starts its log | `tools/new_project.py`, `playbooks/0-start.md`, `README.md` |
| 2 | Nothing said to check that the session is working in the project folder | "Before anything else": check where you are; the session start prints the folder and warns if the command was run from outside it | `AGENTS.md`, `tools/log.py` |
| 3 | `README.md` and this page gave different draft numbers | The number is stated on this page only, and a check fails if another page states one | `README.md`, `tools/check_kit.py` |
| 5 | No method for finding which version produced the published results, or for when none does | Five steps of evidence, and what to say when one, several or no version matches | `playbooks/route-legacy.md` ("Which version produced the published results") |
| 6 | "Report both" had no place for the published value | Tables that set the published inputs and results beside the code's and the reproduced ones | `templates/published-inputs.csv`, `templates/published-results.csv`, `templates/publication-and-versions-columns.md`, `playbooks/3-evidence.md` |
| 7 | Does a reference list count as copied text? | A reference list and the short quote that holds a value may be kept; abstracts, passages and whole tables may not | `playbooks/3-evidence.md`; the rule for reference lists also in `AGENTS.md` |
| 8 | The newest code sat in a folder with another name | Search the whole area for the model's files and group copies by content; keep the dates | `tools/legacy_files.py inventory`, `playbooks/route-legacy.md` ("Finding and copying the files") |
| 9 | No template for the description of the legacy model | A template with thirteen headings, put in place for an audit or an update | `templates/legacy-description.md` |
| 10 | "Numbers come from files" was unclear for values that stand in legacy code | Such a value may be written with its file and line; legacy files never change | `AGENTS.md`, `templates/legacy-description.md` |
| 11 | No guidance for 93 differences between versions, many structural | Every difference is listed; values, rules, structure, reporting and cosmetic differences are each handled their own way; measure the version as a whole first | `playbooks/route-legacy.md` ("When two versions differ in many places"), `templates/version-differences.csv` |
| 12 | Are a helper agent's claims "shown in this session"? | Only where it ran something you can see or run again. What it read is labelled so, a sample is checked, and the brief is logged | `AGENTS.md`, `playbooks/5-verify.md`, `tools/log.py helper` |
| 13 | The null-test template failed on a legacy model's known failure and so stopped every save | A recorded result: the check says the null test does not pass, passes while exactly that result holds, and fails on anything else | `templates/null-test-check.py`, `playbooks/5-verify.md`, `AGENTS.md` |
| 14 | The null-test template compared one average | It compares every column patient by patient; the tolerance is a limit on one mean, a limit per column, or "identical" | `templates/null-test-check.py`, `playbooks/5-verify.md` |
| 15 | Nothing said to take times from the clock | The log writes its own times; other records take theirs from `python tools/log.py now` | `AGENTS.md`, `tools/log.py`, `templates/STATUS.md` |
| 16 | A read across the network stopped early without an error | Copy with proof (size and SHA-256 against the source), read the copy, and check the number of rows of every table read | `tools/legacy_files.py copy`, `AGENTS.md` ("Read files whole"), `playbooks/4-build.md`, `playbooks/5-verify.md` |
| 17 | No test that each patient's random stream is its own; a replay could not see the fault | A check template for the stream, and the rule that a replay proves the logic and not the engine's own random numbers | `templates/own-stream-check.py`, `playbooks/4-build.md`, `playbooks/5-verify.md` |
| 18 | Installing an old R was undocumented | The recipe that worked for R 3.5.1 on a Mac, where to keep such an environment, and what to record | `playbooks/route-legacy.md` ("Running an old version of R"), `templates/STATUS.md` ("Environment") |
| 19 | May recomputing a long legacy summary script's rules stand in for running it? | Only where the tables the script itself wrote still exist and are matched cell for cell; say which was done and list the unchanged run as not done | `playbooks/route-legacy.md` (step 5) |
| 20 | The run log could not mark a superseded run | A `status` column (`superseded`, `comparison only`) and `superseded_by`; rows are never deleted; an earlier line that said to remove a row is corrected | `templates/run-log.csv`, `templates/times-columns.md`, `playbooks/4-build.md`, `playbooks/6-analyse.md` |

### The activity log

Every project keeps, by itself, a record of every prompt, decision, check, analysis and saved version.

| Change | Where |
|---|---|
| The record: one entry per line, added at the end, with the time from the clock. Each entry carries a fingerprint of the one before, and the log must still begin with the log saved in the last version, so a later change shows (the limit is stated in `playbooks/activity-log.md`) | `tools/log.py`, `tools/kit_common.py`; kept in the project's `log/` |
| The tools write their own entries: each check run, each saved version, each long run with its time and memory, each analysis, the setting up of the project | `tools/check.py`, `tools/save.py`, `tools/awake.py`, `tools/kit_common.py` (`record_run`), `tools/new_project.py` |
| The assistant records the lead's messages word for word, plans, decisions, what was done, findings, helper agents, corrections, and what was not done | `AGENTS.md` ("Before anything else", "Keep the activity log"), `playbooks/activity-log.md` |
| A version cannot be saved while the log holds no prompt for the session in progress, does not say what was done since the last save, or has been changed | `tools/save.py` |
| A page to read, rebuilt at every save and saved with the version; counts for the statement on the use of AI; what to hand a reviewer | `tools/log.py build`, `tools/log.py stats`, `playbooks/activity-log.md`, `playbooks/7-report.md`, `playbooks/review.md` |
| The hand-written log across projects is now the lead's choice, above the projects | `templates/development-log.md` |

### The time report

| Change | Where |
|---|---|
| A report of how long the legacy model took, how long the rebuilt engine takes for each kind of analysis, the two side by side per million simulated patients, and an estimate for larger analyses; rebuilt at every save once there is a time to report | `tools/time_report.py`, written to the project's `reports/time-report.md` |
| The legacy times, each with its source and how it is known; read from a cluster's job logs (LSF) by a command | `templates/legacy-times.csv`, `templates/times-columns.md`, `playbooks/route-legacy.md` ("How long the legacy model took") |
| Each analysis records its time, its size, the cores and the computer | `tools/kit_common.py` (`record_run`, `computer`), `templates/run-log.csv`, `playbooks/4-build.md`, `playbooks/6-analyse.md` |

### Also

| Change | Where |
|---|---|
| R's random numbers: `rdunif`, `rnorm`, `rgamma`, `rbeta` and weighted `sample` added, as extended in the hemophilia B project | `tools/r_random.py` |
| A check of SHEENA itself, to run after any change to it | `tools/check_kit.py`, `README.md` ("Changing SHEENA") |
| A list of packages and versions for a new project; where the environment is kept and how it is made again | `templates/requirements.txt`, `templates/STATUS.md` |

### Tested in draft 0.8 (run on 12 December 2026 unless a source is named)

| Item | How |
|---|---|
| `tools/log.py` | Its self-test: 19 cases, among them that a save is not allowed without a prompt for the session or without what was done, that a changed entry and a removed entry are found, and that after a save a change to the newest entry is found |
| The log with `check.py`, `save.py`, `awake.py`, `new_project.py` and `record_run` | In scratch projects made with `tools/new_project.py` outside any synchronised folder: a save was refused with no prompt, refused with nothing recorded as done, allowed with both, refused again for a second save until new work was recorded, and refused after an old entry was altered; a failing check, a long run and an analysis each appeared in the log; the page to read and the time report were in the saved version; nothing was left changed after the save |
| `tools/new_project.py` | Refused a folder inside SHEENA, a folder inside another project and a folder that was not empty; made a project with 17 forms in place for an audit. `tools/log.py start` refused to start a log in the SHEENA folder itself |
| `tools/legacy_files.py` | Its self-test: 9 cases, among them copies of one file found in folders of other names, folders too deep to be entered reported, a copy that stops early caught, a copy of the right size with changed contents caught |
| `templates/null-test-check.py` | Its self-test: 12 cases, among them a counter that differs in some patients while the averages agree, values that differ in the last digits, and a recorded result that holds, that has something added, and that is gone |
| `templates/own-stream-check.py` | Its self-test: 6 cases, among them cycles that reuse the numbers drawn at the start of life (the fault found in the hemophilia B project) |
| `tools/time_report.py` | Its self-test: 12 cases. Then on real files in a scratch project: three job logs of the hemophilia B model's 2020 cluster runs (39 job reports read; the last completed try of each job kept; for example one 500,000-patient job at 5 h 7 min on the clock, 5 h 22 min of processor time and 2.9 GB), and copies of the run logs of the Hodgkin project (24 runs) and the hemophilia B project (5 runs, 2 of them left out as superseded) |
| `tools/r_random.py` as extended | The hemophilia B project's check, run on a scratch copy with this folder's file: every stored value drawn by R 3.5.1 and R 4.5.3 matched exactly (that project counts 29,988 and 59,976 values). For `runif` and `sample` it gives the same numbers as the earlier file |
| A save that git cannot make | In a scratch project with no git identity allowed: the save reported it, `versions.csv` was left without the version, and the log carries a correction |
| A fresh reader's test of this draft | An AI session given only this folder answered 20 situations (the twenty points, the log, the time report) and tried the tools in a scratch project of its own. Every situation had an answer and every tool ran. It reported 16 contradictions, 4 loose references and 11 ambiguities in the new material. Four of its claims were run again here: three were confirmed (a change to the newest log entries went unnoticed; "identical" accepted differences in the last digits; an inventory passed over folders deeper than its limit in silence) and one was not reproduced as first tried. All four, and most of the rest, were then corrected in the tools and pages; what is left is in the table below |
| `tools/check_kit.py` | Run in this folder: no problems. On its first run it found a draft number in `README.md`, templates named in no page and itself named in no page; all corrected |

### Not tested in draft 0.8

| Item | Why |
|---|---|
| Points from the second fresh reader left open | The check that compares `tools/r_random.py` with values drawn by real R is kept with the hemophilia B example, not in this folder. No tool marks a run-log row as superseded; it is edited by hand (closed in draft 0.9: `tools/runs.py`). `tools/check_kit.py` tests file names in the pages, not step numbers or section names. The order of the reproduction ladder (run the legacy code first, or replay the original outputs first) reads two ways. Which claims of the reader were only read, not run, is in the development log |
| Draft 0.8 followed through a project | The tools were run in scratch projects. No model has been built or audited with these pages yet. The hemophilia B and Hodgkin projects still carry the draft 0.7 pages and tools, and have no `log/` folder |
| Whether an assistant keeps the log as the pages ask | The save refuses when the log is behind, but only the assistant can enter a prompt word for word. Recording prompts through a hook of the assistant software, where it has one, was not built |
| Bringing an existing project's history into its new log | The page says how (notes marked as written afterwards); not done for either worked example |
| The recipe for R 3.5.1 | Taken from the hemophilia B project's `STATUS.md`; not run when this draft was written, and not tried on another computer (draft 0.9: it was run in that project on 11 December 2026, on one computer) |
| The job-log reader on a scheduler other than LSF | Only LSF output was available |
| `tools/awake.py` memory figure on Linux, and the log on Windows | Run on macOS only |
| The templates for the published inputs and results, the version differences and the legacy description | Written from what the hemophilia B project made for itself; not yet filled in by a project |
| The time report's estimates against a measured large run | The estimates scale a recorded run; none was checked by running the larger analysis |
| Two sessions writing to one project's log at the same moment | The tool takes turns through a marker file; this was not tried under load |


## Changes in draft 0.9

From the hemophilia B audit's speed comparison (the legacy R code against the Python engine) and its estimate of the
probabilistic analysis, and from the lead's rule of 12 December 2026: when the estimate for a piece of work on the lead's
computer is more than 4 to 6 hours, the lead decides whether to stop and send that part to a cluster. Also closes the two
of the hemophilia B session's points that draft 0.8 left open (20: marking a superseded run; 21: running on a cluster).

| Change | Where |
|---|---|
| The long-run point: 4 to 6 hours of the lead's computer; the tools act at 4 (`LONG_RUN_HOURS`). Past it, the assistant stops and puts the choice to the lead: run here (when), on a cluster, or smaller | `AGENTS.md` ("Speed"), `playbooks/6-analyse.md` ("Long runs"), `playbooks/4-build.md` (step 3), `README.md`, `tools/kit_common.py` |
| `awake.py --estimate-hours H --decided "..."`: a run estimated past the point is refused (exit 3) until the lead's choice is given; the estimate and the choice go into the activity log | `tools/awake.py` (now with a self-test) |
| The time report marks every estimate past the point | `tools/time_report.py` |
| Writing each draw as it finishes, keeping summaries rather than every patient of every draw, checking a long run's first draws against the estimate | `playbooks/6-analyse.md` ("Long runs") |
| Another language is not the first answer to a long run; measure where the time goes, and only after the cluster | `AGENTS.md`, `playbooks/6-analyse.md` |
| Running on a cluster: prepare jobs from a saved version and its commit (LSF or Slurm array), set up on the cluster with the full check passing there, each job refusing other files and recording itself, one run-log row gathered with the version the jobs ran | `tools/cluster.py` (new), `playbooks/6-analyse.md` ("Running on a cluster"); `kit_common.record_run` takes `version` and `computer_name` |
| Replaying very large original output: estimate first; sample patients, sample files, or replay on a cluster | `playbooks/route-legacy.md` (step 5) |
| Marking a run superseded or comparison only, by tool, never deleting; `none yet` filled in later | `tools/runs.py` (new), `kit_common.mark_run`, `playbooks/4-build.md` (step 4), `playbooks/6-analyse.md` |

### The hemophilia B session's twenty-one points, checked against this draft (12 December 2026)

Searched in the pages and tools by the hemophilia B session, not taken from the log of draft 0.8.

| Point | Answered in |
|---|---|
| 1 Where a project folder goes; copying the kit | `tools/new_project.py`, `playbooks/0-start.md` |
| 2 Checking the working folder | `AGENTS.md`, "Before anything else", 1 |
| 3 Draft numbers that disagree | `tools/check_kit.py`; the number is stated only in this file |
| 4 What to copy | `tools/new_project.py` |
| 5 Which version produced the published results | `playbooks/route-legacy.md`, "Which version produced the published results" |
| 6 The published value beside the code's | `templates/published-inputs.csv`, `published-results.csv` |
| 7 Reference lists and terms of use | `AGENTS.md`, `playbooks/3-evidence.md` |
| 8 Newer code in other folders | `tools/legacy_files.py` (inventory by content), `playbooks/route-legacy.md` |
| 9 A template for the legacy description | `templates/legacy-description.md` |
| 10 Legacy values in prose | `AGENTS.md`, "Numbers in text come from files" |
| 11 Many differences between versions | `playbooks/route-legacy.md`, "When two versions differ in many places"; `templates/version-differences.csv` |
| 12 Claims of helper agents | `tools/log.py helper`; `AGENTS.md` |
| 13, 14 The null test of a legacy model; its tolerance | `templates/null-test-check.py`, `playbooks/5-verify.md` |
| 15 Times from the clock | `tools/log.py now`, `playbooks/activity-log.md` |
| 16 Network reads that stop early | `kit_common.expect_rows`, `playbooks/route-legacy.md`, `playbooks/4-build.md` |
| 17 Testing the own random stream | `templates/own-stream-check.py`, `playbooks/4-build.md` |
| 18 Installing an old R | `playbooks/route-legacy.md`, "Running an old version of R" |
| 19 A costly legacy summary script | `playbooks/route-legacy.md`, step 5 ("Compare the reporting") |
| 20 Marking a superseded run | `tools/runs.py` (this draft; the columns came in 0.8) |
| 21 Running on a cluster tied to a saved version | `tools/cluster.py`, `playbooks/6-analyse.md` (this draft) |

### Tested in draft 0.9 (run on 12 December 2026)

- Self-tests: `tools/runs.py` 12 of 12 cases; `tools/cluster.py` 13 of 13 (in a scratch git project: an unsaved version and a command without `{job}` refused; LSF and Slurm scripts written; jobs record themselves; a job refuses changed files; a finished job is not run twice; gather refuses a missing job, a failed job and a job from another version, and otherwise writes one run-log row with the jobs' version); `tools/awake.py` 6 of 6; `tools/time_report.py` with two new cases (an estimate under 4 hours not marked, one over marked); the other self-tests as before. `tools/check_kit.py`: 0 problems.
- Each new check was shown to fail on a planted fault, in a scratch copy of the tools: a replacement not in the log accepted (runs.py: 7 of 10 at the time); a job running other files (cluster.py: 11 of 13); gather ignoring missing jobs (11 of 13); a long run started without a decision (awake.py: 4 of 6); long estimates not marked (time_report.py failed).
- The R 3.5.1 recipe of `playbooks/route-legacy.md` was run in the hemophilia B project on 11 December 2026 (Apple M3, Rosetta), and the legacy code ran unchanged with it.
- The numbers quoted in "Long runs" (1½ days, 8 days, 11 and 60 times, 5 times on eight cores, 120 GB, 400 GB) come from that project's `reports/performance.md`, run log and share listing.

### Not tested in draft 0.9

| Item | Why |
|---|---|
| `tools/cluster.py` on a real cluster | Run only in scratch projects on a Mac; no job was submitted to LSF or Slurm. The scripts' `#BSUB`/`#SBATCH` lines follow the 2020 hemophilia B job scripts (LSF) and Slurm's documentation as known, not a cluster's own rules (memory units, time limits, modules) |
| The cluster copy giving the same numbers as the lead's computer | The design requires the full check to pass there; not yet seen. Platform maths libraries can differ in the last bit (`tools/r_random.py` notes a case), which an exact replay check would show |
| The 4-hour point applied by a project | Neither worked example has run with draft 0.9 |
| Copying back many job records and large outputs | Not tried at scale |

## Changes in draft 0.10

From the lead's question of 12 December 2026, after the hemophilia B audit and at the start of the Global Childhood
Cancer project: should the null test be relaxed, with the assistant judging whether it is appropriate and the lead
deciding? The answer agreed: the run stays; the judgement moves to where it belongs.

What the projects had shown when this was written (read from their files): in the Hodgkin project the test took 14.4
seconds of a 237-second full check and showed a survivor given no treatment losing 6.76 years against the general
population, which changed the base case; the assistant had listed that loss as one of twenty findings and the lead
saw that it was the important one. In the hemophilia B project it took 11.3 seconds of 160 and showed one counter
differing in 219 of 10,000 patients, with cost and QALYs identical. The Global Childhood Cancer project had not run
one yet.

| Change | Where |
|---|---|
| Which null tests apply to a model is a judgement: the assistant lists the candidates and recommends for each, the lead decides, at Gate 2 (for an audit, before the first run). "Does not apply" is an allowed answer, with a reason about the model and the lead's decision; the assistant does not decide it alone | `playbooks/5-verify.md` ("Which null tests apply"), `playbooks/2-structure.md` (step 6, Gate 2), `playbooks/route-legacy.md` ("What to look for"), `AGENTS.md` ("Run the null tests"), `README.md` |
| Running the tests that apply is not a judgement: by script, before any result is shown, and the result always reported, whatever it is and whatever the lead decided about it | `playbooks/5-verify.md` ("The rule in short", "What is reported"), `AGENTS.md`, `templates/validation-report.md` (row 3b), `playbooks/7-report.md` (methods), `design/dashboard.md` (audit view) |
| Three kinds of null test, so that a model of scenarios or an arithmetic model has tests too: two runs of the same engine; a comparator outside the model; the model at a limit against the value it must give | `playbooks/5-verify.md`, `templates/null-tests-columns.md` |
| Two kinds of result: where both sides are the same engine, or a limit, the sides must be identical and a difference is a fact, reported as a finding; where the comparator is outside the model, a difference is a question of structure, with the tolerance set beforehand. In both the lead decides what is done | `playbooks/5-verify.md` ("Two kinds of result") |
| A table of the null tests considered: recommendation, reason, the lead's decision, the check, the result. Put in place in every new project | `templates/null-tests.csv`, `templates/null-tests-columns.md`, `tools/new_project.py`; kept in the project as `reports/null-tests.csv` |
| The full check reads that table: it fails on a decision with nobody's name, a "does not apply" without a reason, a same-engine test whose tolerance is not "identical", or a check that is named and does not exist; it prints a note while nothing is proposed, while a proposal waits for the lead, and while a test that applies has no check or result | `tools/check.py` (now with a self-test), `tools/kit_common.py` (`null_test_notes`) |
| The check template states its kind and refuses a same-engine test with any tolerance other than "identical"; "patient" may be read as a cell for a cohort or arithmetic model | `templates/null-test-check.py` |
| The independent reviewer asks whether the null tests chosen are the right ones, whether each "does not apply" is justified, and names one that was not considered | `playbooks/review.md` (point 7) |

### Tested in draft 0.10 (run on 12 December 2026)

- `tools/check.py --self-test`: 14 of 14 cases (what fails the check and what is only a note).
- `templates/null-test-check.py --self-test`: 15 cases, three of them new (a same-engine test with a limit on the mean refused; a same-engine test that is identical passes; a test whose kind is not stated refused).
- A scratch project made with `tools/new_project.py` outside any synchronised folder: the table was in place; with an engine and an empty table the full check printed a note and passed; two proposals printed two notes; with the lead's decision entered and a check named but not written the full check failed and the save was refused; the check copied from the template failed until its kind was set; filled in for a toy model it passed and the version was saved.
- `tools/check_kit.py`: 0 problems, 9 self-tests.

### Not tested in draft 0.10

| Item | Why |
|---|---|
| The applicability step in a real project | No project has yet listed its null tests in the table, had the lead decide, and run them. The Global Childhood Cancer project is the first that could; it was made with draft 0.9 and does not have the table |
| Whether the assistant's list of candidate null tests is a good one | The pages give three kinds with examples from three models; whether an assistant finds the tests that matter for a fourth is not known. The reviewer's point 7 is the guard |
| An `identity` test and a cell-by-cell test on a real arithmetic model | The template was run on toy data only |
| The three worked examples | Not changed. The Hodgkin and hemophilia B projects run their null tests from their own checks and have no table; the full check says nothing about a project without one |


## Changes in draft 0.11

From the lead's mock walk-through of starting a new model, 12 December 2026: the start asked for a set phrase and a
path, and put about six set-up questions and a folder switch to the lead before the first question about the model.
The lead asked that the start be in plain language, that everything a command can find out be checked rather than
asked, and that the assistant recommend, the lead approve, and the assistant do.

| Change | Where |
|---|---|
| The lead starts in their own words; no set phrase, file name or path | `README.md` ("Start"), `playbooks/0-start.md`, the pointer files for each assistant |
| A check of the computer before anything is asked or made: Python the packages support, uv, git and its name and email (or the one used by the most recent project), synchronised folders, disk space, and optional Chrome, GitHub command line and R; with the recommended project folder, environment and git-data folder. It changes nothing | `tools/preflight.py` (new, with a self-test) |
| One form to the lead with the recommendation chosen in each row; rows the check settled are shown as one line | `playbooks/0-start.md` (step 2) |
| One command makes the folder and sets up the software: the environment made and installed outside any synchronised folder, version control (git data outside a synchronised folder), the name and email for saved versions, the first check, and all of it written into `STATUS.md` and the activity log | `tools/new_project.py --setup` |
| The assistant moves itself into the project folder where it can; it asks the lead to open it only where it cannot, and never asks for a typed path | `playbooks/0-start.md` (step 4) |
| A standing rule: ask only what a command cannot find out; do the approved work rather than giving the lead steps | `AGENTS.md` |
| Go straight on from set-up to the first playbook without waiting to be told | `playbooks/0-start.md` |
| Gate 1 is a draft of the whole decision problem with recommendations, not an interview topic by topic | `playbooks/1-question.md` |
| After the lead's first draft of a form: "unsure, mark settled" confused (choosing the recommended option did not count, and the lead was asked twice). Replaced by four kinds of entry: filled in; your choice (nothing chosen, recommendation labelled, picking is the answer); a direct question with a free-text box and a suggestion; already decided (shown, not asked). Each entry shows "Your choice", "Question" or "Done", and the top says what is left | `tools/form.py`, `playbooks/1-question.md`, `AGENTS.md` |
| Typing errors in the lead's free text are corrected by the assistant and listed, not asked about; only a truly unclear word is asked (the lead's rule, 12 December 2026) | `playbooks/1-question.md` |
| Going back: one page lists all the project's forms with their state (`form.py home`), and any signed form can be opened, changed and signed again. That makes the next version: the earlier is kept, each change (old and new answer) goes to `decisions.md` and the log, and signed later gates are marked "needs review" until signed again. `form.py list` at the start of a session shows them. Signing with comments the assistant has not read asks for confirmation and records them | `tools/form.py`, `AGENTS.md`, `README.md`, `playbooks/1-question.md` |
| Proposals in the form: the lead asked to change the population after signing, but the proposed wording was only in `decisions.md`, so the form still showed the old answer and the lead signed a version 2 with nothing changed; an earlier spelling correction made only in `decision-problem.md` was also written over. Now the assistant puts a suggested answer into the form (`form.py propose`), shown filled in and marked "Proposed" with its reason and the signed answer beside it; and a form with no change cannot be signed again (except to confirm a form marked for review) | `tools/form.py`, `playbooks/1-question.md`, `AGENTS.md` |
| The route is recommended from evidence: the check lists the models already beside SHEENA, the assistant reads any that could touch the topic, and names the one that points to an audit or update, or a related one a new model could draw on | `tools/preflight.py`, `playbooks/0-start.md` |
| Forms in the lead's browser: the assistant writes the questions with its recommendation chosen and unsure entries marked; the lead edits, comments, saves and signs in the page, which writes the answers, the target document, `sign-off.md` and the activity log. Served by this computer to itself only, with a one-time link; it cannot be signed while an unsure entry is unsettled or an answer is empty. Every gate is signed this way | `tools/form.py` (new, with a self-test), `AGENTS.md`, `README.md`, playbooks 1, 2, 3, 5 and 7 |
| Gate 2 starts by asking what the lead already has (the lead's request, 12 December 2026): a short form with a drop box for any file (a TreeAge or R model, slides, a spreadsheet, a paper, a photo of a sketch), copied into `inputs/from-lead/`. The form first asks "Do you have anything to share?" (Yes / No, propose options / Not yet: the lead's point that there was no way to say no), and shows the drop box only after "Yes". A form that is not a gate ends, like a gate, in one clear button: "Done: send to the assistant" beside "Save for later" (the lead found a lone "Save draft" unclear). After Done the page says what happens next, and the page of all forms opens with where the project stands ("Signed: Gate 1. You are at Gate 2, Structure."), with a step such as this one labelled with its gate (the lead could not tell whether they were in Gate 1 or Gate 2) "No" is an answer and means "propose a structure" | `playbooks/2-structure.md`, `AGENTS.md`, `tools/form.py` (`"type": "files"`, `"optional"`, `"show_if"`) |
| What the lead shares is read (`tools/read_shared.py`: slide text with boxes and lines counted, the pictures inside, Word and Visio text, Excel cells and formulas, TreeAge and other XML labels, the lines of code that name states and risks; pictures and PDFs left for the assistant to look at), drawn as it is, checked (`tools/check_structure.py`) and then reviewed as a second modeller and clinician would, in `reports/structure-review.md`, each finding ranked and put to the lead as a proposal | `tools/read_shared.py` and `tools/check_structure.py` (new, with self-tests), `playbooks/2-structure.md` |
| With nothing shared, two or three structures are proposed, one recommended, from published models of the same decision and recognised methods guidance. Every recommendation about structure or method cites sources looked up before citing (never from memory), listed with how and when each was checked in `reports/structure-sources.csv`; an unchecked source supports nothing (the lead's request, 12 December 2026) | `playbooks/2-structure.md`, `AGENTS.md`, `templates/structure-sources.csv` and its columns (new) |
| The structure is drawn as a picture for each strategy (`reports/structure-STRATEGY.svg`), opened in any browser, and shown in the Gate 2 form (`"figures"`), with the lead's own drawing beside it | `tools/draw_structure.py`, `tools/form.py` |
| Before a heavy step (a literature search, a review, a long build) the assistant offers the choice of model: its own, a quicker and cheaper one, or a stronger one, with time, relative cost, what a cheaper run risks missing and a recommendation; the lead chooses and the choice is recorded (the lead's request, 12 December 2026) | `AGENTS.md`, `playbooks/2-structure.md` |
| A live note while the assistant works between forms: `form.py working "..."` shows a spinner and the step on every page the lead has open (they check every few seconds); `form.py open` turns it into "Ready for you" with a link (the lead asked for a sign that the assistant is still working) | `tools/form.py` |
| The note did not appear after Done (it waited for the assistant's next turn, which came only when the lead said so in the chat). Now pressing Done or signing shows "waiting for the assistant" with a spinner at once, telling the lead to say so in the chat if it has not changed within a minute; `form.py wait ID`, run in the background after `open`, tells the assistant when the lead finishes; AGENTS.md says to use it where the tool allows | `tools/form.py`, `AGENTS.md` |
| A parameter's status can be `proposed`: found and checked by the assistant, not yet confirmed by the lead (the list had no word for a sourced value awaiting Gate 3) | `templates/parameters-columns.md`, `playbooks/3-evidence.md` |
| `log.py --by` takes "Lead" as well as "lead" (a capital letter made the entry fail; with its output hidden, two Gate 3 entries were lost and recorded late) | `tools/log.py` |
| The time report counts a cohort model's time per simulation (it said "no rate known, time a small run first" after a timed cohort run), and its legacy section says it stays empty for a new model | `tools/time_report.py` |
| Playbook 4 says which build checks a cohort model skips (seeds, cores, each patient's own stream) and to write that down | `playbooks/4-build.md` |
| Playbook 3, common mistakes: a parameter added after Gate 3 must not inherit the Gate 3 signature (it happened in the walkthrough's build script) | `playbooks/3-evidence.md` |
| The findings register's `finding` column no longer assumes a legacy model. Noticed, not changed: a gate form fills only two-column tables, so the Gate 4 decisions go in their own table at the end of the validation report | `templates/findings-register-columns.md` |
| The signature box offers the last signer's name, and a name that differs from an earlier signer's only in capitals or spaces is written as that name (Gate 4 was signed "Nickhill BHakta") | `tools/form.py` |
| A form can list the sources its recommendations cite (`"sources"`), shown at the end of the page with links and how each was checked | `tools/form.py` |
| The diagram's labels no longer sit on top of one another; a row with an unquoted comma is named instead of stopping the drawing or the check | `tools/draw_structure.py`, `tools/check_structure.py` |
| Moving a project to a newer draft: a new page says how. Only SHEENA's own files are copied, never the project's; a tool the project extended is kept or merged, never dropped without the lead; the move is checked and recorded, and staying on a draft is allowed and recorded (reported by another session, T-35: a project stayed on 0.9 because no page said how) | `playbooks/upgrade.md` (new), `README.md`, `AGENTS.md` |
| The fingerprint covers `reference/`, so editing a helper script there stops a save and marks queued runs "+ unchecked changes": now said where the save is described, with `work/` (left out of the fingerprint) as the place for working scripts (T-35) | `AGENTS.md` |
| `awake.py --help` ran "--help" as a command; it now prints the usage. The time report no longer calls every wrapped run long: its table is "Runs through the keep-awake wrapper", with a column saying which took over 4 hours (T-35) | `tools/awake.py`, `tools/time_report.py` |
| The register has a status for a correction built and measured but not yet on in a corrected model: `built` (T-35) | `templates/findings-register-columns.md`, `playbooks/route-legacy.md` |
| How a scenario switches on an option: `inputs/scenarios.csv`, one row per setting, a parameter's value or `option:NAME` set `on`; the engine refuses an unknown setting (T-35) | `templates/scenarios.csv` and its columns (new), `playbooks/6-analyse.md` |
| The `jobs` column of the legacy times when the logs read are a sample: each row gets the analysis's jobs divided by the rows read, so the total is right (3,000, not 18 × 167 = 3,006); the tool's message says so (T-35) | `templates/times-columns.md`, `tools/time_report.py` |
| Pictures of several structure options were shown together in the form's introduction, two captioned "Option A" with drawings titled only by strategy, so the lead read option A as repeated. Now an option carries its own pictures, shown under it; `draw_structure.py --title` names the option on each picture; a form that shows one picture twice is refused | `tools/form.py`, `tools/draw_structure.py`, `playbooks/2-structure.md` |
| Signing wrote a broken signature line when the target's placeholder held spaces ("Date: (not yet)" left " yet)"), and filling a table's last row swallowed the blank line after it (seen in Gate 1 and Gate 2 of the CAR-T mock). Signing now replaces the whole signature line, adds one if there is none, and fills a row without touching the next line | `tools/form.py` |
| A question with no suggested answer showed an empty answer box as well as the question, so it was counted twice ("1 question to answer, 1 empty"); it is now a question only, answered by the reply. A form's sources list showed every source in the table; it now lists only those the form cites | `tools/form.py` |

### Tested in draft 0.11 (run on 12 December 2026)

- `tools/preflight.py --self-test`: 18 of 18 (with the list of existing models). Run on the lead's computer: Python 3.9.6, git, disk and Chrome ready; the
  folder in OneDrive recognised, so the environment and git data are put outside it; git has no name of its own, and the
  one used by the most recent project was found; nothing left to ask the lead but approval.
- `tools/new_project.py --setup` in scratch folders, with and without separate git data and with `--no-install`: the
  environment made, git started (the pointer file written when separate), the first check passed, `STATUS.md` filled and
  three setup entries in the log. A first try failed to start git because the git-data folder's parent did not exist;
  the command reported it as not set up and left `STATUS.md` without it. Fixed and run again.

- `tools/form.py --self-test`: 76 of 76 with the signer's name kept consistent; 75 of 75 (four runs in a row) with the page showing "waiting for the assistant" at once after Done or a signature, and `form.py wait ID` returning when the lead finishes (also when Done came while it was starting); 73 of 73 with question-only entries counted once and only cited sources listed; 70 of 70 with the signature line and the blank line after a table kept right; 69 of 69 with pictures under their option and a repeated picture refused; 67 of 67 with the live working note (served, cleared, turned into "Ready for you" in an open page) and the sources list; 61 of 61 with the page of all forms saying which gate the project is at, steps within a gate shown under it, "Save for later" and "Done" on forms that are not gates, entries shown only after a given answer (`"show_if"`), the drop box (a file copied, never over another, no name reaching outside its folder), optional answers and figures (only pictures in `reports/` and `inputs/` served); 43 of 43 with proposals, the no-change refusal, the stable link and the pages run in a browser (needs the project's Python, which has playwright); 32 of 32 after the third design, with the page of all forms and versions (20 of 20 after the second, 17 of 17 after the first) (draft saved and logged; signing refused with an unsure entry unsettled, without a
  name, with an empty answer, and on a form that is not a gate; signed form fills `decision-problem.md`, its signature
  line and `sign-off.md`, logs a decision by the lead, and closes its page; signing again adds a second row; a request
  without the link's token refused).

- `tools/read_shared.py --self-test`: 10 of 10 (slides, Word, Excel, TreeAge XML, R, a photo, a PDF, an unknown and a
  broken file; the lead's files unchanged). Real files from a lead: not yet.
- `tools/check_structure.py --self-test`: 10 of 10. On the CAR-T mock: no problems; seven points to consider, among them
  that "Referred for treatment" has no risk of death and that the two CAR-T strategies have the same moves.

- `tools/awake.py --self-test`: 7 of 7, with `--help`. `tools/time_report.py --self-test` passes after the change to
  its table of wrapped runs.

### Not tested in draft 0.11

| Item | Why |
|---|---|
| A full installation of `requirements.txt` by `--setup` | Run with `--no-install` only, when this was written |
| uv bringing its own Python (`--python uv:3.12`) | uv is not installed on the computer used |
| An assistant moving itself into the folder, and assistants that cannot | Not yet tried |
| Windows and Linux | Run on macOS only |
| A lead using a form on a real gate | First use is the CAR-T mock project (Gate 1) |
| Forms for Gates 2 to 5 and for the null tests | The pages say to use them; the Gate 2 materials form is the first beyond Gate 1 |
| `read_shared.py` on real TreeAge, PowerPoint and Visio files | Tested on small files built to the formats; TreeAge's own element names may differ from the test's |
| `playbooks/upgrade.md` on a real project | Written from the report of the session that met the problem; not yet followed |
| Engines reading `inputs/scenarios.csv` | Read by the walkthrough project's analyses (a cohort model on DUMMY inputs, December 2026); no real project yet |
| Looking up sources from inside a lead's session | Depends on the assistant having a literature or web search tool there |

## Changes in draft 0.12

From the end of the CAR-T mock walkthrough (analyses, release, and the parts first left untried: the probabilistic analysis, the formula trace, the dashboard and publishing), and from the hemophilia B session's lessons, 12 December 2026.

| Change | Where |
|---|---|
| `record_run` warns when a run comes from unsaved files (a base case ran from "v1 + unsaved changes" with no word), and refuses a run name already in the run log, so `tools/runs.py` can tell runs apart | `tools/kit_common.py` |
| A Gate 5 target: `templates/release.md` (what is released, the Gate 5 decisions, the signature); playbook 7 names it and says the released version is the save made right after signing, since signing writes files | `templates/release.md`, `playbooks/7-report.md` |
| New projects get `inputs/scenarios.csv`, `reports/release.md` and the findings register (which was placed only for a legacy model) | `tools/new_project.py` |
| `openpyxl` in the requirements, for the results workbook playbook 7 asks for | `templates/requirements.txt` |
| Starters for the release products, placed in every new project: `reports/build_workbook.py` (parameters, every run in use, null tests, findings; a Notes sheet with placeholders and what was not done), `reports/check_workbook.py` (each sheet against its file, a stale or missing run sheet, `--show-fail`), and `reports/methods/build_methods.py` with `methods-template.md` (fills figures from the files; writes nothing while a `[write: ...]` or a failing claim is left). In the walkthrough they replaced about 150 lines written by hand | `templates/`, `tools/new_project.py`, `playbooks/7-report.md` |
| The time report ends with a sentence for the methods text (the latest base case and probabilistic runs: size, time, version, computer); a cohort model's estimate for a probabilistic analysis now scales the base case's number of simulations, not the slowest run's | `tools/time_report.py` |
| When no stored run matches the published results, rebuild the published run step by step: add the known differences one at a time on the same patients, accept a match only on every cell, test each remaining difference alone (two differences can cancel), record "reproduced with settings X"; with the usual suspects (from the hemophilia B session's lessons, 12 Dec) | `playbooks/route-legacy.md` |
| Finding the version of record by running each candidate briefly and comparing its intermediate files; testing a job from each software group; comparing stored summaries at the precision they were written; copying from a network share early (from the hemophilia B session's lessons, 12 Dec) | `playbooks/route-legacy.md` |
| Finding the cause of a gap one strategy shows: one-mechanism variants on the same patients, reading the cost and effect changes together; blanks treated as equal in exact-property checks (from the hemophilia B session's lessons, 12 Dec) | `playbooks/5-verify.md` |
| Never a negative cost per QALY: "dominates" or "is dominated", from `kit_common.icer_text` (from the hemophilia B session's lessons, 12 Dec) | `playbooks/6-analyse.md`, `playbooks/route-legacy.md`, `tools/kit_common.py`, `templates/build_workbook.py` |
| Several scenarios in one run (`A+B`): settings merged, options combined, the same parameter set twice refused (`kit_common.combine_scenarios`) (from the hemophilia B session's lessons, 12 Dec) | `templates/scenarios-columns.md`, `playbooks/6-analyse.md`, `tools/kit_common.py` |
| A decision in free text is recorded as "reading by the assistant, to be confirmed" and put back in the next form; later evidence that bears on a decision gets a dated note and is told to the lead, without changing the decision (from the hemophilia B session's lessons, 12 Dec) | `AGENTS.md`, `playbooks/route-legacy.md` |
| A passing fast check on unchanged files keeps the full check's record, so the save no longer refuses after it (from the hemophilia B session's lessons, 12 Dec) | `tools/check.py`, `AGENTS.md` |
| Development log numbers: `tools/devlog.py` takes the next number at the moment of writing, under a lock, and adds to an earlier entry before the next heading (from the hemophilia B session's lessons, 12 Dec) | `tools/devlog.py` (new), `templates/development-log.md` |
| The run log notes when other work was using the computer as a run ended, and the time report says those times may be long (from the hemophilia B session's lessons, 12 Dec) | `tools/kit_common.py`, `tools/time_report.py` |
| Values read from a PDF by script, from exact pages and patterns, with two places required to agree (from the hemophilia B session's lessons, 12 Dec) | `playbooks/3-evidence.md` |
| A cohort model's probabilistic analysis: draws sized from the standard error of the mean incremental cost and effect as draws are added, written to a convergence table; one draw shared by every strategy (an engine that refuses unread parameters lets that run pass the whole draw) | `playbooks/6-analyse.md` |
| The time report counted a cohort model's probabilistic run per simulation without its draws (4.5 s each instead of 0.05 s); it now divides by draws too, with a test that runs the report | `tools/time_report.py` |
| The formula trace: `replica()` in the workbook starter says how to build it (inputs, tables, one formula row per cycle, from the engine's rules) and returns a line for the Notes sheet saying what it covers; the check starter shows how to evaluate it with pycel row by row; `pycel` in the requirements. On the walkthrough: current practice in India, 1,033 months, equal to the engine within 3e-16; pycel took 7 minutes, so its failure is shown on 60 months | `templates/build_workbook.py`, `templates/check_workbook.py`, `templates/requirements.txt` |
| The workbook takes every table a run wrote (results, draws, convergence), not only `results.csv`, so a probabilistic run is no longer left out | `templates/build_workbook.py` |
| The methods text names the version it will be saved as (it said "v7 + unchecked changes", being built before the save) | `templates/build_methods.py`, `templates/methods-template.md` |
| Starters for the dashboard, placed in every new project: `dashboard/build.py` (views from blocks: tables read from a file, lines, ranges, points, cards, Markdown), `dashboard/template.html` (tabs, side panel saying where the numbers come from, footer with caution, state, version, fingerprint and the SHEENA mark, vector charts drawn at the card's width) and `checks/full/30_dashboard.py` (not stale, version, tables against their files, every view in a browser at 1440 and 390 px, numbers on screen at their rounding, caution and mark once, text in charts; `--show-fail`). On the walkthrough: five views in about 80 lines of the project's code; it found and fixed a panel heading the check missed when upper-cased, rounding that differed between the browser and the check, a line over a number, labels cut off on a phone, and a phone footer taking a fifth of the screen | `templates/dashboard-*`, `tools/new_project.py`, `design/dashboard.md` |
| A computing cluster (HPC) is an option, not an assumption. The set-up form has a row for it (default "None"; the lead's last project's answer is recommended), recorded under a new "Computing" section of `decision-problem.md` (the cluster, its scheduler, whether the project's data may go there). Past 4 hours, the cluster is offered, and usually recommended, only if one is recorded; if the entry is blank the long-run form asks; a lead with none is not asked again. The refusal from `awake.py` says the same | `templates/decision-problem.md`, `playbooks/0-start.md`, `playbooks/6-analyse.md`, `AGENTS.md`, `README.md`, `tools/awake.py` |
| Before the first cluster job (from the MCC rebuild session): one subfolder of the project's own in the group folder, agreed with the lead, and nothing else in the group folder looked at (it may hold patient data); both names of the folder (cluster path and the laptop's network share) recorded, and shown to be the same storage with a marker file before relying on it; write access and room checked from the cluster; the lead logs in at first, and a way for the assistant to send commands through the lead's login is set up only when jobs are due, never with a stored password; the cluster is set up when a long run is coming, not before. From the same session: the first login by the lead (a VPN off campus; a connection closed before the password prompt points to it); the cluster path found from the lead's share path or support, not by searching the cluster's storage; a short test job before the full set | | A guided option for the St. Jude cluster: `playbooks/cluster-st-jude.md` (address, LSF and its queues from the 2020 job scripts, VPN off campus, group storage on the cluster and as a laptop share, support), in six steps with the commands the lead types: record, first login, find the group folder from the share, one project subfolder, prove it with a marker file, and a reusable SSH connection the lead opens; then a one-job test before the full set. Offered in the set-up form, the long-run form, AGENTS.md and the README. Holds no lead's user name or group folder (the kit is public) | `playbooks/cluster-st-jude.md`, `playbooks/0-start.md`, `playbooks/6-analyse.md`, `AGENTS.md`, `README.md` |
`playbooks/6-analyse.md` ("Running on a cluster"), `templates/decision-problem.md` |

### Added in draft 0.12 after the full pressure test (12 and 13 December 2026)

A new model on dummy data (hepatitis B birth dose, five gates, saved to v5) and an audit of the Hodgkin R model (Gate 4, saved v1), each form put to the lead.

| Change | Where |
|---|---|
| A form whose fixed entries had no `recommended` value blanked them on signing (Gate 1 lost its name and route); such a form is now refused | `tools/form.py` |
| A form copied from another project kept its text; a form with `[the …]` or `[write: …]` marks left in it is refused, and there are generic starters for the materials forms | `tools/form.py`, `templates/forms/gate2-materials.json`, `templates/forms/legacy-materials.json` |
| A gate half-signed when its document lacked a row; the form is now checked against its document before anything is written, and Gates 2 to 4 have documents of their own | `tools/form.py`, `templates/structure.md`, `templates/parameters.md`, `templates/validation-report.md` |
| Declining the assistant's proposal gave "nothing has changed since version 2" with no way out; it is now recorded as declined, and every refusal has a link back to all forms | `tools/form.py` |
| A signed release that named an analysis never run, or a product not built, passed; the full check now refuses it. The findings register's statuses and who decided are checked | `tools/kit_common.py`, `tools/check.py` |
| New projects get a check of the parameter table (names, units, ranges, sources, confirmed rows) | `templates/input-check.py`, `tools/new_project.py` |
| The dashboard check blocked every save before a dashboard existed | `templates/dashboard-check.py` |
| The dashboard is recommended by default | `playbooks/7-report.md` |
| The lead can point to folders (a chooser, or a pasted path), not only drop files; the folders are checked to fit the project before anything is read | `tools/form.py`, `playbooks/route-legacy.md` |
| Folder analysis: inventory, what is known and missing (`reports/folder-review.md`), the structure pictures, one form | `playbooks/route-legacy.md`, `templates/folder-review.md` |
| The parameters are checked source by source, not value by value: the assistant says what each file (or block of a big code file) is, what it holds and how the model uses it; the lead answers "Yes, this is correct", "Yes, and look for more data on it" or "Something is wrong or missing"; the assistant's doubts are questions. A tick list of 91 values was tried first and rejected as too granular | `tools/source_review.py`, `playbooks/route-legacy.md`, `playbooks/3-evidence.md` |
| Further evidence only on request, for the sources the lead marks | `playbooks/3-evidence.md`, `templates/parameters-columns.md` |
| Structure pictures redrawn to read at form width: about 1,100 points wide, columns by fewest moves from the start, no text on arrows (listed underneath), moves to death as coloured tags, moves back dashed, one arrow per pair of states. The old drawing was 3,480 points wide and stacked every end state in one place | `tools/draw_structure.py` |
| Shell and job scripts (.sh, .bsub, .slurm and others) are read | `tools/read_shared.py` |
| The forms' note "most answers are already filled in" showed on forms with nothing filled in; help text keeps its line breaks | `tools/form.py` |
| A signed document edited after signing gave no warning. Signing now keeps a fingerprint of the form's document; a later edit shows in `form.py list`, on the home page ("Needs review"), on the form, and as a note in the full check, and signing again, even with the same answers, confirms the document as it now is | `tools/form.py`, `tools/kit_common.py`, `tools/check.py` |
| A save was refused after a session that only recorded the lead's decisions (an approval); a decision in the log now counts, like a "did" entry | `tools/kit_common.py`, `tools/save.py`, `playbooks/activity-log.md` |
| Preflight copied a saved-versions name from another project ("… (via assistant)", or the placeholder "Model kit") without asking; the name is now cleaned, placeholders are skipped, and the lead confirms it | `tools/preflight.py`, `playbooks/0-start.md` |
| Preflight did not notice an existing project of the same model; it now reads each SHEENA project's route and gate and flags any project or legacy folder sharing a distinctive word (the disease) with the new name, for the lead to decide whether to continue it | `tools/preflight.py`, `playbooks/0-start.md` |
| The source review hid placeholders, offered only yes or no to an either/or question, and could not ask about one source again: a source's placeholders are now listed in its question and after applying; a question ending in "[A / B]" becomes a choice (an either/or question with no choices is refused); `--only ids --id NAME` asks again about chosen sources | `tools/source_review.py`, `playbooks/3-evidence.md` |
| A search for more data took one or two papers per value from a few abstracts, with no record of what was set aside, and put all values in one form. Now one parameter at a time: at least 3 queries in 2 databases, every record kept or set aside with a reason, each kept paper abstracted the same way with what speaks for and against it against the value in use, then a form that walks the lead through each paper and the decision (the value in use always an option), applied with the distribution refitted | `tools/evidence_review.py`, `playbooks/3-evidence.md`, `templates/parameters-columns.md` |
| No single view of the parameters once the model exists. Now a parameter dashboard on the lead's forms page (and `reports/parameter-board.html`): every value grouped by type (new column `group` used as type; new column `applies_to` places it on a move or state), beside the approved structure picture (pointing at a value lights its move or state; clicking a move or state shows its values), with where each stands and its next step; and, from each type (or any of its values), that type's form to act on its values (confirm, look for data, give a paper or data, keep a placeholder, say what is wrong) | `tools/parameter_board.py`, `tools/form.py`, `tools/draw_structure.py`, `playbooks/3-evidence.md`, `templates/parameters-columns.md`, `templates/parameters.csv` |
| A new parameter (from a review or a decision) had to be written into the table by hand, and the dashboard's forms led back to All forms. Now the assistant proposes it in `reports/new-parameters.csv`; `parameter_board.py new` checks it and writes the form New parameters (add as proposed, as a placeholder, not add, something wrong); `apply` adds approved rows and records each decision; a banner on the dashboard opens the form. Forms opened from the dashboard lead back to it | `tools/parameter_board.py`, `tools/form.py`, `tools/evidence_review.py`, `playbooks/3-evidence.md` |
| Three cluster faults from the hemophilia B run: the chosen cluster folder was never tested for writing (the group folder was read-only and the package was remade); the login node and compute nodes run different systems, so an environment built on the login node did not start on a compute node; an exact check passed on the Mac and failed on the cluster because its stored reference held only what the Mac needed. Now `setup.sh` tests the folder first and stops; a check job (`check.sh`) builds the environment and runs the full check on a compute node, and every job refuses to run until it passed (`runs/RUN/node-check.json`); `--module` loads the cluster's Python in every script; jobs record their system. New rule: exact checks store the reference's values, never only where this computer differed, and run where the work runs | `tools/cluster.py`, `tools/r_random.py`, `playbooks/6-analyse.md`, `playbooks/cluster-st-jude.md`, `playbooks/5-verify.md` |
| From the hemophilia B independent review (by another company's AI, chosen by the lead): the review page named `reports/structure.md`, which the legacy route does not make; and the kit did not say whether review findings must be settled before Gate 4. Now the review page names `inputs/structure.csv` with its picture, and the legacy description in an audit, says a missing file is a point to report, and tells a reviewer that cannot run commands to mark everything "by reading, not run". New rule: review findings need not be fixed before Gate 4, but none is left undecided; one that could change the results and is not fixed is decided by the lead in the Gate 4 form (fix first, accept as a limitation, or later with who and when). The validation report names the reviewer, who chose it and what it was given | `playbooks/review.md`, `playbooks/5-verify.md`, `templates/validation-report.md` |
| A form could be finished with an answer that asks for a comment ("say what in the comment") and none written; now the page says "comment to write", opens the comment box and keeps Done off, and the save refuses it | `tools/form.py` |
| Asking again about a source wrote the same note into each parameter a second time; now a note already there is not repeated | `tools/source_review.py` |
| A distribution left centred on an old value passed the project's checks; the input check now fails a gamma, lognormal, beta or normal not centred on its value (within 10%) | `templates/input-check.py` |
| The Hodgkin worked example was moved from draft 0.7 to 0.12 and saved (v28); the public copy of SHEENA on GitHub was recreated with a fresh history on 13 December 2026 | `playbooks/upgrade.md` |

### Tested in draft 0.12 (run on 12 December 2026)

- `tools/kit_common.py --self-test`: 9 of 9 (dominance wording, combined scenarios, the busy note). `tools/devlog.py --self-test`: 7 of 7, five sessions writing at once taking five numbers.
- `tools/time_report.py --self-test` passes with the cohort probabilistic case; `tools/check.py --self-test` passes with the kept full-check record.
- On the CAR-T mock project (DUMMY cohort engine), saved as v8: a probabilistic analysis of 100 draws (600 runs, 27 s); the workbook with its formula trace checked against the engine; the dashboard built from the starter and passing its check, shown to fail on a changed number; published locally with `tools/publish.py` (the numbered copy and the upload copy equal the checked page; a page changed after the check refused). 11 of 11 full checks.

### Not tested in draft 0.12

| Item | Why |
|---|---|
| The source review on a new model, and the further-evidence search it can request | Tried on one audit, where every source was confirmed and no search was asked for |
| The folder chooser on Windows | It uses the Mac's own chooser; elsewhere the lead pastes the path |
| Projects made before these fixes | Their copies of `tools/form.py` and the checks are older; they get the fixes on upgrade. The Hodgkin worked example moved from draft 0.7 to 0.12 on 13 December 2026 (its activity log starts there; its requirements lacked openpyxl). Hemophilia B and Global childhood cancer are on draft 0.12 from before these fixes, with work of their own not yet saved |
| The guided St. Jude steps 3 to 6 and a job through `tools/cluster.py` | One project has done steps 1 and 2 (a login with the VPN); the share-to-cluster folder match, the marker file, the quota command, the queues and the shared SSH connection are unconfirmed and marked *check* on the page |
| The cluster row in the set-up form, and the long-run form reading "Computing" | Written after the walkthrough; not yet put to a lead. `tools/cluster.py` has still not submitted to a real scheduler |
| Starters for the release products in a real project | Tried on the walkthrough's cohort model only; the formula replica (`replica()`) and `EXTRA_CHECKS` are left for each project to write |
| The dashboard starter on a patient-level model, with settings or a live view | Tried on one cohort model; the blocks cover results read from files |
| Uploading to a website (`tools/publish/setup.py`) | Needs a GitHub repository from the lead; the walkthrough published locally only |
| Subgroups, and figures for papers and slides | None named in the walkthrough |

## Changes in draft 0.13

From the hemophilia B project's list of problems found after it moved to draft 0.12 (its first cluster runs, overnight
runs, and the audit of its TreeAge files), reviewed item by item against the kit on 14 December 2026, and from setting
up website uploads on more than one computer. Five items on that list were already in the kit (the environment built on
a compute node, exact checks storing the reference values, the reviewer's structure page, review findings before
Gate 4, and `form.py` refusing to open a form whose target rows are missing): the project ran older copies of the tools.
One (a memory request for an email job) concerned the project's own script, not the kit.

| Change | Where |
|---|---|
| A cluster package names no folder: it is copied whole to the cluster, the scripts find where they are, and logs go inside it, so a read-only folder or a change of folder needs a copy, not a new package | `tools/cluster.py` |
| Each cluster run has its own checkout and environment inside its folder: the check job writes to the project's files (its activity log), so a checkout shared between runs could not move cleanly to the next version | `tools/cluster.py`, `playbooks/6-analyse.md` |
| The run log's `seconds` for a cluster run is the time on the clock, as for every run; the job seconds added up go in the notes. It held the job seconds, which the time report read as clock time (a 29-minute run shown as 23 h 48 min) | `tools/cluster.py` |
| The package's README says which Terminal window each step goes in (the Mac's or the cluster's), brings results back as one archive streamed through `ssh` (2,101 small files timed out with `scp -r`; the archive took 59 s), and proves the copy with checksum lists sorted with `LC_ALL=C` on both sides | `tools/cluster.py`, `playbooks/6-analyse.md`, `playbooks/cluster-st-jude.md` |
| The shared SSH connection drops when the laptop sleeps, the VPN drops or its window closes: how to tell, and how to reconnect; jobs keep running | `playbooks/cluster-st-jude.md` |
| The full check stops after the fast checks if one fails, instead of running the long checks on files that already fail (about 45 minutes lost when a built page had not been rebuilt) | `tools/check.py` |
| The forms' page stays up while a form the assistant opened waits for the lead (up to seven days), so a form left for the morning still opens | `tools/form.py` |
| A gate form whose target is a page built by a script: the builder writes the decisions and the signature from the signed record | `AGENTS.md`, `tools/form.py`, `templates/validation-report.md` |
| Moving to a newer draft puts in place the project files the newer draft relies on (for example `reports/null-tests.csv`), none optional | `playbooks/upgrade.md` |
| In a synchronised folder, never delete a folder and make it again under the same name (OneDrive renamed one to "psa-1000x50K 2"); check a folder's name after making or moving it | `AGENTS.md` |
| A publisher's reservation of text and data mining (for example Elsevier's `tdm-reservation`) counts as a notice restricting AI use: stop and ask the lead | `AGENTS.md` |
| Tidying the originals at the lead's request: `legacy_files.py move`, with each file's SHA-256 before and after, refusing an existing place, checking the new name, recorded in `reference/legacy-moves.csv` | `tools/legacy_files.py`, `playbooks/route-legacy.md` |
| A TreeAge reading template: strategies, variables at the root and lower in the tree, distributions, tables with a fingerprint of their values, state and transition rewards, terminations, discounting, and the differences between two trees | `templates/treeage-read.py`, `playbooks/route-legacy.md` |
| Website uploads from every Mac the lead works on: one upload for model dashboards, single pages and folders (`publish.json` "kind"), a list of projects in OneDrive so a new Mac sets them all up with `--all`, two Macs uploading the same change without clashing, a notification when uploads fail twice, and a skill for Claude Code that checks and repairs them | `tools/publish/`, `playbooks/7-report.md` |

### Tested in draft 0.13 (run on 14 December 2026)

- `python tools/check_kit.py` (all pages and self-tests). New self-test cases: the cluster package names no folder,
  sets up from a copy in any writable folder and stops in a read-only one, gives each run its own checkout, labels each
  step's window, and records clock time in `seconds`; the move of legacy files; the TreeAge template (on a sample, and
  run on the hemophilia B project's Benefix and Benefix Reduced Costs files, where it found the four cost tables that
  differ).
- The full check stopping after a failed fast check, and running the full checks once it passes (in a scratch project).
- The forms' page waiting rule (opened and not saved; saved; another opened; after seven days).
- The website uploads: three kinds against local repositories, two Macs at once, and on GitHub for SHEENA, the Hodgkin
  dashboard and the CHEMO dashboards from one Mac.

### Not tested in draft 0.13

| Item | Why |
|---|---|
| A cluster package copied and run on a real cluster | The scripts were run locally; `bsub`/`sbatch` reading relative log paths from the submission folder is as documented by LSF and Slurm, not yet seen on St. Jude's cluster |
| Cluster runs gathered before this draft | Their run-log rows hold job seconds in `seconds`; the hemophilia B project's should be marked and re-gathered, or corrected with a note |
| The forms' page staying up overnight on a lead's computer | Tested as a rule, not over a real night |
| The TreeAge template on files from other TreeAge versions | Only the hemophilia B files (TreeAge Pro 2020-2021) were read; anything unrecognised is listed |
| Website uploads from a second Mac | Set up on one Mac; the second waits for OneDrive to bring the new set-up |

## Changes in draft 0.14

From an end-to-end test on 14 December 2026 in which an AI assistant ran both routes with made-up data, acting as the
assistant and as a simulated lead who filled and signed every form in a real browser: a new model (a decision tree and
a cohort model; three strategies; five gates; base case, one-way, scenarios and a probabilistic analysis; workbook,
methods text, dashboard, release) and the audit and update of a made-up legacy model (R code, a TreeAge file, a paper,
a cluster job log and original output files; replay patient by patient; six findings; two corrections; five gates).
Each change below answers a fault or a point of strain met on the way. The lead has not yet reviewed them. Both test
projects are in `Smoke tests 2026-12-14/` beside SHEENA; the full report is in `Development log/`.

| Change | Where |
|---|---|
| The structure picture: columns follow the longest path, moves that skip a column run over or under the boxes in their own lanes, state names are never cut, a long chain is drawn compactly, arrowheads keep their size, a move and a death tag can be clicked. It was drawn with arrows through boxes and names cut at 22 letters. A self-test of eight cases that fails on the old drawing | `tools/draw_structure.py`, `tools/check_kit.py` |
| The TreeAge reader also writes each file's states and moves in the columns of `structure.csv`, drawable as it is, and an outline of the tree; jump states are matched whatever their capitals | `templates/treeage-read.py`, `playbooks/route-legacy.md` |
| Forms: a wider page when a form shows figures; a source "not checked" is marked as such and the heading no longer says every source was looked up; a form that cites a source number missing from its table is not opened; a misspelt field of an item is refused with the field that was meant (a `question` written for `ask` was passed over in silence and the lead was not asked); an answer is no longer written twice | `tools/form.py` |
| The parameter dashboard: "not yet approved at Gate 2" until it is; its own fonts; rows no longer run off the page; the picture stays in view; a value the lead said is wrong is shown as such and nothing confirms it until the assistant settles it (`settle NAME "what was done"`); a placeholder with no value asks the lead for a working value and range | `tools/parameter_board.py`, `tools/source_review.py`, `tools/kit_common.py`, `playbooks/3-evidence.md` |
| Further evidence: taking the assistant's advice needs no comment; a request can be withdrawn with its reason | `tools/evidence_review.py`, `playbooks/3-evidence.md` |
| Three or more strategies: `kit_common.frontier` takes out dominated and extendedly dominated strategies and gives ratios only between neighbours on the frontier | `tools/kit_common.py`, `playbooks/6-analyse.md` |
| The full check writes each null test's result into the table from what its check printed; it notes a signed gate that needs review; where a project has `legacy/` it checks every file-and-line reference to the legacy code (`legacy_files.py refs`: the line exists, the quoted line stands on it, the published-inputs value stands on it). Seven such references typed in the test were wrong and none was caught before | `tools/check.py`, `tools/legacy_files.py`, `tools/kit_common.py`, `playbooks/5-verify.md`, `playbooks/route-legacy.md` |
| The null-test starter says what one row of its results is (`UNIT`) and counts what it compared | `templates/null-test-check.py` |
| The input check: negative costs and rates, ratios not above zero, a value outside its range, a distribution that does not fit its value, a placeholder with no value | `templates/input-check.py` |
| Files a lead shares: a table of data (over 200 lines or 200,000 bytes) is described and never copied into `reports/`; files of one name in different folders are kept apart; the kit's own lists of copies are left out | `tools/read_shared.py` |
| Preflight: a test identity is never recommended as the git name; a folder holding only scripts is not listed as a model; the wording of the gate is not cut | `tools/preflight.py` |
| The model's name is read in one place (`kit_common.model_name`) by the log, the time report, the dashboard, the workbook and the parameter dashboard | `tools/kit_common.py` and those tools |
| The time report: a cohort model's estimate scales its largest run; a ratio from an engine run of under five seconds is given to two figures and says so; the memory sentence no longer calls a short run long | `tools/time_report.py` |
| The methods text follows CHEERS 2022 item by item: new sections (background and question, outcomes and costs, engagement, funding and conflicts), a table of all 28 items built by the script, the null tests, the findings about an earlier model, placeholder values in scenarios, the simulated patients of each analysis, and a fuller prompt for the use of an AI assistant. The earlier template's CHEERS item numbers were wrong | `templates/methods-template.md`, `templates/build_methods.py`, `playbooks/7-report.md` |
| The dashboard starter: table cells wrap at words, a table wider than its card scrolls in its own box and says so, prose uses the full width, phone tabs sit in one row, bar labels are whole; a card's first heading is not repeated; the side panel also names placeholder values in scenarios, and names the open findings by number, not by their whole text (also met by the hemophilia B project) | `templates/dashboard-template.html`, `templates/dashboard-build.py`, `design/dashboard.md` |
| The workbook starter: a Scenarios sheet; placeholder values in scenarios named in the notes; two sheet names that are the same once cut to Excel's 31 characters no longer replace each other (met by the hemophilia B project on the same day) | `templates/build_workbook.py` |
| A correction to a value is built as an option with its own row in the parameter table; the legacy row stays | `playbooks/route-legacy.md` |
| Time within a cycle is an entry of the Gate 2 form: the half-cycle correction is filled in and Simpson's 1/3 rule always offered beside it, each with what it does, what speaks for and against it, and its source; the method not chosen is run as a scenario (the lead's decision of 14 December 2026, after the test; it had been unstated); SHEENA's discounting formula is stated beside the one used in the DARTH group's teaching code | `playbooks/2-structure.md` |
| From a comparison with the DARTH group's framework and tutorials: each state's row of probabilities is tested on its own to a written rounding; the fast checks' limits include utilities at 1 and a discount rate of zero (as in the TECH-VER checklist); results are set beside other published models of the same decision (ISPOR-SMDM); probabilities that leave one state are drawn together; a calibration shows its targets can tell its parameters apart; with three or more strategies the strategy with the highest expected net benefit is named, and expected loss and the value of perfect information are offered; the base case is the headline with the probabilistic mean always beside it, and the lead is asked when the two differ by more than chance or the reference case asks for the probabilistic result (the lead's decision of 14 December 2026, after the test) | `playbooks/4-build.md`, `3-evidence.md`, `5-verify.md`, `6-analyse.md` |
| A signed page that a script builds carries no date, saved version or form version at its top (the signature line and `sign-off.md` carry them). The test projects' validation reports printed "built after vN": every build after a save read as an edit made after the lead signed, and signing again did not clear it | `AGENTS.md`, `templates/validation-report.md` |
| Decided by the lead on 14 December 2026, after the test: while a signature of the lead's is out of date (a signed document changed afterwards, or a signed gate marked "needs review"), a save goes through and its dashboard is not published until the lead has signed again, unless the lead's decision to publish first is recorded in the lead's words (`--publish-decided`). It was a note only, and the test published a page with four gates marked for review. A self-test of seven cases | `tools/publish.py`, `tools/save.py`, `tools/check.py`, `tools/kit_common.py`, `tools/check_kit.py`, `AGENTS.md`, `playbooks/7-report.md` |
| Decided by the lead on 14 December 2026, after the test: Gate 1 has one light entry on engagement with patients and others affected and on results by group (CHEERS 2022 items 19, 21 and 25), with "None planned" filled in; Gate 5 asks the lead for the funding and the conflicts of interest (items 27 and 28). The other items are filled from the project's files when the methods text is built. All four were asked only when the methods text was written. A project whose gates were signed before this is asked at its next signature of each | `templates/decision-problem.md`, `templates/release.md`, `playbooks/1-question.md`, `playbooks/7-report.md`, `templates/methods-template.md` |
| Decided by the lead on 14 December 2026, after the test: two points from the DARTH comparison are tools, not only guidance. Shares that must add up to 1 are marked in the parameter table as one set (the distribution `dirichlet`, a weight, the set's name); the input check tests each set, and `kit_common.joint_draw_problems` fails when a set's shares were not drawn together. `kit_common.value_of_information` gives, from the draws of a probabilistic analysis, each strategy's probability of being best, its expected loss, the strategy to choose and the value of perfect information with its standard error | `tools/kit_common.py`, `templates/input-check.py`, `templates/parameters-columns.md`, `playbooks/3-evidence.md`, `playbooks/6-analyse.md` |
| A save needs a note of at least three words: the note cannot be changed later, and a one-letter note went through in the test | `tools/save.py` |
| Smaller: `check_structure.py` groups its notes; `check.py`, `draw_structure.py` and `r_random.py` answer `--help`; `publish.py` says when no website is set; a race in the development log's lock (one failure in 40 runs of its self-test) is closed; the start page says the findings register is placed in every project | those tools, `tools/devlog.py`, `playbooks/0-start.md` |

### Tested in draft 0.14 (run on 14 December 2026)

- `python tools/check_kit.py` (all pages and self-tests), after the last change.
- A new project and an update project made with `tools/new_project.py --setup`, each taken through every gate in the
  forms with a headless Chrome acting as the lead: drafts, comments, a proposal, signing with an unread comment,
  signing again as a new version, later gates marked for review, a document changed after signing and signed again.
- The parameter dashboard driven in the browser: pointing, clicking a state, a move and a death tag, a type's form,
  apply, an objection and its settlement, a new parameter with the lead's working value.
- The structure picture on eight made-up structures and on the structures read from four real TreeAge files, with a
  measurement of every piece of text for overflow and overlap.
- The legacy route on a made-up model: copies proved, the TreeAge file read, the replay equal for all 20,000 patients
  in both strategies, a planted fault in an event counter found by a null test, a planted difference between code and
  paper found by the comparison of published cells, each correction tested alone.
- The dashboard starter at 1440, 1024 and 390 px in both projects, by the dashboard check and by measurement.
- Saves, a local publish, the time report with a legacy job log, and the activity logs verified.

### Not tested in draft 0.14

| Item | Why |
|---|---|
| A person as the lead | Every form was filled by the assistant as a simulated lead. Whether a lead finds the forms and the parameter dashboard clear is not shown |
| The legacy R code run | R is not on the test computer: the "original" output files were made by a transcription of the code using R's random numbers. The replay therefore tests the tools, not a real reproduction |
| Looking at every picture | The assistant could view about 50 pictures; the later ones (the last views of the first project and all of the second) were checked by measurement and by reading the page's text, not by eye |
| The projects made before this draft | The hemophilia B and Hodgkin projects were not moved to this draft; `legacy_files.py refs` has not been run on them and may find references that no longer hold |
| The changed playbook passages in use | The passages on time within a cycle, joint draws, calibration and the value of information were written from a comparison with published guidance; no project has followed them yet |
| The two tools added after the test, in a project | `value_of_information` equals a case worked by hand and the first test project's own calculation on its 1,000 draws (probabilities equal; the value of perfect information to 1e-9). No project calls it yet. No project has a set of shares: the check and `joint_draw_problems` ran on made-up tables and draws only, and the parameter dashboard and the evidence review have not been tried on a `dirichlet` row |
| The lead's decisions after the test, in a form | The lighter Gate 1 entry on engagement and equity, the funding and conflicts questions at Gate 5, the within-cycle entry at Gate 2 and the headline rule are written in the pages; no form has been made from them. The publishing rule was run on the first test project |
| A website upload, a cluster, an independent review | None was part of the test |
| The upgrade page on an older project | The two test projects were moved from 0.13 to 0.14 by its steps; both began on 0.13 |

## Changes in draft 0.15

From the hemophilia B audit (14 December 2026), which used draft 0.13 and left its proposals in its own folder
(`kit-proposals/`: 23 problems, a design for a faster full check, changes to the dashboard starters with three
diffs, a draft skill and two patterns for checks). The lead asked for them to be brought into the kit. They were
written against draft 0.13, so each was set against draft 0.14 first: five of the 23 problems had been met in 0.14
already, in whole or in part (sheet names, open findings by number, the model's name, the repeated methods heading,
table cells that wrap), and were finished or left as 0.14 had them. The project's folder was read, not edited. The
work was done on a copy of the kit outside the synchronised folder and copied in once the kit's check passed, so no
half-finished state was uploaded.

| Change | Where |
|---|---|
| **A faster full check.** `check.py --changed` runs the fast checks and only the full checks that an edit since the last pass can affect; the others are carried over with the date of the pass they come from. Each full check declares the tracked folders it reads in `checks/reads.json` (a check not listed reads everything); every passing full-level check keeps the SHA-256 of each tracked file; a fast check in between does not lose that record. `--reads` shows what each check is taken to read and what would run. `save.py` accepts the record and writes "N of N passed, full: R run, C carried from DATE" in `versions.csv`. `--full` is unchanged and is asked for before a gate and a release | `tools/check.py`, `tools/kit_common.py`, `tools/save.py`, `playbooks/5-verify.md`, `playbooks/4-build.md`, `AGENTS.md` |
| A fault in the fingerprint, found while testing `--changed`: a project that itself sat under a folder called `work` had every file skipped, so its fingerprint was empty and no edit was ever seen. The skipped folders are now those inside the project | `tools/kit_common.py` |
| **Dashboard starters**, the generic parts of the project's three diffs, merged into the starters as they stood in 0.14: a header with subtitle, pill, "Copy link" and a band; a hero and section headings; settings (selects under "Reset all", the values that define the chosen option, a note) and blocks that follow a setting; a `bars` chart; "Save image" on every chart; the kind of run as a pill; the open findings each view depends on, in a few words, with a build that stops when the words or the views fall behind the register; the methods text with a contents line; the footer with DRAFT (a setting, not fixed), the count of open findings linked to the audit view, and the day of the build; cards whose value is words in small type | `templates/dashboard-template.html`, `templates/dashboard-build.py`, `design/dashboard.md` |
| **Dashboard check**, the two generic tests and three more: tables inside a setting's variants are compared with their files; each setting changes what its view shows, "Reset all" restores it, and a view with no setting says so; the footer is on one line at 1440 px; a number in a sentence (a title, a "how" line, the hero, a card's label, the side panel, the band) must be one the page or a source file holds (`said()` in the builder records a number that was read). `--show-fail` plants a fault for each and shows it fail; `--self-test` (in the kit) builds a scratch project's page with the starters, checks it, shows each test fail, and shows the builder stop | `templates/dashboard-check.py`, `tools/check_kit.py` |
| **A skill for the dashboard**: the order of work for building or reviewing a model's dashboard, its checklist, and a tool that captures any dashboard tab by tab at each width, with each tab's text and controls. The kit's check now reads skills too, set-up copies them, and the pages say when to use it | `skills/model-dashboard/SKILL.md`, `skills/model-dashboard/capture_dashboard.py`, `design/reference-dashboards.md`, `design/dashboard.md`, `AGENTS.md`, `README.md`, `tools/new_project.py`, `tools/check_kit.py`, `playbooks/upgrade.md` |
| What a comparison holds fixed: for every setting that changes a strategy or picks a scenario, say beside the control what the model cannot see, and tell the lead when it could change the answer (kit problem 17) | `design/dashboard.md`, `skills/model-dashboard/SKILL.md`, `templates/dashboard-build.py` (a setting's note) |
| **Check patterns.** Smaller samples in tests of exact identity, each with a minimum count of the event it is about, so a test fails instead of passing on a sample that holds none (`MIN_EVENTS` and `events()` in the null-test starter, with three self-test cases). Simulating a shared run once: a cache keyed by `kit_common.part_fingerprint` of the folders a simulation reads, plus every argument | `playbooks/5-verify.md` ("Keeping the full check short"), `templates/null-test-check.py`, `tools/kit_common.py` |
| A value recorded wrongly in the run log is corrected by a command that keeps the old value in the row's notes and enters the change in the activity log; the run log is never edited by hand (problem 8) | `tools/runs.py` (`correct`), `tools/kit_common.py`, `templates/times-columns.md`, `playbooks/6-analyse.md` |
| A run split into jobs on a cluster records the number of jobs and their run time added up; the time report and the methods sentence say "100 jobs of 8 cores each", and the comparison with the legacy model's CPU time uses the jobs' run time times the cores of a job. It had read as a run on 8 cores (problem 10) | `tools/kit_common.py` (`record_run`, two new columns), `tools/cluster.py`, `tools/time_report.py`, `templates/times-columns.md`, `playbooks/6-analyse.md` |
| Long runs see each other: while a full check or a run through `awake.py` is in progress a marker says so to the sessions of other projects on the same computer; both say, before they start, what else is running and whether the computer is busy; `awake.py --others` asks; `--wait-for-others HOURS` waits (problems 16 and 23) | `tools/kit_common.py`, `tools/awake.py`, `tools/check.py`, `AGENTS.md`, `playbooks/6-analyse.md` |
| The model's name is the row "Name of the model in text that readers see" of `decision-problem.md` once it is filled in, then the Model line of `STATUS.md`, then the folder; set-up writes the name given into both, with or without `--setup` (problem 11) | `tools/kit_common.py`, `tools/new_project.py`, `playbooks/route-legacy.md` |
| The methods starter has the three layers of the report page as its top headings (the model in one page; how the model works, with the CHEERS sections under it; decisions and how to change them; reference tables); a decision register (`reports/methods/decision-register.csv`) is placed in every project and written into the text as a table; the list of analyses names the runs a methods section reports and counts the replays, comparisons and diagnostics; where a prompt says "as signed at Gate 1, 2 or 3", an audit is told to say what the legacy model does (problems 6 and 7) | `templates/methods-template.md`, `templates/build_methods.py`, `templates/decision-register.csv`, `tools/new_project.py`, `playbooks/7-report.md` |
| A Gate 5 form starter, and what each row of the release holds and what the full check then tests; a question-only answer is written into its row without a stray dash (problem 12) | `templates/forms/gate5-release.json`, `templates/release.md`, `tools/form.py`, `playbooks/7-report.md` |
| A text in Markdown is printed to a PDF by the browser the dashboard check uses, with a picture of every page to look at; the report page no longer asks for Word, which nothing in a project can drive (problem 13) | `tools/print_pages.py`, `playbooks/7-report.md` |
| The workbook starter: a sheet's name is cut in the run's name, so the table's name stays whole; a run in use that gives no sheet (no `.csv` directly in its folder) is named in the Notes sheet and printed at the build (problems 3 and 4) | `templates/build_workbook.py`, `playbooks/7-report.md` |
| Moving to a newer draft: the target of a gate the route does not sign is placed and stays unsigned, saying so; content the project already holds in older tables is mapped into a new table by a script; what "forward only" means; packages the newer draft needs are installed and added to the project's requirements; starters the project has made its own are not replaced; the whole check is run, not `--changed` (problems 1, 2 and 9) | `playbooks/upgrade.md`, `playbooks/route-legacy.md`, `templates/structure.md`, `templates/parameters.md` |

Left as they were, with the reason: the settings panel is not folded to one line on a phone (the proposal did not do
it either, and the check reads the panel's text); the project's own test of its cards against its scenarios file,
and its views, are the project's; the rule for wrapping table cells and the labels of bar charts stay as 0.14 made
them (whole columns of sentences wrap; labels are never cut), not as the diff had them; the word DRAFT in the footer
is a setting, because a released page is not a draft.

### Tested in draft 0.15 (run on 14 December 2026)

- `python tools/check_kit.py` (39 pages and every self-test, with a Python that has playwright), after the last change.
- `--changed`: its self-test of 14 cases in a scratch project; and on a copy of the smoke test's legacy project
  outside the synchronised folder: a first run of all 12 checks, then an edit to the page alone (the fast checks and
  the dashboard check run, 9 carried), a save, and the line in `versions.csv`.
- The dashboard starters: the self-test (a scratch page with a setting built, checked, each of four planted faults
  failing, the builder stopping twice, a long footer failing); and the copy of the legacy project's page rebuilt on
  the new starters with a hero, a scenario setting driving cards, a `bars` chart, a run pill and per-view findings,
  passing the new check and the layout measurement at 1440, 1024 and 390 px. The setting, "Reset all", the footer's
  one line and the link to the audit view were read from the page by script.
- The capture tool on that page: five tabs at three widths, with text and controls.
- A project made by set-up from this draft (audit, and new with `--setup`): the skill and the decision register in
  place, the name written once, the page built and checked.
- The methods starter built with every mark filled by a test sentence and a register of two rows; the Gate 5 starter
  filled, opened and signed in a browser with the two questions answered; a report printed to four A4 pages with
  their pictures; the run log of the copy corrected by the new command and its time report rebuilt.

### Not tested in draft 0.15

| Item | Why |
|---|---|
| `--changed` on a project whose full check is long | Only on a test project whose full check takes half a minute. The hemophilia B project, where it would save about 45 minutes, has no `checks/reads.json` yet and was not touched |
| A wrong declaration in `checks/reads.json` | The tool cannot know what a check really reads. A check carried on a wrong declaration is not run; the pages ask for `--full` before a gate and a release |
| The new page by eye | The assistant that made the changes could not look at pictures in this session (a limit on images, reached earlier): the page was measured and its text read by script. The capture tool wrote 15 pictures that nobody has looked at |
| Numbers in sentences | The test finds a number that matches nothing. A typed number that happens to equal a number in a source file passes, so reading each view's text against the files is still needed |
| The skill, followed by another session | It has been followed once, by the session that wrote it |
| Runs seeing each other, between two real sessions | Self-tests only. The note of a busy computer did appear during this work (load 58 on 8 cores, from another project). Not tried on Windows |
| The jobs columns on a real cluster run | Made-up rows and the cluster tool's self-test. The hemophilia B project's rows gathered under 0.12 still hold the cores of one job; `runs.py correct` is the way to repair them, in that project |
| Printing pages on Linux | The pictures were made with macOS's own tool; the other route (`pdftoppm`) was not run. The enlarged printing used for the pictures was compared with the PDF by its number of pages only |
| The methods starter and the upgrade page, in a project | The starter was built with test sentences; no project has written a methods text on it or been moved by the changed page |
| Projects made before this draft | None was moved to it: not the two smoke-test projects (they stay on 0.14), not the worked examples |

### Added in draft 0.15 at the lead's request, later on 14 December 2026

| Change | Where |
|---|---|
| **A dashboard is reviewed by another AI before the lead is asked to judge it,** as the model is before Gate 4. A fresh session on a different AI model (the lead's pairing: built with Fable or Opus, reviewed by Sonnet or GPT Sol; built with Sonnet, reviewed by Opus or GPT Sol) is given a page of instructions and reviews the built page for accuracy, bugs, clarity, look and feel, use on a phone, and what is missing. It writes its report to a file before it answers. What comes back is checked before it is acted on; every finding is dealt with; the review is kept in `reports/review/dashboard-review-vN.md`; it is done again before Gate 5 if the views, the settings or the layout changed. The Gate 5 form has an entry for it, and the full check notes a dashboard with no review on record | `playbooks/review-dashboard.md` (new), `design/dashboard.md` ("Independent review by another AI"), `AGENTS.md`, `playbooks/7-report.md`, `playbooks/5-verify.md`, `playbooks/review.md`, `skills/model-dashboard/SKILL.md`, `templates/release.md`, `templates/forms/gate5-release.json`, `tools/kit_common.py` (`dashboard_review_notes`), `tools/check.py` |
| **From the first trial of that rule** (a GPT Sol session on a test copy's page; 8 findings). In the dashboard starter: "Save image" gives a picture that stands alone, with the page's colours and the chart's legend (it gave black bars and no base-case line); the page's address keeps each setting, so a reload or a copied link opens what was on screen; "Copy link" says "Link copied" or that it could not copy; tables inside a text (the methods, a report) have the download button and the note when they scroll; on a phone the side panel is one line naming the choices made, with a button to open it, "Reset all" can be pressed with a finger, and "Save image" is under its card's title. Five tests for these in the dashboard check, each with a planted fault | `templates/dashboard-template.html`, `templates/dashboard-check.py`, `design/dashboard.md` |
| The count "Analyses recorded in the run log" in the activity summary and the methods is the number of rows of the run log (it was the number of the activity log's entries about analyses, which misses a run gathered from a cluster) | `tools/log.py` |
| The capture tool gives the whole page at every width with `--full`, as a review needs | `skills/model-dashboard/capture_dashboard.py` |

A project made before this keeps its own `dashboard/template.html` and `checks/full/30_dashboard.py`. To take the
starter's fixes, copy both from `templates/` again (the template holds no project content; the check's own tests at
the end of `check()` are carried over by hand), rebuild and run the check.

### Tested (the addition)

- The rule was run once, on a test copy with made-up data: a fresh GPT Sol session, given only
  `playbooks/review-dashboard.md` and the project, returned 8 findings in about four minutes. Its session then
  ended in an error ("302 Found" on the link to the model); the report had been written to its file and was used.
  Each finding was checked against the files: 5 were faults of the kit (4 in the starter page, 1 in `tools/log.py`)
  and are fixed; 1 was a fault of the test page and is fixed there; the rest were wording of the made-up fixture.
- Each of the five new tests fails on the page as it was reviewed and passes on the rebuilt page; the starters'
  self-test plants each fault in a scratch page and each test fails.
- The full check prints its note for a dashboard with no review on record and stops printing it once the record is
  kept (self-test cases in `tools/kit_common.py`; seen on the test copy).

### Not tested (the addition)

| Item | Why |
|---|---|
| The rebuilt page seen by eye | The session that made the fixes could not view pictures; the fixes were measured in the browser (sizes, colours in the saved file, the address, the downloads). The page has not had a second review |
| A review by Sonnet or Opus, or by a colleague | One trial, with GPT Sol |
| A review started by the lead in a fresh session, where the assistant cannot start another model | Not tried |
| The Gate 5 form's "Dashboard review" entry answered by a lead | The starter loads (7 entries); no form was opened with it |
| The reviewer's account that it saw the pictures | Taken from its report; its measurements are in a file, but nothing shows what it looked at |
| The rule on a real project | No project is on this draft |

## Changes in draft 0.16

From two independent end-to-end tests on 14 December 2026, and one request of the lead's. Each test was a fresh
session on another AI model (GPT Sol), given a copy of the kit and nothing of how it was built: one took a made-up
screening model from an empty folder to a signed Gate 5 on the new-model route, the other audited and updated a
made-up legacy model. Each played the lead as well, signing in the forms' page. They reported 32 and 29 problems.
Each was checked against the kit's files before anything was changed.

| Change | Where |
|---|---|
| **The whole conversation is kept with each version** (the lead's request). Every save exports the conversation itself (the lead's messages, the assistant's replies, every command and its result) from where the assistant software keeps it, as a file and as a page to read, with a list that holds each file's fingerprint. A conversation is known to be the project's by a mark that `log.py start` and every save print. Read by itself: GitHub Copilot and Claude Code; other software by hand (`add`). Left out and counted: the software's own set-up text, the assistant's private notes, pictures; what looks like a password or a token is replaced. For patient-level data the record is kept on the computer only, with its fingerprint in each version (`keep beside`); the lead chooses at set-up | `tools/transcript.py` (new), `tools/save.py`, `tools/log.py`, `playbooks/activity-log.md` ("The whole conversation"), `AGENTS.md`, `playbooks/0-start.md`, `README.md`, `playbooks/upgrade.md`, `templates/methods-template.md`, `templates/gitignore` |
| A state whose only move is to itself (Dead to Dead, written out to match a matrix of probabilities) is an end state. It was taken for a state with a way out, so every state "could never reach an end", and a state was to be "merged with itself" | `tools/check_structure.py`, `tools/draw_structure.py` |
| A strategy whose moves are all shared rows (often the comparator) was silently neither drawn nor checked. Both tools now say which strategies they found and take `--strategies "A; B"` | `tools/check_structure.py`, `tools/draw_structure.py`, `playbooks/2-structure.md` |
| The time report stopped with an error when a run took under 0.05 s (its time was recorded as 0.0), or said a thousand million patients would take "under 0.1 s". A short run now keeps four decimals, gives no rate, and no estimate is scaled from it. A new model's report speaks of "the engine", not "the rebuilt engine". The same job report added twice is refused | `tools/time_report.py`, `tools/kit_common.py` (`record_run`) |
| The release check read "independent dashboard review" in the Not done row as "the dashboard is not done" and failed a signed release. A review that was not done is no longer read as a product that was not made | `tools/kit_common.py` (`release_problems`) |
| An answer that asks for its reason in the comment ("Not reviewed (say why in a comment)") now puts the reason into the document's row, so the release holds what the lead signed. The Gate 5 entry on the dashboard's review no longer reads as if a review had happened, and the pages say plainly that the lead may release without one | `tools/form.py` (`row_text`), `templates/forms/gate5-release.json`, `design/dashboard.md` |
| The random-stream check compared two seeds on the numbers drawn before the first cycle only; a model that draws none there failed with sound streams. It compares all the numbers; a seed that changes nothing is a new failing case | `templates/own-stream-check.py` |
| A percentage where the code holds a fraction (3.5 against 0.035) fails the check of line references with a message that says how to write it | `tools/legacy_files.py`, `templates/publication-and-versions-columns.md` |
| The parameter page said "Needs a value" beside a placeholder that had one; it says "Placeholder". The example reply for a new value fits the unit (not "5" for a probability). The page built to a file no longer shows commands to a reader | `tools/parameter_board.py` |
| A uniform distribution with a range but no bounds gets a message that says where the bounds go | `templates/input-check.py`, `templates/parameters-columns.md` |
| The workbook starter copied every table of a run, per-patient tables included, and its check then passed them. A table with one row for each simulated patient is left out and named on the Notes sheet, unless the lead agrees | `templates/build_workbook.py` |
| An accepted proposal was relabelled "changed by the lead" when a form was signed again unchanged | `tools/form.py` |
| A new project has its `reports/forms/` folder; the set-up message no longer calls the starter files "forms" | `tools/new_project.py` |
| Folders named `work` (a reviewer's captures, a check's cache) are no longer saved with versions | `templates/gitignore` |
| Pictures of printed pages had a see-through background, black in some viewers | `tools/print_pages.py` |
| A picture on a line of its own in the methods text (`![caption](reports/structure-NAME.svg)`) is put inside the dashboard and the printed page; it was shown as typed | `templates/dashboard-build.py`, `tools/print_pages.py`, `templates/methods-template.md` |
| Dashboard starter: the last label of an axis is kept inside its chart; the side panel's source line no longer ends in two full stops; planted-fault copies are removed after a check | `templates/dashboard-template.html`, `templates/dashboard-check.py`, `templates/check_workbook.py` |
| A failing check with long output says that only its last 15 lines are shown and how to see the rest. A cohort model's null test no longer calls the spread across its cells a chance error. The inventory says "listed by size and date only" where no file was read | `tools/check.py`, `templates/null-test-check.py`, `tools/legacy_files.py` |
| Pages that contradicted each other or left a newcomer guessing: the set-up choices are a table in the chat, not a browser form (no project exists yet); where the legacy materials form's first sentence applies; the old engine is rebuilt before an update's gates; an update's differences at Gate 2; the author's summary is not a Word file; traces are shown after the null tests; the base case uses the signed table, placeholders included; the allowed kinds of null test; Gate 1 has no form starter and leaves out rows that do not apply; which reference pages the dashboard skill captures | `playbooks/0-start.md`, `1-question.md`, `2-structure.md`, `4-build.md`, `5-verify.md`, `6-analyse.md`, `route-legacy.md`, `AGENTS.md`, `README.md`, `skills/model-dashboard/SKILL.md`, `capture_dashboard.py` |

A project made before this draft keeps its own copies of the starters (`dashboard/`, `checks/`, `reports/build_workbook.py`).
To take a starter's fix, copy it from `templates/` again and carry the project's own additions over by hand.

### Not changed, and why

| Reported | Why not |
|---|---|
| The kit asks for a search of the literature and checked sources at Gate 2 and offers "Look for data" by default at Gate 3, with no way to record "no search" for a project (both tests had a made-up brief that forbade searching) | That every recommendation rests on a checked source is one of the kit's rules. Whether a project may switch searching off, and what its pages then say, is the lead's decision |
| The set-up choices are not a browser form | Now said plainly in the pages. A real form before a project exists needs a tool of its own |
| There is no starter for the Gate 1 form; the source review asks about each placeholder in turn | Not faults; both are more work for the assistant and the lead than they might be. For the lead to decide |
| The dashboard skill captures a third page that the list of reference pages does not name | Which pages are references is the lead's to say; the skill now says so |
| The footer takes about a tenth of a phone's screen; wide tables scroll inside their cards on a phone | The caution must be whole; a table that is wide stays readable only by scrolling |
| `r_random.py --self-test` prints its help | The tool has no self-test; its reference values are in a worked example. Not claimed anywhere |

### Tested in draft 0.16 (run on 14 December 2026)

- `python tools/check_kit.py`: no problems. Every self-test passes, the new ones included (the conversation record:
  17 cases; the structure tools; the time report; the release check; the form's rows; the random-stream check).
- The conversation record at real saves, in a scratch copy of the independent test's project: a save with the record
  in the version (one conversation of 2,622 entries, 7.1 MB, read in 3 seconds from a 72 MB store), then a save
  with the record kept beside the version (the list's fingerprint equals the file's). The first try failed on a
  backslash in the record and the save went through, saying so; the fault is fixed and is a self-test case.
- The record's content was read for who said what: the lead's 8 messages, not the 14 the store files under the same
  heading (a software notice and five briefs to helper agents are now told apart).
- The workbook starter with two planted per-patient tables; the figure in the methods on the page at 1440 and 390 px
  and in print; the dashboard starter's check and self-test after each change.

### Not tested in draft 0.16

| Item | Why |
|---|---|
| The conversation record with Claude Code at a real save | Read from a made-up file in the self-test, written to match the keys of a real one on this computer; no project was saved from Claude Code |
| The conversation record with any other assistant software | None on this computer; such a conversation is brought in by hand |
| That nothing sensitive is left in a record | The masking is by pattern; a record of a patient cannot be recognised. Hence `keep beside` |
| The fixes followed by an independent session | The two tests ran on the kit before these fixes. Neither has been repeated |
| The page of a conversation read through | Its first lines and headings were read; 53,000 lines were not |
| A project moved to this draft | None has been |

## Changes in draft 0.17

Six decisions of the lead's on 14 December 2026, each taken from a form after the choices and what speaks for and
against each were set out. They settle what the independent tests of draft 0.15 left open ("Not changed, and why",
above).

| Decision | Change | Where |
|---|---|---|
| 1. A project may be a **practice project**, and only then is there no search of the literature | At set-up the lead says whether the project is a real analysis or a practice project (teaching, a test of the kit, a first sketch). In a practice project no search is made or promised, the forms suggest keeping a placeholder and offer no search, the review of the structure says its options were not checked against published models, and the methods, the workbook, the dashboard's caution and the release all say "Practice model, not for use"; the full check refuses a release that does not. Nothing else is relaxed. A real analysis is unchanged. It becomes a real one only by the lead changing that row at Gate 1 and signing again | `templates/decision-problem.md` ("Kind of project"), `tools/kit_common.py` (`practice_project`, `release_problems`), `tools/new_project.py` (`--practice`), `tools/parameter_board.py`, `tools/source_review.py`, `tools/check.py`, `templates/dashboard-build.py`, `dashboard-check.py`, `build_methods.py`, `build_workbook.py`, `templates/forms/gate5-release.json`, `AGENTS.md`, `playbooks/0-start.md`, `1-question.md`, `2-structure.md`, `3-evidence.md`, `7-report.md` |
| 2. The set-up choices are **a page in the browser** | Before the project exists, the choices of set-up open as a form like every later one, with what the check of the computer found and the recommendation chosen in each entry; the tool then prints the lead's answers and the command that makes the project, and the form and its answers are kept in the project. Where the page cannot be opened, the choices are a table in the chat, as before | `tools/setup_form.py` (new), `playbooks/0-start.md`, `AGENTS.md`, `README.md` |
| 3. **A starter for the Gate 1 form** | Twenty entries in the order of the question page, each with a line of help and the usual options; what was decided at set-up is shown, not asked; the entries that apply only with patient-level data or a cluster are left out. The kit's check tests that every form starter can be read and names only rows its document has | `templates/forms/gate1-question.json` (new), `playbooks/1-question.md`, `tools/check_kit.py` |
| 4. The lead's own working values are **one entry of the source review** | Placeholders the lead gave a value for are put together on one entry that shows each value with its range and asks once; a gap found in a named source stays with that source; a placeholder with neither value nor source is still refused | `tools/source_review.py`, `playbooks/3-evidence.md` |
| 5. The Hodgkin late-effects dashboard is **a third reference page** | Named with its role, "the pattern, not the standard": the first reference stays the standard for the look and the second for what a model's page holds | `design/reference-dashboards.md`, `skills/model-dashboard/SKILL.md`, `playbooks/review-dashboard.md` |
| 6. **A second independent run** | See "Tested" below | |
| Also: the banner a form shows after Done said "The assistant is working" and "waiting for the assistant" at once; it says "Sent to the assistant" until the assistant starts | | `tools/form.py` |

### From the second independent run (decision 6)

Two more fresh sessions, each with a copy of this draft and nothing of how it was made. A GPT Sol session built a
patient-level simulation as a practice project from nothing (no sketch, no papers): five gates signed, 37 problems
reported. A Sonnet session audited and updated the made-up legacy model as a real analysis: five gates signed, 95
numbered entries, of which it counted about 74 as problems. Each finding was checked against the kit before anything
was changed. What the first run's fixes were meant to cure did not come back: both testers reported the time report,
the structure check and the failing-check message as working.

| Change | Where |
|---|---|
| The dashboard check refused a run label the starter itself had made from the run log: read as one text, two numbers side by side in a table ("1000,24") were one number. Tables are read cell by cell | `templates/dashboard-check.py` |
| The TreeAge reader refused to write anywhere in a project kept under a folder called "legacy"; so did the tool that tidies the originals. Only the project's own `legacy/` folder counts | `templates/treeage-read.py`, `tools/legacy_files.py` |
| A lead could answer a question the assistant asked and sign while the entry above it still held the assistant's wording, so that the signed row could disagree with itself. Signing asks first while the assistant has not seen the answer | `tools/form.py` |
| A form can link to what the lead is asked to sign or read (`"documents"`): the validation report at Gate 4, the dashboard, the methods and the workbook at Gate 5. They were paths in the form's words, which a clinician cannot open | `tools/form.py`, `playbooks/5-verify.md`, `playbooks/7-report.md`, `templates/forms/gate5-release.json` |
| Signed rows held the form's own words ("Other:", "(say why in a comment)") and ran several lines into one; the signed pages held notes written for the assistant. The rows hold the lead's answer, lines stay apart, and the notes are in comments that a built page does not show | `tools/form.py`, `templates/release.md`, `validation-report.md`, `structure.md`, `parameters.md` |
| The methods text takes the funding and the conflicts of interest from the signed release (`{{funding}}`, `{{conflicts}}`); the full check fails a methods text built before the signature; the pages give the order after signing (build again, check, save). A number of a result can be a field (`RESULTS`); the computing sentence is made from the run log as it stands | `templates/build_methods.py`, `methods-template.md`, `tools/kit_common.py` (`release_row`, `released`, `release_problems`), `playbooks/7-report.md` |
| The practice project was incomplete: the parameter page and its forms still offered a search. Nothing on them does now; the source review says "Your own working values" where no file was read | `tools/parameter_board.py`, `tools/source_review.py` |
| Dashboard starter: a saved image carries its title, the page's caution and the version; a long label takes two lines on a phone and the check fails a label cut short; the footer says "Released" once Gate 5 is signed as a release; the example views find their run folders from the run log; the builder warns when the footer will not fit one line | `templates/dashboard-template.html`, `dashboard-build.py`, `dashboard-check.py` |
| The structure picture's legend was cut after two lines in a narrow picture | `tools/draw_structure.py` |
| The workbook works out whether the model is a cohort model (it asked a patient-level model for a formula replica), opens with readable columns, a kept heading row and a filter, holds the run log, names files it leaves out, asks no sheet of a timing run, and says which version each run came from | `templates/build_workbook.py` |
| The methods said "from 1 sources" where none was sought and spoke of legacy replays in a new model; a picture line written wrongly stops the build instead of being printed as typed | `templates/build_methods.py`, `dashboard-build.py`, `tools/print_pages.py` |
| A record that says the dashboard was not reviewed no longer counts as a review; the count of findings in the methods is the register's; a range that leaves 0 to 1 for a probability or a utility fails the input check; long commands in the time report can be told apart; a file-wide answer in the source review is labelled as about the file | `tools/kit_common.py`, `tools/log.py`, `templates/input-check.py`, `tools/time_report.py`, `tools/source_review.py` |
| Set-up page: a shorter opening, "no website" as a choice, what happens after Done said truthfully, models found nearby named, kept from the new project as well as from the SHEENA folder, another place for its files where the home folder may not be written (`SHEENA_SETUP_HOME`) | `tools/setup_form.py` |
| The conversation record's times are shown as this computer's, and each save says how large the record is | `tools/transcript.py` |
| Pages: three reference dashboards, not two; where the project's own tests of a dashboard begin; when to write "does not apply" at Gate 1; the row "Time within a cycle" on the structure page; run names carry their version; keeping the validation report and the register current after corrections; conflicts of interest are for every author; save before ending a session; simulated patients are not people | `AGENTS.md`, `design/dashboard.md`, `playbooks/1-question.md`, `2-structure.md`, `5-verify.md`, `6-analyse.md`, `7-report.md`, `route-legacy.md`, `templates/structure.md` |

### Not changed in draft 0.17, and why

| Reported | Why not |
|---|---|
| No starter for the forms of Gates 2, 3 and 4, the folder review, the null tests, the corrections after an audit, or the plan of analyses (reported in all four runs) | Each needs its entries and wording thought through as the Gate 1 starter was. For the lead to decide |
| No starter engine for a patient-level model: the engine folder starts empty | A design decision. For the lead |
| A saved version does not hold the small result tables its dashboard and workbook were built from (run outputs are kept out of version control) | Reproducing from a version alone against the size of the versions. For the lead |
| A real analysis of something for which no literature exists (the legacy tester's brief) is still offered a search | The lead decided that only a practice project switches the search off (decision 1) |
| No tool writes the lead's answers on the null tests or on the corrections back into their tables; no choice "I do not know, I must ask someone" on the parameter forms; a confirmed reading of a legacy file marks its values "confirmed" | Each changes what a status means or adds a tool; not done in this round |
| A uniform distribution is not filled in from the range the lead gave | How a placeholder is drawn is a methods choice; the check now says where the bounds go |
| The standing instructions are long (33 KB) | Not shortened in this round |

### Tested in draft 0.17 (run on 14 December 2026)

- `python tools/check_kit.py`: no problems; every self-test passes, the new ones included (the set-up page: 9 cases;
  the form's documents, late answers and rows; the practice project; the release and the methods; the TreeAge reader
  under a folder called legacy; the dashboard starters with ten planted faults).
- The set-up page opened from this computer's own check and answered in a headless browser; the Gate 1 starter
  opened and signed in a scratch practice project, which stayed a practice project.
- The second independent run used the practice project, the set-up page, the Gate 1 starter and the conversation
  record at every save, on both routes, to a signed Gate 5.
- On a test copy of the smoke test's legacy project: the dashboard rebuilt on the changed starters passes its check,
  each planted fault fails, and the layout check passes at three widths; the workbook builds and checks; the methods
  take the funding from the signed release, and the full check fails when the two are made to disagree.

### Not tested in draft 0.17

| Item | Why |
|---|---|
| The fixes made after the second run, by an independent session | They were made from that run's findings; no third run was made |
| The one entry for the lead's own working values, in a browser | Self-test cases only |
| A form's documents opened by a person | Served and linked in the self-test; no lead has clicked one |
| A practice project changed into a real analysis | Described in the pages; not tried |
| The pages and pictures by eye | The session that made the changes could not view pictures. The testers say they looked at theirs |
| A project moved to this draft | None has been |

## Changes in draft 0.18

Decisions of the lead's on 15 December 2026 on what the second independent run left open ("Not changed in draft
0.17, and why", above), each taken after the choices and what speaks for and against each were set out. The form page was changed at the lead's request of the same day.

| Decision | Change | Where |
|---|---|---|
| 1. **Starters for the other forms**, and tools that write two of them from their tables | Starters for the forms of Gate 2 (structure), Gate 3 (evidence) and Gate 4 (validation), the folder review and the plan of analyses, each with its entries in the order of the page it fills, a line of help in plain words and the usual choices. The pages the gates sign have the rows the starters fill. The null tests and the findings of an audit are put to the lead by a tool that writes the form from the table and writes the decisions back into the table, `decisions.md` and the log: nothing is copied by hand. "Not yet: someone must be asked" is a choice for a finding, and keeps it open with the person's name. Where the assistant itself recommends that a null test does not apply, the lead need not write a reason | `templates/forms/gate2-structure.json`, `gate3-evidence.json`, `gate4-validation.json`, `folder-review.json`, `analysis-plan.json` (new), `tools/decide.py` (new), `templates/structure.md`, `parameters.md`, `validation-report.md`, `findings-register-columns.md`, `playbooks/2-structure.md`, `3-evidence.md`, `5-verify.md`, `6-analyse.md`, `route-legacy.md`, `upgrade.md`, `AGENTS.md` |
| 2. **A small working starter for the engine**, patient-level and cohort | Two starters, each a working engine around the same three-state example (Well, Ill, Dead; two strategies; one option), which holds no clinical number: every value is read by name from `inputs/parameters.csv` and the engine refuses a table that lacks one. What every engine needs is written once and tested: values replaced by name with an unknown or unused name refused; scenarios from `inputs/scenarios.csv`, several in one run giving the one table the dashboard's starter reads; named options, off by default; discounting; time within a cycle as a setting (half-cycle, Simpson's rule, none); the states compared with `inputs/states.csv` before every run; the moves the engine can make, for the check against `inputs/structure.csv`; the count of chances that are not chances; the plain probabilistic analysis; the tables of results and the row of the run log. Patient-level: each patient's own stream (`numpy.random.default_rng([seed, i])`), numbers handed out one at a time and recorded in the order the compiled code asked for them, a fixed count for each cycle so the strategies stay in step (another count is a problem), every strategy on the same patients, increments with their chance error patient by patient. Cohort: the trace, the result look by look, so the null test compares cell by cell. The head of each file says which models it does not fit (events at their own drawn times, patients who affect one another, survival curves, a decision tree) and gives the lines that hook the Kit's check of the streams and null test to it. The build page tells the assistant to start from the starter, to say to the lead first where the signed structure differs from it, and to replace the example whole. The patient-level starter runs on one core (about 7 seconds for a million patients of 40 cycles on the lead's laptop); its head says how the blocks go to several cores. The plumbing shared by both is in the common tool: `parameter_values`, `within_cycle_weights`, `discount_weights`, `draw_parameters` | `templates/engine-patient.py`, `templates/engine-cohort.py` (new); `tools/kit_common.py`; `playbooks/4-build.md`, step 1; `AGENTS.md`, "How the engine is written"; `playbooks/6-analyse.md`, steps 3 and 4; `templates/scenarios-columns.md`; `templates/own-stream-check.py`, `templates/null-test-check.py` (a pointer each); `tools/check_kit.py` (both self-tests) |
| Found by an independent read of the two starters before release (a second assistant, asked for faults only; it found none in the arithmetic or the streams, and nine in what was counted and tested). Corrected: a chance that is not a number was not counted as a problem (the test is now written as what is sound); the shares at entry were not checked; the record of random numbers was filled in from the stream where a patient had stopped, so the check of the streams compared the stream with itself and passed on an engine that used one number in every cycle; a run that counted problems still wrote its tables and its row of the run log (it now writes neither); a run with `--draws` or `--scenario` was logged as a base case unless told otherwise (the kind is now worked out, and a scenario called a base case is refused); a list of scenarios with a wrong name was found only after the others had run; the kept streams were kept only for small runs. Tests added so that each of these, and each fault the reader planted that the tests had let through, now fails: 23 faults were put into the two starters one at a time and every one is caught | | `templates/engine-patient.py`, `templates/engine-cohort.py` |
| The check of the streams read a record with no gaps only. It now reads "not a number" as "the patient had stopped drawing", and fails when no number was drawn in the cycles, when fewer than 30 patients drew the last number reported, and when a number follows a gap. Its head says never to fill the record from the stream | | `templates/own-stream-check.py`; `playbooks/4-build.md`, step 2; `playbooks/upgrade.md`, step 4 |
| A scenario that set an option to anything but `on` or `off` (`yes`, `1`) ran as the base case under the scenario's name: refused now. A scenarios table saved by Excel as "CSV UTF-8" could not be read: read now. A value or a setting of `nan` or `inf` is refused | | `tools/kit_common.py` (`combine_scenarios`, `scenario_options`, `parameter_values`, `draw_parameters`); `templates/scenarios-columns.md` |
| 3. **The small result tables are saved inside each version** | The folders of runs stay out of version control, since a run can write files of many gigabytes; at each save the small tables of the runs in use (not superseded, not a comparison only) are now added by name, where they are: tables and small records of up to 5 MB each, 100 MB for the project. A copy of a version taken on another computer has them in `runs/RUN/`, so its dashboard and workbook can be built again and compared with their tables. Never saved: a table with one row for each simulated patient (named so, with a column that numbers the patients, or with as many rows as the run had patients), and files that are not tables. `runs/kept.csv`, saved with the version, lists every file of the runs in use: kept or not, size, fingerprint, and the reason if left out. A table kept once and later left out is taken out of the versions that follow; a superseded run keeps what earlier versions saved | `tools/results.py` (new); `tools/save.py`; `templates/gitignore` (its comment); `playbooks/6-analyse.md`, "Output"; `AGENTS.md`, the table of folders; `playbooks/upgrade.md`, step 3; `tools/check_kit.py` |
| The lead, 15 December: an answer that asks for a comment is easy to miss, and the form then will not close without saying why; make what is left clearer, in line with good practice for forms | **The note an answer asks for**: the words in brackets are no longer part of the option, which carries the label "Asks for a note"; when it is chosen a box opens directly under it, named for what is asked ("Say what (required)"), and the entry is marked "Note needed". **What is left**: a bar beside the buttons always says how many entries are left, with a link to the next and a list of all, each link going to the box to fill. **Buttons that answer**: Done and Approve and sign are no longer greyed out; pressed too early they send nothing, say by the button what is missing (entries, the name, the tick), mark each unfinished entry with a red edge and a line saying what it needs, and put the cursor in the first box. Also: the list of all forms says how many entries of each still need the lead; a page with unsaved answers asks before it is left; boxes and groups of options are named for screen readers and the keyboard's place is outlined; "Why I have not chosen for you" goes once the lead has chosen; the bar no longer hides the foot of the page. The set-up page's answer on patient-level data now asks for its note the same way. A second assistant looked at pictures of the page at two widths, twice, and its points were taken up | `tools/form.py` (the page, `entries_left`, the list of forms); `tools/setup_form.py`; `AGENTS.md`, "Forms open in the lead's browser" |
| Found by the LMIC hemophilia project (development log, T-56, point 8) and corrected in its copy; brought into the Kit: the TreeAge reader dropped a transition reward held inside a node's Markov data without listing it, against its own rule that nothing is skipped. In that project's eight files every cost and utility loss of a bleed is such a reward: none was read, 602 after the correction. It is read now, and any other part found there is listed as not recognised. A model already read with the older starter should be read again. The project's other points (21) are not taken up in this draft, except point 12, which is the change to the form page above | | `templates/treeage-read.py` (with a self-test case that fails on the older reader) |
| Also: a starter's mark was recognised as unfilled only when it began "the" or "write:", so a form could open with other marks still in it (in the Gate 1 and Gate 5 starters too). Any phrase in square brackets is a mark now; an interval or a citation by number is not | | `tools/form.py` (`unfilled`) |


### Not changed in draft 0.18, and why

| Item | Why not |
|---|---|
| A switch to keep a project's result tables out of its versions | The lead chose the tables in every version. They are the numbers the dashboard and the workbook already show, and a table with a row for each patient is never among them. A project that must not hold them can be given a switch when one asks |
| The patient-level starter on several processor cores | It runs on one core (about 7 seconds for a million patients of 40 cycles on the lead's laptop). Its head says how the blocks of patients go to several cores without changing a number; built when a measurement says the time matters |
| The engines of projects already under way | An engine is the project's own. `playbooks/upgrade.md` now has the assistant read it beside the starter for two things (a record of random numbers filled in from the stream; a chance that is "not a number" not counted) and put what it finds to the lead |
| The other points the LMIC hemophilia project met (development log, T-56: 22 points, of which the TreeAge reader's dropped rewards and the comment that an answer asks for are taken up here) | Not yet put to the lead. Several are small faults of tools (`tools/preflight.py` with a relative path, `tools/check_structure.py` and a state no move enters, `tools/legacy_files.py refs` and TreeAge files); the rest are places where a page is silent |
| A firmer way for the assistant to learn that a form was signed, and a page of each version that links its dashboard, forms, methods and workbook | Offered to the lead on 15 December; not yet answered |
| The forms on a telephone | The forms are served by the lead's own computer and reach no other device. The narrow layout is for a narrow window beside the editor |

### Tested in draft 0.18 (run on 15 December 2026)

- `python tools/check_kit.py`: no problems; every self-test passes, the new ones included (the starter engines: 44
  cases each, with the Kit's check of the streams and null test hooked to them; the results tool: 14 cases; the forms
  written from tables: 13 cases; the form page in a browser: 111 cases).
- The starter engines: each in a practice project made by `tools/new_project.py`, with a base case (a million
  patients in 7 seconds), four scenarios in one run and a probabilistic analysis; the dashboard, the workbook and the
  time report built on what they wrote. The patient-level average agrees with the cohort value within chance error.
  A second assistant read both files for faults; after its nine points were corrected, 23 faults were put into the
  two files one at a time and the self-tests caught each.
- Result tables in a version: a practice project saved as v1 (12 tables of 3 runs kept; a table of patients and an
  array left out and listed); the version cloned to another folder, where its dashboard and workbook were built again
  from the clone alone, passed their checks, and equalled the saved ones apart from the time of building.
- The form page: a trial gate form in a headless browser at 1280 and 390 pixels wide: the foot of the page and the box
  the page jumps to are clear of the bar. A second assistant looked at eight pictures of it, twice.
- The starters of the forms for Gates 2 to 4 opened, signed and filled their pages in a scratch project; the null-test
  and findings forms written from their tables, answered and written back.

### Not tested in draft 0.18

| Item | Why |
|---|---|
| A real model built from a starter engine by an assistant | The starters were run as they are. No independent run has been made on this draft; it is the next thing an independent run should try |
| The form page by the lead | Driven by a script and looked at in pictures by a second assistant. The last small changes to the narrow layout (the order of the buttons, the list in the bar) were measured, not looked at again |
| The question a browser asks before a page with unsaved answers is left | A headless browser does not show it; the page's side of it is in place |
| The form page with a screen reader | The names and roles are in the page; no screen reader was run |
| Result tables in the version of a project with gigabytes of run output, or with runs gathered from a cluster | Tried on a small practice project |
| A project moved to this draft | None has been |

## Changes in draft 0.19

The lead, 15 December 2026: "lets finish the other tasks still awaiting me" (the three left open in draft 0.18: the
other points of the LMIC hemophilia project, a firmer way for the assistant to learn that a form was signed, and a
home page for each project), and, while it was being built: "the save draft to the assistant when there are comments
you have not seen does not seem to make sense. check that bug too".

| What was found or asked | Change | Where |
|---|---|---|
| **The panel at signing** ("comments the assistant has not seen"), reported by the lead. Three faults. A note that the chosen answer itself asks for was counted as a comment the assistant must see first, so the panel came up for words that are part of the answer; so was the reply to an entry that is only a question. And "Save draft for the assistant" saved a draft and told the assistant nothing | A note to the assistant is now only a comment the answer did not ask for, or a reply under an entry that has its own answer. The panel says in plain words what each choice does, and its choices are "Sign as it stands" and "Send to the assistant first, unsigned": the second saves the form, signs nothing, tells the assistant (its wait returns, the tools print a note) and shows the lead "Sent to the assistant, not signed" with what happens next. The assistant's status says what to do with such a form | `tools/form.py` (`note_to_assistant`, `unread_comments`, `save`, the page) |
| **Learning that the lead has finished a form** (offer 4) | The assistant's `wait` now tells the page's server it is listening, and returns on Done, a signature, or a form sent back unsigned. After the lead finishes, the page says which is true: "The assistant has been told", or "the assistant is not watching this form", with a line to send in the chat and a button to copy it. As a second line, `tools/log.py` and `tools/check.py` print a note for every form finished or signed that the assistant has not read with `status`, so it is learnt at the assistant's next step whatever happened. `AGENTS.md` says to start the wait as soon as a form is open and not to end work in a way that drops it | `tools/form.py` (`cmd_wait`, the server's `/listen` and `/state`, the page); `tools/kit_common.py` (`form_news`, `form_read`, `form_marks`); `tools/log.py`; `tools/check.py`; `AGENTS.md`; `templates/gitignore`; `playbooks/upgrade.md` |
| **Where the forms and the dashboard are once the work is done** (offer 5) | `reports/home.html`, built at each save and saved with the version: one file to open with a double click, needing nothing to be running. It says where the project stands (version, released or a draft, the gates signed and by whom), links the dashboard, the workbook, the methods and the record where the project has them, and shows every form the lead signed or finished, entry by entry, as signed. It states no result, runs no script and loads nothing from elsewhere | `tools/home.py` (new); `tools/save.py`; `playbooks/7-report.md`, "After release"; `AGENTS.md`, the table of folders; `tools/check_kit.py` |
| **The LMIC hemophilia project's points** (development log, T-56; points 8 and 12 were taken up in draft 0.18, point 9 was withdrawn by the project) | | |
| 1. The pre-flight check, given a folder relative to where it was run, did not see that the folder was synchronised | The folder is resolved first, also when it does not exist yet | `tools/preflight.py` |
| 2, 3. The start page assumed the set-up page was used and that `Projects/` exists; silent on a lead who names another place | Said: what to do where the set-up choices were a table in the chat; the folder is made if it is not there; another place is followed and checked | `playbooks/0-start.md` |
| 4. Silent on an assistant that is not told which model it is | `--model "not told"`; never guess a model's name | `AGENTS.md` |
| 5. The help showed one manifest for `legacy/`; a copy writes one for each destination | The help says so, and how to keep one list | `tools/legacy_files.py` |
| 6. The order of an update was unclear: reproduce first, or sign the gates first | Said: collect, read and compare always come first; then either order, the lead's choice, with reproduction first as the default; nothing of the update's own engine before Gate 2 | `playbooks/route-legacy.md`, step 7 |
| 7, 11. The Gate 1 starter had no place for the willingness-to-pay threshold, nor for a request that is not a row of the page | The threshold belongs to the reference case where it names one (the starter's entry says so), and is otherwise asked with the plan of analyses; an item with no row is allowed and its answer carried into `decisions.md` | `playbooks/1-question.md`; `templates/forms/gate1-question.json` |
| 10. The table of differences is written for two versions; silent on several variants each of record | A table with a column for each variant, made by a script, may take its place | `playbooks/route-legacy.md`, step 3 |
| 13. The structure check did not point out a state that no move enters | Two or more states that no move enters are each taken as a start, and are now pointed out: patients start there, or a move is missing | `tools/check_structure.py` |
| 14. Silent on which parts of a TreeAge state reward are counted in a microsimulation | The reader lists every part and does not say which were counted; where the parts differ, both readings are worked out, compared with a stored result, and put to the lead. The Kit does not state TreeAge's rule: it was not verified here | `templates/treeage-read.py`; `playbooks/2-structure.md` |
| 15, 16. References into TreeAge files were not checked, and the full check did not say whether the check of references had run | TreeAge and other text files are read; the full check prints how many references it checked, or that there were none | `tools/legacy_files.py`; `tools/check.py` |
| 17. One copy of the null-test check for each test; silent on many tests that differ only in a setting | One script may run them, if it keeps what a copy for each would give | `templates/null-test-check.py` |
| 18. The look at other work named no run while the computer was heavily loaded | It now says the load comes from work that is not a SHEENA run, and that a time measured then is not the engine's own | `tools/kit_common.py` (`busy_lines`) |
| 19, 22. No pattern for an engine that writes its own compiled code; "each option alone" silent on an option that works only with another | Both said | `playbooks/4-build.md`, step 2 |
| 20. The input check refused every value that is not a number, except a table | A row whose unit is `text` or `name` holds a setting in words; it has no range and no distribution | `templates/input-check.py`; `templates/parameters-columns.md` |
| 21. No way to record that a legacy model has no time on record | A row whose analysis is `none`, with the reason; the report says so in place of "0 legacy times" | `tools/time_report.py`; `templates/times-columns.md` |

### Not changed in draft 0.19, and why

| Item | Why not |
|---|---|
| The home page reached from the page of all forms | The forms' pages are served by the form tool and the home page is a file that links to files beside it; served through the form tool its links would not work. The lead opens it as a file |
| The assistant told by the page itself when no wait is running | A page in a browser cannot start an assistant that has stopped. What can be done is done: the page says so, and the assistant's next command says it |
| TreeAge's own rule for which reward parts a microsimulation counts | Not verified against TreeAge here. The pages say how to settle it against a stored result |

### Tested in draft 0.19 (run on 15 December 2026)

- `python tools/check_kit.py`: no problems; every self-test passes, the new ones included (the home page: 11 cases;
  the form page in a browser, with the panel, the hand-over and the two messages about the assistant; the news of a
  form; new cases for the pre-flight check, the structure check, references into TreeAge files, a setting in words and a
  legacy model with no time on record. The two changes of wording, in the full check and the look at other work, have no case of their own).
- In a scratch project made by `tools/new_project.py`: a form finished with no assistant waiting (the page's state
  said nobody was listening; the next `tools/log.py` command printed the note; reading the form cleared it); a version
  saved, whose home page was built and saved with it, with 18 links that all led to a file and the finished form shown
  with its note.

### Not tested in draft 0.19

| Item | Why |
|---|---|
| The home page, and the changed panel, by eye | The session that made them cannot view pictures, and no second assistant looked at these two. The form page's earlier changes were looked at in draft 0.18 |
| The wait started in the background by a real assistant, through a long unattended run | Tried with a script standing for the assistant. Whether an assistant's software wakes it when the wait returns depends on that software |
| The LMIC points, by the project that met them | The changes follow its descriptions; the project has not been moved to this draft |
| An independent end-to-end run | None on drafts 0.18 or 0.19 |

## Changes in draft 0.20

The lead, 16 December 2026: "I want to see if we can incorporate the SHEENA dashboard with the structure and
parameters as a dynamic page as a tab in all project dashboards moving forward. It is a wonderful tool for
transparency."

| Asked | Change | Where |
|---|---|---|
| The lead's parameter page (the structure's picture with every value at its place), as a tab of every project's dashboard | A view of its own, **Structure and parameters**, which the dashboard starter builds without being asked, as soon as the project has a structure. The picture stays in view at the top while the values scroll under it, by type; each value is shown as the parameter table holds it, with its name in the model, where it acts, its unit and range, its source, and where it stands in a reader's words (confirmed; proposed, not yet confirmed; placeholder: no source yet). Pointing at a value lights its state or move in the picture, which moves to show it; choosing a state or a move, in the picture or in a menu, shows only its values; a button with a count shows only the values at that stage of review; one link shows the whole model again. Every value can be downloaded as a table. It is for reading: nothing on it opens a form or names a step for the lead. A structure with no values yet shows its picture and says so | `tools/parameter_board.py` (`reader_block`); `templates/dashboard-build.py` (`structure_view`, and its place in `views()`); `templates/dashboard-template.html` (the block `structure`, its styles and what it does) |
| That it stays true to the files, and stays in the page | The check compares the view's values with `inputs/parameters.csv` cell by cell, its picture with the moves of `inputs/structure.csv` and each value's place with `applies_to`; in a browser it chooses a place and requires its values to be shown and its place lit, and the whole model to come back; a planted fault shows that test can fail. A page of a project that has a structure and no such view fails the check, unless the lead decided to leave it out (`STRUCTURE_VIEW = False`, with the decision in `decisions.md`) | `templates/dashboard-check.py` |
| The rule, and the projects already under way | "The structure and its values: the view every dashboard has" in the dashboard design page; the report page names it; the upgrade page says what an older project brings into its own dashboard files | `design/dashboard.md`; `playbooks/7-report.md`; `playbooks/upgrade.md` |

### Not changed in draft 0.20, and why

| Item | Why not |
|---|---|
| The picture drawn for the dashboard without its caption and its list of what drives each move | The view shows the picture as the structure tools draw it for the lead. The list under the picture repeats what the values beside it say and takes room; leaving it out needs a change to `tools/draw_structure.py`, which the lead's approved pictures also come from |
| One picture for each stratum or strategy | The view shows the whole structure table in one picture, as the lead's parameter page does. Where the lead approved several pictures, they are shown in the methods |
| A decision tree | The view is for a model in states and moves. A tree read from TreeAge is drawn by its own tool and is not placed in this view |
| The AI-use report (ELEVATE-GenAI and NICE) of the lead's prompt in `Planned work/` | The prompt is written for a session of its own, needs the NICE statement from the lead before anything is built, and asks for four decisions first. Not started here |
| The points for SHEENA entered in the development log by other sessions since draft 0.19 (T-59 to T-62) | Not yet asked for |


### Tested in draft 0.20 (run on 16 December 2026)

- `python tools/check_kit.py`: no problems; every self-test passes. The dashboard starters' self-test now builds a
  scratch project with a structure, so the new view is in the page it checks, and plants a fault in it (choosing a
  place does nothing), which the check catches.
- At the size of a real model: a scratch project given a copy of the LMIC hemophilia project's structure and its
  295 values (the project itself was read, not changed). The page was built and passed the dashboard check. In a
  browser at 1440, 600 and 390 pixels wide: all 295 values drawn; a state chosen showed its 105 values and lit its
  box; the counts followed; "Show the whole model again" brought back all 295; no page scrolled sideways; the text
  of the picture is at least 10 pixels high; the pinned picture takes 46, 36 and 37 per cent of the window's height;
  the heading of a type and the value pointed at are clear of it.
- A structure with no values yet (a copy of the Hodgkin ARIA project's structure table): the picture and a sentence
  saying so; the check passes.
- A second assistant looked at pictures of the view, twice (ten, then fourteen). Its points were taken up, among
  them: the picture drawn over the page's footer in a narrow window; the highlight in the same red as the end
  states; no status once the list is scrolled; rows without labels.

### Not tested in draft 0.20

| Item | Why |
|---|---|
| The last changes by eye: the heading of a type under the pinned picture, the note on the number of places, the empty state | Measured in a browser after the second look; no third look was made. The session that made the changes cannot view pictures |
| Whether the picture's scrollbar shows on every computer | Styled to show always; in the pictures taken without a screen none showed. A note above the picture says when it is cut |
| The view in a project's own dashboard, by a lead or a reader | Tried on scratch projects only. No project has been moved to this draft |
| The opening screen in a window 390 pixels wide | The second assistant found it is mostly text and controls before the picture. Left as it is: the page is read on a computer |
| An independent review of a dashboard with this view, by another AI model (`playbooks/review-dashboard.md`) | Due in each project when its dashboard takes the view |

## Changes in draft 0.21

The lead, 16 December 2026: "go ahead and do it", to the offer to bring into the Kit the points other sessions had
entered in the development log since draft 0.19: T-59 (the LMIC hemophilia project, points 23 to 36 and one more),
T-60 (point 37), T-61 (the Hemophilia B project, K19-31 to K19-37) and T-62 (the LMIC project, points 38 to 60).
Forty-six points. Points 50 (starters for Gates 3 and 4) and K19-33 (a recommendation in the findings form) were
written against draft 0.17 and are in draft 0.18.

| Point | Change | Where |
|---|---|---|
| After a full check failed, the check said "a fast check failed" and ran none of the full checks after it (T-59) | A full check that fails no longer stops the others; only a failed fast check does, and only then is it said | `tools/check.py` |
| 25. A run's summary in `runs/` could not be linked from a form | A form's documents may be in `runs/` | `tools/form.py` |
| 30, 31. The cluster's check job was limited to two hours, and the scripts wrote a bare `module load` | `--check-hours`, and `--before` for lines every script runs before it loads a module | `tools/cluster.py`; `playbooks/6-analyse.md`, "Jobs on a cluster and the run log" (also point 32: jobs write no row; `gather` records the run) |
| 34. The assistant gave the lead a form's link without its last part | `open` says to give the link whole | `tools/form.py` |
| 35. A bar in a decision's words broke the table of `decisions.md` and nothing noticed | The full check fails on a row with another number of cells than its heading; a form's signature notes it; `decision_cell` writes a bar so that it does not end a cell | `tools/kit_common.py`; `tools/check.py`; `tools/form.py` |
| 37. A form's introduction was one block of text, with no lists and no links | Paragraphs, lists, bold words and web addresses that can be clicked, in the introduction and in each entry's help (brought from the LMIC project's copy, with a case in the self-test) | `tools/form.py` |
| 38. The page printer had no page break, no footer and no numbers set to the right | `[[new page]]`, columns set right by `---:`, `--footer`, `--compact`, `--figure-width`; a caption stays with what follows; a short table is not split (the LMIC project's copy) | `tools/print_pages.py` |
| 39. A paper dropped on a form went into `inputs/`, changed the fingerprint and was saved with every version | A form's file entry may name `shared/papers`: a folder kept on this computer only, not saved and not fingerprinted; new projects have it | `tools/form.py`; `templates/gitignore`; `tools/new_project.py`; `AGENTS.md`, "Sources have terms" |
| 41. A long file name lost the end of ".pdf" | A long name is cut before its ending | `tools/form.py` |
| 43, 52. A page could not say which version the full check ran on before that version existed | `kit_common.next_version()` gives the number the next save will make; `tools/save.py` already writes the version into the check's record | `tools/kit_common.py` |
| 54, K19-36. A run could not be marked valid and timed on a busy computer; and the note the run log was meant to carry was never written into it | The note is written into the row; `python tools/runs.py busy RUN --why "..."`; the time report shows such a run and leaves its time out of the engine's rate where a quiet run exists | `tools/kit_common.py` (`record_run`, `busy_run`); `tools/runs.py`; `tools/time_report.py` |
| 59. A count typed from memory into a form was wrong | "Numbers in text come from files" names forms; `open` lists the numbers a form's own words hold | `AGENTS.md`; `tools/form.py` (`typed_numbers`) |
| K19-37. A synchronised folder left "script 2.py" beside the script, and the next run used the older one | The full check fails while such a copy is in a tracked folder | `tools/kit_common.py` (`conflict_copies`); `tools/check.py`; `AGENTS.md` |
| 23, 29. Results of the legacy model found after Gate 1; "none" carried as a fixed entry through three gates | A late result is a new reference entered at the gate in progress; "none" is not carried as a fixed entry; an earlier decision goes back to the lead only if the comparison changes what it rested on | `playbooks/route-legacy.md`, step 7 |
| 24, 45, 49, 53. A null test that fails as built and passes corrected; a correction's size not pinned; findings left "not measured"; the direction of a structural choice not said | Four rules under "After corrections to a legacy model": both results kept; a check that ties each correction's size to its description and fails on a planted number; a finding sized by a quick run where one can; for every option, direction and size on the corrected model, in words, with a label on a recommended option that favours the intervention, and written into the decision's row | `playbooks/5-verify.md` |
| 44, 58. The review assumed a validation report and a full check run in the project; no review for pages the lead decides on | "Where the reviewer works" (a scratch copy; "what must the report not claim") and "Reviewing a page the lead signs or decides on", with its brief | `playbooks/review.md` |
| 26, 27, 28. A probabilistic run stopped part way; a range with the base value at its end; a site's setting drawn as if uncertain | "A probabilistic analysis in parts, and what is drawn" | `playbooks/6-analyse.md` |
| 33, 46, 47, 48. A long run killed with the turn; helpers and `/tmp`; a helper writing into a tracked folder while runs wait; two projects' runs on the same cores | Rules: start a long run so that it outlives the turn; a helper's brief names its scratch folder and it delivers there while runs wait; look for other runs and wait or take fewer cores | `AGENTS.md` |
| 40, K19-35. Text from a PDF, and from `.doc` and `.xls` | "Reading what the lead shares": the computer's own tools, page numbers kept, anchors checked | `playbooks/3-evidence.md` |
| 42. An open-access article that also carries its publisher's notice | The licence on the article applies; an open archive may be read for it | `AGENTS.md`, "Sources have terms" |
| 60. The model's name where the software does not give it | The lead's statement, entered as a prompt | `AGENTS.md` |
| K19-31, K19-32. Gate 3 of an update: "found in the authors' files, the paper not opened"; two drafts against two states of the model | Status stays `legacy` with the authors' file as its source and a note; one table of published against coded values for each draft | `playbooks/route-legacy.md`, step 3 |

### Not changed in draft 0.21, and why

| Point | Why not |
|---|---|
| 36. `checks/reads.json` by file, not only by folder | The check's record of what changed is kept by folder. Telling files apart needs a fingerprint for each file and a new record: a change to the tool every save depends on, to be made and tested on its own |
| 40. A Kit tool that takes the text out of a PDF | It depends on what each computer has (PDFKit, pdftotext). The page now says how; a tool can follow if the lead wants one |
| 48, 51. A queue shared by projects, and one that can be paused between runs | New tools. The rule is written (look, wait, take fewer cores); the queue needs a design the lead should see first |
| 55. A tool to size a rule on a copy of the engine (a "what if") | A new tool with rules of its own (what counts as a clean what-if). Worth building; put to the lead |
| 56. A starter for the plan of a dashboard | Wanted, and small; left for the lead to say which choices it should hold |
| 57. A decision taken before, shown with "change it" beside it | A fixed entry is shown and not asked on purpose: a set-up decision is changed where it was taken. An ordinary choice with the earlier decision as its recommendation does what was wanted |
| K19-34. A tool that adds a dated note to a decision's row | Not built; a row of `decisions.md` is still edited by hand or by a project's script |
| The dashboard's rule that the picture's scroll bar shows, and other open points of draft 0.20 | Unchanged |

### Tested in draft 0.21 (run on 16 December 2026)

- `python tools/check_kit.py`: no problems; every self-test passes, with new cases for: the rich introduction of a
  form in a browser; the numbers a form's words hold; a long file name; a broken decisions table; copies left by a
  synchronised folder; the next version; a run timed on a busy computer; the page printer's additions (its own
  self-test, from the project that wrote them).
- The self-tests were run while another project's runs held the computer (load about 20 on 8 cores), which showed
  that two of them depended on the computer being quiet; they no longer do.

### Not tested in draft 0.21

| Item | Why |
|---|---|
| The cluster options on a cluster | The scripts they write were read; no job was sent |
| A paper dropped into `shared/papers` in a browser | The form tool accepts the folder; no file was dropped there |
| The new rules in the pages, by a project | Written from the sessions' descriptions; none has been followed yet |
| An independent end-to-end run | None since draft 0.17 |

## Changes in draft 0.22

The lead, 15 and 16 December 2026: a report on how AI was used, made by a tool once Gate 5 is signed, following two
pieces of guidance on reporting the use of AI. The two sources, as read on 16 December 2026:

- **ELEVATE-GenAI.** Fleurence RL, Dawoud D, Bian J, Higashi MK, Wang X, Xu H, Chhatwal J, Ayer T. Reporting
  guidelines for the use of large language models in health economics and outcomes research: an ISPOR Working Group
  on Generative AI report. Value in Health 2025; doi:10.1016/j.jval.2025.06.018. Read whole from the open copy
  (arXiv:2501.12394, version 2 of 6 June 2025; CC BY 4.0): the ten domains with their definitions and levels of
  maturity, the checklist (its Table 2, quoted in the report) and the worked example on a study that had GPT-4
  program two models (its Table 4).
- **NICE.** The 2024 position statement the lead named (ECD11) has been replaced. What was read is its successor,
  "AI methods for evidence framework (draft for public feedback)", corporate document ECD20, published 9 November
  2026, open for comment until 31 December 2026 (the lead gave the PDF, 90 pages), with the artificial intelligence
  declaration (AID) checklist it links (20 items) and the report of NICE's HTA Lab whose 18 early best-practice
  principles it names (Generative AI in health economic modelling, October 2025). It is a draft: when NICE publishes
  the final text, the report's parts on NICE are to be made again against it. NICE's text is NICE's copyright; the
  tool describes it in its own words and quotes none of it.

Two things in NICE's draft that the lead should know, because they bear on SHEENA itself and not only on the
report. For health-economic evaluation its interim position is that AI may be used for support only, with a person
closely in the loop, and not for semi or full automation (its example: code that a person then verifies and runs).
And guidance on AI agents is outside what the draft covers for now; it asks organisations planning a use it does
not cover to contact its AI methods and safety team. With SHEENA the assistant is an agent that writes and runs the
model itself, and a person decides at the gates. The report says this plainly in every project and does not claim
that the work meets NICE's draft.

| What the lead asked for | Change | Where |
|---|---|---|
| A report made when Gate 5 is signed as a release | `reports/ai-use-report.md`, with a page to print and a PDF beside it. A short main part (five lines "In short"; a declaration; four things to see first: the models, who checked, what was run and what only read, what was not done; where the project stands against NICE's draft; what the report cannot show) and three appendices (ELEVATE-GenAI's 22 questions; NICE's ten principles; the 20 items of NICE's declaration checklist) | `tools/ai_use_report.py` (build, check, preview, gaps, models, `--self-test`); `7-report.md`, "The report on how AI was used" |
| Filled from the project's own records, never from memory | Every sentence about the project is built from a file the project keeps; where none holds the answer the row says "Not reported" and why. The report never says the work "complies with" or "meets" either document, and the full check fails one that does | The same tool; `tools/kit_common.py` (`ai_report_problems`) |
| The few things only the lead can say | Four entries in the Gate 5 form, three of them questions with nothing filled in: the AI models on record (to confirm or correct), why AI was used, what went to the AI provider and under what agreement, and what people checked themselves beyond the gates. Quoted in the report word for word, each once | `templates/forms/gate5-release.json`; `templates/release.md` (four rows) |
| Collected as the work goes | A session must name its model (`--model`, or "not told"), and may name the model's developer and the settings shown (`--developer`, `--settings`); a helper agent's entry may name its model. The assistant software's own record of which model wrote each message is kept at every save, the time and the model only (`log/transcripts/models.csv`). The rule that each entry says whether work was run (`--run`, `--result`) or read (`--checked "by reading, not run"`) | `tools/log.py`; `tools/transcript.py`; `AGENTS.md`, step 2; `activity-log.md` |
| The checks | The full check fails a signed release with no such report; with one built before the release as it is now signed; with an empty cell in any row; with a question, principle or checklist item missing; with a claim that the work meets a document; a practice project's report that does not say so; a methods text that does not point to the report or names other models | `tools/check.py`; `tools/kit_common.py` |
| The methods text | Two new fields: `{{ai_models}}`, the sentence on the models that the report also carries, and `{{ai_report}}`, which points to the report. The builder builds the report with the methods text once Gate 5 is signed. The words to write under "Use of an AI assistant" now cite NICE's draft framework and forbid "only supported" | `templates/build_methods.py`; `templates/methods-template.md` |
| Every route and kind | An audit signs Gates 4 and 5 only, and the report says so and calls the question written, not signed; a practice project's report says "Practice model, not for use" at its head; before Gate 5 there is no report, only a preview for the lead to read before signing and a list of gaps for the assistant | `tools/ai_use_report.py` |
| Projects already started | What an older project must add, and what will read "Not reported" because it was never recorded | `upgrade.md` |
| The lessons of the three papers | The report's section 2: which models were at work and when; who checked and whether they were independent; what was run against what was only read; what was not tested | `tools/ai_use_report.py` |

Also changed, because the report needed it: the home page links the report (`tools/home.py`); the page printer keeps a
bar inside a table cell, lets a long table of few rows break between rows, takes `<!-- new page -->` as a page
break, and prints its footer clear of the paper's edge (`tools/print_pages.py`).

### What an independent reading changed

A fresh session on another AI model (gpt-6.2-sol) read a finished report three times against the two documents,
the checklist, the HTA Lab report and the project it was built from, and checked a sample of its statements by
running commands. Other fresh sessions looked at every printed page, five times. What they found and what was
done:

| Found | Done |
|---|---|
| Models were given to steps they were not shown to have done: a kept conversation was counted whole, by day | The software's record is now one row for each message. A message counts for the project only if the activity log has an entry within half an hour of it; the number left out is given; the table is in the order the gates were signed and says it is messages near log entries, not a record of who did what |
| "Gates signed after the lead read what each covers"; a planned review quoted among the safeguards | The report says who signed and when, never that anything was read; it counts all signatures, and those made with comments the assistant had not yet read. It reads the first words of the signed entry on a review and says "a review is recorded as made", "none had been made when the lead signed; one is planned" or "no independent review was made" before quoting it |
| Checks of the model offered as a measure of the AI | The report says the checks are of the AI's output, written by the same assistant, and that no measure of the AI's own accuracy was made |
| NICE softened in places ("what stood in the place of"; "no position on this way of working") and three kinds of work left out | Reworded; rows added for what the draft says on taking values from sources, searching the literature and drafting documents; the HTA Lab's principles given as 18 in six groups, with the statement that the report does not show each was considered |
| Counts without their cut-off; "prompts" that were also form answers; failing runs called fixes; the run log said to hold commands; run time given as the AI's | Each relabelled; the report gives the number of log entries and versions it was built from |
| Ratings too generous by the standard of the guideline's own worked example | The rule is strict and says so: "clearly reported" only where the records themselves answer the whole question (in practice two of the 22: how facts were verified, and whether discrepancies are documented); the rest "ambiguous", "not reported" or "not applicable" with the reason. None of NICE's ten principles is rated "clearly reported". The checklist's column is "what the records support", not an answer to NICE |
| Too long and repetitive | Main part and appendices; each statement of the lead's quoted once |
| File names broken across lines, headings parted from their tables, pages left blank | Fewer and wider columns, notes under their tables, long tables allowed to break between rows |

Left as the reader found it, and said in the report: a model is tied to a project only by the time of its
messages. Where one conversation holds several pieces of work (as the test project's did), the count includes
messages that were not this project's.

### Not changed in draft 0.22, and why

| Point | Why not |
|---|---|
| A "How AI was used" view in the dashboard | The lead's decision; not built. The report's "In short" and section 2 could be shown there |
| Canada's Drug Agency's position statement | Its website refused to be read by machine. Not built for |
| The FDA's draft guidance (Considerations for the use of AI to support regulatory decision-making for drug and biological products, January 2025) | Read. It is for AI models that produce data on a medicine's safety, effectiveness or quality, and sets it out of scope for operational uses. Its steps (the question, the context of use, the risk from the model's influence and the decision's consequence, a plan to show the model can be trusted, its results) ask for nothing the report lacks that NICE's "risk and influence" does not also ask. Not built for |
| ELEVATE-GenAI's optional total score | Not shown, as the lead leaned; each question has its rating |
| A list of every use of AI, use by use, with its risk (NICE's checklist, items 1, 2, 5, 6, 9) | The activity log is not kept by use. The report says "in part" for these. A project could keep such a list; it would be a new record |
| The model's release date, licence and documentation | Not held by a project, and not to be written from memory. The lead can add them in the Gate 5 entry on the models |
| An exact tie between a model and a piece of work | The assistant software records the model of a message, not the task. The report says what it has |
| The seven points left in draft 0.21 | Unchanged |

### Tested in draft 0.22 (run on 16 December 2026)

- `python tools/check_kit.py`: no problems; every self-test passes. New: the report tool's own (32 cases: a released
  project, the full check's seven failures each shown to fail, before Gate 5, a preview, a practice project, a
  project released before the lead was asked, no log at all, a model not told, a planned review, an audit, the
  lead's words quoted once); the log's (a session with no model is refused; the developer, the settings and a
  helper's model are kept); the conversation record's (the list of models, also for a conversation exported before
  the list was kept).
- **End to end, on made-up projects, with a simulated lead**, in scratch copies outside the Kit:
  an **update** of a legacy model, moved from an older draft: the four rows and entries added, the Gate 5 form
  opened in a browser and signed with the four answers, the methods text and the report built, the dashboard built
  again, the full check passed, the version saved; and, before that, the full check shown to fail on the missing
  report, on a report older than the signature and on a methods text naming other models.
  A **new** project made with `tools/new_project.py`: the preview made before Gate 5 and linked from the form, the
  form written from the starter and signed in a browser (with a correction to the list of models in the lead's
  words), the starter methods builder building the methods text and the report in one command, the preview taken
  away.
  A **practice** project, released under an older draft and moved: the report built with the lead's four answers
  as "Not reported", the full check passed, the version saved, the home page linking the report.
  An **audit**: a copy of the update project with its route set to audit and only Gates 4 and 5 signed.
- The printed report looked at page by page by fresh AI sessions, five times (two of the sessions failed on a second question and were replaced).

### Not tested in draft 0.22

| Item | Why |
|---|---|
| A real project | The test projects are made up, their leads simulated. In the one whose report was read, the work had been done by a helper agent inside a long conversation that also held the making of this draft, so its table of models is noisier than a real project's should be |
| The lead reading a report | One finished report has been put before the lead, outside the Kit; nobody but AI sessions has read one |
| A true audit taken to Gate 5 | The audit was a changed copy of an update |
| A project with patient-level data, a conversation kept beside the versions, or the record switched off | The tool's words for each were read, not built from such a project |
| Assistant software other than GitHub Copilot | The list of models is read from Copilot's and Claude Code's records; only Copilot's was tried on a real conversation |
| The last layout of the printed page, by eye | The last look found nothing that hides or damages content; after it, one page break was taken out and the footer moved up a little, and those two were not looked at again |
| NICE's final framework | Not published. The report follows the draft of 9 November 2026 |

## Changes in draft 0.23

The lead, 16 December 2026, on the eight decisions draft 0.22 left: the three statements the lead makes at Gate 5
are to come already filled in and open to change, built from each project's records; "I am okay with all other
recommendations", which decides: the report keeps its name and place; each ELEVATE-GenAI rating is shown and no
total; the dashboard gets a short view on how AI was used; neither Canada's Drug Agency's statement nor the FDA's
draft is built for; no use-by-use list of AI uses for now.

| Decision | Change | Where |
|---|---|---|
| Why AI was used: a text already filled in, open to change | A starting text in the lead's sense, set in the terms NICE's draft asks for (why AI and not another way, the alternative, what people can do with its output, the risk seen and how it is managed), in two forms: for a model rebuilt from an existing one, and for a new model | `tools/ai_use_report.py` (`form_entries`) |
| Data and the AI provider: "I confirm that no patient-level, confidential or licensed material was used", if that is correct; otherwise adapted, naming what was used | The confirmation is filled in only where the question as written says that no patient-level data is used and that no source has terms of use. Where either was used, the text names what the question holds (the data and its approval; the sources) and the entry asks the lead what the assistant was given and under what agreement: it cannot be signed without that answer. Where the question says nothing, nothing is filled in and the lead is asked | the same |
| Checks by people: a text to start from; where the code is new, the text says so | For a model rebuilt from an existing one: that nobody checked the new code line by line, and that the rebuilt model was compared with the existing model's known results, with what the lead signed at Gate 4. For a new model: that the code is new, that nobody checked it line by line and that there is no earlier model to compare it with. Who looked at what (statisticians, a colleague) is the lead's to add; the help line gives examples | the same |
| One command | `python tools/ai_use_report.py form` writes all four entries (the models on record too) into the project's Gate 5 form. The starter holds a mark in their place, so the form cannot be opened before the command is run. An entry the lead has already answered is not written again | `tools/ai_use_report.py` (`fill_form`); `templates/forms/gate5-release.json`; `templates/release.md`; `7-report.md`, "Gate 5" |
| (follows from it) The report must not call a proposed text "the lead's words" | The report introduces each statement with how it came about: "In the lead's words"; or "the wording was proposed by SHEENA's tool from the project's records, and the lead signed it without change"; or the same with the lead's own addition. It reads this from the signed form | `tools/ai_use_report.py` (`said_how`); `7-report.md` |
| (found on the way) A text already filled in was half hidden: the box showed three lines of it | A box that holds text grows to show all of it, when the page opens and as the lead types | `tools/form.py` |
| A view "How AI was used" in the dashboard | Every dashboard has it, last: five lines in short, a table of who checked, the lead's statements once Gate 5 is signed, and where the full report is. Built with the page from the same tool as the report. It holds no count that changes with each check run. The check fails a page without it, one that claims the work meets a guideline, and, once Gate 5 is signed, one built before the signature | `templates/dashboard-build.py` (`ai_view`); `templates/dashboard-check.py` (`AI_VIEW`, `ai_check`, three new cases); `design/dashboard.md`; `7-report.md`; `upgrade.md` |

### Not changed in draft 0.23, and why

| Point | Why not |
|---|---|
| The strict ratings | Draft 0.22 asked whether to relax them and gave no recommendation; they stay strict until the lead says otherwise |
| A sentence on the agreement under which the assistant software is used | Only the lead knows it. The entry's help line says it may be added; whether to ask for it once at set-up and fill it in at Gate 5 is put to the lead |
| "Reviewed by statisticians" in the text on checks by people | The records do not say who reviewed a comparison, so the tool does not write it. Put to the lead: a place to record it at Gate 4 |
| The points left in drafts 0.21 and 0.22 | Unchanged |

### Tested in draft 0.23 (run on 16 December 2026)

- `python tools/check_kit.py`: no problems. New cases: the report tool's (41 in all: the form's entries for a
  clear project, for one with patient-level data and a source behind a login, for a question that says nothing, for
  a new and for a rebuilt model, an entry already answered; how the report introduces a statement signed as
  proposed, in the lead's own words, and proposed with an addition; the dashboard's texts); the dashboard starters'
  (the view is built; a page without it fails; a page built before the signature fails and passes when built again);
  the form tool's (a box grows to show a long text).
- On a made-up project released under an older draft, moved by the steps of `upgrade.md`: the entries written by
  the command into the form that was there, the form opened in a browser, two starting texts signed as they stood
  and one changed, the methods text, the report and the dashboard built, the full check failing on the page built
  before and passing after, the version saved. The report said of each statement how it came about.
- The form with its starting texts and the dashboard's new view looked at from pictures, on a desktop and a phone,
  by a fresh AI session.

### Not tested in draft 0.23

| Item | Why |
|---|---|
| A project with patient-level data, in a browser | The entry that names the data and asks the lead was built and read by the tool's own test; no such form was signed in a browser |
| The starting texts read by the lead | They are the lead's sentences reworked; the lead has not read the result |
| A real project | As for draft 0.22 |
| The dashboard's new view reviewed as `review-dashboard.md` asks | It was looked at for layout only |

## Changes in draft 0.24

The lead, 16 December 2026, on the questions draft 0.23 left. This is the draft the lead's projects are to move to.

| The lead's answer | Change | Where |
|---|---|---|
| The confirmation is not to speak of licensed material; published papers are named apart | The text on data now reads "I confirm that no patient-level or confidential material was used in this project, so none was given to the AI assistant", given only where the question says no patient-level data is used. It then names the sources the assistant read (those of the parameter table, listed when they are few, counted when many, and any the question records as having terms of use). It never says that nothing licensed was read: a published paper is licensed material | `tools/ai_use_report.py` (`form_entries`); `7-report.md`, "Gate 5" |
| Gate 4 is to ask who reviewed the comparison | A new entry in the Gate 4 form, "Who reviewed the model's results, and for what?": the clinical team for face validity; statisticians for the comparison with the existing model; a health economist or modeller outside the project; nobody other than the lead; or the lead's own words. Nothing is chosen for the lead. The Gate 5 text on checks by people carries what was ticked, and the report and the dashboard's view show it | `templates/forms/gate4-validation.json`; `templates/validation-report.md` (row "Review of the results by people"); `5-verify.md`, "Gate 4"; `tools/ai_use_report.py` |
| The agreement with the AI provider is to be asked once at set-up and filled in at Gate 5 | The set-up form asks under what agreement the assistant software is used (the institution's, named; a personal or free account; not known yet), with nothing chosen. The Gate 5 text on data ends with it. A project set up earlier records it once in the lead's words: `python tools/ai_use_report.py agreement "..."` | `tools/setup_form.py`; `0-start.md`; `tools/ai_use_report.py`; `upgrade.md` |
| For a new model, the text on checks is to say that the results were reviewed by the clinical team for face validity | It says so in the lead's words where a record supports it: what the lead ticked at Gate 4 or, in a project past Gate 4 without that entry, the validation report's step on face validity where it records a review. Where neither does, the sentence is left out and the help line tells the lead to add it if it was done. This is narrower than what the lead first asked for (the sentence in every new model's text); asked, the lead confirmed it the same day: "tied to a record" | `tools/ai_use_report.py` |
| The other wording as proposed | Unchanged | |
| A line on the website | One sentence added to "A record of everything" on the website's page: each released project carries a report on how AI was used, built from its records and set against ELEVATE-GenAI and NICE's draft framework | `Website/index.html` (not part of the kit) |
| Feedback to NICE | Held, at the lead's word | |

### What the strict ratings mean in practice

Asked by the lead. In the two test projects' reports, of ELEVATE-GenAI's 22 questions 2 read "clearly reported"
(how facts were verified; whether discrepancies are documented), 4 "not applicable" with the reason, 11 or 12
"ambiguous" and 4 or 5 "not reported" (no test of how steady the AI is, twice; no assessment of bias; no completed
expert evaluation; and, for a new model, no benchmark). None of NICE's ten principles reads "clearly reported". Of
NICE's 20 checklist items, 15 read "in part", 1 "no", 1 "not applicable" and 3 are left to the person submitting.
A real project will read much the same: most rows cannot rise above "ambiguous" whatever the project does, because
part of each answer lies with the AI provider or needs a test of the AI that nobody makes yet. Nothing in the
ratings stops a release; the full check tests that the report is there and whole, not what it rates.

### Tested in draft 0.24 (run on 16 December 2026)

- `python tools/check_kit.py`: no problems. New cases in the report tool's self-test (45 in all) and the set-up
  form's.
- In a browser, on a made-up project: the Gate 4 entry (the form could not be signed until an option was ticked;
  the row was written), the agreement recorded by its command, the Gate 5 form with the new texts shown whole in
  their boxes on a desktop and a phone, signed as they stood; the report then said of each that the lead signed
  the proposed wording.
- The other made-up project built again and passed its full check.

### Not tested in draft 0.24

| Item | Why |
|---|---|
| The set-up form's new entry, in a browser by a person | Its self-test answers it by program |
| A project with patient-level data, in a browser | As for draft 0.23 |
| A real project | The lead's projects are to move to this draft next |
| The website's page with its new sentence, by eye | One sentence in an existing card; not looked at |

## Changes in draft 0.25

What two projects reported about the kit, brought in at the lead's word (16 December 2026): the Global Childhood
Cancer project's rows 63 to 79 of its `reports/kit-feedback.md` (development log T-68 and five rows never logged;
row 65 was already corrected in draft 0.21) and the hemophilia B project's audit of draft 0.19 (K19-01 to K19-41;
K19-31 to K19-37 were taken in draft 0.21). Two of the points carry the lead's own words: that form entries had
become hard to understand (K19-40), and that the times beside each option were what he wanted everywhere (K19-41).

### What the lead asked for in his own words

| Point | Change | Where |
|---|---|---|
| K19-40 (high). "Very unclear and hard to understand as written"; "the feedback has gotten less comprehensible through various versions" | An entry that asks the lead to decide about the model is written in **three plain parts**: what happens (to patients or to results, with a number from a run), what is asked, and what does not change. The form page shows the three under the entry's title and puts the technical text under them, closed, as "The technical detail". No name from the code may stand in the plain parts: the form does not open while one does, and names elsewhere in what the lead reads are noted when the form is opened. The findings register has a column `plain` (and `unchanged`); `tools/decide.py findings form` writes the entry's title from it, keeps the register's own sentence as the technical detail, and refuses a finding that has no plain wording. The Gate 4 starter's entry for a finding left to the lead has the three parts as marks to fill. The rule is in `AGENTS.md` | `tools/form.py` (`"plain"`), `tools/decide.py`, `tools/kit_common.py` (`code_words`), `templates/findings-register-columns.md`, `templates/findings-register.csv`, `templates/forms/gate4-validation.json`, `AGENTS.md` ("How to write to the lead"), `playbooks/route-legacy.md`, `playbooks/5-verify.md` |
| K19-41. "I like that you added the times as well as the explanation" | An option that needs a rerun says, under the option, which analyses are run again, how long that takes on this computer and on the cluster, and (where the form's writer gives it) what it changes: the option's `"rerun"`. For a finding the register's columns `rerun`, `rerun_here`, `rerun_cluster` fill it beside "Correct it", and what the correction changes is said in the entry's plain parts; left empty, the form says that the cost has not been worked out. Opening a form notes an option that speaks of a rerun and gives no time | `tools/form.py`, `tools/decide.py`, the same pages |

### High

| Point | Change | Where |
|---|---|---|
| GCC 69. The session ended with "302 Found" whenever a picture of a page was opened | A check of printed pages that opens no picture: at every printing `tools/print_pages.py` reads the words of each page back from the PDF and writes them to `NAME-pages/pages.txt` with what it found (a heading that did not reach the PDF or that ends a page, markup left in the words, a short table split over two pages, a page nearly empty), and ends with an error while one stands. `--read` does the same for a PDF printed before. It reads the PDF itself, with no new package. A rule in `AGENTS.md` ("Looking at a picture can end the session") says to record the work before the first picture, not to try again once it has happened, which check to use instead for a printed page, a dashboard and a structure picture, and to say that the pages were not looked at | `tools/print_pages.py`, `AGENTS.md`, `playbooks/7-report.md`, `playbooks/5-verify.md`, `playbooks/review-dashboard.md`, `skills/model-dashboard/SKILL.md` |
| GCC 70, K19-22. OneDrive emptied four files and kept a second activity log | Every check (fast or full) and every save compares each file with the last saved version: a file that held something and is now empty fails, as does an activity log shorter than the one saved; a file under a quarter of its saved size is a note. The search for copies left by a synchronised folder now covers `log/` and `reports/` and knows "activity 2.jsonl", "activity.jsonl 2.jsonl" and "x.csv.fetch"; the save refuses on one too. The activity log reads each entry back after writing it | `tools/kit_common.py` (`emptied_files`, `conflict_copies`, `log_event`), `tools/check.py`, `tools/save.py`, `AGENTS.md` |
| K19-01. The line under a saved chart split "Version" from its number | "Version vN" is kept together whatever the caution's length; the dashboard check tests it at many lengths and is shown to fail when the fix is taken out | `templates/dashboard-template.html`, `templates/dashboard-check.py` |
| K19-09. Old pictures of the structure could not be read and nothing looked at them | `tools/draw_structure.py` reports each picture's size and warns of one too wide to read; each picture records which table and which tool it was drawn from; the full check notes a picture drawn by an earlier tool or older than its table; `upgrade.md` says to draw them again | `tools/draw_structure.py`, `tools/kit_common.py` (`structure_picture_notes`), `tools/check.py`, `playbooks/upgrade.md` |
| K19-14. A project's own copies of the starters fall behind unseen | A new tool, `tools/starters.py`: at a move, `changed OLD` lists every starter that differs between the two drafts, the project's file made from it, and writes each change to be read; with no argument it shows where each copy stands and names the tests of the starter's dashboard check that the project's check lacks. The full check prints a note until it lacks none | `tools/starters.py`, `tools/kit_common.py` (`starter_notes`), `tools/check.py`, `playbooks/upgrade.md` |

### Forms

| Point | Change | Where |
|---|---|---|
| K19-39 | `python tools/form.py answer ID --words "..."` writes a form's answers from the lead's words in the chat (`--recommended`, `--set`, `--note`, `--reply`), marks them as given in the chat and logs them. It never signs a gate | `tools/form.py`, `AGENTS.md` |
| GCC 63 | An answer the software made for a lead who was not there is not the lead's answer: recorded as unanswered; only what is off by default and changes no record may then be built | `AGENTS.md` ("Who decides what"), `tools/form.py` |
| K19-04 | An entry added after the lead saved a draft stands at its recommendation in `status` and the count of what is left, as it does on the page, and is marked "New since you last saved" | `tools/form.py` |
| K19-05 | After "Send to the assistant first, unsigned" the page's heading is "Not signed"; after a signature it names the version | `tools/form.py` |
| K19-06 | A reply that belongs in the answer: an option may hold `{reply}`, where the lead's reply to the question below is written in; it is then part of the answer, not a note to the assistant | `tools/form.py` |
| K19-07 | A picture (.svg, .png and the like) may be one of a form's documents | `tools/form.py` |
| K19-29, first half | `python tools/form.py withdraw ID KEY` takes a proposal back | `tools/form.py` |
| K19-11 | Gate 2 starter: on an update the old model's own rule for time within a cycle is the first option | `templates/forms/gate2-structure.json`, `playbooks/route-legacy.md` |
| K19-28 | Gate 1 starter: each reference case says what kind of setting it was written for; where the lead's choice is written for another, the assistant asks once before signing | `templates/forms/gate1-question.json`, `playbooks/1-question.md` |
| GCC 76 | Register column `measured_on`: the form says when a finding's effect was measured on a run since replaced | `tools/decide.py`, `templates/findings-register-columns.md` |
| GCC 77 | A fifth choice for a finding already corrected by an earlier decision (recommendation `already`) | `tools/decide.py` |
| Found in this draft's own trial | The findings form's own words were read by another AI as the lead would: "named option" is now "so that it can be switched on or off"; "limit" and "limitation" are one word; the introduction says in a sentence why findings about reporting come first; the names of runs are in the technical detail, not in the plain parts. A form's introduction no longer explains marks ("Your choice", "Question") that the form does not have. The numbers in an entry's plain parts are listed when the form is opened, like those of its help | `tools/decide.py`, `tools/form.py` |

### Checks, the log and the save

| Point | Change | Where |
|---|---|---|
| K19-03 | A full check started through `tools/awake.py` no longer reports itself as another run | `tools/kit_common.py` (`other_runs`) |
| K19-12 | One test of "is this page signed" (`kit_common.is_signed`), used by every tool; the unsigned line is the same in every template. The older form "Approved by:   Date:" was read as signed | `tools/kit_common.py`, `tools/ai_use_report.py`, `templates/structure.md`, `templates/parameters.md` |
| K19-30 | A released analysis counts as "not done" only where a part of the Not done row names it, not where a word of it appears | `tools/kit_common.py` (`release_problems`) |
| K19-26 | Numbers in sentences: a whole number below 1,000 must be on the page itself or written with `said()`; standing in a source file is not enough. The starter's run label now records its numbers | `templates/dashboard-check.py`, `templates/dashboard-build.py`, `design/dashboard.md` |
| K19-27 | The save names a run that adds more than 200 files to a version, and says to write one table | `tools/results.py`, `playbooks/6-analyse.md` |
| K19-21 | The project's home page links each picture of the structure | `tools/home.py` |
| K19-08 | A slide whose diagram is drawn with shapes is said to be read as its words only, with what to ask the lead for | `tools/read_shared.py` |
| GCC 71 | `tools/transcript.py keep` requires `--by` | `tools/transcript.py`, `tools/setup_form.py`, three pages |
| GCC 79 | A prompt logged just before the session's start entry counts for that session; otherwise the refusal names the cause | `tools/kit_common.py` (`log_ready_for_save`) |
| GCC 75 | One table of expected counts, `inputs/expected-counts.csv`, read with `kit_common.expected()` | `tools/kit_common.py`, `playbooks/5-verify.md` |

### Rules and pages

| Point | Change | Where |
|---|---|---|
| GCC 64 | Readings of an unstated step that bracket a published result are reported as a finding; a setting in between only by a rule written first | `AGENTS.md`, `playbooks/route-legacy.md` |
| GCC 66 | What a `table` row quotes | `templates/parameters-columns.md`, `playbooks/upgrade.md` |
| GCC 67, 68, 73 | At a move: run the full check after placing files; the model's name is one cell; when the draft named is not the kit folder's, list the drafts that can be had and ask | `playbooks/upgrade.md` |
| GCC 72 | `work/` is scratch and is not saved; a script behind a reported number goes in `reports/scripts/` | `AGENTS.md`, `templates/gitignore`, `playbooks/upgrade.md` |
| GCC 74 | Write each test as what is sound; plant a value that is not a number; read a project's own checks for it at a move | `playbooks/5-verify.md`, `playbooks/upgrade.md` |
| GCC 78 | Checksums on the cluster before copying back; resume with `rsync --partial` | `playbooks/6-analyse.md`, `playbooks/cluster-st-jude.md` |
| K19-10 | A section "From audit to update" | `playbooks/route-legacy.md` |
| K19-13 | The tolerance of a browser copy's parity test | `design/dashboard.md` |
| K19-15 | Said plainly: a live view is the project's own to write, with what the starters give it to hang on | `design/dashboard.md` |
| K19-16 | A browser copy compiled from another language | `playbooks/4-build.md`, `design/dashboard.md` |
| K19-17 | What is drawn, which patients, and what to report from 20 draws | `design/dashboard.md` |
| K19-18 | The reviewer's brief has a section for pages that calculate | `playbooks/review-dashboard.md` |
| K19-19 | Where a check added after Gate 4 is reported, and what makes Gate 4 due again | `playbooks/5-verify.md` |
| K19-20 | A table too fine to draw: the code's table kept, a reader's table drawn, events named on moves | `playbooks/2-structure.md`, `tools/draw_structure.py` (the warning) |
| K19-24 | A correction to what is counted, shown by a test to change no result, may be made and reported | `playbooks/upgrade.md` |
| K19-25 | What the footer's state may leave out | `design/dashboard.md` |
| K19-38 | The order of work for a value that will come from a calibration | `playbooks/3-evidence.md` |

### Not changed in draft 0.25, and why

| Point | Why |
|---|---|
| K19-23. The background upload is refused by macOS when reading OneDrive | The upload job is the lead's own set-up and was not to be touched in this work. The fault stands: until Full Disk Access is given to the job's shell, dashboards are not uploaded from a OneDrive folder. For the lead to decide |
| K19-29, second half. A change of wording only, signed without putting later gates under review | It would let a signature change with no review of what follows it. For the lead to decide |
| K19-20, the column `event` drawn on the arrows | The pictures carry no text on arrows, by an earlier decision, so that they can be read; events are listed under the picture. The convention is written; the drawing is unchanged. For the lead to decide |
| K19-25, a shorter footer on a narrow screen | Every part of the footer is required by the rules as they stand; which part to drop on a phone is the lead's to say |
| K19-08, a picture of each slide | Needs a program this computer does not have (LibreOffice), so it could not be tested; the tool now says what it did not see |
| K19-15, a live view in the starter | A live view is a second engine and differs from model to model; the page now says what the starters give and what the project writes |
| K19-38, a row kind "to be calibrated" in the tool | The order of work is written with the tools as they are; a new status would touch five tools |
| K19-02, GCC 65 | Already corrected in draft 0.21 |

### Tested in draft 0.25 (run on 16 December 2026)

- `python tools/check_kit.py`: no problems. A new tool, `tools/starters.py`, with its self-test; new cases in the
  self-tests of the form tool (137 in all, the new ones in a browser too), the decisions tool, `kit_common` (86), the
  log, the results tool, the home page, the drawing tool, `read_shared`, `print_pages` and the dashboard check
  (one more planted fault, and a small count typed into a sentence).
- The reading of a PDF's words was tried on three printed documents (the tool's own test document, a validation
  report of 10 pages and a report on how AI was used of 16 pages): every page's words came back in order, and the
  tables that run over several pages were noted with their pages.
- A made-up project on an older draft was moved to this one as `playbooks/upgrade.md` now says: its old `templates/`
  kept, `python tools/starters.py changed` (15 starters listed, the register's six missing columns named),
  `python tools/starters.py` (7 tests its dashboard check lacks, named), the full check (it passed, with the notes
  on the dashboard check and on two pictures of the structure drawn by an early tool), the pictures drawn again
  (the notes went; each picture's size reported).
- On that project: a file in `reports/` emptied by hand failed the fast check and stopped the save, with the
  command that puts it back; a second activity log and a copy beside a report stopped the save.
- On that project: two findings put to the lead. `decide.py` refused them until the register said them in plain
  words; the first form it then wrote was refused by the form tool, because the register's technical `effect` had
  been carried into a plain part (corrected in this draft: the effect is now under the entry). The form was
  measured in a browser at 1280 and 390 px (three parts in each entry, the technical detail closed, nothing wider
  than its card), read as pictures by another AI as the lead would (its points on wording are in the table above),
  answered from "the lead's words in the chat" with `form.py answer`, and applied to the register.
- On that project: an entry in three plain parts added to a signed Gate 4 form was shown as new and was signed
  again in a browser at 390 px (version 5; Gate 5 marked for review).

### Not tested in draft 0.25

| Item | Why |
|---|---|
| Any real project on this draft | The lead's projects move to it next; each move is the test of `playbooks/upgrade.md` as it now reads |
| The new rules and pages, by an assistant that has not seen this work | No independent end-to-end run was made on this draft (the last was on draft 0.17) |
| "Looking at a picture can end the session" | The fault could not be reproduced on purpose; the rule and the check of pages by their words rest on the two projects' reports. The check itself was run on three documents |
| A file emptied by OneDrive itself | Emptied by hand in a scratch folder outside OneDrive; the comparison with the saved version is the same |
| The check of pages by their words on a PDF made on another computer or by another browser | Chrome on this Mac only. Where the words cannot be read back the tool says so and checks nothing |
| `tools/starters.py changed` on a project that had changed a tool as well as a starter | The made-up project had not |
| The Gate 1, Gate 2 and Gate 4 starters' new marks, filled in and put to a person | They load, and the form tool refuses a form with a mark left; no form was written from them in this draft |
| A full check started through `tools/awake.py` | The fix (a run does not count its own starter) has a self-test; no long check was started through the wrapper |
| A browser copy compiled to WebAssembly, a live view's uncertainty, a calibration row | Pages only; no project in this work has them |
| The findings form and the Gate 4 entry by the lead | Read by another AI as the lead would, not by the lead |

## Changes in draft 0.26

The lead, 16 December 2026, after the LMIC hemophilia project's 26 questions for the author of its TreeAge files had gone to her
and he found them "hard to understand and laden with jargon and annotations": "we should add to the SHEENA kit that we need to
have plain language questions at all times and to all parties. Just like i said to the forms. Also we should add to the SHEENA
kit that we make editable pdf's if we need to send questions to a colleague to fill in." The project had by then rewritten the
questions in plain words and made a fillable PDF with two scripts of its own; this draft takes the rule and the tool into the kit.

| The lead's words | Change | Where |
|---|---|---|
| "plain language questions at all times and to all parties. Just like i said to the forms" | A rule: a question put to anyone (the lead, a colleague, the author of the model rebuilt, a reviewer, a co-author) is written to the standard of a form entry: in the reader's words, what the model or the files do (a number read from a file) and what is asked, one thing to a question; no finding number, name from the code, file name, line number or bracketed note; those go in a technical version kept for the record. The page says how to write the technical version first, then the plain one from a starter with a script that reads every number, how to keep the numbering when a set already sent is rewritten, and when a fresh session on another model reads the questions before they go | `AGENTS.md` (a rule after "An option that needs a rerun says what it costs"); `playbooks/questions-to-others.md` (new); `templates/questions-plain.md` (new starter); `playbooks/7-report.md`, "A summary for the author of the original model" |
| (the same) | `python tools/fillable_pdf.py check QUESTIONS.md` refuses a questions page that has a name from the code, a file name, backticks, a line number, a function, an annotation such as "(Finding 12)", a gap in the numbering or a character the PDF's font cannot draw. It uses the same test as the forms' plain parts (`kit_common.code_words`) | `tools/fillable_pdf.py` |
| "editable pdf's if we need to send questions to a colleague to fill in" | The same tool makes the PDF (`make`): the introduction, a box for the colleague's name and the date, a box under each question (a long question gets a bigger one), a hidden form id; and reads it when it returns (`read`): the returned PDF is kept unchanged in `reports/answers-from-others/`, the answers are written as a table and a page, the blank questions are named, a PDF of another form is refused. The answers are not written into any record by the tool: each goes to the lead in a form | `tools/fillable_pdf.py`; `playbooks/questions-to-others.md`; `templates/requirements.txt` (reportlab, pypdf); `tools/check_kit.py` (its self-test, skipped with a message without the two packages) |
| Projects already started | What a project does at the move: add the two packages; keep sent questions as they are unless the lead asks; follow the page for the next set | `playbooks/upgrade.md` |

### Not changed in draft 0.26, and why

| Item | Why |
|---|---|
| A tool that writes the plain version from the technical one | Plain wording is a judgement and its numbers come from each project's own files: the page says how to build it with a script, the check refuses what is not plain, and the wording stays the assistant's to write and the lead's to read |
| Sending the PDF, or reading a returned one from an email | Nothing is sent by the assistant; the lead sends it and gives the returned file. The page says what to do with an answer given by email |
| Moving the LMIC hemophilia project to this draft | That is the lead's decision (`playbooks/upgrade.md`); the project keeps its own scripts that made its questions and its PDF |

### Tested in draft 0.26 (run on 16 December 2026)

- `python tools/check_kit.py`: no problems; 33 self-tests pass, the new one included. Two earlier runs, made while another project's full check held the computer (load 60 to 80), each failed one self-test that looks at the computer's state, a different one each time (a timing case of `tools/form.py`; `tools/awake.py`, which looks for other projects' runs); each passed on its own or when the computer was quiet. Neither is a case this draft touches.
- `python tools/fillable_pdf.py --self-test`: 14 cases. A plain page passes; a name with an underscore, a file name, backticks, "(Finding 12)", a gap in the numbering and a character the font cannot draw are each refused; a PDF is made with a box for each question, a name, a date and a form id; a copy is filled (line breaks and accents) and read back; the returned PDF is copied unchanged; a second reading the same day does not overwrite the first; a PDF of another form and a PDF with no form fields are refused; a PDF is not made from a page with code words.
- On the LMIC hemophilia project's real set of 26 questions: the plain page passes `check`; the same questions in their technical wording are refused (nine names from the code and six "(Finding N)" notes named); `make` writes a PDF of 10 pages with 29 fields; every box is on the page of its question, inside the margins, with no text under it (measured with another PDF library, no picture opened); `read` of the empty PDF reports 0 of 26.

### Not tested in draft 0.26

| Item | Why |
|---|---|
| The PDF opened and typed in by a person in Preview, Acrobat or a browser | No picture or window could be opened here; only the fields, their places and the reading back were tested |
| A returned PDF from a colleague | None has come back yet |
| The page and the starter read by the lead | The lead has not reviewed them |
| A project moved to this draft | None has been |

## Changes in draft 0.27

The lead, 17 December 2026: "lets check if there are other findings from the various models from overnight that are
needed to update ... 1) make sure plain language and clarity is required for all forms and materials shared back to end
users. Including things like editable .pdf's when we are sending questions to partners. 2) lets check the whole kit. It
feels like it runs slow at times ... 3) lets see if we can optimize when we are doing full checks ... Can we create rules
and gates that are more logical and aligned with software development but not onerus to the end user ... 4) lets do an
inteventory of when we use a second model to "cross check" the work of a primary model ... 5) Lets put together a
diagram that shows at what stages we do full checks, second AI cross checks and interaction with the end user."

### The lead's five requests

| Request | Change | Where |
|---|---|---|
| 1. Plain language in everything shared with people, including editable PDFs | One rule for everything a person reads (the chat, forms, reports, summaries, letters, questions, PDFs, the dashboard, the methods): the reader's words, abbreviations given in full the first time, short sentences; names from the code only in a table, a section headed "Technical detail" or "Appendix", or after "(in the files: ...)"; anyone asked to fill something in gets an editable PDF. A new tool, `tools/plain.py`, refuses names from the code in the running text of a page and notes abbreviations never written out and sentences over 40 words; `tools/print_pages.py` runs it on every page it prints, and `tools/fillable_pdf.py check` adds its notes. The starters of the pages people read (validation report, release, decision problem, methods, description of a legacy model, folder review) were rewritten so that they pass it: instructions to the assistant moved into hidden notes, file names into tables or "(in the files: ...)" | `AGENTS.md` ("How to write to people"), `tools/plain.py`, `tools/kit_common.py` (`plain_notes`, `prose_of`), `tools/print_pages.py`, `tools/fillable_pdf.py`, six starters |
| 2. The kit runs slow | Measured first, on a quiet computer: the kit's own check took 298 seconds, 186 of them the dashboard check's self-test, 41 `tools/awake.py`'s. A normal dashboard check took 21 seconds, 14.6 of them one step that waited a fixed 0.7 s at every view and width. Now: that step waits until the page has stopped changing (at most 0.7 s); the dashboard check uses one browser for its tests instead of starting two; `awake.py`'s self-test no longer waits out a 36-second limit on a process it had not collected; the kit's check runs the long self-test beside the others. A dashboard check takes 9 seconds; the kit's check 108 to 121 seconds; no test was removed or weakened | `tools/check_dashboard_layout.py`, `templates/dashboard-check.py`, `tools/awake.py`, `tools/check_kit.py` |
| 3. Full checks only where they are needed, as in software | A table, "Which check, when": the fast checks while editing; `--changed` before a save (it runs what an edit can affect); the fast checks for Gates 1 to 3, which sign words; `--full` before Gate 4 and Gate 5, where a signature rests on results; `--changed` for runs that will be reported. A move to a newer draft no longer runs the kit's whole check and `--full`: `python tools/check_kit.py --quick` tests this computer's Python and browser and only the tools the project changed (the kit's tools were tested at release: `tools/kit-manifest.json`), and `--changed` now follows the kit's tools each check imports, so only the checks that use a changed tool run again. `--changed` says why each check runs. Messages that said "run --full" now say `--changed` where that is what is needed | `playbooks/5-verify.md` ("Which check, when"), `AGENTS.md` (step 4), `tools/check.py`, `tools/kit_common.py` (`tool_hashes`, `tools_used`, `checks_to_run`), `tools/check_kit.py`, `tools/save.py`, `tools/publish.py`, `playbooks/upgrade.md` |
| 4. Inventory of second-AI cross-checks | Four practices with different rules were found: the model before Gate 4 ("a different model where possible"), the dashboard (the lead's pairing, named), "a page the lead signs or decides on" (any page, before any decision), and questions to others (when answers could change results). Now one rule and one table: the model before Gate 4; the dashboard before the lead judges it and before Gate 5 if it changed; what goes to people outside and could change a result or be quoted, before it is sent; a page that could lean, when the lead asks. The same for each: a fresh session on a different model (the lead's pairing for all), a scratch copy, claims checked before acting, every finding dealt with, the record in `reports/review/` and the log; the lead may decide a review is not made, said in the gate's form | `playbooks/review.md` ("When a second AI reviews, and how"), `AGENTS.md`, `playbooks/5-verify.md`, `playbooks/questions-to-others.md` |
| 5. A diagram of the process | One picture: the stages from set-up to release and a move to a newer draft; for each, what the lead is asked or signs, which check runs, and where a second AI reviews; drawn from one table, with the same table in words beside it | `design/process.md`, `design/process-map.svg`; linked from `AGENTS.md` and `README.md` |

### What three projects reported overnight

| Point | Change | Where |
|---|---|---|
| GCC 80 | The parameter board reads several tables as one where the project lists them in `inputs/tables.json` (never by name alone: an alternative structure must not be merged) and writes each row back to its own table | `tools/parameter_board.py`, `templates/dashboard-check.py` (`structure_check`) |
| GCC 81 | Values with the status `legacy` or `calibrated` have a state of their own on the board, not "To confirm" | `tools/parameter_board.py` |
| GCC 82 | A structure page other than the default gets pictures named after it; `--picture-prefix` | `tools/draw_structure.py` |
| GCC 83, LMIC 81, 85 (high) | A copy of the activity log left by a synchronised folder is compared with the log: the entries only the copy holds are named, and `python tools/log.py recover COPY` writes them back as new entries, the lost entry word for word, with the chain kept. The save looks for such a copy right after it commits | `tools/kit_common.py` (`log_only_in_copy`), `tools/log.py`, `tools/save.py` |
| GCC 85 (high) | The forms' page decodes what it is sent ("late mortality" arrived as late%20mortality and opened an empty form); the board refuses a form with nothing in it, reuses an open form of a type, and keeps a table's line endings | `tools/form.py`, `tools/parameter_board.py` |
| GCC 86 | Reading values from a paper's figures: three traps, and recovering an unstated prior weight | `playbooks/3-evidence.md` |
| LMIC 61 | `kit_common.can_record_run(run, kind)` refuses a misspelt kind or a name used before, before the run | `tools/kit_common.py`, `playbooks/4-build.md` |
| LMIC 62 | A check may name files in a folder it does not use (`"except"`), taken from the LMIC project's own copy with its tests | `tools/kit_common.py`, `tools/check.py`, `playbooks/5-verify.md` |
| LMIC 63 | Signing a gate while an answer says the work is to be done first asks once, and the record keeps it; such options are marked in the starters | `tools/form.py`, `templates/forms/gate3-evidence.json`, `gate4-validation.json`, `gate5-release.json` |
| LMIC 64 to 66, 68 | `upgrade.md`: the order of the work in step 4; a check with no self-test shown at the level of the expression; the size of the run and a planted fault for a correction to the engine's count; versions saved before the move without the scripts in `work/` | `playbooks/upgrade.md` |
| LMIC 67 | Where "Looking at a picture can end the session" and "look at every picture" meet, the first comes first | `AGENTS.md` |
| LMIC 70 | `starters.py` says to leave a page the lead has signed until its gate is next signed | `tools/starters.py` |
| LMIC 71 to 73 | The board's view of the structure: a value for "every state" shows under every state; on a phone the picture is not pinned (the list now has 724 px at 390 x 844, against 264); one sentence names the options switched on in the runs shown (`STRUCTURE_OPTIONS_ON` in the dashboard's builder) | `tools/parameter_board.py`, `templates/dashboard-build.py`, `templates/dashboard-template.html` |
| LMIC 74 | The report on how AI was used names a review on record in `reports/review/` where Gate 4 was signed before the form asked about one | `tools/ai_use_report.py` |
| LMIC 75, K19-45 | The earlier version kept when a form is signed again is no longer taken for a form of its own (the note that could never be cleared) | `tools/kit_common.py` (`form_marks`) |
| LMIC 76 | A finding closed by the lead no longer stops the dashboard's build: it is left out with a note | `templates/dashboard-build.py` |
| LMIC 77, 78 | The workbook keeps "nan" and "inf" as text; the methods text says "3 of the parameters are placeholders", not "3 of the sources" | `templates/build_workbook.py`, `templates/build_methods.py` |
| LMIC 79 | The report on how AI was used says a PDF was made when it was (it judged by the printing tool's exit code, which a note about the pages now sets) | `tools/ai_use_report.py` |
| LMIC 80 | One test of "still to be confirmed" in `decisions.md`: a row confirmed later carries "Confirmed by the lead (DATE)"; the full check notes the rows still waiting | `tools/kit_common.py` (`unconfirmed_decisions`), `tools/check.py`, `AGENTS.md` |
| LMIC 84 | A self-test that fails while the computer is busy is run once more alone, and the output says so | `tools/check_kit.py` |
| K19-42, K19-44 | The cluster package installs a browser for the check job where the project uses one; a job's refusal names the missing file and the command that makes it; `python tools/cluster.py rehearse RUN` tests a package on this computer before it is copied; what a job requires is listed | `tools/cluster.py`, `playbooks/cluster-st-jude.md`, `playbooks/upgrade.md` |
| K19-43 | Whether a table is wider than its box is decided again when the box changes size | `templates/dashboard-template.html` |
| K19-46 | A form may name the builder of its page (`"builder"`): signing builds the page twice and says so if the two differ or the signature is lost | `tools/form.py` |

### What a tool now requires

| Tool | What changed for a project's own scripts |
|---|---|
| `tools/cluster.py` | `check.sh` installs playwright's browser into the run's folder when the project uses playwright, and `jobs.sh` uses the same folder; a job refuses to run in another environment than the one its check passed in; a job command that begins with `python` runs the environment's Python. Run `python tools/cluster.py rehearse RUN` on a project's own package before it is copied |
| `tools/check.py` | A full pass now keeps the fingerprints of the kit's tools; the first `--changed` after a move from an earlier draft runs every check that imports a tool |
| `tools/parameter_board.py` | Several tables are read as one only when `inputs/tables.json` lists them |

### Not changed in draft 0.27, and why

| Item | Why |
|---|---|
| A second reading of the values at Gate 3 by another AI model | Not one of the review points the kit has had. Proposed to the lead; not a rule until the lead decides |
| LMIC 81, 85: the cause of the split activity log (OneDrive syncing while the save writes) | Not removed: the entry is now named at once and can be written back. A lock that waits for OneDrive was not tried |
| LMIC 69: a zip whose name and draft date differ | A file of the past, kept as it is |
| K19-34: a tool that writes a dated note on many decisions at once | Left as in draft 0.21; the dated note now has a fixed form ("Confirmed by the lead (DATE)") |
| The kit's own pages for the assistant | They name files and commands by design; `tools/plain.py` is for what people read |

### Tested in draft 0.27 (run on 17 December 2026)

- `python tools/check_kit.py`: no problems, in 108 to 121 seconds (298 before, measured the same way, test by
  test). New cases in the self-tests of `kit_common` (91), the form tool (all passed, with the not-done question, the
  decoding of a name with a space and the page built twice), `check.py` (the exceptions, and a move that runs only the
  checks using a changed tool), `log.py` (recover), `starters.py`, `ai_use_report.py`, `awake.py`, `plain.py`,
  `parameter_board.py` (56 cases) and `cluster.py` (34). `--quick` with nothing changed: 2 seconds; after an edit to
  one tool, that tool's test and the two that name it.
- The dashboard check's self-test: 92 seconds (186 before); a normal check of its page 9 seconds (21).
- A made-up project moved from an earlier draft to this one by `upgrade.md` as it now reads: `check_kit.py --quick`
  in 6 seconds; `check.py --changed` ran one of the six full checks (the only one that uses a kit tool) and carried
  five, 13 seconds in all; it found a page not rebuilt since a change to the findings, which was then rebuilt.
- `tools/plain.py` on the starters of the pages people read: none has a name from the code in its running text.
- The diagram: measured in a browser (no text outside its box, none overlapping another); looked at by another AI.

### Not tested in draft 0.27

| Item | Why |
|---|---|
| Any real project on this draft | The lead's projects move to it next |
| The cluster changes on the cluster | No connection was made; whether compute nodes can download the browser is marked "check" on the page |
| K19-43 on Linux | No Linux computer here |
| The new forms behaviour (signing over work to do) by the lead in a browser | Tested by the page's own requests, not by a person |
| `tools/plain.py` on a real project's pages | Tried on a made-up project's summary and validation report only |

## Changes in draft 0.28

The lead, 17 December 2026: "we should also add a second AI cross check to the process before we deploy a dashboard and
based on feedback from the LMIC model. Also, on the website, can we add the how Sheena runs? ... Last just make sure the
figures like the sheena project conform to the UI rules that we put in place broadly across all the websites and
projects. If this is not an obvious skill that is evident for agents to reference, please make it so."

### A review before a dashboard goes public

The LMIC hemophilia project put its dashboard on a public website before any second AI had reviewed it; the software
had answered "is the site public?" in the lead's place; the review that followed found a wrong banner, a site switch
that changed the question silently, downloads that lost the placeholder status, a phone layout that pushed the results
off screen and a release statement the signature did not support (`Development log/9-dashboard-best-practices.md`, DB-21).

| Change | Where |
|---|---|
| The first upload of a project's dashboard to a website is refused until two things are on record: the lead's own word that the page may be public, in `publish.json` (`"public_confirmed"`: who, when, in what words; "not available", "default" and the like are refused), and a review of the page by another AI. The lead may decide to go without the review: `--publish-decided` records it in the lead's words in `decisions.md`. Projects that have published before are not affected. Later versions say which review they rest on | `tools/publish.py`, `tools/save.py`, `tools/kit_common.py`, `templates/publish.json` |
| The dashboard's review point: before the lead judges it, **before it first goes on a website**, and again before Gate 5 if a view changed | `playbooks/review.md`, `design/dashboard.md`, `AGENTS.md`, `skills/model-dashboard/SKILL.md`, `playbooks/7-report.md`, `design/process.md` |
| The reviewer's brief has a part "Before the page goes public", from the LMIC review: what the page says about itself against the signed release, the run and settings line on every view, a control that changes the question, downloads that keep the status, the share of the screen the header and footer take, what the file holds | `playbooks/review-dashboard.md` |
| The newest review is found by its version number (v10 after v9, not by the order of the letters) | `tools/kit_common.py` (`dashboard_reviews`) |

The rest of the LMIC project's list of dashboard practices (`9-dashboard-best-practices.md`) is not brought in: by its
own rule it goes to the lead in a form first.

### Figures and pages in the house style

| Change | Where |
|---|---|
| A skill that says what the house style is and where each rule lives: palette, type, the frame of a page and a website (a menu that can be reached on a phone; several pages rather than one long one, on the model of the SJCARES Registry site), figures, and measuring instead of judging by eye. It is linked into the lead's skills folders so that sessions outside SHEENA find it too | `skills/house-style/SKILL.md`, named in `AGENTS.md`, `README.md`, `design/brand.md`, `design/dashboard.md` |
| A check of the look: colours outside the palette, another typeface; in a browser, text on text, text out of its box, text too faint (WCAG contrast) or too small, a page that scrolls sideways, a menu hidden on a phone, a picture that did not load. `--tokens` for a site with its own palette | `tools/check_look.py` |
| The palette names the colours the kit's pictures already needed (dark green, teal, purple and orange tints, a line grey); 51 near-copies of palette colours in seven tools and starters became the palette colour | `design/tokens.css`, `tools/parameter_board.py`, `tools/draw_structure.py`, `tools/home.py`, `tools/form.py`, `tools/print_pages.py`, `tools/fillable_pdf.py`, `templates/dashboard-template.html` |
| Green words on a pale green ("signed", "ok", "audited") were too faint to read (about 3 to 1): dark green | `tools/form.py`, `templates/dashboard-template.html` |
| The process diagram is drawn by a tool of the kit, from one list, in the palette; its self-test fails if the picture and the page's table differ. It now shows the review before a dashboard goes online and the lead's word that it may be public. Looked at twice by a helper session and corrected after each (forms and quick checks were hard to tell apart; the review row's subtitle seemed to contradict its note) | `tools/draw_process.py`, `design/process-map.svg`, `design/process.md` |

### The website (beside the kit, not part of it)

The one long page became five, on the model of the SJCARES Registry site: Home, How it runs (new: the five gates, the
diagram and the three rows), Why trust it, Get started, Video, with one shared style sheet. The menu marks the page the
reader is on and can be reached on a phone (it was hidden below 1,000 px). Old addresses such as `#video` reach the
right page. Three colours outside the palette were replaced. `Website/README.md` says how the pages fit together.

### What a tool now requires

| Tool | What changed for a project |
|---|---|
| `tools/publish.py` | A first upload to a website needs `"public_confirmed"` in `publish.json` and a dashboard review on record (or the lead's recorded decision). A project already on its website is not affected |

### Not changed in draft 0.28, and why

| Item | Why |
|---|---|
| The other LMIC dashboard practices (the header's share of the screen as a check, a compact mode for framed pages, the version shown on the page) | They go to the lead in a form first, by the list's own rule |
| A review is not required again by the tool when a view changes after the first upload | A rebuild that only brings in new numbers needs none, and the tool cannot tell the two apart reliably; the pages ask for it and the output names the review each version rests on |
| `Training/` keeps its own copy of the colours | The video is built from it; it is not drawn again in this draft |

### Tested

The self-tests of every changed tool (publish 12 of 12, kit_common, check_look 7 of 7, draw_process 4 of 4, the board,
the structure drawing, forms, home page, printed pages, PDF 14 of 14, the dashboard layout check) and the kit's own
check. `tools/check_look.py` on every tool and starter (nothing outside the palette), on the diagram, and on the five
website pages at 1440, 1024 and 390 px (the old page failed four of its checks; the new pages pass). The website's links,
the redirects from old addresses and the video chapters, in a local copy laid out as on the website.

### Not tested

A real first upload with the new refusal (tested in a scratch project only). The website on GitHub itself: it goes up at
the next upload. The new colours in a project's rebuilt dashboard and parameter board, beyond the self-tests.

## Changes in draft 0.29

The lead, 18 December 2026: "check for any learnings from the other models that may need to go into the kit", then, on
the list of ten faults and six recommendations: "i agree with all your recommendations. go ahead". The points came from
the Hemophilia B project (K19-47 to K19-52; dashboard practices DB-60 to DB-76 in `Development log/9-dashboard-best-practices.md`,
section K), the Global Childhood Cancer project (points 87 to 99 of its `reports/kit-feedback.md`) and the LMIC project
(the upload kind "combined"). The new Hodgkin lymphoma ARIA project sent none.

### Faults

| Point | Change | Where |
|---|---|---|
| GCC 87 | A Markdown document linked from a form opens as a page, its tables laid out, never as raw text (the lead: "i cannot read this table in the format") | `tools/form.py` (`md_page`) |
| K19-47, GCC 92 | The look check measures text on a gradient against the gradient's colours (white on navy was called "too faint" 27 times); an escaped quotation mark in a page's data is no longer read as a typeface | `tools/check_look.py` |
| K19-51, DB-76 | The look check counts a phone's "View" menu (a select) or a menu button as the menu; the capture tool and the layout check open a view whose tab is hidden from that menu or by its address (the capture had stopped at 390 px after 58 tries) | `tools/check_look.py`, `skills/model-dashboard/capture_dashboard.py`, `tools/check_dashboard_layout.py` |
| K19-48 | The layout check finds a strong line running through an outlined value label even when the line is drawn first (a red reference line through two labels passed); pale grid lines are judged by their colour as drawn, style sheet included | `tools/check_dashboard_layout.py` |
| GCC 97 | With `--full`, the capture cuts views taller than 1,200 px into tiles: a helper given whole captures (13,404 px) ended with an error; given tiles, three helpers finished | `skills/model-dashboard/capture_dashboard.py` |
| GCC 98 | The report on how AI was used counts a review kept under any name in `reports/review/`; a dashboard's review is not taken for the model's | `tools/ai_use_report.py` |
| GCC 99, K19-49 | A save that changes only records leaves the page as it was: nothing new goes online under a new number, and the website keeps the version the page names | `tools/publish.py` |
| GCC 89 | The house-style skill says it is linked by the lead's `AI skills/link-skills.sh`, not by hand; the dashboard skill names the lead's own `data-dashboard` skill and the order in which the two hold | `skills/house-style/SKILL.md`, `skills/model-dashboard/SKILL.md` |
| LMIC | The upload kind `combined` (one page framing several projects' dashboards), added to the upload tools on 17 December after draft 0.28, is kept and now described | `tools/publish/setup.py`, `tools/publish/sync.sh` (unchanged by this draft), `playbooks/7-report.md` |

### The lead's decisions of 18 December

| Decision | Change | Where |
|---|---|---|
| 2. Publishing after the release (K19-49, high: a Gate 4 re-signature went public as "released" while Gate 5 named v66) | Once Gate 5 is signed as a release, only the version it names goes online; a later version needs the lead's decision in their words, recorded in `decisions.md` | `tools/publish.py`, `tools/save.py`, `AGENTS.md`, `playbooks/7-report.md` |
| 3. A helper on another model may look at pictures (GCC 88) | Allowed where opening a picture can end the session, with safeguards: the main session records first and opens none; tiles; notes written after each picture; a failed helper started again; a sample of its claims checked | `AGENTS.md`, `skills/model-dashboard/SKILL.md` |
| 4. The upload refuses a kind it does not know (K19-50: both framed dashboards showed "404") | Asked of the session that looks after the upload tools, which this draft does not edit | `Development log/18-notes-for-the-uploader.md`; `playbooks/7-report.md` says to open each framed address after set-up |
| 5. Two method points (GCC 98b, 99b) | A literature sweep may be run by two smaller models on one brief, merged by identifier, with the overlap reported; a probe outside the engine first reproduces an engine value and lists every reading of the quantities the engine does not define | `AGENTS.md`, `playbooks/3-evidence.md` |
| DB-60, DB-70, DB-75 | Measure, then look by eye at three widths, saying which points were seen; the reviewer gets a frozen copy; a live view's edges are tried against the engine's rules | `skills/model-dashboard/SKILL.md`, `playbooks/review-dashboard.md` |

### The dashboard starter (decisions 1 and 6; K19-52, GCC 90, 91, 93 to 96, DB-61 to DB-74)

What the hemophilia B page proved on 17 December, which the lead called "much better", and what Global Childhood Cancer
found, made general in the three starter files. Their self-test now plants 37 faults, each caught (it planted 12).

| Point | Change |
|---|---|
| GCC 90 (high) | A missing value no longer blanks the page: written as null and drawn as "no value"; infinity stops the build, naming the block; the check fails a data block a browser could not read |
| GCC 95 (high) | A table naming a column its file lacks stops the build and fails the check; so does a chart drawn wholly as "no value" |
| GCC 94, decision 6 | Every number on a card, chart or map is read through `read()`, `rows()` or `value()`, which record the file, row and column; the check reads each again. A block may be excused in `UNTRACED_ALLOWED`, with the reason |
| DB-61 | The state of the work, the DRAFT tag and the caution are read from the signed Gate 5 record, never typed; a page built after the release says which version was released. The release page and the Gate 5 form have a new optional row, "Caution", the lead's words for the footer |
| DB-62, DB-64, DB-65 | A figure may say its run's size (`run=`); a share may be shown as a percentage (`scale=`), compared after scaling, and a table's download is what the screen shows; plain words over file values (`PLAIN`) |
| DB-66 to DB-69 | One colour per strategy, by name (`COLOURS`); a reference line never crosses a value label (its value is in the key, and the line is dark, not red, so it is not taken for a red strategy); the tornado draws only the inputs that move the answer, low and high in two colours, and says how many change nothing; numeric headings right-aligned |
| DB-71, DB-73, DB-74 | An address resets every setting it does not name; a diagram is shown at its drawn size in a box that scrolls; a glossary opened by a tap or the keyboard, and links within a page that move the focus |
| GCC 93, DB-25, DB-40, DB-41, DB-48 | A compact header; tabs in two groups with a line, moved with the arrow keys, Home and End; a "View" menu on a phone (up to 860 px); no settings column on views without settings; the title row hidden when the page is framed; 14 px text; row names kept in sight in a wide table |
| GCC 91 | "Save image" reads only the legend's own keys (a key holding a number broke it) |
| GCC 96 | The note on a wide table is measured again when the table or its box changes size and when the fonts arrive; the check waits up to 2 seconds for a reloaded view (it failed one run in two or three) |
| GCC 99 | A page may name any saved version whose stored page is identical to it |

### What a tool now requires

| Tool | What changed for a project |
|---|---|
| The dashboard starters (`dashboard/build.py`, `dashboard/template.html`, `checks/full/30_dashboard.py`) | Copy the three together (the check's planted faults edit the new template); `tools/starters.py` lists the new tests as missing until then. Read every card and chart number with `read()` or `value()`, or name its block in `UNTRACED_ALLOWED`. A typed `STATE` or `DRAFT` must agree with the signed release. `table()` stops on a column its file lacks. The base value of `bars` and `hbars` is in the key, not beside the line. Add `run=` where a view mixes runs of different sizes. The starter's self-test takes about 4.5 minutes (1.5 before) |
| `tools/publish.py` | After Gate 5 is signed as a release, a later version is published only with `--publish-decided` (the lead's words) |
| `templates/release.md`, the Gate 5 form | A row "Caution". A project's signed release without it keeps the caution its dashboard was built with |

### Not changed in draft 0.29, and why

| Item | Why |
|---|---|
| The upload refusing a kind it does not know (K19-50) | Asked of the session that looks after the upload tools (`Development log/18-notes-for-the-uploader.md`) |
| The lead's own `data-dashboard` skill | His, kept outside the kit; his review of it (`Development log/17-skill-review-from-the-lead.md`) is still blank |
| The Hodgkin lymphoma ARIA project | It sent no points; it is on draft 0.17 and moves up when the lead says |

### Tested

The self-tests of every changed tool: the dashboard starter (37 planted faults caught), publishing (16 of 16), forms,
the look check (8 of 8; the same page that drew three false problems from the 0.28 check now draws none), the layout
check (its new planted line through an outlined label is found; a line beside a label is not), the report on how AI
was used, and the kit's own check. On the hemophilia B dashboard (read only): the capture opened all nine views at
390 px from the "View" menu and cut them into tiles; the layout check opened every view at 1,440 and 390 px; the look
check found nothing with the project's palette. A page built from the new starter passes the look and layout checks at
1,440, 1,024 and 390 px.

### Not tested

A project's dashboard rebuilt from the new starter (only the starter's scratch page was built). The new caution row
signed in a real Gate 5. A publication refused after a real release (tested in a scratch project only).


## Changes in draft 0.30

The lead, 21 December 2026: "for the sheena toolkit, read the findings of the FIT chat regarding checks/updates rules and
how we were overdoing it. Make adjustments". The findings are the Global Childhood Cancer project's page on how the work of
20 December was done (`reports/process-appraisal-2026-12-20.md` in that project), the lead's words of 21:37 and 22:52 on
it ("I do not understand why we need to run full checks every time we submit jobs on the cluster, especially when parts of
the full check have no bearing on the job being submitted") and his six answers of 07:47 on 21 December.

| Change | Where |
|---|---|
| A cluster run waits only for the checks the analysis rests on (`prepare --checks`), not for the whole full check; the check job records each, a job is let through only by those, `gather` names them in the run log, and no browser is installed where no dashboard check gates the run. The tool is the one the project extended; its self-test covers it. Without `--checks` everything is as before | `tools/cluster.py` |
| The rule and its risk, said plainly: what gates, what does not change (the full check on the lead's computer before every save and before Gates 4 and 5, a saved version behind every run, every copy proved), and the fresh-copy test before sending | `playbooks/6-analyse.md` ("Which checks gate a cluster run"), `playbooks/5-verify.md` ("Which check, when"), `AGENTS.md` |
| St. Jude: the connection is opened with `-o ServerAliveInterval=30` (51 minutes against 12); the lid open and mains power for a wait; the mounted group folder reads results without the connection; the email also comes when the check failed | `playbooks/cluster-st-jude.md` |
| Declare what each check reads in `checks/reads.json` when the check is written (the project had none, so `--changed` re-ran all of them: about 7 minutes, 16 times in a day) | `playbooks/5-verify.md` |
| Do not check a table of counts that moves with the records (the tab on how AI was used) against the live records | `playbooks/5-verify.md` |

### Not changed in draft 0.30, and why

| Item | Why |
|---|---|
| Reusing the cluster environment and starting a run's folder from the last run's files | Done by hand in one project and rehearsed once; not yet in `tools/cluster.py`. Written in `6-analyse.md` as practice |
| A tool that derives the list of named checks from `checks/reads.json` and the job's command | Not built; the list is written down by the assistant, confirmed by the lead, and passed to `prepare --checks` |
| The whole full check on the lead's computer before every save | The lead's answers keep it; only the cluster's gate and the re-running of unaffected checks are cut |

### Tested

The kit's own check (`python tools/check_kit.py --quick`), below.


## Changes in draft 0.31

The lead, 22 December 2026: "the FIT chat has found several learnings to apply back to SHEENA. Review what they found and pull over. One other innovation to the forms is that it created an option to provide more information and an example when I was not sure. This was very helpful for complex questions and I would like added in", then "the model dashboard concerns chat made several modifications together with the kit chat regarding how to present pages and also write up methods. Look there for additional inputs", then "lets also update any skills i have for myself". His answers of 12:20 on three choices are below. Sources: `reports/kit-feedback.md` rows 100 to 120 of the Global Childhood Cancer project; its decisions of 20 to 22 December; the dashboard chat's second round (v246), its two reviews and the Methods tab; the fit chat's method write-up and its review (`reports/review/method-review-2026-12-22*.md`). A helper's digest of the dashboard files was read and its claims checked against the files before use.

### Forms

| Change | Where |
|---|---|
| An entry may carry `"explain": {"more", "example"}`: the page shows a closed "More information and an example" (what the question means and why it matters; one worked case with the project's numbers). A choice entry then ends with "Explain this one to me first", which decides nothing: the form cannot be signed or sent while it is the answer, `status` tells the assistant to explain in the chat and ask again, and the panel ends by pointing to that option | `tools/form.py`, `AGENTS.md` |
| A form may name `"supersedes": [ids]`: the home page folds them under "Earlier forms", each with the form that replaced it, and `list` prints them last; nothing is moved or deleted (kit-feedback 113) | `tools/form.py`, `AGENTS.md` |

### Tools

| Change | Where |
|---|---|
| A copy of a log or file named for the computer that wrote it (`activity-MY-LAPTOP.jsonl`) is found: in `log/` whatever the name after the hyphen, elsewhere only this computer's own name (116) | `tools/kit_common.py` |
| A bracket "(in the files, to open it again: ...)" over a line break is accepted in plain text (120) | `tools/kit_common.py` |
| The save no longer reads in full every file of the results that it leaves out: 60 GB at every save in one project; they are listed by name and size (106) | `tools/results.py` |
| `STATUS.md` over 20 KB, or with no "Start here" first, is noted by the check; the status template starts with "Start here" (105) | `tools/kit_common.py`, `tools/check.py`, `templates/STATUS.md` |
| `said_in()` reads a count from the words of a signed report and stops when they are gone; `cited_rows_exist()` checks that a decision list cites real rows; the methods build lists numbers typed into the prose (`STRICT_NUMBERS` makes it stop) | `tools/kit_common.py`, `templates/build_methods.py` |
| The search for existing models skips a folder a cloud service cannot fetch, instead of stopping (found when the kit's own check timed out on a Box folder) | `tools/preflight.py` |

### Dashboard starters and rules

| Change | Where |
|---|---|
| Tab order: results, Methods, Model, Audit, How AI was used. The structure view follows the methods view | `templates/dashboard-build.py`, `design/dashboard.md`, `skills/` |
| An opt-in long text view: a menu setting drawn as a contents list, cards, Previous and Next, "See also" links, a setting placed on the page, one `arrive()` that makes a history step and focuses the heading; the check tests that links name views and settings that exist, that Next walks every section with the open one marked, and that Back returns. 12 more planted faults (50) | `templates/dashboard-template.html`, `dashboard-build.py`, `dashboard-check.py`, `design/dashboard.md` |
| A Back check for the tabs, with its planted fault | `templates/dashboard-check.py` |
| The chart-label rule no longer restyles the structure picture; the structure's groups may start closed; phone buttons are 40 px and the footer fingerprint is left off a phone | `templates/dashboard-template.html` |
| Rules of layout and navigation: control on the page, the Methods one section at a time, structure first with notes for places with no value | `design/dashboard.md`, `skills/house-style`, `skills/model-dashboard` |

### Playbooks

| Change | Where |
|---|---|
| How a methods text is written (one sentence to open each section, plain words, who decided at the grain of the record, counts from data, a section on how it was developed and one on key decisions, a draft note, limits) and three optional sections in the template | `playbooks/7-report.md`, `templates/methods-template.md` |
| A test on made-up figures judges what the analysis reports, says what chance alone would give, writes its rule first, and checks that twin worlds are twins; the order of reporting it | `playbooks/5-verify.md` |
| Review briefs: break the headline; the builder's choices the lead did not make; can a wrong method pass; a variant for the prose of a methods text and a list of decisions; measure navigation; what the check cannot see; changes after the review are listed as not reviewed | `playbooks/review.md`, `playbooks/review-dashboard.md` |
| A script is not edited while its run is in progress; a check's self-test counts the engine's own error as the fault seen; a signature changes a report that a check reads | `AGENTS.md`, `playbooks/5-verify.md` |
| The fresh-copy test before a cluster run, with the home folder replaced; the named checks measured on the cluster (622 seconds against 15 to 19 minutes) | `playbooks/6-analyse.md` |
| A second model belongs in a project of its own, with a fixed copy of what it shares | `playbooks/0-start.md` |

### The lead's answers of 22 December, 12:20

| Question | Answer |
|---|---|
| Two models in one project: a project for each, or a chain of gates for each model in SHEENA | A project for each: advice only, no code (`playbooks/0-start.md`, "One model to a project") |
| One command to rehearse a cluster run on the lead's computer (a `fresh` command in `tools/cluster.py`) | Yes, in the next draft |
| A session number for each chat in the activity log, so that two chats do not file entries under each other's AI model (kit-feedback 103) | Yes, in the next draft |

### Not changed in draft 0.31, and why

| Item | Why |
|---|---|
| The `fresh` command; the session number for each chat | The lead chose them for the next draft |
| The phone first-number test and the hero fold of the project's page | The long text view was ported without them; the design page says the project adds them |
| The list of forms by topic, and a gate form's "which model" | The lead chose advice only for two models |
| Reusing the cluster environment and a run's folder (from 0.30) | Still done by hand |
| `tools/ai_use_report.py` counting signatures and reading every validation report (kit-feedback 111) | The project patches it; a fix of the tool needs its own round |
| A starter for a self-test that plants one fault and counts the engine's own error as seen (118) | Written as a rule in `AGENTS.md` only |
| Where a long list of decisions is checked for fairness | Only a reader with the record can: the review brief says so |

### Tested

`python tools/check_kit.py` (the full self-test, in staging): see the dev log entry for the result. The form self-test (including the page in a browser), the kit's common tools (101 cases), the results tool, the preflight self-test, and the dashboard starter's own check with 50 planted faults.

### Not tested

A project's dashboard rebuilt from the new starter with the long text view (only the starter's scratch page was built, looked at at 1,440 and 390 px by the porting helper). The new form option in a real form the lead signs. No second reader has reviewed the starter's long text view.

## Changes in draft 0.32

The lead, 23 December 2026: "Can we check if there are any updates to the SHEENA kit from work done over the past couple days that need to be incorporated?", then in a form: all seven points then logged (121 to 127) and the two items booked in 0.31, the new check rule for every project, and three extras (show the planned AI models at the start and let them be changed; rules for several people on one project through GitHub; the tool that shares version history between computers). Then, passed on from the project's other chats, points 128 and 129 and (in a form: all seven) 130 to 136, and: "after you are done with your updates, have two subagents, Opus 5.6 and Astra 6.3 do full independent checks of the SHEENA kit".

| Point | Change | Where |
|---|---|---|
| 121. The same checks ran up to five times for one change | While building, only the checks of the piece changed; at a save `--changed`; before a cluster run the fresh copy tries two jobs and runs no checks; every check only before Gates 4 and 5. `check.py --reads` names the checks that declare nothing | `AGENTS.md`, `playbooks/5-verify.md`, `6-analyse.md`, `tools/check.py` |
| 122. A source read correctly was wrong | Before a data source is used, test every unit of it for what cannot be true | `playbooks/3-evidence.md`, `AGENTS.md` |
| 123. More jobs than the scheduler takes in one array | `prepare --array-limit` (4,000 on LSF) splits the run; every list waits for the check; each job keeps its number | `tools/cluster.py`, `playbooks/6-analyse.md`, `cluster-st-jude.md` |
| 124. The whole package copied for every run | `prepare --from PREVIOUS_RUN` sends only new commits and changed files, proved on the cluster; `--with` carries files the version does not hold; a watching loop never tries to log in | same |
| 125. Large results had to arrive before a test could be read | Two patterns: read results where they are; the rule for passing a test is a script written and tried before the results arrive | `playbooks/6-analyse.md` |
| 126. A recommended value disagreed with data in the model | Compare a value with what the project holds before recommending it | `playbooks/3-evidence.md`, `AGENTS.md` |
| 127. A check left running slowed every save | Before a long step, list and stop only your own left-over processes, by number | `playbooks/6-analyse.md` |
| 128. Nothing told the assistant to recommend a new chat | It recommends one, unasked, when the chat is long and the work is at a natural break | `AGENTS.md`, the end of each gate's playbook |
| 129. No words to start the next chat | With every such recommendation, the words in one block, tested before they are given | `AGENTS.md` |
| Booked in 0.31: a rehearsal command | `tools/cluster.py fresh RUN`: unpack as the cluster would, try the first and last job, no checks, nothing written to `runs/` | `tools/cluster.py` |
| Booked in 0.31: a session number for each chat (103) | `log.py start` prints it; `--session N` (or `SHEENA_SESSION=N`) keeps a chat's entries and its save's prompt its own | `tools/log.py`, `tools/kit_common.py`, `AGENTS.md`, `playbooks/activity-log.md` |
| Planned AI models shown and changed | A table of job, model, who confirmed and when, at the start of a project and of each round with more than one AI | `AGENTS.md`, `playbooks/0-start.md`, `templates/planned-models.csv` |
| Several people on one project | Rules: fixed rules first, one check-out per area, a branch and pull request per change, instructions kept true, no patient data. SHEENA holds no tool for it | `playbooks/several-computers.md` |
| Version history between the lead's computers | `tools/history_sync.py` is in the kit, with its hooks built into `save.py` and `log.py`; nothing happens until a project is linked | `tools/history_sync.py`, `save.py`, `log.py`, `playbooks/several-computers.md`, `templates/gitignore` |
| 130. The methods were written in one day from the whole record | Each gate drafts its stage's Methods section and marks its key decisions; the gate form asks "Fair as written" or "Change to"; `reports/methods/confirmed.csv` records it and the build shows it | gate playbooks, `7-report.md`, `templates/build_methods.py`, `methods-confirmed.csv` |
| 131. No way to mark a key decision | `log.py decision --key --question --options`, or `key_decision` on a form entry; `{{key_decisions}}` lists them | `tools/log.py`, `tools/form.py`, `templates/methods-template.md` |
| 132. A public table came from an older fit and every check passed | `reports/results-of-record.csv` names the file of each reported quantity; the builder reads through it and the check fails a table read elsewhere or a headline count unlike the signed report | `tools/kit_common.py`, `templates/dashboard-build.py`, `dashboard-check.py`, `results-of-record.csv`, `6-analyse.md` |
| 133. The methods layout was built twice | The outline goes to the lead in one form before anything is built | `7-report.md` |
| 134. A rebuilt model's structure read "not yet approved" | Titled "Structure of the model as built" | `tools/parameter_board.py` |
| 135. A day's page work beside another chat was carried by hand | `tools/side_copy.py`: a copy outside the synchronised folder, carried back only where the project did not change; `held` and `free` | `tools/side_copy.py`, `several-computers.md`, `AGENTS.md`, `save.py` |
| 136. A public page carried empty AI checklists | The four statements are asked when a page first goes public | `7-report.md` |

### Two independent audits (Claude Opus 5.6 and GPT-6.3 Astra), 23 December

Fixed: the shared history (an unanswered patient-data question now refuses GitHub and every upload is checked again; a second computer with another default branch; a half-arrived file is never written over; the destination; silent failures); a page kept without a website could later go online without the lead's word or a review; identical strategies could stay on the cost-effectiveness frontier; a changed page or a file changed during a check could be passed; a failed tag reported as saved; `log.py show` crashed; two chats could meet each other's save conditions, and form answers went to the newest chat; cluster records from another run were accepted, and the first package did not carry the history; helper imports missed by `--changed`; a computer's name printed in the kit; and pages that still asked for full checks, promised more than the tools do, or were out of date.

### What a tool now requires

Nothing new is required. A project moving from 0.31 need not change anything; a project already linked to a shared history keeps its own hooks or takes the kit's `save.py` and `log.py`.

### Not changed in draft 0.32, and why

| Item | Why |
|---|---|
| Reusing the cluster environment between runs | Still done by hand |
| Automatic check-outs for a team (the prototype the rules come from has its own tool) | A tool for one project; the rules come first |
| `tools/ai_use_report.py` counting signatures and reading every validation report (111) | As in 0.31 |
| Raised by projects and not yet decided by the lead: 100 (part), 101, 102, 104, 107 to 110 | Put to the lead at this release |
| The dashboard check declared like the others, so that it stops running on model-only changes | The risk is a stale page passing; for the lead |
| The uploader (`tools/publish/`) | Another session looks after it; the page file is now written for upload only when a website is set |

### Tested

`python tools/check_kit.py` (the full self-test, in staging): see the dev log entry for the result.

### Not tested

No run has used the split lists, `--from`, `--with` or `fresh` on a real cluster (they follow what one project did by hand). No project has yet used two chats with session numbers, a side copy's `carry`, key decisions, the record of results, or linked its history with the kit's built-in hooks. The team rules have not been tried in a SHEENA project. Nothing was tried on Windows or Linux.

## Added after draft 0.32

The lead, 23 December 2026, in a form after the release: put the four rules for two chats in one folder into the kit, decide the older undecided requests (points 100 to 110) one by one in the next draft, leave the published history as it is, and fix the website's out-of-date statements. The rules are in `playbooks/several-computers.md`, "Two chats, one project", with a line in `AGENTS.md`. Tested with `check_kit --quick` only (pages changed, no tool).

## Changes in draft 0.33

The lead, 24 December 2026: "check if any new findings and update", then in forms: all four new items from his recent chats (check citations, consult a second model, GitHub changes by number, forms prepared together) and of the older requests 100, 101, 104, 108, 109 and 110.

| Point | Change | Where |
|---|---|---|
| The lead: "question 3 i chose more info and the form is not registering. I think there is a bug" (Care Chain project, 24 December). "Explain this one to me first" blocked Done and Sign, and saving a draft told nobody | Saving, Done or Sign with an explanation asked sends the question to the assistant at once; nothing is decided or signed; the page stays open; `wait` returns and `status` says what was asked | `tools/form.py`, `kit_common.py`, `AGENTS.md` |
| 100. A script edited during a long run changed later parts | `awake.py` names a script in its command that changed while it ran | `tools/awake.py` |
| 101. A research archive was down | Try the other archive; record "archive failed" apart from "not open access" | `AGENTS.md` |
| 104. A website needed switching on by hand | Passed to the session that looks after the uploader (development log 18) | |
| 108. Results stayed in duplicate, 60 GB | After `gather`, offer the duplicates for removal once compared | `6-analyse.md`, `tools/cluster.py` |
| 109. Form links opened raw files | `form.py open` notes a linked spreadsheet or text file | `tools/form.py` |
| 110. Every save republished | `save.py --no-publish` | `tools/save.py`, `7-report.md` |
| Cited sentences changed after the lead read them; one source had a correction | Check each cited sentence against its source, and look for corrections and retractions, before the lead reads it | `7-report.md`, `3-evidence.md` |
| The lead twice asked for a second model to be consulted | When stuck or left alone, consult a second model and say so | `AGENTS.md` |
| The lead's multiplayer skill: a GitHub command without a number changed an old pull request | Change pull requests and comments only by number | `several-computers.md` |
| "make as many forms as possible" | Prepare every form that does not wait on a signature, at once | `AGENTS.md` |

Not taken: 107 (checking that a file reached the cloud before freeing it) was not chosen.

### Tested

`python tools/check_kit.py` (the full self-test, in staging): see the dev log entry.

### Not tested

The explanation request has been tried in the form's own test in a browser, not yet by the lead on a real form. `save.py --no-publish` was tried in a scratch project with no website.

## Changes in draft 0.34

The lead, 25 December 2026: "I want to reduce all red tape throughout SHEENA. I worry we spend too much time on full checks, such that every answer I give to a subsection requires another full check. Lets balance efficency vs safety". Seven changes, all chosen in a form, and the shared dashboard rule of two projects (point 137).

Measured before, in one project: a full check of about 14 minutes, run about 9 times in one day, with one check taking 9 of the 14 minutes. Confirming values when a gate was signed, and any edit to `checks/reads.json`, sent every check round again.

| Change | Where |
|---|---|
| A. Signing or confirming values does not run model checks again: for a check that declares what it reads, `set_by`, `set_on`, `notes`, `evidence_review` and status proposed-to-confirmed are not changes. A value, unit, range, source or label still is | `kit_common.py` (`material_bytes`, `checks_to_run`) |
| B. An edit to `checks/reads.json` runs only the checks whose entry changed | `kit_common.py` |
| C. Every check at full size only before Gate 4 is first signed and before Gate 5; a gate signed again takes the new `--gate` (what changed, at full size) | `tools/check.py`, `5-verify.md`, `AGENTS.md` |
| D. A second AI reviews again only when a value, a result, a claim or a method changed (dashboard: a view, a setting, a claim, a caution or a limit) | `review.md`, `AGENTS.md`, `7-report.md`, `design/dashboard.md` |
| E. Answering a form runs no checks; the next save checks once | `AGENTS.md`, `5-verify.md` |
| F. A long check may have a `--quick` version, which `--changed` runs for saves; `--full` and `--gate` run full size | `tools/check.py`, `checks/reads.json` ("quick"), `save.py`, `4-build.md` |
| G. Declared checks may run side by side, longest first (off unless the project sets `"_side_by_side"`) | `tools/check.py` |
| 137. A cosmetic change to a dashboard needs no form, decision row or second-AI review; a changed number, claim, caution or limit is not cosmetic; a change of AI model alone runs nothing | `skills/model-dashboard`, `AGENTS.md` |
| 137. A new project starts with `checks/reads.json` | `templates/reads.json`, `new_project.py` |

What a tool now requires: nothing new. `checks/reads.json` may hold `"quick": true` in an entry and `"_side_by_side"`; a project that uses neither behaves as before, except A and B.

Not changed: the fast checks; the full run before a first signature of Gate 4 and before Gate 5; a save still refuses files that no passing check covers; publishing accepts a save's check, carried and quick passes included. A record of a pass made under 0.33 does not hold the new fields: after the move, the checks that use `check.py` or `kit_common.py` run once, and A applies from the next full pass.

### Tested

`python tools/check.py --self-test` (six new cases) and `python tools/kit_common.py --self-test` pass. `python tools/check_kit.py` (the full self-test, in staging): see the dev log entry.

### Not tested

Not yet used in a real project. Checks side by side were tried only with small test checks, not with simulations that each use many processor cores.

## Changes in draft 0.35

The lead, 28 December 2026: "after I sign gate 5, we should automatically remove all layers of unnecessary checks to the project and dashboard and not require any resigning of the gates/forms unless the engine or input is changed ... Checks should not be required when merging dashboards ... this "release" should be automated at the end of SHEENA ... unless there a fundamental change, forms only get resigned before gate 5. Otherwise questions are managed in the chat". He chose, in a form: all four kinds of fundamental change (question, structure, how the engine calculates, model of record); Gate 5 signed once when the engine or inputs change after release; only two silent checks after release; every save published after release.

Measured before, in one project: Gate 4 signed six times and Gate 5 four times in six days.

| Change | Where |
|---|---|
| Signing Gate 5 makes the release by itself: methods text, report on AI use and dashboard rebuilt, products checked to be there, saved and published | `tools/release.py` (new), `form.py wait` |
| While engine/ and inputs/ are as released: no gate or form signed again; no model or page check or review; only two silent checks (no file emptied or copied by a synchronised folder; no field in the page naming or numbering a person); every save publishes | `kit_common.release_lock`, `check.py`, `publish.py`, `form.py` |
| After release, an engine or input change asks for Gate 5 only, once, with the changed files listed | `form.py`, `publish.py` |
| Before Gate 5, a gate is signed again only for a fundamental change (`form.py fundamental`); other changes no longer mark later gates for re-signing or hold publishing; Gate 5's page lists and confirms them | `form.py`, `kit_common.py` |
| Questions after a signature, or with no form, are asked in the chat in the form's shape (plain words, example, options, recommendation, "Explain this one to me first"); never ask again what is decided | `AGENTS.md` |
| A second AI reviews again before a fundamental re-signing, once before Gate 5 if something of substance changed, and after release only for an engine or input change | `AGENTS.md`, `review.md`, `design/dashboard.md` |
| Pages showing several models with a switch need no check or review of their own | `7-report.md`, `skills/model-dashboard` |

A project released before this draft is released at the move: the released model is the saved version its Gate 5 names, compared with engine/ and inputs/ (tried on one released project: unchanged, so nothing is asked).

What is given up, said plainly: after the release, a wrong word or number typed into the page goes online at the next save with no check or review. The identifier check finds fields such as a patient or record number or a date of birth, not every way a page could carry a person's record. `python tools/check.py --full` still runs every check when asked.

### Tested

`python tools/release.py --self-test` (new), `check.py`, `kit_common.py`, `publish.py` and `form.py` self-tests (new cases for each change). `python tools/check_kit.py` (the full self-test, in staging): 46 pages, 0 problems. The release lock read on one real released project, without changing it.

A second AI model reviewed the change and found five faults, each fixed before release: a release now locks only a model that passed its checks (else the checks run until one covers it, and the release runs them); `wait` reads a signature only once it is written whole; signing Gate 5 as "not yet" clears nothing; a release signed and never made fails the check until `release.py` has run.

### Not tested

`form.py wait` making the release at a real Gate 5 signature; a release in a real project.

## Changes in draft 0.36

The lead, 28 December 2026: "when there are reports, they generate a .pdf for the onedrive but then put the report on an .html format that they then open up in a browser ... lets integrate that into the kit". He chose, in a form: every report meant for him to read (results, reviews, plans, gate reports); opened in the browser when finished.

Taken from what three projects' chats had done by hand: one text, a PDF kept in the project, a web page in the house look with section tabs, opened for the lead; question first, the answer in bold, decisions with a recommendation, and versions named by what they do (the lead had asked for plainer labels on one such page).

| Change | Where |
|---|---|
| The printed page's web version now has, on screen only, a bar with the project's name, a tab for each `##` heading and a link to the PDF, sections in cards, and the footer; the PDF is as before | `tools/print_pages.py` |
| `--open` opens the web page in the browser, only when the pages print without a problem | `tools/print_pages.py` |
| The rule: every report the lead reads is written once, printed with `--open`, and given in chat as two or three lines and both links | `AGENTS.md`, "How to write to people"; `5-verify.md`, `7-report.md`, `templates/STATUS.md`, `skills/house-style` |

### Tested

`python tools/print_pages.py --self-test` (new cases, with a stand-in browser for `--open`). A real 10-page report printed in staging: the look checker passes, no sideways scroll at 1440 or 390 pixels, the tabs jump below the bar. `python tools/check_kit.py` (in staging): see the dev log entry.

### Not tested

The new page was measured, not looked at by eye. A report with its own interactive charts is not covered: pictures go in as `.svg` files drawn by the report's script.

## Changes in draft 0.37

The lead, 29 December 2026: "review the SHEENA webpage ... remove stale language and make sure the video and other components are all up to date".

| Change | Where |
|---|---|
| A signed form with nothing waiting says so at the top ("needs nothing more from you") and in the bottom bar ("Signed. Nothing more to do"), where it said "You can sign when you are content" and "Signing again makes it version N", which invited the re-signing drafts 0.34 and 0.35 removed | `tools/form.py` |
| The forms page said "preparing the next form for this gate" when a signed gate was waiting to be signed again; it says so now | `tools/form.py` |
| The set-up page: "Beside SHEENA I found: none found" is left out, and a practice project made real later no longer speaks of signing gates again | `tools/setup_form.py` |
| The pages said a released site keeps the released version, and that changing a signed form marks later gates for review | `README.md`, `tools/save.py` |
| The website, its pictures and the introductory video (now 9 minutes, version 3) brought up to draft 0.37; the script that takes their pictures from made-up test models is kept | `Website/`, `Training/` (outside this folder) |

### Tested

`python tools/check_kit.py` (in staging): see the dev log entry.

### Not tested

The video was not listened to from start to finish.

## Changes in draft 0.38

The lead, 30 December 2026: "can you update my skills and house style with the new dashboard look".

| Change | Where |
|---|---|
| Dashboards take the look of the lead's childhood cancer burden page and St. Jude Global Observatory: white page, navy rules in place of boxes and shadows, large light headings and bold numbers, one navy band for each view's finding. It replaces the CHEMO look; CHEMO stays the reference for filters and behaviour | `design/reference-dashboards.md`, `design/brand.md`, `design/dashboard.md`, `skills/house-style`, `skills/model-dashboard` |
| The look as a style sheet to put at the end of a starter page's styles | `design/observatory-look.css` |
| Tab order includes Compare models, after Model; audit tables show what was met first, the whole table; no update or version badges for readers; header links without "own page" or "Copy link" | `design/dashboard.md`, `design/reference-dashboards.md`, `skills/house-style` |

### Not changed, and why

The starter templates still draw the old look until the style sheet is added, and still have a Copy link button: changing them and their checks was not asked for. Websites and documents keep their style. Pages already built keep their look.

### Tested

`python tools/check_kit.py` (in staging): see the dev log entry.

### Not tested

A new project was not created and styled from start to finish.

## Changes in draft 0.39

The lead, 30 December 2026, in two forms in another chat: keep draft 0.38 for dashboards; add the look of a site that
gathers other work; add the Observatory's colors to the shared palette; American spelling on every public page from now
on, official names keeping their own.

| Change | Where |
|---|---|
| The look of a site that gathers other work (bands, light large headings, the hospital's logo, one finding first, the map of how the work feeds itself, country maps in five classes) | `skills/house-style`, `design/brand.md`, `design/reference-dashboards.md` |
| Eight colors: warm paper and its rules (websites only, never a dashboard), five map classes, no figure | `design/tokens.css`, `design/brand.md` |
| American spelling on every public page | `skills/house-style` ("Spelling"), `AGENTS.md` ("How to write to people") |

### Not changed, and why

The kit's own pages and skills keep British spelling: the rule is for public pages. Pages already published by
projects are changed only when the lead says. The corner radius token stays 8 px.

### Tested

`python tools/check_kit.py` (in staging): see the dev log entry.

### Not tested

No site was built from the new website words.

## Changes in draft 0.40

The lead, 30 December 2026: "Also dates to US style month, day, year", then "update the skills please".

| Change | Where |
|---|---|
| Dates on public pages are written month, day, year, beside the American spelling rule | `skills/house-style` ("Spelling and dates"), `AGENTS.md` ("How to write to people") |

### Tested

`python tools/check_kit.py --quick` (in staging): only text changed.

### Not tested

The starter templates were not looked at for day-first dates.

## Changes in draft 0.41

The lead, 31 December 2026, after choosing among mock-ups for a registry dashboard: "all these options are excellent and
I want you to update my house style and dashboard skills to include the A and B styles as options", and, asked which:
the dark banner and the pale banner, "but open to all deep colors, not just purple or green. Others may prefer a
different option".

| Change | Where |
|---|---|
| A board may have its own deep color, in one of two styles: A, a dark banner; B, a pale banner. Below the banner black text and that one color; red only for an adverse outcome; black bars on a green or teal board; what to tell the owner about green | `skills/house-style` ("A board's own color") |
| Four colors added to the palette, all from St. Jude's own website: a deep purple, a black, a grey for notes and a pale grey for the track behind a bar | `design/tokens.css`, `design/brand.md` |
| An example page with example numbers, to switch between the two styles and four deep colors | `design/board-colorings.html`, `design/reference-dashboards.md` |

### Not changed, and why

Navy stays the default look of a new dashboard (`design/observatory-look.css`, the starters): a board gets its own color
only when its owner chooses one. The starter template does not yet read a board color from the tokens: a project that
wants one sets the roles in its own style sheet.

### Tested

`python tools/check_look.py design/board-colorings.html` and the same page opened in each of the other seven
combinations of style and color: no finding (colors in the palette; contrast; nothing off the side at 1,440, 1,024 and
390 px; the menu reachable). The contrast of each deep color with white, with its tint and with black was also
calculated by hand: the lowest is dark green, 6.6 to 1 with white and 5.8 to 1 on its tint. `python tools/check_kit.py`
in staging: see the record of the release. A helper on another AI model (Claude Sonnet) looked at pictures of the
mock-ups these styles come from, at 1,440, 1,024 and 390 px, in five rounds.

### Not tested

The example page itself was not looked at by a helper, only the mock-ups it was made from. No project has built a
dashboard in either style yet; the first is under way. Teal and deep blue were measured, not shown to an owner.

## Changes in draft 0.42

The lead, 31 December 2026: "lets have some consistency with regards to linkages. At the top next to the top right logos
(different logos like SJCARES or St. Jude Global are OK), we should put links to St. Jude Global, the observatory and
the data library. I am happy to look at the look as a prototype across a few dashboards and then finalize something."
After a prototype of three placements on four live dashboards: "Option C, the words are ok. CC-Bridge and Hodgkin page
get St. Jude Global logo. Yes to team only dashboard. no to changing the observatory. Finally, I would also remove the
\"copy link\" button throughout as it is redundant." He approved the words for the house style skill the same day.

| Change | Where |
|---|---|
| Every dashboard carries the same three links in a slim strip above its header: St. Jude Global, Observatory, Data library; 28 px high on a desktop, 40 px on a phone; the links open in a new tab; the Observatory itself does not carry it | `skills/house-style` ("The frame of a page or a website"), `design/dashboard.md`, `design/reference-dashboards.md` |
| The strip and its style, as two small files to put into a page | `design/site-links.html`, `design/site-links.css` |
| The dashboard starter has the strip above its header (hidden when the page is shown inside another page, which carries it) and no "Copy link" button | `templates/dashboard-template.html` |
| The starter's check tests the strip where it tested the button: the three links are there, by their words, and no "Copy link" button is on the page. The planted fault "a silent Copy link" is replaced by "a link missing from the strip" | `templates/dashboard-check.py`, `design/dashboard.md` |
| The dashboard review no longer asks a reviewer to try "Copy link"; it asks for the three links | `playbooks/review-dashboard.md` |

### What a tool now requires

A dashboard made from the starter fails its check if the strip does not hold the three links, or if a "Copy link" button
is on the page. A project that moves up to this draft and keeps its own older page is not affected until it takes the
new starter check.

### Not changed, and why

Pages already built keep their header until their own project changes it; the lead's public dashboards were changed by
their own projects on the same day (the record is in `St. Jude Global Observatory/shared/site-links/ROLLOUT.md` in his
OneDrive). The starter does not add a logo: the header's logo stays each dashboard's own. `tools/check_dashboard_layout.py`
measures the header, tabs, band and footer as before; the strip is not added to what it counts. The button "Copy link to
these strategies" on the Compare tab of the Hodgkin example is kept: it copies what the address does not hold.

### Tested

`python tools/check_kit.py` in staging: see the record of the release. The strip was measured on five of the lead's
dashboards with a check of its own (height, the three links and their addresses, no sideways scroll, ending where the
logo ends) at 1,440, 1,024 and 390 px, and a helper on another AI model (Claude Sonnet) looked at four of them.

### Not tested

No new dashboard has been built from this starter by a project yet. The strip inside the starter was not looked at by a
helper; the same strip was, on the lead's dashboards. Safari and a real phone.
