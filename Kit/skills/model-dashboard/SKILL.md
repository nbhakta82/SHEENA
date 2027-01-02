---
name: model-dashboard
description: Build, review or improve the dashboard of a SHEENA decision model so that it meets the standard of the lead's reference pages. Use when asked to build a project's dashboard, to "make it look like" or "learn from" another dashboard, to review a dashboard (one's own or another project's) for what it shows and lets the reader compare, before showing a dashboard to the lead, and before Gate 5. Covers capturing pages, the checklist of what a model dashboard should have, how to add each piece with the project's dashboard/build.py, the checks that must pass, and what a comparison of strategies must say it holds fixed.
---

# The dashboard of a decision model

Written in the hemophilia B audit (14 December 2026) after reviewing the Hodgkin lymphoma late-effects dashboard and
applying what it does well. It has been followed once, in that project. The steps, the checklist and the capture tool
are here; the blocks and tests it names are in the dashboard starters (`templates/dashboard-build.py`,
`dashboard-template.html` and `dashboard-check.py`, which a project holds as `dashboard/build.py`,
`dashboard/template.html` and `checks/full/30_dashboard.py`).

Read first: `design/reference-dashboards.md` and `design/dashboard.md`. This skill does not replace them; it is the
order of work and the list of things that were missed without it. Where the assistant can also read the lead's own
`data-dashboard` skill (his general rules for any results page, kept with his other skills; not part of SHEENA), follow
it too, in this order where they differ: the project's decisions, then this skill and the kit's pages, then
`data-dashboard`, then the house style (`skills/house-style/SKILL.md`).

## 1. Capture, do not remember

Capture each reference page and the project's own page the same way, with `capture_dashboard.py` beside this file.
The references, their addresses and what each is a reference for are in `design/reference-dashboards.md`: capture
each page that list names (the commands below), then the project's own page (the last command).

    python skills/model-dashboard/capture_dashboard.py https://nbhakta82.github.io/AllChildhoodCancerBurdenModels/ --out work/ref/burden
    python skills/model-dashboard/capture_dashboard.py https://nbhakta82.github.io/StJudeGlobalObservatory/ --out work/ref/observatory
    python skills/model-dashboard/capture_dashboard.py https://nbhakta82.github.io/CHEMO-Dashboards/#trk/overview --out work/ref/chemo
    python skills/model-dashboard/capture_dashboard.py https://nbhakta82.github.io/HodgkinLifeModel/ --out work/ref/hodgkin --wait-text Simulating
    python skills/model-dashboard/capture_dashboard.py https://sites.google.com/view/p-hodgkin-relapse/full-page-embed --out work/ref/relapse
    python skills/model-dashboard/capture_dashboard.py reports/dashboard.html --out work/ref/own --widths 1440,1024,390

It clicks every tab of the page's top row (inside frames too), screenshots each at each width, and writes each tab's
text and its controls. It does not open a second row of tabs inside a view: where a reference has one, capture those
views by their own addresses, or say which you did not see.
Look at every picture. Where opening a picture is not safe in your software (`AGENTS.md`, "Looking at a picture can
end the session"), work from the text of each tab and its controls, which the capture writes beside the pictures, and
from the measurements of the dashboard check; mark every point about look or layout "not seen", and say so in what
you report. A page that computes in the browser must be waited for (`--wait-text`), or you review a
half-drawn page. Keep the captures in `work/`, never in the SHEENA folders or another project.

Reviewing another project's page is reading only: do not edit that project. Recommendations about that model go to its
lead, to act on in that project's own session.

## 2. Go through the checklist

For each row: does the reference have it, does the project's page, does it apply to this model? Write down each one you
will not apply, with the reason (a live engine needs a parity test; a cohort model has no patients to spread).

**Look (`design/reference-dashboards.md`, "Traits of the look to match").**
- [ ] `design/observatory-look.css` is at the end of the page's `<style>`.
- [ ] Header: the model's name (the lead's name, from `decision-problem.md`, never the folder's) in navy, not in capitals, a one-line subtitle, a pill for what the page is; a 1 px navy rule; a band under it saying what the results are (which model, how many simulated people, which setting).
- [ ] Tabs in navy capitals with a red line under the open one; on a phone, one row that scrolls sideways.
- [ ] A navy finding band on the first view: the finding in large type with its key words in bold, two or three sentences, buttons to the other views.
- [ ] Headline numbers large and bold, divided by rules, not boxed; a card whose value is words (a result such as "dominates") in small type, not headline size.
- [ ] No boxes, shadows or coloured borders around cards.
- [ ] A "Save image" button on every chart; "Download" on every table.
- [ ] Footer bar on one line at 1440 px: DRAFT, the caution, the state, the open findings with a link to Audit, version and date, fingerprint, "Built with SHEENA".

**Side panel (Hodgkin).**
- [ ] Settings first, "Reset all" at the top; then "Where the numbers come from".
- [ ] A pill naming the kind of run: full run, shorter run, uncertainty analysis, live run (exploratory).
- [ ] The open findings **this view's numbers depend on**, each in a few words, not every open finding on every view. Keep the mapping in `build.py` and make the build stop when an open finding has no words, or a view names a finding that is no longer open.
- [ ] Under a scenario setting, the values that define the chosen scenario (read-only on audited views), and one sentence on what every scenario holds fixed.

**Content.**
- [ ] Fixed results and results that follow a setting are separated by a heading that says which is which ("The corrected base case (fixed)", "Selected scenario").
- [ ] A scenario selector on the first view that drives the "Selected scenario" cards, and a product or subgroup selector where the runs have them.
- [ ] Over a lifetime: what happens to the simulated people under each strategy (events, causes of death, share alive by age against the general population), from the run's per-person files by a summary script.
- [ ] For a patient-level model, the spread across people behind each average (distributions, percentiles; the share of people for whom one strategy is better than another, patient by patient), labelled as variation between people, not uncertainty.
- [ ] Compare scenarios: one chart of every scenario's result on one scale (net benefit at the threshold, or the difference in the main outcome) with the base case marked, and a table of what each scenario changes, in words, read from the scenario table.
- [ ] Sensitivity: tornado and its table, with readers' labels for the inputs, not code names.
- [ ] Uncertainty: plane, acceptability, summary across draws, enough draws, and the two kinds of uncertainty side by side (spread between draws against the chance error of one draw).
- [ ] Audit: headline cards (people replayed and how many differ, null tests that pass, findings by status), the model as built against the corrected model, each correction alone, the null tests, the findings, the published figures beside ours. The model as built and the published figures appear here only.
- [ ] Model and data: the methods text in its three layers with a contents line, every input with its source and status, the states.

**What a comparison holds fixed** (found in the Hodgkin review). A model that starts after cure, or holds relapse,
response or eligibility fixed, shows only one side of a trade-off when a reader lowers a dose or removes a treatment.
For every view where the reader changes a strategy or picks a scenario, write down what the model cannot see, say it in
one sentence beside the control, and tell the lead if it should become a structural question (Gate 2). Examples:
Hodgkin (entry 10 years after diagnosis: a dose change never changes the chance of cure; "every dose removed" loses no
life-years); Hemophilia B (a scenario changes only its listed inputs; the same 100,000 patients in each).

**Truth.**
- [ ] Every number on the page comes from a file through `build.py`; numbers in sentences are read too (threshold, discount rate, prices,
  numbers of patients, band widths) and written with `said(value)`. In the hemophilia B build four counts had been typed
  into sentences and passed every check, because the number test read only numbers drawn through `fmt()`. The starter's
  check now fails on a number in a sentence that is in no table of the page and no source file, but it cannot tell
  that a number which matches something is the right one: after building, search the captured text for every count
  you know (500,000, 100,000) and find where each comes from in `build.py`.
- [ ] Summary scripts check row counts, that the strategies follow the same people when the page says they do, and that their means equal the reported base case.
- [ ] Labels that are cut on a chart keep their meaning: put what tells the rows apart first ("5. FIX 34, falls 1, back to prophylaxis at 15"), with the full label in the table beneath.

## 3. Build with the blocks

In the project's `dashboard/build.py` a view is `view(id, title, source=, depends=depends_on(id), run=, settings=, blocks=[...])`.
Blocks: `hero`, `heading`, `cards`, `table` (it records its file, so the check compares it), `lines`, `bars` (values
with labels, a base line), `hbars` (ranges, the tornado), `scatter`, `html` (with `contents=True` for the methods), and
`selected(key, {option value: block})`, nested for two settings. Settings are a list of
`setting(key, label, [(value, label, [(name, value), ...]), ...], note=)`; a setting starts at its first option unless
`DEFAULTS` names another. The run's pill is `run=run_pill(run name)`. The words for each open finding go in `SHORT` and
the findings of each view in `VIEW_FINDINGS`. The builder's first lines list every block with its arguments.

## 4. Check

1. `python dashboard/build.py`, then `python checks/full/30_dashboard.py` (rebuild after editing the check: the check
   folder is in the fingerprint).
2. The starter's tests include: tables inside a setting's variants equal their files; each setting changes what its
   view shows and Reset all restores it; the footer is on one line; a number in a sentence is one a file holds; the address keeps the settings; "Copy
   link" says what happened; a saved image has its colours and legend; every table can be downloaded; the panel is
   folded on a phone. Add
   the project's own at the end of `check()`: cards that follow a setting equal their file. Show once that each can
   fail, with a planted fault in a copy of the page (`python checks/full/30_dashboard.py --show-fail` does it for the
   starter's tests; add the project's own to it), and keep the output.
3. `python tools/check_dashboard_layout.py reports/dashboard.html --routes ... --widths 1440,1024,390`.
4. **Measure, then look by eye, at 1,440, 1,024 and 390 px.** The tools passed what the eye caught on the hemophilia B
   page (a reference line through two value labels, an axis title cut short, diagram labels at 6 to 7 px, two headers
   stacked inside a framed page). Capture with `--full` (tall pictures come cut into tiles; a phone's "View" menu is
   used where tabs are hidden); where opening pictures can end the session, a helper on another model looks
   (`AGENTS.md`, "Looking at a picture can end the session"). In the record, say which points were seen and which only
   measured. Capture your page again (step 1) and look at every picture beside the reference's: footer on one line, no text at
   headline size that should not be, labels readable, nothing cut at 390 px.
5. Navigation, measured: Back and Forward after each kind of move, the keyboard, where focus goes, and that every link
   names a view and setting that exist (`playbooks/review-dashboard.md`, point 2).
6. Read the text of every view against the files (the `.txt` captures): every count, every "every", every name.
7. `python tools/check.py --changed` (every check at full size, `--full`, only before Gate 4 is first signed and before
   Gate 5).
8. Have the page reviewed by a fresh session on a different AI model, with `playbooks/review-dashboard.md`
   (`design/dashboard.md`, "Independent review by another AI"), the model the lead kept in the planned-models table
   (`AGENTS.md`, "Show the planned AI models at the start"; the usual pairing: built with Fable or Opus, reviewed by Sonnet or GPT
   Sol; built with Sonnet, reviewed by Opus or GPT Sol). Check what comes back before acting on it, deal with every
   finding, rebuild and check again, and keep the review in `reports/review/dashboard-review-vN.md`. Then save, and
   show the lead. Before the page first goes on a website, the review covers the brief's part "Before the page goes
   public" (`tools/publish.py` refuses the first upload without a review on record).

## Changing a page that is built

- **After the release** (Gate 5 signed, engine and inputs unchanged), no page check, review, form or decision row: build,
  `python tools/check.py --changed` (two silent checks) and save, which publishes. The rest of this section is for
  before the release. Pages of several models shown together (a switch between them) need no check or review of their own.
- **A cosmetic change** (colours, spacing, fonts, layout, or words changed so that no number, claim, caution or limit
  changes): rebuild, then `python checks/full/30_dashboard.py` (the project's page check); before a save
  `python tools/check.py --changed` and one `python tools/log.py did` line. No form, no decision row, no second-AI
  review, and one look at the page for a batch of such changes, not one for each.
- **A changed number, claim, caution or limit is not cosmetic.** The same checks, and the words are read against the
  result files. Before the changed passages reach people outside the project, a second AI reads them (those passages,
  not the page again), or the lead's word that they go without is recorded.
- The lead still says yes before anything is first made public, and after Gate 5 a new version goes online only at
  their word (`AGENTS.md`, "A dashboard reaches its website only through a save").

## 5. Record and ask

- `decisions.md`: which references were used, what was borrowed, what was not and why, the mapping of findings to views;
  "Assistant, to be confirmed".
- The dashboard's review goes into the Gate 5 form: who reviewed which version, how many findings, and each choice it
  left for the lead as an entry with your recommendation.
- The views and the caution go into the Gate 5 form for the lead to confirm; if the form is open and not started, write
  it again with the new list.
- What the kit lacked goes into the session's list of kit problems.

## What came from where: the hemophilia B page, as an example

| Piece | Seen in | Applied in the Hemophilia B page |
|---|---|---|
| Header, tabs, hero, cards, footer | CHEMO | v49 |
| Fixed and selected results under headings; scenario selector with its values | Hodgkin Overview | v49 Overview |
| Run pill and per-view findings in the panel | Hodgkin | every view |
| Over a lifetime; spread across people | Hodgkin "Over a lifetime", "Simulated survivors" | "Over a lifetime", "Simulated patients" |
| Two kinds of uncertainty | Hodgkin Uncertainty | Uncertainty |
| Audit headline (replayed, differing) | Hodgkin Overview card | Audit cards |
| Compare scenarios chart | Hodgkin Compare (live, own strategies); here display-only | Scenarios and sensitivity |
| What a comparison holds fixed | missing in Hodgkin | sentence under the scenario setting |
| Live view and Compare of the reader's own strategies | Hodgkin | not applied: the engine is not in the browser (would need a second engine and its parity test) |
