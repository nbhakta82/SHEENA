# Dashboards and figures

First read `reference-dashboards.md`: open the reference pages it names and study them before building anything.

## Rules

- **The dashboard shows what the engine produced.** By default it reads result files. If it recalculates in the
  browser, that code is a second engine: it needs an automated test against the Python engine, run in the full check.
- **It shows the results the lead signed.** An older table left beside a newer one looks just as good, and a check
  that compares the page with the file the builder names cannot tell them apart. So once the lead signs, the record of
  results (`reports/results-of-record.csv`; `playbooks/6-analyse.md`, "The results of record") says which folder or
  file holds each reported result, the builder reads it from there (`k.of_record()`, `made_from()` for a table a script
  wrote for the page), and the check fails a result read from anywhere else.
- **One file, no server.** A static page that opens from a folder or a simple web host. Nothing is loaded from the
  internet: data, styles and chart code are inside the page.
- **Every figure can be traced.** Each table can be downloaded, and the Model and data view lists every input with its
  source and status.
- **The caution is said once.** A fixed footer bar on every screen carries the caution text the lead has worded (for
  example "Estimates for discussion, not for clinical decisions or quotation"), the state of the work, the version
  number and the engine fingerprint. The caution text appears nowhere else: not on cards, not in the header, not in
  the hero.
- **Each view says once where its numbers come from.** In the side panel, under "Where the numbers come from": which
  run the view's results come from (a full run, an uncertainty analysis with fewer patients per draw, a live run in
  the browser) and which open findings or placeholder inputs they depend on. A chart or table carries its own label
  only when it comes from a different run than the rest of its view. Live or approximate results say so once in their
  view, with their chance error. On a narrow screen the panel sits above the content, so this is still read first.
- **The footer shows the version number.** The page is built before it is saved, so it carries the number it will be
  saved as: one more than the last row of `versions.csv`. After the save that number is the last row, and the page
  must then be the very page stored under that version. A reader can tell which version they are looking at.
- **One model for the reader.** Every view shows the same version of the model. For a legacy model with corrections
  that is the corrected model. The model as built, and any figure as it was originally reported, are shown in the
  audit view only: they are evidence, not results. Do not offer the reader a "model version" setting.
- **No individual records in the page.** If the project has an approved exception to use patient-level data, the page
  still holds only a summary table (for example counts by sex and whole year of age). The file is searched for the
  records' values by the check.
- **Checked like the engine.** The full check opens every view in a headless browser and compares the numbers on screen
  with the result files. It also tests the rules above (see "What the dashboard check tests").

## How a dashboard is built

Three small pieces, all in the project. A new project starts with all three (placed from `templates/dashboard-*`):
write the project's views in `views()` of `dashboard/build.py` from the blocks it offers (tables read from a file,
lines, ranges, bars, points, headline cards, a hero, section headings, Markdown text, and blocks that follow a setting);
the page, the look, the header, the settings panel, the footer and the check come with them. In the walkthrough the
starter gave five checked views in about 80 lines of the project's own code, against about 2,400 lines written for
the Hodgkin example. Add a view the blocks cannot draw, a live view, and their tests, to the starter's files.

What the starter gives beyond tables and charts, each filled from a setting at the top of `dashboard/build.py`:
- **The header:** the lead's name for the model in capitals, a one-line subtitle, a pill saying what the page is, and
  a band under it saying which model and how many simulated people the results are from.
  The page's address always holds the open view and each setting that is not at its default
  (`#overview?scenario=lower-price`), so a reload, or the address copied from the browser's bar, opens what was on
  screen. There is no "Copy link" button (the lead, 31 December 2026: "it is redundant").
- **The strip above the header:** the same three links on every dashboard of the lead, at the right, ending where the
  header's logo ends: St. Jude Global, Observatory, Data library (`design/site-links.html` and `design/site-links.css`;
  `skills/house-style/SKILL.md`). Inside a page that shows several dashboards the strip is hidden: that page carries it.
- **Settings:** a view's `settings` is a sentence when it has none, or a list of `setting(...)`: selects in the side
  panel under "Reset all", each with the values that define the chosen option and a note. A `selected(key, {...})`
  block shows the variant the setting chooses. The build stops on a setting that no block follows, or a block whose
  variants are not the setting's options.
- **The run and the findings, per view:** `run=run_pill(run)` puts the kind of run in the side panel as a pill;
  `depends_on(view id)` names the open findings that view's numbers depend on, each in a few words. The words (`SHORT`)
  and the findings of each view (`VIEW_FINDINGS`) are kept in the builder, which stops when an open finding has no
  words or a view names a finding that is no longer open. Which finding touches which view is the assistant's
  reading: put it to the lead.
- **Numbers in sentences:** `said(value)` writes a number into a title, a "how" line, the hero or the band and records
  it, so the check can tell a number that was read from a typed one. A number in a sentence passes when the page's
  data or a source file holds it at the sentence's rounding; a whole number below 1,000 must be on the page itself
  (in a table, a card or a chart, or written with `said()`), because a small number stands in some source file by
  chance ("18 other original files" was typed, and passed while 18 was an input).
- **The footer:** the word DRAFT until Gate 5 is signed (`DRAFT`), the caution, the state, the count of open findings
  with a link to the audit view, the version with the day it was built, the fingerprint, and the mark. At 1440 px
  these share one line, which leaves about 45 characters for the state of the work once the caution is of ordinary
  length (the build prints a note when the two pass 150 characters together). The state is the part to shorten: it
  says in a few words where the work stands ("Draft for review", "Audit: corrections not yet signed") and leaves to
  the side panels what they already say (the run, the open findings, what a view depends on). The caution is the
  lead's wording and is not shortened to make room. On a narrow screen the footer wraps onto several lines in
  smaller type, with every part kept; the settings panel is folded there to one line with a button that opens it,
  so a long panel of a live view does not push the results down the screen.
- **On every chart** a "Save image" button (the chart as an SVG file that stands alone: its colours and its legend
  are in it); on every table "Download this table (CSV)", the tables inside a text (the methods, a report) included,
  each in a box that scrolls sideways with a note when it is wider than the screen.
- **On a phone** the side panel is one line that names the choices made ("Scenario: Lower price"), with a button to
  open it, and "Save image" sits under its card's title.

`skills/model-dashboard/SKILL.md` is the order of work for building or reviewing a dashboard, with a checklist of what
a model's dashboard should have and a tool that captures any page tab by tab (`capture_dashboard.py`).

| Piece | What it does |
|---|---|
| `dashboard/build.py` | Runs the engine or reads logged runs, gathers every number the page needs into one data block, and writes `reports/dashboard.html` |
| `dashboard/template.html` | The page: layout, styles from `design/tokens.css`, and the code that draws charts and tables from the data block. It adds and subtracts; it does not model |
| `checks/full/..._dashboard.py` | Confirms the page is not stale, that its data equal the logged runs, and that each view opens and shows the data |

Conventions that make the check possible:

- Every number written on the page goes through one function that records where it came from (a path into the data
  block), its value and its rounding. The check reads those three and compares.
- The data block carries the fingerprint of the engine, inputs, checks, reference results, dashboard source and
  methods source (`reports/methods/`), and the record of results where there is one. If it differs from the current fingerprint, the page is stale and the check
  fails. `tools/publish.py` also reads it (as `"fingerprint": "<64 hex characters>"`) and publishes the page only if
  it equals the fingerprint of the last full check.
- The page keeps its state (selected tab, scenario, filters) in one object that the check can set directly.
- Charts are drawn at the measured width of their card, so text stays the same size everywhere; they are redrawn when the window changes.
- Charts are drawn as plain vector graphics by a few short functions (stacked bars, lines and areas, intervals,
  histograms, horizontal bars). No charting library is needed for these, and none has to be bundled or kept up to date.
- The browser check uses Playwright. Where its own browser cannot be downloaded (for example on a network that
  inspects traffic), it drives Chrome or Edge already on the computer. Do not switch off certificate checks to get
  round a failed download.

## What the dashboard check tests

The starter check (`checks/full/30_dashboard.py`) tests the rows below except those marked "(the project adds
this)": those depend on what the project's page holds, so the starter cannot test them, and a page that needs one is
not covered until the project has added it at the end of `check()` and shown that it can fail.

| Test | Fails when |
|---|---|
| Not stale | The page was built from other files than the current engine, inputs, checks, reference results, dashboard source, methods source and record of results |
| The results of record (where the project has `reports/results-of-record.csv` with rows) | A result table (a `.csv` under `runs/` or `reports/`, other than the registers and logs) read from a place the record does not name, unless listed in `NOT_RESULTS` with the reason; a headline count of a signed report that is not on the page or differs there; a record that names a missing place or a run marked superseded or comparison only |
| Version label | The footer shows no version. Or the number is neither of these two: the next one to be saved; or a version already saved, with the page identical to the page stored under that version (so a save of records only, which leaves the page as it was, does not fail the next check) |
| The data can be read | A value in the page's data block that a browser cannot read (a missing value written as NaN, or infinity): the page would be blank while the build and a Python reader pass it. The build writes a missing value as null, drawn as "no value", and stops on infinity, naming the block |
| Every number is traced | A number on a card, a chart or a map that was not read from a file by `read()`, `rows()` or `value()` (it records the file, row and column; the check reads them again), unless its block is named in `UNTRACED_ALLOWED` with the reason. A table that names a column its file does not have, or a chart drawn wholly as "no value" |
| The release is read, not typed | The state of the work, the DRAFT tag or the caution differ from the signed Gate 5 record (`reports/release.md`); a page built after the release that does not say which version was released |
| Shown as in the file | A column shown with a display scale (a share as a percentage) that does not equal its file after scaling; a table's download that differs from what is on screen |
| Numbers | A number in the page's data differs from the logged run it came from, or a number on screen differs from the page's data or is rounded differently |
| Every view opens | A view gives a browser error, draws nothing, or shows an unfilled placeholder such as `{N}` |
| Layout | A view scrolls sideways at 1440 px or at 390 px (a phone). Wide tables sit in their own scrolling box |
| Caution once | The caution text is missing from the footer, or appears anywhere else |
| Footer on one line | At 1440 px the footer bar takes more than one line (a long state of the work pushes the version and the mark onto a second) |
| Numbers in sentences | A number in a title, a "how" line, the hero, a card's label, the side panel or the band is in no table of the page and in no source file. A count typed into a sentence passes every other test, because nothing compares it with anything (four were typed in one project and found only by reading). Whole numbers up to twelve are taken as words. The test finds a number that matches nothing; it cannot tell that a number which matches is the right one, so read the text of every view against the files as well ("Auditing a finished page", step 3) |
| The address keeps the settings | After a setting is changed, opening the page's address in a new window shows something else: a reload or a copied link would give a reader another result than the one on screen |
| The strip above the header | One of the lead's three links (St. Jude Global, Observatory, Data library) is missing, or a "Copy link" button is on the page |
| Saved image | The file "Save image" gives lacks the page's colours (a colour written as a style variable is black, or missing, outside the page) or the chart's legend |
| Every table can be downloaded | A table, one inside a text included, has no "Download this table" button or is not in a box that scrolls with a note |
| Panel folded on a phone | At 390 px the side panel is not one line with a button that opens it, or "Save image" sits above its card's title |
| Tables inside a setting | A table shown only when a setting is changed differs from its file: every variant is compared, not only the one first shown |
| Run labels | A view's side panel does not say which run its results come from, or does not name the open findings and placeholders they depend on; a card repeats its view's label; a card outside the audit view lists findings |
| No individual records (the project adds this, where it uses patient-level data) | The page holds a record of the patient-level data, or numbers equal to exact values of those records. Show once that it can fail: put the records back in a copy and the test must flag them |
| Methods (the project adds this) | A named heading of the methods section is missing, the text links to another file, or wording that should be gone is still there. Test for named headings, not for a count |
| Text in charts | In any chart, at 1440, 1024 and 390 px: text is cut off at the edge of its chart, overlaps other text, or has a line, curve or marker drawn over it. Pale grid lines behind a number do not count when the number has a white outline. Show once that it can fail. `tools/check_dashboard_layout.py` does this for any page |
| Links name something that exists (where the page has a row of "See also" links or buttons that open a view) | A link of the page names a view, or a setting and choice, that does not exist; a card of the contents names a section that is not there; a row of links holds none |
| Back returns, and a long text is walked (where the page has a long text view) | The list of contents lacks a section or does not mark the open one once; Next does not walk every section with the address following; after a move inside a view (Next, a card, a link) the browser's Back does not return to what the reader came from, or the focus is not on the new heading; a setting chosen on the page has no select there, or has one in the panel too; at 390 px the list is not behind one button "All ...", the panel stays open after a choice, or a button is under 40 px high. A test that finds nothing to press fails, not passes |
| First number on a phone (the project adds this) | At 390 px the first headline number is below the footer, "Read more" does not open the folded text, or the check found no number to measure (finding nothing must fail, not pass) |
| Audit tables equal the signed report (the project adds this, where the page has an Audit tab) | A table of limits or steps differs from the signed report it quotes (the count of parts met, the number of steps, both verdicts where the report gives two); the build stops on it |
| Footer mark | The footer bar does not end with the small mark "Built with SHEENA" exactly once, or the mark is anywhere else on the page |
| Controls (the starter tests the settings, Reset all, Save image and the downloads; the project adds the rest) | A control does not do what it says. Where the page has a live view: choosing a scenario shows its values; "Change these values" opens the live view on that scenario; moving a slider marks the scenario "Custom"; choosing a scenario again restores it |
| Settings change something | A setting shown in the panel of a view changes nothing visible on that view (test every view, not only the live one); or a view with no setting does not say so in its panel; or, on the live view, changing a dose, a rate or a filter leaves the result as it was |
| Compare view (if there is one) | It does not open on the stated pair of scenarios; a number on screen differs from the second engine called directly; an audited scenario is not shown to agree with its audited result; adding, renaming, unticking, reopening from storage or from a link fails; a name is shown as markup; more strategies than the cap are compared; its uncertainty analysis differs from the second engine called directly or stays on screen after the strategies change |
| Live view (if there is one) | With settings equal to an audited scenario, the live result disagrees with the audited one by more than chance |

Screenshot every view at 1440 px and 390 px after a change to the layout and look at them (in the walkthrough this
found a card label lower-cased by the project's code and a footer that took a fifth of a phone's screen). The check finds overflow
and wrong numbers; it does not find a page that is hard to read.

The full check must run on a computer that cannot reach files kept outside the project. Keep in `reference/` what the
check needs: small summary files, or compact extracts of large original files made by a script kept beside them. A
replay that needs the large files themselves is a separate script, run when they can be reached; the validation
report says when it was last run and on how many files.

Two layout faults to avoid: a rule that lets table columns break anywhere (`overflow-wrap: anywhere` on a card
squeezes columns to single letters), and a wide element in the header that makes the whole page wider than a phone.
The starter's tables wrap long text within a column at word breaks, keep numbers on one line, and, where a table is
still wider than its card, scroll inside their own box under a line that says so; text set as prose (the methods, the
validation report) uses the full width of its card. In a bar chart every label is shown whole, on two lines beside
the bar on a desktop and above it on a phone.

The look to follow is in `reference-dashboards.md`, "Traits of the look to match", with its style sheet
`observatory-look.css`. A worked example is beside SHEENA: the Hodgkin lymphoma late-effects project (built before
that look). It shows one embedded font (`design/fonts/`, with its licence), a left settings panel, cards with one title
style, and a fixed footer bar with the caution, the state of the work and the version.
The footer ends with a small "Built with SHEENA" mark (see `design/brand.md`); it is not a caution and is not repeated.

## Displaying results, or recalculating in the browser?

| | Display only (default) | Recalculate in the browser |
|---|---|---|
| What the reader can change | Choose among the scenarios, subgroups and analyses that were run | Move a slider to any value and see the result |
| Calculation | The engine only | A second copy of the model in the browser |
| What it needs | Run the wanted scenarios in advance | A parity test: the browser copy replays a set of simulated patients and must match the engine (below: counts and draws exactly, sums within a stated tolerance) |
| Suits | Patient-level models; anything for publication or audit | Cohort models; a few "what if" controls on a patient-level model once the main results are settled |

If the page recalculates: (1) the browser copy is ported line by line from the engine and kept in one file; (2) both languages
use the same random-number generator, so the check can compare every simulated person, not only averages; (3) the check also
shows it can fail (change one input in Python only and the comparison must flag it) and compares large runs statistically;
(4) every live result is labelled exploratory with its chance error, and when the settings match an audited scenario the live
view says, in words or a small card, whether the two are consistent; (5) the audited numbers stay those of the engine; (6) audited results and live runs are on separate
views, never in one chart; (7) the lead sets which controls exist, how far each slider goes and how live results are worded;
(8) if the engine draws its simulated people from individual records, the page draws from a summary table instead, and the
parity test gives the Python engine that same table, so the two are compared on the same people. Report what the summary
table costs (the engine with the records against the engine with the table).

**How close the browser copy must be.** Everything that is counted or drawn is identical, patient by patient: the
random numbers, the events and their times, the state at each step, every count. Sums of real numbers (costs,
life-years, QALYs) are identical where both languages compute them the same way, and otherwise agree to a relative
tolerance that the parity check states and the methods report: 1e-12 is the starting point. Two languages can round
the last digit of a power or an exponential differently, which gives differences near 1e-16 for one patient; a
difference that grows with the number of patients, or that is larger than the tolerance, is a difference in the
logic and fails. The tolerance is never widened to make a comparison pass: find the line that differs.

**A copy compiled from another language** (Rust or C, to WebAssembly) follows `playbooks/4-build.md`, "A browser copy
of the engine in another language": the Python engine stays the engine, the source and the compiled file are both in
the project, and the check proves the one was built from the other.

**A live view is the project's own to write.** The starters build a page that displays results; they hold no live
view, no block of controls for one, and no test of one. What they give a live view to hang on: the settings panel
(a view's `settings`), the page's address, which keeps every setting so that a copied link opens what was on screen,
the `html` block for the view's own drawing, the footer and the caution, and in the check the tests of layout, of
the footer and of the sentences. What the project must add: the copy of the calculation, the controls, the parity
check in `checks/full/`, a test that each control changes the result, and the labels that mark a live result as
exploratory. The check of numbers in sentences is given the page's own settings: a live view whose numbers are
computed in the browser has none to compare, so it passes an empty list of settings to that test and says so in a
comment; its numbers are tested by the parity check instead. The Hodgkin and hemophilia B examples each have a live
view to read before writing one.

## The settings panel

The left panel holds the settings that apply to the open view and "Where the numbers come from".

- The scenario, and under it the values that define it (doses, prices, ages).
- On views of audited results the values are read-only. If the page has a live view, a button opens it on that
  scenario. A page that only displays results has no such button and no sliders.
- On the live view the same values are sliders in the same panel. Once one is moved by hand the scenario shows
  "Custom"; choosing a scenario restores its values.
- A setting that does not apply to the open view is not shown. Do not show it greyed out.
- **Every setting shown must change something the reader can see on that view.** A control that only shades a table row
  looks broken. A view with no settings says so in its panel ("There are no settings on this tab; it shows audited runs
  exactly as logged") and points to the live view.
- **Fixed results beside results that follow a setting.** If a view shows the average over all strategies (fixed) and
  one scenario (follows the setting), put a header above the fixed cards that says they are fixed and why, and name the
  card that follows the setting ("Selected scenario"). A reader who changes a setting and sees a number stand still
  should know why before they ask.
- **A figure that needs a finer level than the saved run holds** (for example each scenario's result in every uncertainty draw, when the run saved only the regimen averages): run again with the same seed keeping the finer level, and make the build stop unless the new run reproduces the saved run (here: the regimen averages equal the saved ones in every draw, and the scenarios weighted as the model weights them equal the regimen averages). Say in the log that the run was made for this figure.
- **Say what a setting applies to.** A discount rate that applies to QALYs and not to life-years says so beside the
  slider.
- **Say what a comparison holds fixed.** For every setting that changes a strategy or picks a scenario, ask which
  consequences of that change the model cannot see, and say it in one sentence beside the control (the setting's
  note). A model that starts after cure, or that holds relapse, response or eligibility fixed, shows only one side of
  a trade-off: in the Hodgkin example the model begins ten years after diagnosis, so lowering a dose shows only
  gains, because the chance of cure does not follow the dose, and "every dose removed" loses no life-years. In the
  hemophilia B example a scenario changes only its listed inputs, on the same simulated patients. Write the sentence
  before the view is built. If what is held fixed could change the answer, tell the lead: it may be a question about
  the structure (Gate 2), not about the page.

## A view that compares the reader's own strategies

For a page with a live view, when readers want to build strategies of their own and set them side by side. First built
for the Hodgkin example (its "Compare" tab), on the pattern of the Scenarios tab of the lead's CHEMOSCALE page: a card for
each strategy with a tick box, "copy and edit", and an editor with a name and "start from a scenario".

- **A strategy is a named row of settings.** The reader names it, starts it from a scenario and changes values. Each
  card says what was changed from where it started ("anthracycline 300 → 150 mg/m²"), or which audited scenario it is.
- **Say, where the values are changed, what no strategy can change** ("The settings panel", "Say what a comparison
  holds fixed"). A reader who builds a strategy of their own takes its result as the whole effect of the change.
- **Every strategy follows the same simulated patients.** Run the comparator once, and each strategy on the same
  patients and chance numbers. Report each difference patient by patient, with its chance error, against a reference
  strategy the reader picks. Say on the page that chance error is not uncertainty about the inputs.
- **The function that runs several strategies is part of the second engine.** Test that each strategy equals its single
  run, and that a difference and its standard error equal the main engine's on the same patients. Show the test can fail.
- **Beside a strategy that is an audited scenario, show the audited result** and whether the live run agrees with it.
  Leave it out when a subgroup or a discount rate is set, because then the two are not the same thing.
- **Do not run again what has not changed.** A new name runs nothing. One changed strategy runs only that strategy.
- **Keep the strategies** in the browser's storage and in a link the reader can copy. A link can be written by anyone:
  check every value read from it, cap how many strategies it can hold, and write names as text, never as markup.
  Test with a name that contains markup, and with a link that holds nothing readable.
- **Cap how many are compared at once** (five in the example) and say so on the page.
- **Parameter uncertainty is run when asked for,** under the same draws for every strategy, and is labelled exploratory
  with its number of draws. An uncertainty result is removed from the screen when the strategies change.
  Three things are said on the page. *What is drawn:* the inputs the audited probabilistic analysis draws; where a
  strategy the reader built sets one of those inputs itself (its own dose, its own age at treatment), that input is
  held at the reader's value in every draw and the page says which were held. *The patients:* every draw and every
  strategy follows the same simulated patients (the same seed), so that a difference between strategies is not
  chance between patients. *What a few draws can show:* with 20 draws, report the range of the difference between
  strategies across the draws and how many draws favour each; do not report a 95% interval or a probability of
  being cost-effective, which that many draws cannot support, and say so beside the result.
- **The one-strategy view and the compare view share the settings that are not part of a strategy** (subgroup, number
  of patients, discount rate), and a button in the one-strategy view saves its values as a strategy.
- **The run label in the side panel follows the settings** (for example the number of patients chosen).

- **Text in charts is never crossed by a line.** Give every chart label a white outline, draw reference lines and grid lines
  before the bars and the labels, and put a label beside or above a line, not on it. Test it with a script that measures the
  position of every piece of text in every chart, at a desktop, a tablet and a phone width (see the table of tests).
- **A phone is a design, not a squeezed desktop.** The tabs become a "View" menu; the settings panel folded to a line that
  names the choice made, with a button to open it; the title of a card on its own line above its buttons; labels above the bars
  when they do not fit beside them; an axis title set on two lines rather than cut off; a note where a chart scrolls sideways.
- **Say what a code means where it is shown.** A short code on screen (a dagger for "dead", a relapse code, SCT) is written out
  in a note under the table or chart, and a code from the data (`Yes:late(1st)`) is never shown to a reader as it is.

## Auditing a finished page

Do this before a page is shown to the lead for review, and again after any change to the layout.

1. **Look at every view at 1440 px and 390 px** as screenshots, and at 1024 px for the views with charts. Look at the
   whole page, not the top: long views hide their problems at the bottom.
2. **Measure the charts.** `python tools/check_dashboard_layout.py PAGE --routes a,b,c --widths 1440,1024,390` opens each
   view and reports text that is cut off, text on text, and a line, curve or marker over a number. Run its `--self-test`
   once on a new computer. A project's own dashboard check should include the same measurement (the Hodgkin example's
   check 10 does) so that it runs before every save, not only when someone remembers.
3. **Read the text of every view for truth.** Dump the text of each view (`skills/model-dashboard/capture_dashboard.py`
   writes it, with a screenshot of every tab at every width) and read it against the run files: every
   number, every count ("26 plans" when 27 rows are shown), every statement about what is or is not in a figure. A
   statement that was true three versions ago is the usual fault. Take counts and percentages from the data, not from
   typing.
4. **Read it as the lead would.** Is every code spelled out? Is every column heading understandable without the methods
   section? Is there a sentence a reader could take as saying something the model does not say?
5. **Vary what the reader can vary.** Open every view with at least two scenarios, a short label and a long one, a large
   value and a small one: a bar at 98% and at 0.3%, a name of three words and of ten. Most layout faults show only for the
   extreme.
6. **Repeat on the published page**, not only on the local file, once the save has been published and the website shows
   the saved page.

## Independent review by another AI

The session that built a page reads it as its maker: it knows what each number is meant to be and what each control
is for. So, as the model has an independent review before Gate 4 (`playbooks/5-verify.md`), the dashboard has one
before the lead is asked to judge it. The rules every review in SHEENA follows (who, where, what comes back, the record) are in `playbooks/review.md`,
"When a second AI reviews, and how"; what follows is what is particular to a dashboard.

- **Who.** A fresh session running a different AI model from the one that built the page, given
  `playbooks/review-dashboard.md` and nothing of the conversation that built it. The lead's pairing: a page built with
  Fable or Opus is reviewed by Sonnet or GPT Sol; a page built with Sonnet is reviewed by Opus or GPT Sol. For any
  other builder, a model from another maker, or another model of the same maker. Start it yourself where your
  software can start a session on another model; where it cannot, ask the lead to open one and give it the page. A
  colleague may review instead. A reviewer that could not open the page in a browser and see its pictures has
  reviewed the text only: say so, and the review of the look is still to do.
- **When.** After "Auditing a finished page" above and a passing full check, before the page is first shown to the
  lead; before the page first goes on a website, where anyone can open it (`tools/publish.py` refuses that first
  upload until a review, or the lead's decision to go without one, is on record); and again before Gate 5 only if a view
  or a setting was added or removed, or a claim, a caution or a limit changed since the last review. A rebuild that
  only brings in new numbers, or a cosmetic change (`skills/model-dashboard/SKILL.md`, "Changing a page that is
  built"), does not need one; nor does anything after the release while the engine and inputs are as released. The review before the page goes public covers the brief's part "Before the page goes public" as well.
- **What it covers.** Accuracy (numbers, counts and statements against the files), bugs (every control on every
  view), clarity (what a reader who has not seen the model would take from each view), look and feel against the
  reference pages, use on a phone and a tablet, and what a reader would look for and not find.
- **What comes back is a set of claims, not results** (`AGENTS.md`, "What a helper agent reports"). Enter the brief
  and what came back in the activity log (`python tools/log.py helper`). Check each finding yourself, by looking at
  the picture or running what the reviewer ran, before acting on it.
- **Every finding is dealt with, none left undecided:** shown not to hold (say what was looked at or run); fixed, the
  page rebuilt and checked, and, where a test could have caught it, the test added to the dashboard check; a choice
  for the lead (a missing view, a wording, a look the lead may prefer), put to the lead in the Gate 5 form with your
  recommendation; or not done, with the reason. A wrong number or a statement the model does not support is fixed
  before the page is shown to anyone.
- **The reviewer writes its report to a file** (`work/review/report.md`) before it answers, so that a session that
  ends in an error has still left its report (the first trial's did: the link to the reviewing model failed after
  the report was written). A report found that way is used, and the record says the session ended in an error.
- **Record it** in `reports/review/dashboard-review-vN.md`, N being the version the reviewed page would be saved as:
  the reviewer (the model, or the person), the date, who chose it, what it was given, whether it opened the page and
  saw the pictures; its report as it came back, unchanged; and a table of the findings with what was done about
  each. The full check notes a dashboard that has no such record. The Gate 5 form has an entry for it ("Dashboard
  review"): who reviewed which version, how many findings, how many are left for the lead, or that it was not done
  and why.
- **The lead may release without one** (no second model at hand, a page for the team only). That is the lead's
  choice, made in the Gate 5 form ("Not reviewed", with the reason in its comment, which goes into the release). Never
  name a review that did not happen, and do not count your own checks of the page as one.
- The review does not replace the dashboard check, your own audit of the page, or the lead's reading of it. It finds
  what the maker no longer sees.

## Layout

Header with the model name and the state of the work, on one compact row. Tabs in two groups (the results; the evidence
and methods) divided by a thin line, moved between with the arrow keys, Home and End; on a phone (up to 860 px) a
"View" menu instead. A settings panel on the left, on the views that have settings, and no empty column on the others. Cards for the
headline numbers, then charts, each with a title that states what it shows and one sentence on how to read it. A fixed
footer bar with the caution, the state of the work, the version number and the engine fingerprint. Colours, type and
spacing come from `tokens.css`. The page must read without sideways scrolling on a phone.

**Tab order.** The results first; then the evidence, in this order: **Methods**, **Model** (the structure and its values),
**Compare models** (where there is one), **Audit** (where the page has one), **How AI was used**. The lead set this order on the Global Childhood Cancer page
(20 December 2026) after finding that inputs shown above the structure of the model made no sense to a reader, and put
Compare models after the Model (29 December 2026).

**A control that decides what the tab shows is on the page, at the top of the tab,** in a bordered box with a large
select (a country, an input), not only in the settings panel: a select in the panel was not found, and a phone folds the
panel. The panel then says where the control is. On a phone every button and link a finger must hit is 40 px high, the
first headline number is above the footer at 390 px, opening text folds to its first sentence with a "Read more", and the
files' fingerprint is left off the phone's footer. The settings panel opens with one plain line on where the numbers
come from, and the runs, files and open findings sit behind "Details".

**Do not make a reader work out that a control exists.** A drop-down was not seen as one (a lead said the Methods tab
did not make clear that its drop-downs could be used). Where a page has a list of sections, show them, as below.

### A long text view (the Methods)

A text of more than a few screens is read one section at a time, never as one scroll:

- a **contents list** always in sight (beside the text on a wide screen, with the open section marked; behind one button,
  "All sections", on a phone), in groups with a heading each;
- the first section, "Start here", shows **a card for every section** with one line on each;
- every section ends with **Previous and Next**;
- each move **makes a step in the browser's history and puts focus on the new heading**, so that Back returns to the
  section the reader came from; and an address names the section;
- each step of the model shows **its own inputs and links to its results**, and the results tabs link back to "how this
  is calculated" (a row of "See also" links; a link names a view and a setting, and the check tests that both exist);
- a note under the contents list says whose words these are and whether the lead has signed them.

It is in the starter and opt-in: a page that does not use it is unchanged. In `dashboard/build.py` write a `methods_view()`
with these helpers (the self-test of `templates/dashboard-check.py` holds a small one, `SCRATCH_METHODS`):

- `section = setting("section", "Sections", [(key, label, [], group), ...], kind="menu")`: the sections are its options, each
  under a group heading; the panel draws a list of contents, `view(..., settings=[section])`;
- one `selected("section", {key: block or None, ...})` for each place a section fills (its text, its table, its links);
  `None` where a section has nothing there. `defaults()` stops the build on a section that is missing;
- `contents("section", title, [(group, [(key, label, one line), ...])])` on "Start here", `pager("section", [(key, label), ...], key)` last,
  and `related([(words, "view?setting=value"), ...])` to the results ("scenarios?scenario=lower%20price");
- a choose-first control goes on the page: `setting(..., place="page")` and `picker(key, label)` as the first block of the view.
The starter check (`navigation_check`) then walks the list, Next, Back, the cards and the links; "Reset all" leaves the open section.

Body text 14 px. A wide table keeps its row names in sight as it scrolls, and its numeric headings are right-aligned
over their numbers. A drawn diagram is shown at its drawn size in a box that scrolls, never shrunk. One colour per
strategy on every chart, kept by the strategy's name (`COLOURS`), not by its row. A reference line never crosses a value
label. Words the reader may not know are in a glossary opened by a tap or the keyboard, not by hovering. Where views
show results from runs of different sizes, each figure says its run's size. File values are shown in plain words
(`PLAIN`). A page framed inside another (two models on one site) hides its own title row. The settings for all of
this, and the blocks that carry them, are in the starter's own description (`templates/dashboard-build.py`). They were
proven on the hemophilia B pages (`Development log/9-dashboard-best-practices.md`, section K).

State on the first view, in a sentence, what the scenarios assume about the patients and their treatment (for example
the risk group and schedule), and repeat it under the scenario setting.

## The structure and its values: the view every dashboard has

Every dashboard has one view the lead does not have to ask for: **Structure and parameters**. It shows the picture
of the model's structure with every value of the model beside it, by type, each value as the parameter table holds
it, with its unit and range, its source, and where it stands in a reader's words (confirmed; proposed, not yet
confirmed; placeholder: no source yet). A reader points at a value to see where it acts in the model, and chooses a
state or a move, in the picture or in a list, to see only its values. It is there so that a reader can see what the
model is made of without asking: which numbers drive which step, where each comes from, and which are still
working values.

- It is the lead's parameter page (`tools/parameter_board.py`) in a form for reading: nothing on it opens a form or
  names a next step for the lead.
- The starter builds it (`structure_view()` in `dashboard/build.py`, from `inputs/structure.csv` and
  `inputs/parameters.csv`), and it appears as soon as the project has a structure, before any value or result
  exists. Keep it when the starter's example views are replaced with the lead's own; give it the place among the
  tabs that suits the page, after the methods (see "Tab order" in "Layout").
- A value is placed on the picture by its `applies_to` in the parameter table (`templates/parameters-columns.md`).
  A value with no place is listed and says so: fill the column in rather than leave a reader guessing.
- The check compares its values with the file cell by cell, the picture with the moves in the structure table, and
  tries it in a browser: choosing a place must show its values and light it. A page of a project with a structure
  and no such view fails the check.
- It may be left out only by the lead's decision (a model whose inputs may not be shown), written in `decisions.md`;
  the check's setting `STRUCTURE_VIEW` is then set to `False`.
- The picture comes first, with its values in groups that stay closed until pressed (or until a place is chosen), so that
  on a long model the values do not push the picture out of sight. Settings of a fitting search sit in a closed group of
  their own, not among the values of the model. Every place with no value of its own says what sets it, so that choosing
  it is never a dead end ('No value matches this choice'). Inputs that differ by country come below the picture.
- The chart-label rule (dark text, a white outline) is scoped to charts and leaves the structure picture alone, whose
  white labels on dark boxes are otherwise drawn dark and outlined.
- The picture is the one the structure tools draw. Where the lead approved several pictures (one for each stratum
  or strategy), this view still shows the whole table in one picture; show the approved pictures in the methods.

## How AI was used: the other view every dashboard has

Every dashboard has a second view the lead does not have to ask for: **How AI was used**. It is short, and it holds
no result of the model:

- **In short:** five lines: what the AI did, which AI, who checked its work, what was not done about the AI itself,
  and where the project stands against NICE's draft framework.
- **Who checked the AI's work:** a table of what was checked, by whom, and whether they were independent of the AI.
- **The lead's statements, and the full report:** once Gate 5 is signed, why AI was used and what was given to the
  AI, as the lead signed them; and where the full report is (`reports/ai-use-report.md`, with its PDF).

The starter builds it (`ai_view()` in `dashboard/build.py`) from the project's records, through
`tools/ai_use_report.py`, the tool that builds the report (`playbooks/7-report.md`, "The report on how AI was used"):
the two cannot disagree, and nobody writes either. It shows the records as they stood when the page was built and
holds no count that changes with each check run. Keep it last, after the model view, when the other views are
replaced with the lead's own. The check fails a page without it (unless `AI_VIEW = False`, the lead's decision,
recorded in `decisions.md`), a page whose view claims that the work meets a guideline, and, once Gate 5 is signed
as a release, a page built before the signature, since the lead's statements are not yet in it. Like the report,
it says what was done and never that the work "complies".

## Views to choose from

Pick the ones the question needs, beside the view of the structure and its values. The lead chooses them when the
dashboard is planned and confirms them at Gate 5.

| View | Shows | Model types |
|---|---|---|
| Overview | Headline results for each strategy, the preferred one, and a table of every scenario | all |
| Decision tree or structure | The diagram or the table of moves, with what drives each. The view above covers a model in states; a decision tree is drawn by its own tool | all |
| Over time | Survival, state occupancy, deaths by cause, cumulative cost and QALYs | cohort, patient-level |
| Events and late effects | Who ever has each event, age at first event, events per person | cohort, patient-level |
| Simulated individuals | One line per simulated person; distributions across people; results by patient group | patient-level |
| Costs | Cost by category, by year, and who pays | cost-effectiveness, budget, forecast |
| Scenarios and sensitivity | Tornado chart, policy scenarios, subgroups | all |
| Uncertainty | Intervals and distributions across draws; chance error shown separately from input uncertainty; how many simulated people are enough; cost-effectiveness plane and acceptability curves | probabilistic analysis |
| Year-by-year table | The table for one strategy, with its audit sum, downloadable | cohort, patient-level |
| Validation or audit | Model against each target or reference, the checks run, the null tests (which were considered and which the lead decided apply; the result of each; for one that did not pass, what an untreated patient loses against the comparator, what it was made of, and what each structure gives), the findings with what was decided on each. For a legacy model: the model as built, what each correction changes, and figures as originally reported, shown here only | all |
| Geography | Map and country or region tables | multi-country analyses |
| Model and data | The methods section in full as one page (`playbooks/7-report.md`): the model in one page, how it works, the decision register, and the reference tables with every input, its source and status | all |

Views that only a patient-level model can offer are worth including, because they show the reader why the model is
built that way: individual life courses, the spread across people behind each average, and results by patient group.

## Figures for papers and slides

Same colours. One message per figure. Direct labels where they fit instead of a legend. Uncertainty shown as a range.
Export as vector graphics. The rules for every figure and page, and the check that measures them
(`python tools/check_look.py FILE`), are in `skills/house-style/SKILL.md`.
