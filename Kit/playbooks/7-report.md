# 7 Report and release (Gate 5)

**Purpose.** Results that others can read, check and reuse.

## The assistant produces

1. **Results workbook** (Excel): the parameter table with sources and status, the base case, each sensitivity
   analysis, and the validation summary. For a cohort model, also a live-formula replica of the trace that
   recalculates from the inputs, tested against the engine. Patient-level models do not get a formula replica.
   Start from the project's `reports/build_workbook.py` and `reports/check_workbook.py` (placed from `templates/`):
   they read the parameters, every run in use in the run log, the null tests and the findings, and the check compares
   each sheet with its file and shows with `--show-fail` that it can fail. Set `NOT_DONE`, write `replica()` for a cohort
   model, and add the project's recomputations from the raw run files to `EXTRA_CHECKS`. Only the `.csv` tables that
   lie directly in a run's output folder become sheets. A run that wrote Parquet files or subfolders, or whose
   summary is made by a script into `reports/`, gives none, and the Notes sheet names it: add its summary table to
   `OTHER_SHEETS`, so that the base case and the summary of the probabilistic analysis are in the workbook.
2. **Methods text** following CHEERS 2022, including a statement of how the AI assistant was used and what people
   checked. See "The methods section" below. The counts for that statement come from the activity log
   (`python tools/log.py stats`): the period, the sessions, the assistants and models, the prompts, the decisions made
   by the lead and those proposed by the assistant, the checks and the saved versions.
3. **The record of the work,** for a co-author, a journal or a reviewer: `log/activity-log.md` with `decisions.md`,
   `versions.csv`, `runs/run-log.csv`, the validation report and, for a legacy model, the findings register
   (`playbooks/activity-log.md`, "For a publication or a reviewer"). Before it leaves the project: run
   `python tools/log.py verify`, rebuild the page, and have the lead read it.
   **The time report,** `reports/time-report.md` (`python tools/time_report.py`): how long the legacy analyses took and
   on what, how long the rebuilt engine takes for the base case and the probabilistic analysis and on what computer,
   and what larger analyses would need. The methods text takes its computing times from it.
   **The report on how AI was used,** `reports/ai-use-report.md` with its page to print: built by
   `tools/ai_use_report.py` from the project's records once Gate 5 is signed. See "The report on how AI was used" below.
4. **Figures** in the project's design (see `design/`): each one answers one question, with a title that says what it
   shows. A figure exported for a paper or a slide leaves the page, so it carries its own note of any placeholder
   inputs; a chart on the dashboard does not (the view says it once).
   A practice project's products each say "Practice model, not for use": the starters put it at the head of the
   methods, on the workbook's Notes sheet and before the dashboard's caution, and Gate 5 releases it only "as a
   practice model, not for use" (the full check refuses any other yes).
5. **Dashboard**, recommended by default: every project has the starter (`dashboard/build.py`, about 80 lines of the
   project's own code, and its check in `checks/full/30_dashboard.py`). Build a first page as soon as the base case
   exists, so the lead sees the results there before Gate 5, and recommend it in the Gate 5 form. Every dashboard
   carries the view "Structure and parameters" (the structure's picture with every value at its place; `design/dashboard.md`,
   "The structure and its values") and the view "How AI was used" (in short, who checked, and where the full report is;
   "How AI was used: the other view every dashboard has"): the starter builds both, and they are kept when the other views
   are replaced. Before the lead
   is asked to judge it, have it reviewed by a fresh session on a different AI model (`playbooks/review-dashboard.md`;
   `design/dashboard.md`, "Independent review by another AI"), and again before Gate 5 if a view or a setting, or a
   claim, a caution or a limit in its words, changed (a cosmetic change needs none). Leave it out only if
   the lead says so, with the reason in `decisions.md`. Putting it on a website is a separate choice (below). First study the reference pages (`design/reference-dashboards.md`), then see `design/dashboard.md`. It shows results the engine produced. If it
   recalculates in the browser, that calculation is a second engine and needs its parity test. To put it on a website
   that updates with each saved version, see "Putting the dashboard on a website" below.

## A summary for the author of the original model

Write it for the person who built the legacy model, in plain language. Contents, in this order: the short version (what
reproduces exactly, how many findings, what changed the answer); a table of what was kept and what changed; the
validation checks and what each showed; the coding changes; time, number of simulated patients and the statistics of the
probabilistic analysis, side by side with the legacy figures from the legacy files (the times from
`reports/time-report.md`); every inconsistency found, with its
status and what was done; the reason for each methods change (a null-test correction, a reporting change); what was not
done; and the questions you need the author to answer, in plain words and sent as an editable PDF to fill in
(`playbooks/questions-to-others.md`).

- **Build it with a script** from the run files and the registers, so that every figure is read, not typed. Keep the
  script in `reports/`.
- **Check it with a second script** that opens the finished file, recomputes each table from the raw run files (for
  example, percentiles from the draws, not from a summary file) and compares typed figures with the validation and
  results reports. Show once that it can fail.
- **Write it in Markdown and print it with `python tools/print_pages.py FILE.md --open`,** which makes the web page, a PDF
  printed by the browser the dashboard check uses, and a picture of every page, and opens the page in the lead's browser
  (`AGENTS.md`, "A report is a PDF in the project and a page in the browser"; while drafting, leave `--open` off). No Word file is needed and the
  project's software cannot write one; make one only if the lead asks (a new package, with the lead's say-so).
- **Look at the pages as they will be read.** View every page's picture: tables that split, lists that continue
  numbering from an earlier list, headings left at the foot of a page. The pictures of an earlier printing are
  removed first, so what you look at is this printing. At every printing the tool also reads the words of each page
  back from the PDF and writes them, with what it found, to `NAME-pages/pages.txt`: a heading that did not reach the
  PDF or that ends a page, markup left in the words, a short table split over two pages, a page left nearly empty.
  It ends with an error while one of these stands. Where opening a picture is not safe in your software
  (`AGENTS.md`, "Looking at a picture can end the session"), this is the check to use: read `pages.txt`, and say in
  your report that the pages were checked by their words only and have not been looked at.
- Say in the document what is not done and which decisions are the assistant's, to be confirmed.

## The lead does

Reads everything as a critical reader would. Ask the assistant to do the same first: "Review this as a sceptical
journal reviewer" or "as the person who has to fund this".

## Gate 5

The lead signs the release in a form (`tools/form.py`, `"gate": 5`) whose target is `reports/release.md` (placed from `templates/release.md`). Check before the form that `reports/results-of-record.csv` names the results the release reports (`6-analyse.md`, "The results of record"). Signing writes files, so the released version is the save made right after signing, and the form says which number that will be. **The release is then made by itself:** `python tools/form.py wait gate5-release` runs `tools/release.py` as soon
as the lead signs (run it by hand only if no wait was running). It builds again what takes its words from the signed
release (the methods text, with funding and conflicts of interest, which also builds the report on how AI was used;
then the dashboard, whose footer says "Released"), stops if a product the release names is missing, saves, and the
save publishes the page. No gate or form is signed again and no model or page check or review runs after that while the
engine and inputs are as released (`AGENTS.md`, "Each gate is signed once; Gate 5 closes the project").

Before the form, run `python tools/check.py --full` (`5-verify.md`, "Which check, when"). Give the lead links to what
they sign for: put the dashboard,
the methods (printed with `tools/print_pages.py`, with `--open` once final), the workbook and the preview of the report on how AI was used
(`python tools/ai_use_report.py preview`) in the form's `"documents"`, so that each opens from the form.

When the engine or inputs change after a release, sign Gate 5 once more: fill the same form again (its page lists the
changed files; nothing else needs a signature), after `python tools/check.py --gate`.

Start the form from `templates/forms/gate5-release.json`: fill each `[the ...]` mark from the project's files (the
form is not opened while one is left) and write it to `reports/forms/gate5-release.json`. `templates/release.md` says
what each row holds and what the full check then tests.
The form has an entry for each row of the release's table: the analyses, the products, what was not done, and two
questions only the lead can answer, asked here because the answers can change up to the release and a report
following CHEERS 2022 states them (items 27 and 28): **funding** (who funded the study, and any part the funder had
in its design, conduct or reporting; or that there was none) and **conflicts of interest** (the authors', or that
there are none). Ask them as questions with nothing filled in; never write either answer yourself. The methods text
takes both from the signed release (`{{funding}}`, `{{conflicts}}`). The statement on conflicts is for every author.
An answer that leaves one of them unknown ("none for me; I have not asked my co-author") is not "none declared":
write it into the release as the lead said it, name it under "Not done" (the co-author's statement is still to be
had), and say to the lead that it has to be had before the work is submitted.

The form also has four entries on the use of AI, which the report on how AI was used quotes word for word: **AI
models** (the models on record, for the lead to confirm or correct: where the record says "not told", only the lead
can see in the software which model it was), **why AI was used** (rather than another way; what was expected of it;
what risk was seen), **data and the AI provider** (whether anything patient-level or confidential was given to
the assistant, which sources it read, and under what agreement the assistant software is used) and **checks by
people** (whether the lead or anyone else read the code or ran the checks
themselves, beyond the signatures at the gates; "nobody" is an answer).

Write all four with one command, after the form is written from its starter and before it is opened:
`python tools/ai_use_report.py form`. It puts the models on record into the first entry, and gives each of the
other three a **starting text** built from the project's records, which the lead changes or signs:

- *Why AI was used:* the same reason for every project (the assistant writes and tests code more efficiently than
  the team; the alternative; what the methods team can do with its output; the risk seen), in the words for a model
  rebuilt from an existing one or for a new model.
- *Data and the AI provider:* "I confirm that no patient-level or confidential material was used", but only where
  the question says that no patient-level data is used. The sources the assistant read are named apart (those of
  the parameter table, and any the question records as having terms of use): a published paper is licensed
  material, so the text never says that nothing licensed was read. The agreement under which the assistant software
  is used follows, where the lead gave it at set-up (or later: `python tools/ai_use_report.py agreement "..."`).
  Where patient-level data was used, the text names it with its approval and the entry asks the lead what the
  assistant read of it: it cannot be signed without that answer. Where the question does not say, nothing is
  confirmed and the lead is asked.
- *Checks by people:* for a model rebuilt from an existing one, that nobody checked the new code line by line and
  that the rebuilt model was compared with the existing model's known results, with what the lead signed at Gate 4;
  for a new model, that the code is new, that nobody checked it line by line and that there is no earlier model to
  compare it with. Then who reviewed the results, as the lead recorded it at Gate 4 ("Review of the results by
  people": `5-verify.md`, "Gate 4"). Where Gate 4 has no such entry, a new model's text says that the results were
  reviewed by the clinical team for face validity if the validation report's step on face validity records a
  review, and says nothing of it otherwise; the help line then tells the lead what to add if someone did.

A starting text says only what a record supports. Read each against the project before the lead sees it, and never
write one yourself, improve one, or add to one what you believe happened: if a text is wrong for this project, say
so to the lead and let the lead change it in the form. An entry the lead has already answered is not written again.
The report says of each statement whether the lead signed the starting text or words of their own.

## After release

Questions from readers become the next prompt. A change after release goes through check and save like any other,
and the version number moves.

**Where everything is afterwards.** Tell the lead, at release and whenever they ask where something is, to open
`reports/home.html` (a double click on the file, or `python tools/home.py open`). It is built at each save and saved
with the version, and needs nothing to be running: the dashboard, the workbook, the methods text and the record are
one click from it, and every form the lead signed is on it, entry by entry, with who signed and when. The forms
themselves are pages the lead's own computer serves only while the assistant has them open; to change an answer the
lead asks the assistant to open the form again, and signing makes a new version beside the old.

## The report on how AI was used

A reader of AI-assisted work asks six things: what the AI did; what people did; which AI models were at work and
when; who checked the AI's work and whether they were independent of it; what was run and what was only read; and
what was not tested. `reports/ai-use-report.md` answers them from the project's own records, and sets those records
against two documents: ELEVATE-GenAI, the reporting guideline of the ISPOR working group on generative AI (ten
domains, 22 questions), and NICE's draft "AI methods for evidence framework" (what it says about health-economic
evaluation, AI agents, taking values from sources, searching the literature and drafting reports; its ten
principles; and the 20 items of its AI declaration checklist). Both are named in the report with their dates.

The report has a short main part and three appendices. The main part: five lines "In short" and the words the
report uses; 1, a declaration (what the AI did, what people did, why AI was used and what went to the AI provider,
both in the lead's words, and how much the AI did by itself); 2, four things to see first (the models, who checked,
what was run and what only read, what was not done); 3, where the project stands against NICE's draft; 4, what the
report cannot show. The appendices go through ELEVATE-GenAI (A), NICE's ten principles (B) and NICE's declaration
checklist (C) row by row. Each of the lead's statements is quoted once and pointed to from the other places.

- **Built by a tool, from records, never from memory.** `python tools/ai_use_report.py build` reads the activity
  log, the kept conversation, the signatures, the signed question, the validation report, the null tests, the
  findings, the run log, the parameter table and the signed release, and writes the report and its page to print
  (`reports/ai-use-report.html`, and a PDF where a browser is found). Nobody writes or edits it: to change a row,
  change the record and build again. Where no record holds the answer the row says "Not reported", and why; the tool
  never fills a gap with what is likely.
- **When.** Once Gate 5 is signed as a release, in the same step that builds the methods text again
  (`python reports/methods/build_methods.py` runs it). A project that stops before Gate 5 has no such report. Before
  the gate, `python tools/ai_use_report.py gaps` lists the rows that would read "Not reported" or "Ambiguous" today
  with the record that would change each, and `python tools/ai_use_report.py preview` makes the report as it would
  be, for the lead to read before signing (`reports/ai-use-report-preview.html`; it says it is a preview, and is
  taken away when the report is built). Run `gaps` before Gate 4 too: a record that was never kept cannot be made
  afterwards.
- **It reports; it does not judge.** The report says what was done and where the record is. It never says that the
  work "complies with", "meets" or "is in line with" either document, and the full check fails a report that does. Never write such a
  sentence about it elsewhere either (the methods text, the dashboard, an email to the lead): a reader judges.
- **It says plainly how much the AI did.** With SHEENA the assistant writes and runs the code, the checks and the
  analyses itself, and a person decides at the gates. NICE's draft framework asks, for health-economic evaluation,
  that AI be used for support only, and says it does not yet cover AI agents. The report says that this project goes
  beyond that position and what stood in the place of a person writing and running each line. Do not soften this in
  any text about the project. NICE's framework is a draft: when the final text is published, the report's NICE
  section is to be made again against it (a change to SHEENA, not to the project).
- **Ratings.** Each question of ELEVATE-GenAI gets the guideline's rating (clearly reported, ambiguous, not
  reported, not applicable with the reason), given by a fixed rule from what is on record. The rule is strict:
  "clearly reported" only where the records themselves answer the whole question, "ambiguous" wherever part of the
  answer rests on what the tool cannot see (whether a review took place, whether files are shared, what the AI
  provider does). The guideline rates domains; rating each question is the report's own way of using it, and it
  says so. The guideline's optional total score is not shown. A rating says how fully a matter is reported, not how
  well the work was done; say so when the lead asks what a rating means. Do not argue a rating up in other text.
- **Which models were at work, and when.** The assistant software records the model with each message, and
  `tools/transcript.py` keeps that list (`log/transcripts/models.csv`, the time and the model of each message,
  none of its words). A conversation is kept whole and can hold other work, so the report counts a message for the
  project only if the activity log has an entry within half an hour of it, and says how many it left out. The rows
  follow the order in which the gates were signed. The report says what this is: messages near the project's log
  entries, not a record of which model did which piece of work. So log each entry when the work is done, not in a
  batch at the end; keep a project's work in conversations of its own where you can (a conversation that also holds
  other work blurs the count); and name a helper agent's model in its entry (`python tools/log.py helper ... --model`).
- **A signature is not a reading, and a planned review is not a review.** The report says who signed what and
  when; it does not say that anything was read. For a review it reads the first words of what the lead signed and
  says which it was before quoting them: "Reviewed by ..." is a review that was made; "A colleague will read it"
  and "Have it reviewed ... before I sign" are a review still to come; "Not reviewed" is none. Keep those openings
  when the Gate 4 and Gate 5 forms are written from their starters (anything else and the report can only say that
  it cannot tell), and never word an option so that a planned review reads as one that was made.
- **The lead's statements.** Three of them begin as starting texts (above, "Gate 5"). The report introduces each
  with how it came about: "In the lead's words", or "the wording was proposed by SHEENA's tool from the project's
  records, and the lead signed it without change", or the same with the lead's own addition. Do not blur this
  elsewhere: a text the lead signed as proposed is the lead's statement, and it is not the lead's wording.
- **The dashboard's view.** Every dashboard has a view "How AI was used" (`design/dashboard.md`): the five lines in
  short, who checked, the lead's statements once Gate 5 is signed, and where the full report is. It is built with
  the page, so build the dashboard after the methods text and the report once Gate 5 is signed; the dashboard's
  check fails a page built before the signature.
- **The methods text agrees with it.** The methods text carries the same sentence on the AI models
  (`{{ai_models}}`) and points to the report (`{{ai_report}}`); both are filled from the same records, and the full
  check fails if they differ.
- **Every route and kind.** An audit, an update and a new model each get the report (an audit signs Gates 4 and 5
  only, and the report says so). A practice project gets it too, with "Practice model, not for use" at its head.
- **What the full check tests,** once Gate 5 is signed as a release: the report exists; it was built from the
  release as it is now signed; no row of any of its tables has an empty cell; all 22 questions, 10 principles and 20
  checklist items are there; it makes no claim that the work meets either document; a practice project's report
  says so; and the methods text points to it and names the same models.
- **CHEERS-AI does not apply** (it is for economic evaluations of AI technologies); the report says so in a line.

## The methods section

Written so that a content expert can understand the model and see where to change a decision they disagree with.

- **When it is written: as each stage is done, not at the end.** At each gate from 1 to 4, draft the Methods section of
  that stage from what the gate signs, opening with its one sentence, and mark that stage's key decisions, a handful,
  as they are taken (`log.py decision ... --key --question "..." --options "..."`, or `"key_decision": true` on a form
  entry). Put both in the gate's form, each section and decision answered "Fair as written" or "Change to", so that
  the lead confirms a few while remembering them. Record each confirmation in `reports/methods/confirmed.csv` (`item`:
  the section's heading or the decision's question, as written; `confirmed_by`, `date`, `note`); a row with no
  `confirmed_by` is shown as not yet confirmed. The build writes what that record says under each heading and in the
  table of key decisions. The report stage then joins sections that exist and writes the opening, the limits and the
  terms. (In one project the whole explanation was written in one day from 482 rows of decisions; a second AI found 18
  of 39 summaries fair only in part, and the lead was given all of it to confirm at once.)
- **Check the citations before the lead reads them.** Before a section goes into a form, open each source and check
  that it supports the sentence that cites it, and that the publisher has not issued a correction or retraction (search
  the article's page or PubMed for "erratum", "correction" or "retraction"). Where the text is the assistant's own sum
  or comparison and not the source's, say so. In one project five sentences had to change after the lead had read them,
  and one source had a correction.
- **Put the outline to the lead before writing.** Where the model has a published description, list its methods
  appendix first (headings, order, tables and figures, no text: sources have terms), beside the clinician's slides.
  Put one form: the sections and their order, which hold a figure or a choice, where each step's inputs are shown,
  and what a reader may stop after. Build the layout only after it is answered.
- **One copy, built from the project's files.** `reports/methods/` holds a text template and a script that fills
  every table, number and figure from the inputs, the run results, `decisions.md` and the findings register. A new
  project starts with `methods-template.md` and `build_methods.py`: the template's `[write: ...]` marks the prose to
  write, its `{{fields}}` are filled from the files (the computing time from the time report's "For the methods text"),
  and the build writes nothing while a mark is left or a claim in `CLAIMS` no longer fits the inputs. The template's
  headings follow CHEERS 2022, and its last section is a table saying where each of the 28 items is reported, built
  by the script (an item that does not apply is said not to apply, never left out; the build stops if a heading the
  table names is missing). The null tests and, for a rebuilt model, the findings with their decisions are fields
  filled from their tables. The section on the use of an AI assistant asks for the points readers of AI-assisted work
  expect: which assistant and when, what the assistant did itself and what a person decided, how the output was
  checked, how made-up facts were guarded against, how the work can be repeated, and what data the assistant was
  given; it carries the sentence on the AI models and the pointer to the report on how AI was used (above). There is
  no second copy to keep in step. By default it is shown in full in the dashboard's Model and data view, as one page
  with a contents list (the starter's `html(..., contents=True)` writes it and leaves out the text's own first
  heading, which the card's title repeats), with no links to other files. Make a PDF copy only if the lead asks, from
  the same text, with `python tools/print_pages.py`. The list of analyses in the text names the runs in use that a
  methods section reports (base case, scenarios, one-way, probabilistic) and counts the replays, comparisons and
  diagnostics, which belong to the validation.
- **Three layers,** so that being complete does not make it hard to read:
  1. *The model in one page:* the question, who is simulated, the states, the strategies, the main results and their
     limits, with one overall schema figure.
  2. *How the model works:* short sections on the simulated population, the disease process and the state diagram
     (drawn from the structure table), one cycle, treatment and how each dose or cost was derived, weights, mortality,
     quality of life, costs, calibration, analyses, and verification. Verification names the null tests considered,
     which applied and which did not and why, and the result of each, filled from `reports/null-tests.csv`.
  3. *Decisions and how to change them:* a register of every decision that sets a number, kept with the methods
     source. (`decisions.md` stays the dated record of who decided what.) Each row has an ID, the
     decision, its source, who decided, the file and name where it is changed, and what it moves when changed on its
     own (or "not measured"). A reviewer marks each row "agree" or "change to". Below it, the steps to change one:
     edit the named file, run the analysis from a saved version, rebuild the page, run `python tools/check.py --changed`. The register
     is `reports/methods/decision-register.csv` (placed from `templates/decision-register.csv`; columns `id`,
     `decision`, `source`, `decided_by`, `file`, `name`, `effect`), and the starter's field `{{decision_register}}`
     writes it as a table. For a legacy model, write its rows by a script from the findings register and the
     engine's list of options, so a decided finding and its row cannot drift apart.
  The starter template has these three layers as its top headings ("The model in one page", "How the model works",
  "Decisions and how to change them"), with the sections that follow CHEERS 2022 under the second.
  Then the *reference tables* (every parameter with source and status, every table of rates, the states and moves),
  folded away so they open when wanted.
- **How each section is written** (from the Global Childhood Cancer page, December 2026, after two second-AI reviews):
  - **Open every section with one sentence a reader can stop at** ("In one sentence."), and give the first section's
    card the same line. Then short labelled paragraphs. The first section says who made the model, **how far to rely on
    it** and **what it cannot show**.
  - **Plain words.** Explain or replace a word from the code on first use ("of record" becomes "the selected analysis";
    "sets" becomes "one set of fitted values").
  - **Say who decided, at the grain of the record.** "The lead decided" or "the assistant chose; the lead has not yet
    confirmed it", citing the row for each phase of a choice that changed. State the legend once. "The lead" alone did too
    much work: the reviewers found 18 of 39 summaries only partly fair for attribution, options listed and which of
    several rows was cited.
  - **Say what each label is the share of** (of all cases, or of those who reach care), and what a test shows from the
    signed table: the criterion and the quantity that fails. Both were got wrong in a first draft whose numbers were all right.
  - **An absolute ("every", "no", "none", "the papers do not state") needs the file that shows it.** About thirty such
    sentences were reworded after a review.
  - **Counts come from data, never typed.** A count is a `{{field}}` filled from a file; a count read out of the words
    of a signed report is read with `said_in()` (`templates/build_methods.py`), which stops the build when those words are
    gone. The build lists numbers typed into the prose as a note.
  - **A section on how the model was developed,** built from the signed table: each step, what it was compared with,
    what it showed, when and by whom signed (the build stops if a signature is missing from the table or the table shows
    one that is not signed). It says what the work started from, and when the original's code was not held, that this is
    the weakest kind of test; and the rule for gaps (limits written before the run; a miss is reported; where a rule was
    bent, say so).
  - **A section of key decisions:** the question, the options, what was chosen and why, who decided, and whether the
    lead has confirmed it. The starter's `{{key_decisions}}` lists the decisions marked as key; add why, and the row of
    `decisions.md` it comes from. Where a project compiles the list itself, mark it "the assistant's summary of the record, tested by a program in one respect
    only: every row and finding it cites exists; the lead has not confirmed that each summary is right". A guard
    (`cited_rows_exist()` in `tools/kit_common.py`) checks the citations; only a reader with the record can check the
    fairness, which is what the second AI's review of the list is for.
  - **Mark the draft.** Under the contents list: written by the assistant from the project's records; the lead has not
    signed it; it describes this model and no other. The footer's DRAFT tag is read from the release, never typed.
  - **How a test on made-up figures is reported:** "Nothing on this page is a result of the model" first; the answer
    first (held x of y worlds, the direction of any lean with a number, the width of the ranges, and the world where the
    premise is false and what it is for); then each world; then by kind of value, saying which count in the rule; the
    planted faults and where each shows and does not; and "what was not done", with any omission in the rule kept visible
    (`playbooks/5-verify.md`, "A test on made-up figures judges what the analysis reports").
  - **State the limits as a short list in plain words** ("Known and not hidden"): what the data cannot tell, what was not
    reproduced, what rests on the project's readings, who has and has not reviewed it. A page on a method whose test is
    still running says that no result exists yet.
- **Say what the scenarios assume.** State the population, risk group and schedule each scenario describes, filled
  from the input table, with the sources. Say which inputs come from data that are not limited to that group.
- **The build stops if the text no longer fits the inputs.** Where the text makes a claim about the inputs ("every
  scenario starts with one of two schedules"), the script tests it and stops with a message if it is false.
- **Say which results are full runs and which are limited runs,** and give the sources of all data in one table.
- Refer to things by name ("the decision register, D15"), not by section number, so the text survives a reshuffle.
- Study the clinician's own slides for how they picture the model before drawing the figures.

## After each save that publishes

1. Fetch the website and compare the SHA-256 of what it serves with the saved page in `releases/`. Report the result.
2. If it has not arrived after several minutes, run `python3 tools/publish/setup.py --status`. The upload may not be
   installed on the computer you are working on; the page then travels through the synchronised `dist/` folder and is
   uploaded by another computer. Say which.
3. If an earlier published version held something that should not have been public, tell the lead that copies remain
   in the GitHub repository's history until they are removed there. The tools do not remove them.

## Putting the dashboard on a website

Optional, if the lead wants a link to share. Each project has its own GitHub repository and its own website
(`https://OWNER.github.io/NAME/`), under the lead's GitHub account or their group's. Nothing in SHEENA names an
account to publish to: ask the lead which one, and never reuse another project's repository.

Once it is set up, publishing needs no extra step. Every `python tools/save.py` of a checked version also publishes
that version's dashboard, and the computer that uploads it puts it on the website within a few minutes.

**Rules.**
- Only a saved version is published, and only the exact page that passed the full check. `tools/publish.py` refuses
  anything else and says why. Never upload a page by hand, edit the website repository, or push to it yourself. To save
  work that should not be seen yet, `tools/save.py --no-publish` leaves the website as it is.
- A version saved while a gate marked for a fundamental change is not yet signed again (before the release), or while the
  engine or inputs differ from the released ones (after it), is kept and not published. When the lead has signed,
  `python tools/publish.py` publishes it. If the lead decides to publish first: `AGENTS.md`, "Nothing is published that
  the lead has not signed for".
- The page keeps its statement of the state of the work and its caution text, in the footer bar.
- **Before the first upload,** two things must be on record, and `tools/publish.py` refuses the first upload without them:
  1. *The lead's own word that the page may be public.* Tell the lead that anyone with the address can open it (GitHub
     Pages on a free account publishes only public repositories), ask in the chat or a form, and write the answer in
     `publish.json` as `"public_confirmed": "who, when, in what words"`. An answer the software filled in for the lead
     ("not available", a default) is not one; ask again. Record it in `decisions.md` too, especially if a gate is unsigned.
  2. *A review of the page by another AI* (`playbooks/review.md`, the dashboard row; the brief is
     `playbooks/review-dashboard.md`, with its part "Before the page goes public"). The lead may decide to put the page
     online without one; record it with `python tools/save.py --note "..." --publish-decided "who, when, in what words"`.
  Later versions go out at each save; the output names the review the page rests on. A version in which a view or a
  setting was added or removed, or a claim, a caution or a limit changed, is reviewed again before Gate 5; one that
  only brings new numbers or changes the look is not.
- **A page that goes public before Gate 5 carries the AI checklists,** so ask the lead for the four statements on the
  use of AI (above: AI models, why AI was used, data and the AI provider, checks by people) in the form that decides
  the publication, not only at Gate 5. Write the answers into `reports/release.md`'s rows; the Gate 5 form then
  recommends the same words, which the lead confirms or changes.
- **After the release,** while the engine and inputs are as released, every save publishes the page, with no word,
  review or page check asked (two silent checks: no file emptied by a synchronised folder, no field in the page that
  identifies a person). The page says which version was released (it reads this from the signed release). To save work
  that should not be seen yet, use `tools/save.py --no-publish`. When the engine or inputs change, Gate 5 is signed
  again before the new page goes out.
- Before the first upload, and whenever the page gains a new kind of data, look at what the page file itself contains, not only what it shows. A page that simulates in the browser carries its inputs inside it. No individual record may be in the file (`AGENTS.md`, "No patient-level data"); the dashboard check tests this.
- Each published version becomes a numbered file in `releases/`. The newest `keep` versions (5 by default) stay on GitHub
  and in `releases/`. Older numbered files are moved to an archive folder on the uploading computer, and nothing is deleted.

**Set up, once per project (the lead's Mac, with the project folder synchronised to it).**
1. The lead creates an empty, public repository on github.com for this project, for example `MyModelDashboard`.
2. Copy `templates/publish.json` to the project folder. Fill in `name` (the title on GitHub), `description`, and `file`
   (the name of the numbered copies, for example `My model dashboard`). Leave `repository` blank; the set-up asks for it.
3. Run `python3 tools/publish/setup.py` (or add `--repository OWNER/NAME` with the lead's answer). It checks that the
   GitHub account signed in on this Mac can push to the repository. If no account is signed in, run `--sign-in` first:
   the lead pastes their own token, and it is kept in the Mac's keychain. A fine-grained token needs Contents and Pages
   set to read and write, for "All repositories" (simplest: new projects then work without editing the token) or with
   this repository listed. Never delete and recreate a repository once it is set up: GitHub treats the new one as a
   different repository, and the token and the website stop working for it. The set-up then clones the repository, switches on
   GitHub Pages and installs the upload. If the token may not switch on Pages, the lead does it once by hand: in the
   repository's Settings, Pages, choose Deploy from a branch, `main`, `/ (root)`. `--status` shows the website and the
   upload log, and `--remove` stops the upload.
4. Publish the current saved version once with `python tools/publish.py` (after the two things above are on record), then open the website and confirm it shows that version.
5. On each other Mac the lead works from (signed in to the same OneDrive): `python3 tools/publish/setup.py --sign-in`
   once, then `--all`. The set-up keeps a list of projects in `OneDrive/Apps/Website uploads/projects.json`, so `--all`
   installs every project's upload on that Mac. Whichever Mac is on uploads; two Macs uploading the same version do not
   clash. `--status --all` shows, for each project, whether this Mac uploads it and whether GitHub accepts its uploads.
   The set-up also makes the skill in `tools/publish/skill/` available to Claude Code, for checking and repairs.

**Several projects on one page.** Two models that readers compare (for example a US and a global model of one
disease) can share one website: a small page of its own, with a switch between them, frames each model's page. Its
`publish.json` has `"kind": "combined"`, `"source"` (the page) and `"parts"`: one `{"key", "project"}` for each model,
whose saved page is uploaded as `key/index.html` whenever that project saves. Each model keeps its own checks, review and
release; the shared page holds no number and needs no check, review or gate of its own. It has a header, tabs and phone
menu agreed by both (`design/dashboard.md`). The models' pages
hide their own title row when framed. After setting it up, open each `key/` address on the website and confirm it
shows the model, not "404": a Mac whose upload was installed from an older draft does not know this kind (run
`python3 tools/publish/setup.py --all` there again).

**What runs where.** `tools/publish.py` runs wherever the assistant works. It writes only inside the project folder:
`releases/<file>_vN.html`, `releases/versions.json`, `dist/<file>.html`, `dist/for GitHub upload/index.html` and
`dist/release.json`. The upload (`tools/publish/sync.sh`, copied to `~/.dashboard-sync/`) runs on every Mac where it is set up, whenever `dist/` changes, at login and every 30 minutes. A Mac shows a notification when uploads fail twice in a row. It downloads the files from OneDrive if needed and uploads only a file whose SHA-256 matches `release.json`. It keeps the newest versions on GitHub (older commits are dropped) and moves older numbered copies to `~/NAME archive/`.
On Windows or Linux there is no automatic upload: after `tools/publish.py` has passed the page (it has asked for the
lead's word and a review), the lead, not the assistant, uploads `dist/for GitHub upload/index.html` to the repository
by hand, replacing `index.html`.

## Once Gate 5 is signed

A natural break: where the chat is long, recommend a new one and give the words that start it (`AGENTS.md`, "Picking
up and leaving off").
