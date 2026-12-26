# Route: audit or update a legacy model

**Purpose.** Understand an existing model, rebuild it faithfully, and only then change it.

A legacy model may be a TreeAge file, R or other code, or an Excel workbook, with or without saved results.

**TreeAge is not needed to read a TreeAge model.** A `.trex` file is a text file (XML). The assistant extracts the
tree, the states, the variables, the trackers, the tables and the distributions from it directly. Start from
`templates/treeage-read.py` (copy it to `reference/treeage/`): it lists, per file, the strategies, every variable
defined at the root and lower in the tree, the distributions, the tables (with a fingerprint of their values), the state
and transition rewards with their Init, Incr and Final parts, the terminations and the discounting settings, and with
`--compare` every difference between two trees (two versions, or a base case and its reduced-cost copy). It comes from
the reading done in the hemophilia B audit. Extend the copy for the project; anything it does not recognise it lists,
never skips. TreeAge is needed only to run the model again.

**Before a TreeAge licence ends,** run each legacy model worth keeping one last time and export its results for
every simulated patient, at each discount rate used. Those files are the reference the rebuilt model is tested
against, and they cannot be made later without the licence.

## Steps

1. **Collect.** Put the original files in `legacy/`. They are never edited. Find them first (see "Finding and copying
   the files" below): the newest code, or the code that made the results, may sit in a folder with another name. Ask
   the lead which version produced the published or reported results, and for any saved outputs, in one form
   (start from `templates/forms/legacy-materials.json`; its introduction is written for the case where the lead has
   already named a folder and you have listed and copied it first, as "When the lead points to folders" below says.
   Where the lead has named none, take that sentence out: the form is then how the files reach you). Its folder boxes let the lead point to folders instead of
   dragging files: read each one with `python tools/legacy_files.py inventory`, then copy with `legacy_files.py copy`. Include the scripts that turned the raw results into
   the reported tables and figures; they are part of the model. Ask also for what surrounds the model: slide decks,
   draft tables, abstracts, the workbooks in which doses or inputs were derived, earlier versions in other software,
   and the guideline or protocol the inputs describe. They often hold the sources, the intended values and the
   reported numbers that the code does not. Ask where the original output files are. They may be too large to copy:
   keep small summary files in `reference/`, leave the large per-patient files where they are, and replay them from
   a local copy made when needed. A copy of large files made for a replay goes outside the project (the project is
   saved whole at every version) and outside synchronised folders; write where in `STATUS.md`. Ask for the publication
   and its supplement. The files the lead supplies are kept with the legacy files, as sources, if their terms allow
   and the lead agrees; they are never published with the project, and their text is not copied into the project's own
   documents (`3-evidence.md`).
   Find out how long the legacy analyses took ("How long the legacy model took", below).
2. **Read.** Extract the structure (states, transitions, trackers, strategies), the parameters and tables, the
   conventions (cycle length, discounting, rounding of age, first and last cycle), and how the results were produced.
   Put the structure in `inputs/structure.csv` and draw it (`python tools/draw_structure.py`). For a TreeAge file,
   `templates/treeage-read.py` also writes the states and moves it found in the columns of `structure.csv`
   (`structure-FILE.csv`, drawable as it is) and an outline of the tree (`outline-FILE.md`): a first reading to check
   against the file, not the structure itself. Give every value read from the code its file and line
   (`Main.R:10`); `python tools/legacy_files.py refs` checks every such reference in the project's tables and reports
   against the files in `legacy/`, and the full check runs it. Write the rest up in
   `reports/legacy-description.md` in plain language, under the headings of `templates/legacy-description.md`. The lead
   and the clinical experts correct both. Set the publication beside the code: every published input in
   `reference/publication/published-inputs.csv` and every published result to be reproduced in `published-results.csv`
   (columns in `templates/publication-and-versions-columns.md`).
3. **Compare the sources with each other.** Where there is more than one version (for example TreeAge and an R port,
   or one copy of the code for the base case and another for the uncertainty analysis), compare the code and every
   input file of the two, and list every difference in values and rules, one row each in
   `reports/version-comparison/differences.csv`. Do not decide which is right. Say for each row how it is known: a
   command showed it, or it was read in the code.
   The table is written for a version of record set against one other version. Where several variants are each of
   record (the same model for eight sites, each with its own file), a table with one row for each value and one
   column for each variant says more: write that table beside it, made by a script from the files, and say in
   `differences.csv`'s place which table holds the comparison. The rule is the same: every difference listed, none
   judged.
   The table of published against coded values (`reference/publication/`) is written for one publication and one
   state of the model. Where the authors left several drafts that fit different states of the model, keep one table
   for each, named for its draft, and say which state of the model each is compared with.
   **Confirmed against the authors' own files.** At Gate 3 of an update, a value found in the authors' working
   files as the model holds it, where the paper they name was not opened (the lead's decision, or a publisher's
   notice), is not confirmed against its source. Leave its status `legacy`, name the authors' file and place in its
   `source`, and write "found in the authors' file; the publication named was not opened" in its notes; the lead
   confirms it, or asks for the publication to be read, row by row or by source in the source review.
4. **Rebuild** the engine following `4-build.md`. Differences from step 3 that change results are built as named
   settings, so the engine can be run as either version, except where a difference in structure is too large to build
   within the audit's scope; "When two versions differ in many places", below, says how each kind is handled. The default is the version the lead names as the one of record (the one that
   produced the reported results). If the lead has not named one, there is no default and every run must name the
   version it used.
5. **Reproduce.** Use the strongest reference that can be had, in this order. Keep it in `reference/`, with the
   script that made it and a note of the software versions.
   - **Run the legacy code yourself, unchanged,** if it is in a free language such as R. Copy it to a working folder
     (a folder named `work`, for example `reference/work/`, is for files that can be made again: it is left out of the
     fingerprint that the check and the save compare)
     and substitute only what must be (a folder path, the number of patients); list each substitution. Old code may
     fail on current package versions: report it, do not patch the logic. Save the result for every patient. Use the
     version of the software the original run used where it can be had ("Running an old version of R", below). Time
     the run and enter it in `reference/legacy-times.csv` as `run in this project`, with its number of patients.
   - **Replay it.** If the legacy random numbers can be regenerated (`tools/r_random.py` does this for R), feed them
     to the rebuilt engine so that it follows the same simulated patients with the same chance events. Every patient
     must then match on every tracker. Where the original output files still exist, replay those at their full size:
     that compares the rebuilt model with what was actually produced, not with a fresh run of old code. Mind the
     version of the original software (R drew `sample()` differently before version 3.6). Read the original files
     from a local copy proved against its source, and check the number of rows of every file read: a read across a
     network can stop early without an error. Replaying every original file of a large analysis can take days (the
     hemophilia B uncertainty analysis held about 400 GB); estimate it first, and past 4 to 6 hours put the choice to
     the lead (`6-analyse.md`, "Long runs"): a random sample of patients from each file, a random sample of files, or
     the replay run on a cluster near the files.
   - **Compare on averages** with `tools/mc_compare.py`, outcome by outcome, as described in `5-verify.md`. Do this
     even after a replay: it tests the engine drawing its own random numbers, which the replay does not.
   - **Compare the reporting.** Run the legacy summary script on the legacy results and compare its table with the
     engine's summary of the same patients. If the script is too costly to run (hours, or more memory than the
     computer has), time a small case and tell the lead. Working its rules out again in your own script is a different
     test: it tests your reading of the script. It may stand in only where the tables the script itself wrote at the
     time still exist and your tables equal them cell for cell. Say which was done, and list "the summary script run
     unchanged" as not done, with the time and memory it would need.
   - If the legacy model cannot be run (TreeAge without a licence, lost code): use saved per-patient results; ask
     whether a colleague can still run it and export them; otherwise test against the published summary results,
     which is a weaker test, and say so, and rely more on the other steps of the ladder.
6. **Report** to the lead: what reproduces, what does not, each difference found and what it changes in cost and
   outcome. Give each finding a number and a row in `reports/findings-register.csv` (the template is
   `templates/findings-register.csv`; its columns are explained in `templates/findings-register-columns.md`), and
   describe it in `reports/legacy-description.md`. The lead decides each one, with the colleagues who built the model
   where possible.
7. **Audit ends here.** For an update, continue with `1-question.md`: confirm the question, then change structure or
   evidence through the gates. **The order of an update.** Steps 1 to 3 (collect, read, compare) always come first:
   they describe the legacy model and build nothing, and Gate 1 cannot be put to the lead without them. Then either
   order is sound, and the lead chooses: reproduce the legacy model first (steps 4 to 6) and sign the gates of the
   update after it, which is the default and keeps "what the old model gives" apart from "what we changed"; or sign
   Gate 1 and Gate 2 first, where the lead already knows the update wanted and the legacy model is its starting
   material, and reproduce before Gate 4. In both, nothing of the update's own engine is built before Gate 2 is
   signed: an engine built at step 4 reproduces the legacy model as it is and approves nothing (`4-build.md`,
   "Purpose"). Write the order chosen in `decisions.md`.
   **Results of the legacy model that turn up later** (a workbook in a folder shared after Gate 1) are a new
   reference: record where they came from, compare the engine with them as in step 5, and enter them at the gate in
   progress with a row in `decisions.md`. Do not carry "no reference results" from Gate 1 into later gates' forms as
   a fixed entry: a fixed entry cannot be corrected without signing every form that shows it again. If the comparison
   changes what an earlier decision rested on (a structure approved as reproducing, a correction sized against the
   wrong result), that decision goes back to the lead with the comparison; if it does not, say so in one line. Keep the reproduction as a permanent check, so it is clear that later differences come
   from the intended changes.

## When the lead points to folders

When the lead points to one or more folders (a "folders" box in a form, or in their own words), do the whole first
reading before asking anything else, and give back what you found in one place:

1. **First check the folders fit the project.** Compare each folder's name and a first listing with the model named at
   set-up and with what is already in `legacy/`. If one looks like another model (another disease, another project's
   folder), say so in one line and ask before reading further; copy nothing until the lead answers. The lead may mean
   it (a related model that supplies inputs): record why in `decisions.md`.
2. **List everything:** `python tools/legacy_files.py inventory FOLDER --out reference/inventory.csv` for each folder.
   Copy what the model needs with `legacy_files.py copy`; leave large outputs where they are.
3. **Take out what can be read:** `python tools/read_shared.py FOLDER` (code, slides, workbooks, documents, TreeAge files).
   Then read the code and the documents yourself; the tool is a reading aid.
4. **Write what is known:** the structure into `inputs/structure.csv`, drawn with `python tools/draw_structure.py`;
   every parameter into `inputs/parameters.csv` with its location (file and line) and the quoted line, status `legacy`
   for values read from code; the rest into `reports/legacy-description.md`.
5. **Write what was found:** `reports/folder-review.md` (from `templates/folder-review.md`): the inventory summary, what
   is known and how, what is missing and who could fill it, and what could not be read.
6. **Show it to the lead in one form** (start from `templates/forms/folder-review.json`): the structure pictures in its introduction, the known and the missing as
   entries (is the reading of the structure right; who can fill each gap), and the name of the file that holds the full
   inventory. A form's introduction is plain text: a Markdown link in it is shown as typed. Pictures go in
   `"figures": [{"file": "reports/NAME.svg", "caption": "..."}]`.
7. **Then each source, not each parameter:** write `reports/source-review.csv`, one row per file the values come from
   (a big code file: one row per block, such as one equation). For each: what the file is, what it holds (described for
   a person, not listed value by value), the names of its values in `inputs/parameters.csv`, how the model uses them,
   and, where you are not sure, questions for the lead. Every parameter belongs to exactly one row; the tool refuses
   otherwise. Then `python tools/source_review.py form`, opened with `tools/form.py`. For each source the lead answers
   "Yes, this is correct", "Yes, and look for more data on it" or "Something is wrong or missing"; nothing is chosen for them; your questions are entries of
   their own. Write the answers back with `python tools/source_review.py apply`: the values of a confirmed source are
   marked confirmed; fix what the lead says is not right and show it again.
8. **Further evidence only where asked:** `playbooks/3-evidence.md`, "Further evidence, on request".

The same steps apply on the new-model route when the lead points to material in the Gate 2 materials form.

## Finding and copying the files

- **Search, do not assume.** List the whole area the lead points to, not only the folder named: older code, newer code
  and the code that made the results may sit in folders with other names (a person's name, "Debug", a country).
  `python tools/legacy_files.py inventory FOLDER --name "MAIN_SCRIPT" --name "*.trex" --out reference/inventory.csv`
  finds the copies of the named files anywhere under that folder and groups copies with the same content. It says so
  if a folder was too deep to be entered; search those too. Leave out folders of job logs (`--skip`): listing
  thousands of small files can stall a network drive. Run it a second time without `--name` and with
  `--hash-up-to-mb 0` on the folders of outputs: that lists every output with its size and date, which the next
  section needs.
- **Keep the dates.** The date a code file was last changed and the date an output was written show which code made
  which output. A copy can lose them; the inventory and the manifest keep them.
- **Copy with proof.** `python tools/legacy_files.py copy SOURCE legacy/NAME` copies, then compares each copy with its
  source and lists it in a manifest with its SHA-256. The copies are read-only.
- **Tidying the originals.** `legacy/` is never edited: no file in it is opened for writing, and nothing is renamed or
  moved on the assistant's own initiative. If the lead asks for the originals to be tidied (folders with clearer
  names, copies of the same version put together), move them with `python tools/legacy_files.py move legacy/OLD
  legacy/NEW`: each file's SHA-256 is taken before and after, it refuses a place that exists, and it checks the new
  name afterwards; every move goes into `reference/legacy-moves.csv`. Nothing is deleted, even an exact duplicate,
  without the lead's say-so for that file. Record the lead's request in `decisions.md`, and correct any path to the
  moved files in the project's pages, scripts and `reports/legacy-description.md` in the same step.
- **Ask the lead** for the names the project went by over the years and the people who worked on it. They are what to
  search for.
- **Copy early from a network share.** At the start, list every file on the share the audit will need, with its size.
  Copy what fits the disk with `legacy_files.py copy` (in one audit, 84 one-way files of about 105 MB each, about
  9 GB); for files too large to copy, sample them early. Plan for the share disappearing: in that audit it was
  unmounted early in the day and never came back, which blocked the replays and two tables for the rest of the day.

## Which version produced the published results

The audit needs a version of record: the one that produced the results that were reported. Find it with evidence, in
this order, and write what each step showed in `reports/legacy-description.md`.

1. **Ask** the lead and, through the lead, the authors.
2. **Group the copies** by content (the inventory). Identical copies are one version.
3. **Read the dates.** An output written before a code file was last changed was not made by that code as it stands.
   Dates only suggest. Run each candidate copy briefly: a copy that cannot run with the parameter file it was paired
   with did not make the outputs. Where the code writes intermediate files (drawn parameter tables, logs), stop the run
   right after they are written and compare them with the originals: a cheap test of both the code version and the R
   version (in one audit it settled which R version drew the uncertainty analysis in 40 seconds, against hours for a
   full run). Where cluster jobs were split across software versions (draws 1 to 500 with one R version and 501 to
   1,000 with another, read from the job scripts), test at least one job from each group.
4. **Compare the inputs.** For each version, set its values beside the published ones
   (`reference/publication/published-inputs.csv`; with more than one version, one pair of columns for each, as
   `templates/publication-and-versions-columns.md` says). A version whose headline inputs differ from the publication's did
   not produce the published results as it stands.
5. **Compare the results.** Set each stored output and summary table beside the published tables, cell by cell, by
   script (`published-results.csv`). Where a version can be run, run it and compare. Compare a stored summary at the
   precision it was written: a file written to 7 significant figures is compared at 7 significant figures, not by Monte
   Carlo error. Where the legacy summary script cannot be run, recompute each measure exactly as that script defines
   it, oddities included, and register each oddity as a reporting finding.

Then say which of these holds:

- **One version matches.** It is the version of record.
- **Several match.** Say which, and what differs between them that the published tables cannot show.
- **None matches.** Say so plainly: it is a finding, and often the most important one. Give the nearest version, what
  differs, and each published number "not reproduced by any version held". Do not adjust anything to make a version
  match. The lead names the version the audit will take as its version of record, the decision is recorded, and the
  question goes to the authors.

### When none matches: rebuild the published run step by step

This finds what the authors did, without changing the version of record.

- Start from the nearest version and setting. Add the known differences one at a time, cumulatively (the code as built,
  then the price rule, then the published inputs, and so on), on the same simulated patients. After each step compare
  every published cell by script, into `reports/validation/published-steps.csv`.
- Accept a match only when every cell, for every strategy, on both costs and effects, is within Monte Carlo error or
  the published rounding.
- Before accepting it, also test each remaining known difference on its own from the matching step. A near-match after
  one change can be two larger differences that cancel; in one audit this gave a wrong answer an hour before the right
  one.
- Record a match as "reproduced with settings X", not as a correction: the settings say what the authors did, not what
  is right. Any change to the model is still a finding the lead decides.
- Usual suspects: the discounting formula (compounding per cycle against an effective annual rate); half-cycle
  correction; the start age and horizon; how one-off costs are charged and discounted; inputs printed in the paper
  against inputs in the code; a different program (TreeAge against R).

## When two versions differ in many places

A comparison of two versions can give dozens of differences. Every one is listed
(`reports/version-comparison/differences.csv`); they are not all built the same way.

| Kind of difference | How it is handled |
|---|---|
| Values | Rows in a table of the other version's values. One setting, the name of the version, switches the whole set |
| Rules (a formula, an order of events, a condition) | Each is a named option in the engine; the version setting switches on the list that belongs to that version |
| A question the lead must answer on its own | Its own named setting as well, so it can be switched alone and its effect measured |
| Structure (other states, other strategies, other events) | Not forced into one engine at once. Build what the audit's scope needs; list the rest as "not built", with the reason, and record a finding. Reproducing the other version in full is its own piece of work with its own reference results |
| Reporting | Handled in the summary code, with both ways reported |
| Cosmetic (comments, names, layout) | Listed, marked "cosmetic", nothing built |

Measure the version setting as a whole first, on the same simulated patients. If it changes results, find which
differences matter by switching halves of the list, then single items. Put the plan to the lead before building it.

## How long the legacy model took

The lead needs to know what the analyses cost before and what they will cost now. Record the legacy times in
`reference/legacy-times.csv` (columns in `templates/times-columns.md`), one row for each timed piece, each saying how
the time is known. `python tools/time_report.py` sets them beside the rebuilt engine's times.

Where to look, strongest first:

- **Job logs of a cluster.** The scheduler writes the processor time, the time on the clock and the most memory at the
  top of each job's output. `python tools/time_report.py joblog FILES --analysis "base case" --software "R 3.5.1" --add`
  reads them (LSF). A file often holds several tries of a job; the tool keeps the last completed one and shows the
  rest. Name the files you want; do not list a folder of thousands of logs. For an analysis of many like jobs, read a
  few, enter one row with the number of jobs in `jobs`, and say in the note how many were read.
- **Times printed by the code** in its output (a start and an end line).
- **The authors' notes** and what they remember. Record who said it.
- **The dates of the output files:** the first and the last file written bound the time of a set of jobs.
- **A run of the legacy code in this project,** timed. A small run scaled up is an estimate: mark it `scaled` and say
  from what. Old code often slows more than in proportion as the number of patients grows.

Record the size of each timed piece (patients, draws, strategies), or the time cannot be compared with anything.
Job logs hold the names of the people who ran the jobs. Leave the folders of job logs out of what is copied into the
project (`--skip`); read the times from where the logs are, or from a copy outside the project. The tool keeps the job
number and the date, not the user.

## Running an old version of R

The strongest reference is the legacy code run in the version of R it was run in. One way that worked on a Mac in
December 2026 (hemophilia B, R 3.5.1): a private environment made with micromamba from conda-forge,
`CONDA_SUBDIR=osx-64 micromamba create -p DIR -c conda-forge r-base=3.5.1 r-readxl r-tidyverse "libcxx<12"`. On Apple
silicon this runs under Rosetta. micromamba is one program that installs without administrator rights; ask the lead
before downloading it or any other software. That R ran scripts from a file, not commands given inline. It has not been tried on
another computer.

- Keep the environment outside synchronised folders and outside the storage of a chat, and write the exact command in
  `STATUS.md` under "Environment", with whatever had to be worked round.
- Install nothing system-wide, and list each substitution made to the legacy code to run it.
- A newer R reproduces the older `sample()` with `RNGkind(sample.kind = "Rounding")`. That is a second-best reference:
  say which was used.
- `tools/r_random.py` reproduces R's draws in Python. Before relying on it, compare it with values drawn by the R that
  ran the legacy model.

## After the audit: decisions and corrections

The lead may decide to correct findings without starting a full update. Then:

1. **Put the decisions to the lead in one form,** each finding with its options, what each changes, and your
   recommendation selected: `python tools/decide.py findings form` writes it from the register, the findings about
   reporting first, which need no clinical decision. Before you run it, say each finding in plain words in the
   register (`templates/findings-register-columns.md`): `plain`, what happens to patients or to results, with a
   number from a run and no name from the code; `unchanged`, what stays as it is whichever is decided; and, for a
   correction, what it costs to run (`rerun`, `rerun_here`, `rerun_cluster`, from `python tools/time_report.py`). The
   tool refuses a finding that has no plain wording: the register's own sentence, which may name code, goes under
   the entry as the technical detail. Name the run each effect was measured on (`measured_on`); when that run has
   since been replaced, the form says the effect was not measured on the model as it now is, so measure it again
   first where the decision turns on it. Your recommendation for a finding goes in the register's
   optional columns `recommendation` and `recommendation_reason`; without one, nothing is chosen
   for the lead. A finding that a setting the lead chose earlier has already corrected gets the recommendation
   `already`, with the decision named in the reason: the lead confirms it, and nothing is built twice. "Not yet: someone must be asked" is one of the choices, and keeps the finding open with the name of
   the person. `python tools/decide.py findings apply` writes each answer into the register (status, decision, who
   and when), `decisions.md` and the log.
   When the lead answers a finding in free text instead of the form ("that is correct... should not change"), restate
   it as a decision, record it as "lead; reading by the assistant, to be confirmed", build anything it implies switched
   off, and put the reading back to the lead in the next form.

   | Status | Meaning |
   |---|---|
   | `open` | Not decided, or a source is needed. The note names who will look for it |
   | `decided` | The lead decided to change the model and the change is not built yet. A passing state: build it |
   | `built` | Built as a named option and measured on its own, not yet on in the corrected model. A passing state |
   | `corrected` | The lead decided to change the model. The change is built as an option and is on in the corrected model |
   | `resolved` | Settled without changing the model: a matter of reporting or housekeeping, or a point that was checked and found to be right |
   | `accepted` | Kept as it is, and stated as a limitation |

   Once corrections are built, what was signed before them reads as out of date: the validation report signed at
   Gate 4 says what was true at that gate, and the register's `effect` and `note` say what was known then. Bring both
   up to date as the work moves (the effect once it is measured; the status as it changes), mark in the report what
   stands "as at Gate 4" and what was added since, and have the lead sign Gate 4 again: the full check notes a signed
   page that was edited, and the form shows the lead what changed.
2. **Build each correction as a named option in the same engine, off by default.** With every option off, the engine
   is the legacy model and every reproduction check still passes. Do not make a second copy of the engine and do not
   change the legacy behaviour in place. A correction to a value is an option too: the corrected value is a new row
   of `inputs/parameters.csv` with its own source, the legacy row stays as the code has it, and the option makes the
   engine read the new row. Changing the legacy row would break the reproduction.
3. **Test each correction** in the full check: against a hand calculation or an exact property (for example "a
   patient without the condition dies exactly as before"), and that nothing else moves.
4. **Measure each correction:** the model as built, each correction alone, all together, on the same simulated
   patients. Show the lead the table. It tells them which decisions matter. Where one strategy costs less and gives
   more, write that it dominates and leave the ratio out (`6-analyse.md`, "Incremental results").
5. **The corrected model** is the engine with every decided correction on. The engine holds that list in one place
   under one name ("all decided corrections"), every analysis of the corrected model asks for it by that name, and the
   run log records it. From then on the corrected model is what a reader is shown. The model as built, and figures as they were originally reported, are evidence for the audit and are shown
   in the audit view only.
6. **Where a source is missing,** keep the legacy value, mark the finding `open` with "source needed" and a named
   owner, and say which results depend on it. Do not fill the gap.
7. **Run everything the model defines,** including scenarios and strategies the legacy analysis never ran.
8. **When an option becomes the default** (the lead decides, for example, that a structural change is the base case):
   move it into the list of decided corrections in the engine and into the browser copy, if there is one; run again
   only the analyses whose reference changed (the null test, the table of corrections, the sensitivity table), and say
   which stored runs you reuse and how you know they are current; add a note to the run-log rows whose wording ("all
   decided corrections") changed meaning, and delete none; rewrite the text that called it an option "under review" and
   add a scan for that wording to the dashboard check; keep the state before the change visible in the audit view;
   take counts of findings and their status from the register by script, not from memory; record the decision in
   `decisions.md` the same day.
9. **Do not leave a decision half applied.** A page that lists corrections as "decided, not yet applied" after they
   have been built and run is out of date. Save when the corrected analyses are done and checked
   (`6-analyse.md`, "When the engine changes").

## Handing over to the author of the legacy model

The people who wrote the legacy model are the first readers who can say whether the rebuild is faithful. Write them a
short document (plain language, no code; as long as the changes need, a few pages for a small model, written as text
and printed to PDF with `tools/print_pages.py`; no Word file is needed) that says what changed and why; see
`playbooks/7-report.md`, "A summary for the author of the original model".

## When readings of an unstated step bracket the published result

A publication often leaves a step unstated (how a search moved its parameters, which of two tables a rate came
from). Where two reasonable readings of that step give results on either side of the published one, the finding is
the bracket itself: the published result depends on a step the publication does not state. Report both readings and
their results, enter it in the register, and put it to the lead. Do not look for the setting between the two that
lands on the published number: that is tuning to the result (`AGENTS.md`, "Do not tune to pass"). A setting in
between may be used only under a rule written down before it is tried and judged against something other than the
published result.

## From audit to update

When the lead decides, after an audit, to update the model, the route continues at `1-question.md` with all five
gates. What the audit left behind is dealt with first:

- **The pages that an audit does not sign.** `decision-problem.md`, `reports/structure.md` and
  `reports/parameters.md` carry a line at the top saying that an audit does not sign them. Take that line out of
  each as its gate opens; the content beneath it (what the old model does) is the starting text for the form.
- **Gates 4 and 5 as signed for the audit stand** as the record of the audit: they say what the old model
  reproduces and what was found. They are not signed again because the route changed. Each is due again when an
  answer of an earlier gate changes something it rests on (signing Gate 1, 2 or 3 with a change marks them "needs
  review"), and in any case before the updated model's results are used: the update's own validation report and
  release are new versions of those gates.
- **The materials form.** Where the lead has just shared the old model's own folder and the audit has read it, the
  materials form is not put to the lead again in full: ask only whether there is anything to add. Say in the Gate 2
  form what was read.
- **The findings.** Every finding still open, and every correction decided and not yet built, goes into the update's
  plan; the register stays the one list.
- **Record the change of route** in `decisions.md` in the lead's words, and in `STATUS.md`.

## Gates on this route

- **Audit.** Gate 4: the lead signs the validation report, which says what reproduces and lists the findings.
  Gates 1 to 3 are not signed for an audit; the legacy model's question, structure and inputs are described, not
  approved. Their target pages (`decision-problem.md`, `reports/structure.md`, `reports/parameters.md`) are in the
  project and stay unsigned: write one line at the top of each saying that an audit does not sign it and where the
  content is (`reports/legacy-description.md`, `inputs/structure.csv`, `inputs/parameters.csv`). The name the lead
  uses for the model is still entered in `decision-problem.md`, because every page a reader sees takes it from there.
  Where a page or a starter says "as signed at Gate 1, 2 or 3", an audit says what the legacy model does.
- **Corrections after the audit.** The corrected model's results are a draft until the lead has signed Gate 4 and,
  for anything that is to be quoted, Gate 5. If the lead chooses to publish the dashboard before that, the decision
  is recorded in `decisions.md` and the page says what state the work is in.
- **Update.** All five gates, starting at `1-question.md`. The pages of those gates are written for a new model;
  on an update, read them with these differences:
  - *Gate 2, materials.* The lead gave the old model's files at the audit. The materials form asks only for anything
    to add, and promises no search of the literature unless the lead asks for one: take those sentences out of the
    starter.
  - *Gate 2, conventions.* The old model's conventions (cycle, time within a cycle, discounting) are kept as they
    are. Where `2-structure.md` says a method is filled in by default, an update keeps the old model's and offers the
    other as a finding for the lead to decide, with what it changes. In the Gate 2 form, the old model's own rule
    for time within a cycle is the first option, in the old model's terms ("as the old model: half of the first
    week only"), and is the one recommended; the three textbook methods follow it.
  - *Runs before the first save.* The reproduction is run before any version exists, and the run log says so ("none
    saved"). That run is evidence for the audit. After the first save, run it again from the saved version and mark
    the earlier run superseded (`python tools/runs.py`), so that what is reported comes from a version.

## What to look for

- Values typed in more than one place that no longer agree.
- A convention applied differently in two places (discounting, half-cycle correction, rounding).
- Events counted in one strategy and not in another.
- Parameters and ranges written in comments, without a source.
- Calibration factors with no record of the targets.
- Values that are defined and never used, and input columns that are read and ignored.
- A calculation whose result can never be selected (for example the larger of two values where one is always larger).
- In the reporting scripts: weights that do not add up to 1, the same quantity summarised in two ways, and labels
  that do not match the number shown.
- Inputs derived in a workbook: follow each formula. Look for cells typed over a formula, and for one row built
  differently from its neighbours.
- A figure or diagram in the slides that shows something the code does not do.
- Inputs against the guideline or protocol they are meant to describe.
- A conversion factor that appears in a workbook only as its result, without the factor or its source.
- A published value applied to a wider group than its source describes (for example mortality after heart failure
  applied to all cardiac disease).
- Scenarios or strategies that are defined and were never run.
- A setting left over from testing: a discount rate of zero marked "debug", a small number of patients, a strategy
  switched off.
- Headline inputs that changed between versions of the model (a price, a cost of treatment), with no note of why.
- What population the scenarios describe (risk group, age, line of treatment), and whether the data behind the other
  inputs describe the same population.
- The null tests: with every treatment exposure removed, does the model return its comparator? Does a scenario that
  changes nothing return the base case? At its limits, does the model give what it must? Before the first run, list
  the candidates in `reports/null-tests.csv` with a recommendation for each, and have the lead decide which apply
  (an audit has no Gate 2, so the decision is recorded in `decisions.md`). Run those on the model as built, report
  each result and what it is made of as a finding, and leave the correction to the lead. Then write the result into
  the check as the recorded result, so the check passes while it still holds (`5-verify.md`).
- Code or outputs in a folder with another name than the one the lead gave.
- Published results that no version held reproduces.

## Common mistakes

- "Improving" the model during the rebuild, so that it can no longer be compared.
- Comparing only cost and QALYs.
- Treating the code as the truth when the publication says something else. Report both.
- Rebuilding the latest copy of the code when an earlier version produced the reported results.
- Reading a large file across a network and trusting the result without counting its rows.
- Taking a helper agent's reading of the code as if it had been run.
- Correcting a finding by changing the engine in place, so that the legacy results can no longer be reproduced.
