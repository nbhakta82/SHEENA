# 3 Evidence (Gate 3)

**Purpose.** Every number in the model has a source the lead can open.

## The parameter table

All inputs are rows in `inputs/parameters.csv` (the columns are explained in `templates/parameters-columns.md`). Each
row has:

- the value, its unit, and its uncertainty (distribution and its parameters, or a range);
- the **source**: citation, and the page, table or figure;
- the **quote**: the sentence or table cell the value came from, copied exactly;
- any conversion applied (for example a 5-year probability turned into an annual rate) and the formula;
- the **status**: `proposed` (until the lead confirms it), `confirmed`, `placeholder`, `calibrated` or, in the audit of a legacy model, `legacy`, with who set
  it and when.

Tables that vary by age or time are separate files in `inputs/`, with one row in the parameter table that points to
each and gives its source.

## The parameter dashboard

Once the structure is approved (Gate 2) and the table has its first rows, give each row its type (`group`) and its place
on the structure picture (`applies_to`), then `python tools/parameter_board.py check`. The lead's forms page then shows
**Parameters**: every value by type, beside the approved picture (pointing at a value lights its move or state; clicking a
move or state shows only its values), with where each stands (needs a value, to confirm, more data asked for, being
searched, your review is waiting, confirmed) and the next step. `python tools/parameter_board.py build` writes the same
page to `reports/parameter-board.html`. Clicking a type (or any of its values) opens that type's form; from the command line, `python tools/parameter_board.py form [--group TYPE]`
(confirm, look for data, give a paper or data, keep a placeholder, or say what is wrong, including a value's place on the
picture), run `python tools/parameter_board.py wait` in the background, then `python tools/parameter_board.py apply` (every finished one, once). Searches it records go through
"Further evidence, on request" below, one parameter at a time. Come back to the dashboard after each step.
While the dashboard is in use, keep `python tools/parameter_board.py wait` running in the background: the lead opens its
forms without you, so it is the only way you learn they have finished one. Start it again after each `apply`.

When the lead says something is wrong with a value, the dashboard shows it as "You said something is wrong" and nothing
confirms it, not even a later "yes" to its source, until you have dealt with it. Fix what was wrong (or explain why
nothing changes), then `python tools/parameter_board.py settle NAME "what was done"`: the lead's words and yours stay in
the row's notes, and the value goes back to "to confirm" for the lead to look at again.

A value the table does not have (a review splits a cost, a decision adds a branch): do not write it into
`inputs/parameters.csv` yourself. Add a row to `reports/new-parameters.csv` (the table's columns plus `why`: what calls
for it), with its type, its place on the picture, and its value, source and range or none (a placeholder). Then
`python tools/parameter_board.py new`: it checks the rows and writes the form New parameters; the dashboard shows a banner
that opens it. For a placeholder with no value the form asks the lead for a working value and its range ("0.01, 0 to
0.03"): the number is the lead's, never yours, and the row stays a placeholder. Without one the row stays proposed and
the model cannot run on it. After `apply`, make the model use each added row (the engine, and the null tests that set every cost or
effect), then run the checks.

**A value that will come from a calibration.** A correction can need a parameter whose value no source gives: it is
to be fitted. The engine must hold the parameter before the calibration can run, so the order is this. (1) Propose
the row in `reports/new-parameters.csv` with no value, and in `why` say that it is to be calibrated, to which
targets, with what tolerance, and which parameters are free (`AGENTS.md`, "Do not tune to pass": all of this is
written before the first run). (2) The form asks the lead for a working value and its range: these are the
calibration's starting value and bounds, and they are the lead's. Approving the row approves the targets written in
it. (3) The row joins the table as a placeholder, and the engine is made to use it. (4) Run the calibration as
written. (5) Write the fitted value into the row by the calibration's own script, with the status `calibrated`,
the targets and the run in `conversion` and `notes`, and who set it. Until step 5 the row is a placeholder and every
result says so.

## The assistant does

1. Extract values from the papers and files the lead supplies. For each one, fill in the source and the quote.
   If a value cannot be found, enter a placeholder and say so. Do not fill a gap from general knowledge.
   In a practice project (`AGENTS.md`, "A practice project is marked as one") no search is made: a value the lead
   gives without a source is a placeholder and stays one, the forms suggest keeping it, and nothing offers or
   promises a search. The number is still the lead's, never yours.
   - Before using a source, look whether it has a published correction or retraction (the article's page, PubMed). Use the
     corrected value, say so in the row, and tell the lead.
   - Before using a guideline or paper file, look at its first page and at any notice printed on its pages. If it
     restricts use with AI tools, or the source sits behind a login or a paywall, stop there and ask the lead. Do not go round a login. Record the lead's answer in
     `decisions.md`.
   - Take the cited value and its location (page, table, figure). Do not copy the text of a licensed source into the
     project. What may be kept: the short quote that holds the value (the sentence or the table cell), and the
     reference list as a table of authors, title, journal, year and DOI, which identifies sources. What may not:
     abstracts, passages, whole tables or figures. Where a notice forbids even a short quote, give the location only
     and write "quote withheld: terms of the source" in the `quote` column. The source file itself, where the lead
     supplies it, is kept as a source and not published; these limits are about what is copied out of it into the
     project's own tables and documents.
   - If a value cannot be verified in a source you can open, say so. A paraphrase in another paper is recorded as
     what it is, with the primary source named as not seen.
   - For each value, check what the source describes: the population, the risk group, the time scale and the
     condition. Say where the model applies it more widely.
   - Where many values are read from a PDF, read them by script: each from its exact page and pattern, so the script
     fails when the pattern is not found. Where a value appears in two places (the paper and its supplement), read
     both and require them to agree. Keep the script with the sources (for example `reference/paper/`); it records the
     location of each value as it reads it.
   - **Values read from a figure.** A figure drawn as vectors in a PDF (a violin, a curve) can be read from its
     drawing to within a hundredth of a percentage point, with three traps, each found in one project: group the
     pieces of a shape by the label under them, not by which edges touch (a violin trimmed at its data's range has
     halves that do not meet; a density with a gap is drawn in several pieces); settle which colour is which
     parameter against a published table, with a self-test that swaps the colours and fails (a swap gave an error of
     80 points); and say in the row that the value was read from a figure. A prior's mean and standard deviation give
     its Beta count (a + b), which can recover a weight the paper does not state.
2. **Put the sources to the lead, not the values one by one** (`tools/source_review.py`): write
   `reports/source-review.csv`, one row per paper or file the values came from (a big file may have a row per table),
   saying what it is, what it holds, how the model uses it, and what you are not sure of as questions. Then
   `python tools/source_review.py form`, open the form, and `apply` the finished answers: a source the lead confirms
   confirms its values, with who and when; "look for more data" asks for the search below; "something is wrong or
   missing" sends you back to that source. A value with no source yet is a placeholder, and the lead sees every one. Those the
   lead gave themselves (a working value entered in the new-parameter form) need no row: the tool puts them together
   on one entry, "Your own working values", which shows each value with its range and asks once whether they are the
   values the lead gave. A gap you found in a named source (the paper does not report the value) stays with that
   source's row, where the form names it. A placeholder that has no value and no source is a parameter in no source:
   the tool refuses until it has one or the other. The Gate 3 form then signs the table as a whole.
3. For a legacy model: extract the parameters from the model files, then compare them with the sources. List every
   difference for the lead. The published value and the code's value are both written down, side by side, in
   `reference/publication/published-inputs.csv` (`templates/publication-and-versions-columns.md`); a row that differs
   is a finding.
4. Run `checks/fast/` input checks (a new project starts with `checks/fast/10_inputs.py`; add the model's own rules to it): probabilities between 0 and 1, rates not negative, utilities within range,
   every row with a source or marked placeholder, units stated.
5. **Before a data source is used, test it for what cannot be true.** A table can be read correctly by every check and
   still be wrong. Write down what the data cannot show if they are right (a disease at an age it does not occur, a rate
   above a known ceiling, a share above 1, a total below one of its parts), test every unit of the source for it (each
   registry, country, year or study arm), and show the lead the outliers before anything is built on them. A registry's
   table with children's ages mixed up at every cancer passed every check of reading, set part of a yardstick and held
   decisions of the lead for half a day; it was found only because the lead asked why a cancer of infants was common in
   adolescents. Keep the script in `reports/scripts/`.
6. **Before you recommend a value, compare it with what the project already holds on the same quantity,** and say the
   result in the form. A published best survival of 48 in 100 was recommended where the model's own countries recorded a
   middle value of 79; the lead chose it, and it was caught only before it was built.

## Further evidence, on request

Only for the parameters whose source the lead marked "look for more data" in the source review form, or that the lead
asked about in their own words (record it first in the row's `evidence_review` column: "requested by the lead on DATE").
It is opt-in: never search for further evidence on a parameter nobody asked about, and never change a value because of
what you find. **One parameter at a time, with `tools/evidence_review.py`**: the lead decides one before the next starts.

1. **Start**: `python tools/evidence_review.py start NAME` makes `reports/evidence/NAME/`.
2. **Search wide and keep a record** in `search.csv`: at least 3 different queries and 2 databases (PubMed, OpenAlex or
   Crossref through the reference lookup, registries, guidelines, the lead's own papers). Look for systematic reviews
   and primary studies of the same quantity, in the same population, risk group and time scale. Every record looked at
   gets a row, kept or not, with the reason. Never one paper because it came first. For a wide sweep, the lead may
   choose two smaller models on the same brief, merged by identifier, with the overlap reported (`AGENTS.md`, "Before
   a heavy step, offer the choice of model").
3. **Abstract each paper kept** in `papers.csv`, the same fields for each: design, population and n, setting, what was
   measured, its value and interval, the same converted to the model's quantity (and how), whether the full text or only
   the abstract was read, the location and a short quote, its quality with the reason, and **what speaks for and against
   it compared with the value in use**. Read the full text where it is open; never get round a paywall or a login. Every
   paper is looked up before it is cited.
4. **Propose** in `proposal.txt`: keep, replace Pn, scenario Pn, or something else, with the reason. Then
   `python tools/evidence_review.py check NAME` until it is ready.
5. **Walk the lead through it**: `python tools/evidence_review.py form NAME`, then `python tools/form.py open evidence-NAME`.
   The form shows the value in use and how wide the search was, then each paper on its own with its abstracted data, for
   and against, asking how it should count; then the decision, with the value in use always an option. Your advice is
   chosen; the lead changes any of it.
6. **Apply**: `python tools/evidence_review.py apply NAME` writes the decision (the value, interval, source, quote and the
   refitted distribution for a replacement; a row in `inputs/scenarios.csv` for a scenario; a row in `decisions.md`) and
   keeps the lead's view of each paper in `reports/evidence/NAME/review.md`. Words of the lead's own change nothing:
   settle them and ask again. `python tools/evidence_review.py list` shows where each requested parameter stands.
   If the lead decides a search is not needed after all, `python tools/evidence_review.py withdraw NAME --why "..."`
   takes the request back and records why; nothing else changes.

**Probabilities that share a state.** When several probabilities are shares of the same people and must add up to 1
(the branches of a chance node, the split of patients between stages), give them one joint distribution and not a
separate beta each: drawn separately, a draw of the probabilistic analysis can make them add up to more than 1. In
the table each such row has the distribution `dirichlet`, its weight (the count behind the share) and the name of its
set; every share is a row, the remainder included (`templates/parameters-columns.md`, "Shares that are drawn
together"). The input check tests each set, and the check of the probabilistic run calls
`kit_common.joint_draw_problems` on the draws. The weights come from the source's counts: where a source gives only
percentages, ask the lead for the number they rest on, and never make one up.

## The lead provides

The papers, guidelines and data files. Confirmation of each value.

## Gate 3

The lead signs the parameter table in a form (`tools/form.py`, `"gate": 3`, `"target": "reports/parameters.md"`). Start
it from `templates/forms/gate3-evidence.json`: the values as listed, the placeholders that remain, the ranges and
distributions, and what is waiting for someone's answer. The values themselves were gone through in the source review
and on the parameter page; this form signs the table as a whole and links to the page (`"documents"`). For an entry you
add, add a row to `reports/parameters.md` first. After signing, mark the rows the lead confirmed `confirmed` in
`inputs/parameters.csv`, with who and when. Placeholders may remain, but each is listed in the sign-off, and every result
that depends on one says so (on a dashboard, once per view: see `design/dashboard.md`).

## Reading what the lead shares

- A PDF's text is taken out with the computer's own tools, page by page, keeping the page numbers (on a Mac, PDFKit
  or Preview's text; elsewhere `pdftotext`): `tools/read_shared.py` does not read PDFs. A table whose names and
  values come out as separate blocks needs anchors: check a first, a middle and a last row against the page before
  using any of it. Older Word and Excel files (`.doc`, `.xls`) are read after conversion (`textutil -convert txt` on
  a Mac for `.doc`; ask the lead to save an `.xls` as `.xlsx`, or convert it with LibreOffice), and the conversion
  is said where the value is cited.
- Papers under a publisher's copyright go to `shared/papers/`, not saved with versions (`AGENTS.md`, "Sources have
  terms").

## Common mistakes

- A row added after Gate 3 was signed shown as confirmed by that signature (a script that marks every sourced row
  `confirmed` at once does this). A new row stays `proposed` until the lead confirms it.

- A probability used as a rate, or a rate as a probability.
- A data source used without testing it for what cannot be true (step 5 above).
- A value for one period used for another without conversion.
- Ranges for sensitivity analysis without a source.
- A value applied to a different or wider group than the one its source describes.
- A derived input (a dose equivalent, a conversion factor) recorded as a number without the rule that produced it.
  Build such tables from stated rules in a script, so a reviewer can change a rule and see the table change.

## With the Gate 3 form

Draft this stage's Methods section (in `reports/methods/methods-template.md`) and mark its key decisions; put both in
the form for "Fair as written" or "Change to" (`7-report.md`, "When it is written").

## Once Gate 3 is signed

A natural break: where the chat is long, recommend a new one and give the words that start it (`AGENTS.md`, "Picking
up and leaving off").
