# 5 Verify and validate (Gate 4)

**Purpose.** Show that the engine does what the structure says, and that the model agrees with what is known.

## The ladder

Work up the steps in order. Each step is a script in `checks/full/` that writes its result to
`reports/validation/`. Fill in `reports/validation-report.md` from those results.

| Step | Question | How |
|---|---|---|
| 1 Face validity | Do the structure and results make clinical sense? | The lead and a content expert review the diagram drawn from `inputs/structure.csv` and, once the null tests have run (3b: no result is shown before them), the base-case traces |
| 2 Inputs | Are the values the ones in the sources? | Input checks; for a legacy model, parameters against sources |
| 3 Code | Does the engine do what the structure says? | The fast checks, extreme-value tests, the check of each patient's own random stream (`templates/own-stream-check.py`), and a second calculation by another route where one exists |
| 3b Null tests | With the intervention removed, does the model return its comparator? At its limits, does it give what it must? | The tests the lead decided apply (`reports/null-tests.csv`), each a script `checks/full/N_null_test.py` from `templates/null-test-check.py`; see "The null test" below |
| 4 Reproduction | Does it give the legacy model's results? | `tools/mc_compare.py` on every outcome (legacy routes only) |
| 5 Calibration | Does it match the targets it was fitted to? | Only if needed. Targets, free parameters and tolerances written down first. Show that the targets can tell the free parameters apart (start the fit from several points: if different sets of values fit equally well, say so and add a target or fix a parameter; Alarid-Escudero et al., Med Decis Making 2018, doi:10.1177/0272989X18792283). In the probabilistic analysis, draw the calibrated parameters together from the sets that fit, not each on its own |
| 6 External | Does it match data it was not built from? | Compare with published curves or counts that were kept aside. Where other published models of the same decision exist, set this model's results beside theirs and say where they differ and why (cross-validation); say for each comparison whether the model was built from those data, in part or not at all |
| 7 Convergence | Are there enough patients and draws? | Results against number of patients; Monte Carlo error reported |

## The null test

**What it is.** Take the intervention away and compare the model with its comparator on the same simulated patients.
A model of treatment against no treatment must give, for a patient who receives no treatment, what the comparator
gives. The same idea in other forms: every exposure at zero; a risk factor at its reference level; two strategies that
are identical must have a difference of zero. It is called the null test or extreme-value test (ISPOR-SMDM Task Force 7,
Eddy 2012; AdViSHE, Vemer 2016: titles and abstracts read).

**The rule in short.** Which null tests apply to a model is a judgement: the assistant recommends and the lead decides.
Running the ones that apply is not a judgement: they are run, by script, before any result is shown, and the result is
always reported. What is done about a test that does not pass is again the lead's decision, on the assistant's
recommendation. The tests are cheap: in the two models that have run one so far, it took 11 and 14 seconds of the
full check.

**Which null tests apply.** Decided when the structure is agreed (Gate 2; for an audit, before the first run), and
written in `reports/null-tests.csv` (columns in `templates/null-tests-columns.md`).

1. The assistant lists every null test the model could be given, one row each, with its kind, what it is compared
   with, the form of the tolerance, and a recommendation: `apply`, or `does not apply` with the reason. Look for all
   three kinds:

   | Kind | The two sides | Examples |
   |---|---|---|
   | `same engine` | Two runs of this engine on the same patients or cells | A strategy with the treatment never given against the strategy without it. A scenario that changes nothing against the base case. Two strategies made identical |
   | `outside comparator` | A run of this engine against something that is not one | Every exposure at zero against a life table or a general-population run. A risk factor at its reference level against the published rate |
   | `identity` | The model at a limit against the value it must then give | Every treatment available, full quality and no abandonment against the stated maximum survival. Full access and referral: diagnosed cases against total cases. A price of zero against a cost of zero |

   A model of scenarios, or an arithmetic model with no comparator arm, has `same engine` and `identity` tests even
   where "the intervention removed" has no meaning for it.
2. The assistant puts the list to the lead in one form, the recommendation selected:
   `python tools/decide.py null-tests form` writes it from the table (one entry for each row still to decide, and one
   asking whether a test is missing). The lead decides each row: `yes` or `no`.
   `python tools/decide.py null-tests apply` then writes the answer, who gave it and the date into the table and
   `decisions.md`, and enters each in the log as the lead's decision. Nothing is copied by hand.
3. `does not apply` is an allowed answer. It needs a reason that is about this model (the test would be empty, or the
   thing to compare with does not exist), and the lead's decision. "It would fail" and "it takes too long" are not
   reasons: a test expected to fail is the one to run. The row stays in the table and is named in the validation
   report and the methods, so a reader sees what was considered.
4. A null test thought of later (by the lead, a reviewer, or because a result looks odd) is a new row, decided the
   same way.
5. The assistant does not decide alone that no null test applies. In the Hodgkin example the loss at no treatment was
   one of twenty findings in the assistant's list; it was the lead who saw that it was the important one.

**Two kinds of result.**
- `same engine` and `identity`: the two sides must be identical. Whether they differ is a fact, not a judgement, and
  the script settles it. A difference is a finding about the code or the inputs. The lead decides what is done about
  it, not whether it exists.
- `outside comparator`: a difference is a question of structure, and the lead set the tolerance beforehand. The
  assistant says what the difference is made of and recommends an approach (below); the lead chooses.

In both, a test that does not pass does not stop the work for good: the result is recorded, and the lead decides.
Until then the check fails and nothing is saved, which is the point. Once the lead has decided to keep the model as
it is (a finding in an audit; elsewhere an accepted result, with its reason in `decisions.md`), the result is written
into the check as the recorded result, and the check passes while exactly that result holds ("In the audit of a
legacy model", below, describes the mechanism). What is never done is to leave the test out, or the result
unreported, because it did not pass.

**When.** `outside comparator` tests matter most where the comparator is a life table or a general-population run and
the risks come from equations fitted in a selected cohort, as in models of late effects and survivorship. Run every
test that applies at step 3, before any result is shown. For a legacy model, run them on the model as built and report
each result as a finding; do not correct first (`route-legacy.md`).

**How.** One check script for each test that applies, `checks/full/N_null_test.py`, started from
`templates/null-test-check.py`, with its `KIND` set as in the table and its `UNIT` saying what one row of its results
is ("patient" for a simulation, "cell" for the cells of a cohort model's results). Its name goes in the table's `check`
column. Its result is not typed: the full check writes the `result` column from what each check printed ("passes",
"does not pass (finding N)"). A null test that the model as built fails and its corrected model passes has two rows
and two checks, one for each. The full check reads the table: it fails on a decision with nobody's name, a "does not apply"
without a reason, a `same engine` test with a tolerance other than "identical", or a check that is named and does not
exist; it prints a note while a proposal waits for the lead or a test that applies has no check yet.

1. Run the model with the intervention removed, and the comparator, on the same patients and the same random numbers.
2. Compare every column the model writes for a patient (cost, QALYs, each counter), not only the main outcome. Report
   each difference with its Monte Carlo error, worked out from each patient's own values, and the number of patients
   who differ.
3. Write the tolerance in `decisions.md` before the first run. Do not change it to make the test pass. It takes one of
   three forms: a limit on the mean difference in the main outcome; a limit for each column named; or "identical",
   meaning every column exactly equal for every patient (if sums are added up in another order in the two runs, a
   rounding may be allowed: the largest difference per patient that counts as equal, written down with the
   tolerance). For a `same engine` test "identical" is the only form, and the template refuses another: a limit on
   averages cannot see a counter that is wrong in a few patients. For a cohort or arithmetic model read "patient" as
   one cell of the output (a country and diagnosis, a cycle).
4. Show once that the check can fail (`python checks/full/N_null_test.py --self-test`, and on the project's own model
   before any correction).

**In the audit of a legacy model** the test is run on the model as built, and a failure is a finding, not something to
correct. A check that fails stops every save, so the two rules would collide. Once the result is known and entered in
the findings register, write it into the check as the recorded result (`RECORDED` in the template: the columns that
differ and by how much). From then on the check says each time that the null test does not pass, passes while the model
still gives exactly the recorded result, and fails if anything else differs or the recorded difference is gone. Show
that it fails on a planted fault. The validation report gives the null test's own result ("does not pass, finding N"),
not the check's. When the lead has a correction built, the corrected model gets its own copy of the check, without a
recorded result, and must pass.

**If the model fails.** Do not tune. Find what the difference is made of: switch off one mechanism at a time (disease at
entry, each kind of new event, the extra deaths after each event, a calibration factor) on the same patients, and
tabulate events and deaths by age against the comparator's own tables. Read the table with the lead. In the Hodgkin
example four causes explained a loss of 6.8 years:

- The comparator is not inside the model. A life table has no disease, and its deaths from the modelled causes are
  inside its all-cause rate. A patient with no treatment still goes through the disease part of the model.
- Deaths are counted twice: once inside the all-cause rate, and again through the modelled conditions.
- A wide definition of the condition (found by screening) is paired with a narrow, severe definition of death after it.
- The risk equations were fitted in a cohort of survivors, so their value at no exposure is a survivor's risk, not the
  comparator's.

**Approaches.** Put the options to the lead with a recommendation. Where the choice is not obvious, build more than one
as named options (off by default), compare them on the base case, on the comparison between strategies and on the
uncertainty analysis, and let the lead choose. The choice changes the structure, so it is a Gate 2 decision.

| Option | What it does | Needs | Limit |
|---|---|---|---|
| A Explain only | Report the result and what it is made of; state the limit | Nothing | The reviewer's objection stands: results cannot be read as the effect of treatment |
| B Second measure | Report every loss also against the run with the intervention removed | Nothing | Removes the misreading, not the cause; the difference between strategies is not shown to be robust |
| C1 Model only the excess | Each risk is its value at the scenario's exposure minus its value at no exposure (not below zero); background mortality is the comparator's rate plus the excess | Nothing new | Counts only what depends on the modelled exposures; the death rate after each event is unchanged |
| C2 Coherent background, then calibration | Background mortality leaves out the causes the model produces; the death rate after each event is calibrated to the comparator's cause-specific tables | Targets, tolerances and the parameters allowed to move, written before the first run; the aggregate tables | A calibration: it may not meet every target; a rule is needed where the events deliver fewer deaths than the table |
| D Re-estimate as an excess over a reference group | Refit the risk equations in data that include a reference group | Individual records (an exception to the data rule), or the cohort's statisticians | Outside most projects; record it as planned work |

**Calibrating to meet the test** follows "Do not tune to pass": the protocol is written into `decisions.md` before the
first run (what may move, the targets, the tolerances, the sample sizes and seeds); fit on one sample and judge once on
another; a target that is missed is reported as missed; a change of rule is an amendment, written down before the next run,
and both runs are reported; no further rule is tried after the lead has chosen. No result of the intervention
scenarios is looked at until the calibration is adopted.

**What is reported.** Always, whatever the result and whatever the lead decided about it: the null tests that were
considered, which the lead decided apply and which not (with the reason), and the result of each. For a test that did
not pass: the result before and after any change; what it was made of; the difference between strategies under each
structure with its uncertainty interval; what remains (for example a quality-of-life loss at no treatment that comes
from a utility equation); and, where the lead accepted the result as it is, that decision and its reason. These go in
the validation report (step 3b) and the methods; in a dashboard, in the audit view (`design/dashboard.md`).

**Prevent it at Gate 2.** Ask where the comparator is, and whether it is a run of the same model. Where the evidence
allows, model the excess over the comparator's background (`2-structure.md`).

## A test on made-up figures judges what the analysis reports

A fit, or any method that recovers values, is tested on made-up worlds whose true values are known: make the world, run
the method, and ask whether the truth lies inside what the method reports. Two things the Global Childhood Cancer
project (December 2026) learnt, both found by a second AI model in about five minutes after the builder's own checks and an
independent reference had passed:

- **Judge the outcome the analysis reports, not only the values it fits.** The test judged the values the registries speak
  to; the headline (the share of children never diagnosed, driven by countries with no registry) could be moved a long way
  and the test still passed. Write down the quantities the lead will report, judge each against its true value in the
  worlds, and ask the reviewer to move the reported outcome without moving a judged value.
- **Do not judge a quantity that is true by construction.** A third of the cells compared one that could not differ.
  List, for each judged quantity, what in the world could make it wrong.
- **Say what chance alone would give.** A pass is reported with how many of the worlds a range read from that many draws
  would cover by chance (for example 20 of 25 inside, where an exact method gives 22 or 23), and with the limits seen
  (a lean of about a point, ranges a tenth too narrow) stated beside every result and in the methods.
- **Write the rule of what counts as a pass before the test is read**, with the lead (nine in ten counted together; the
  headline inside its range at both ages), and read the made-up worlds before the fit to the real figures is opened.
- **Twin worlds must be twins.** Two made-up worlds meant to differ in one thing (the wrong-diagnoses world and its twin)
  had survival figures that differed by chance in 289 of 355 rows, and seven true values lay where the fit cannot go:
  after making a world, count what differs from its twin and what lies outside the fit's reach.

## Comparing simulated results

Two sets of simulated results differ by chance. Judge a difference against its Monte Carlo error:
z = difference / standard error of the difference. A value of |z| under 3 is consistent with chance.

- Compare every outcome and tracker the model reports, not only cost and QALYs.
- With many measures, a few exceed |z| = 3 by chance (about 1 in 370). When more than about 20 are compared, use
  `--adjust`, which sets the threshold so that the chance of any false alarm is 1 in 100, and report the largest |z|.
- Run the new engine with many more patients than the reference, so the error is in the reference.
- Show that the comparison can fail: run it once with a wrong setting and confirm it is flagged.
- State what size of difference the comparison could detect. Agreement within a wide margin is weak evidence.
- For each test, write in the report what it can see and what it cannot. No single test covers everything: a replay
  misses differences too small to change a patient; a comparison of averages misses small differences and rare events.
- Check the reporting as well as the engine: summaries, weighted averages and standard errors are where a rebuilt
  model most easily departs from the original without any patient-level test noticing.
- Before comparing, check that each file read holds the number of rows it should. A file read across a network can come
  back short without an error, and a comparison of two short files can agree.
- In an exact-property check on tables with empty cells, treat blanks as equal (for example numpy's `equal_nan=True`,
  or pandas' `DataFrame.equals`). Without it the check fails for no real reason.

## Exact checks against stored values

A check that compares with values stored in `reference/` and allows no difference must pass on every computer the
analyses run on: the lead's, and a cluster's compute nodes. Two rules:

- **Store the values themselves, never only where this computer differed.** A table of corrections that holds only the
  cases where the reference (R, the legacy code) and this computer disagreed passes here and fails on a computer whose
  math library disagrees elsewhere. In the hemophilia B project the table of R's math-library results held only the
  arguments where R and the Mac differed; on the cluster's Linux, four beta draws then differed in the last bit and the
  check failed. Fixed by storing R's result at every argument the replay uses. The same holds for any stored
  intermediate result: keep the reference's value, not the difference from this computer.
- **Run the check where the work runs, before the work.** The cluster's check job (`6-analyse.md`) does this. If an
  exact check fails on another computer, find which values differ and why before changing anything: a tolerance is
  added only with the lead's say-so, in `decisions.md`, and never to a `same engine` null test.

## Which check, when

The checks are layered as a software team layers its tests: quick ones on every change, the ones a change can affect
before it is kept, and all of them at full size only when a result is first signed and when it is released. A check is
not run again because a step happened; it is run again because something it reads changed, or because a signature is
to rest on it for the first time.

The lead's words, after one change ran the same checks up to five times: "we have got to stop running full checks on
everything every time" (22 December 2026), and, three days later: "every answer I give to a subsection requires another
full check". So, in every project: while building, only the checks of the piece changed; **when the lead answers a
form, or a part of one, no check at all** (write the answers in, and the next save checks them once); at a save,
`--changed`; before a cluster run, the fresh copy tries two jobs and runs no checks (`6-analyse.md`, "Running on a
cluster"); every check at full size only before Gate 4 is first signed and before Gate 5. Do not run by hand a check
that the next step will run anyway. Trace what a check reads only when you write it or it starts to read a new file,
not before each run.

| Step | Check | Why this one |
|---|---|---|
| While editing | `python tools/check.py` (the fast checks, seconds), and the one full check of the piece being changed, run by its own file | Catches a broken table or a broken page at once |
| The lead answers a form or confirms values | None | The next save's `--changed` checks what was written, once |
| Before a save | `python tools/check.py --changed` | Runs every full check an edit since the last pass can affect (the folders it reads, the kit's tools it imports), as a quick version where it has one, and carries the others with the date of their pass; the save accepts it |
| Signing Gate 1, 2 or 3 | The fast checks passing (for Gate 3, the input check among them) | These gates sign words: the question, the structure, the values. No result rests on them yet |
| Runs whose results will be reported, here or on a cluster | `--changed` passing on the files that run (the run log marks a run made on unchecked files) | A result is only as good as the engine it ran on |
| The check job of a cluster run | The checks the analysis rests on (`prepare --checks`), not the whole full check | The jobs need the engine and inputs they run on to be right on the cluster's processor; the dashboard's checks say nothing about that (`6-analyse.md`, "Which checks gate a cluster run") |
| Signing Gate 4 the first time | `python tools/check.py --full` | The validation is the checks: every one runs, at full size, on the files signed |
| Signing Gate 4 (or an earlier gate) again for a fundamental change | `python tools/check.py --gate` | What the change can affect runs at full size; the rest is carried from the pass that signed it |
| Signing Gate 5 | `--full` on the files the release is saved from | What is released rests on checks that all ran, at full size, on its files |
| Saving after the release, engine and inputs unchanged | `--changed`, which runs only two silent checks (no file emptied by a synchronised folder; no field in the page that identifies a person) | Released means done: nothing else is checked or signed again, and no model or page check runs |
| Engine or inputs changed after the release | `--gate`, then Gate 5 signed once | What the change can affect runs at full size |
| Publishing the dashboard (each save, where the project has a website) | The save's own check (`--changed`) | The page published is exactly the page that check passed (`tools/publish.py` refuses any other) |
| Moving to a newer draft of SHEENA | `python tools/check_kit.py --quick`, then `python tools/check.py --changed` | The kit's tools were tested when the draft was released; this computer's Python, browser and any tool the project merged are tested here, and only the checks that use a changed tool run again. The next Gate 5 runs `--full` |
| Changing SHEENA itself | `python tools/check_kit.py --quick` while editing; `python tools/check_kit.py` once before the draft is released | The same layering for the kit's own tests |

Three things keep this honest. `--changed` prints, for each full check it runs, why (`RUNS  checks/full/21_replay.py:
engine/model.py changed`), so a long one is never a surprise. A confirmation is not a change: who signed a value and
when, its notes, and its status going from proposed to confirmed do not send a model check round again, while any
change to a value, unit, range, source or label does. And `--full` is still run where a result is first signed and at
release, so that a wrong declaration in `checks/reads.json` cannot carry a check into what is released. Run `--full` at
other times when you have a reason (a change you cannot place, a carried pass weeks old before a long piece of work),
and say why.

## Keeping the full check short

A full check that takes an hour is run less often, and every edit to a page then waits for it. Several things shorten
it without weakening it. The first three are the tool's; the others are patterns for the project's own checks, first
used in the hemophilia B project, where three checks that simulate again took four fifths of a 50-minute full check.

**Checking only what an edit can affect.** `python tools/check.py --changed` runs the fast checks and those full
checks whose own file, entry in `checks/reads.json`, or a file in a folder they read, changed since the last pass; the
others are carried over with the date of the pass they come from. Each full check's folders are declared in
`checks/reads.json`:

    {"checks/full/21_replay.py": ["engine", "inputs", "reference"], "checks/full/22_null_test.py": ["engine", "inputs"]}

A check that is not listed reads everything, which is always safe; the dashboard check stays unlisted.
`python tools/check.py --reads` shows what each check is taken to read and what would run, and names the checks that
declare nothing and so run again whenever any tracked file changed. Declare a folder whenever
in doubt: a check carried on a wrong declaration is a check not run. A check that reads a result file another check
writes (in `reports/validation/`) does not need that folder declared, since the file is as that check last left it.
`tools/save.py` accepts the record and `versions.csv` then says how many checks were run and how many carried, and
from when.
A check that reads a folder may name files in it that it does not use, so that an edit to them alone does not send it
round: `{"checks/full/21_replay.py": {"folders": ["engine", "inputs"], "except": ["engine/psa.py"], "why": "..."}}`.
That list is a claim about the check's code: back it with a fast check that reads the check's code and fails if it
loads an excepted file. The kit's own tools a check imports are followed from its import lines, not declared: after a
move to a newer draft, only the checks that use a tool that changed run again.

**A quick version for a long check.** A check that takes more than about 3 minutes should also take `--quick` (the same
tests on a smaller sample; "Smaller samples in tests of exact identity", below, says what a smaller sample can miss),
and say so: `{"checks/full/44_update.py": {"folders": ["engine", "inputs"], "quick": true}}`. `--changed` then runs the
quick version, and the record and `versions.csv` say so. `--full` and `--gate` run it at full size, and `--gate` runs
again any check whose last pass was a quick one.

**Checks side by side.** `"_side_by_side": 3` in `checks/reads.json` runs up to that many declared checks at once,
longest first, each with its share of the processor. Use it only where each check writes its own files (two that write
one file, or one that reads what another writes in the same run, must not run together: leave one of them out of the
file). Checks not declared still run one at a time, after the others.

**Declare what a check reads when you write it.** In the Global Childhood Cancer project no check had a line in
`checks/reads.json`, so `--changed` re-ran every long check on every change: about 7 minutes, 16 times in one day, to
re-check 40 checks after a change to one. Add the line when the check is added, and prove the declarations once with
`--full`. A wrong declaration is the risk; the cover is the `--full` before Gate 4 is first signed and before Gate 5.
The same declarations say which checks an analysis rests on, for the check job of a cluster run (`6-analyse.md`,
"Which checks gate a cluster run").

**A signature changes a report that a check reads.** Signing writes the date of approval into a report that a script
builds, and the checks that compare such reports with their files read `reports/`, which no tracked folder holds, so
`--changed` carried them over after four reports had been written by signing. Run the checks that name the signed form's
target again after a gate is signed, those alone (they passed when run on their own, but the carried result said
nothing).

**Do not check what moves with the records.** A check that compares a table of counts that move with every message, check
run and save (the tab on how AI was used: messages, conversations, "N of M check runs failed", and the sentence naming the
last check run) against the live records fails in any fresh copy of the saved version, and it forced "full check, build,
full check" (14 minutes a save) and stopped two cluster packages. Compare what each row says, or leave the tab out of
the page's check, and rely on the report on how AI was used, which has its own check when it is built for Gate 5.

**Smaller samples in tests of exact identity.** A test that asks "is every patient identical?" (a replay, a `same
engine` null test, a correction that must change nothing else) finds a fault within the first few hundred patients
it touches. It does not need the 20,000 patients of the legacy run or the 500,000 of the base case; 2,000 is often
enough. The risk is a sample that holds none of the events the test is about (no fatal major bleed, no surgery for an
inhibitor, nobody whose gene therapy wears off before 28): the test then passes whatever the model does. So:
1. Write down what each test is about, as events that can be counted in its runs.
2. Measure each count on the smaller sample before choosing it, and set a minimum for each (enough that a fault in
   that event would show: tens, not ones).
3. Put the counts in the test, so that it fails, saying the sample is too small, when a count falls below its minimum
   (`MIN_EVENTS` and `events()` in `templates/null-test-check.py`). A later change to an input that makes the event
   rarer then fails the test instead of emptying it.
4. Show again that each test can fail on the smaller sample, with the planted fault it was first shown to fail on.
5. Keep one test on the full sample where a reference exists only at that size (the replay of the original files).
A comparison of averages is not a test of identity: its sample is set by the chance error it must detect
("Comparing simulated results"), never by the time it takes.

**Simulating a shared run once.** Several tests, in one check and across checks, often start from the same run: the
model as built for the lifetime of the same patients with the same arguments (one check ran it four times). Keep such
a run and use it again:
- within a check, in memory (for example `functools.lru_cache` on the function that makes the run, with arguments
  that can be compared);
- across checks, in a file in a folder called `work/` (for example `reports/validation/work/`), which the
  fingerprint and version control leave out.
A stored run may be used only while everything it depends on is as it was. Its key is therefore
`kit_common.part_fingerprint(("engine", "inputs", "reference"))`, which moves with any edit to those folders,
together with every argument of the run (strategy, options, number of patients, seed, which random numbers). Never
key a stored run by its name or by the date. Write the file under its key, read it only by its key, and delete
nothing by hand: an old key is never asked for again. The first check that needs a run makes it, so a check still
passes when run on its own, and the result is the same with the cache as without: show that once by running the check
both ways.

## Finding the cause of a gap that one strategy shows

Run variants on the same simulated patients, each changing one mechanism, and read the change in cost and the change in
effect together. A mechanism that moves QALYs but barely moves cost points to utilities or discounting, not to clinical
events; one that moves both points to events. In one audit this ruled out a treatment effect wearing off (+0.83 QALYs,
-$4.3M) and the events after treatment, and found the discounting. Record each variant and its two changes in a table
in `reports/validation/`.

## When the legacy random numbers can be regenerated

A comparison on averages cannot see a difference smaller than its Monte Carlo error. A replay can: the engine is
given the legacy run's random numbers and must match it patient by patient (see `route-legacy.md`, step 5).
Where a replay is possible, do both, and say in the report which measures each test covers.

A replay cannot see a fault in the engine's own random numbers, because it does not use them. In the hemophilia B
example every replay matched while the engine's own stream reused each patient's first numbers; the comparison of
averages found it. So after a replay, still run the engine with its own stream against the legacy averages, and test
the stream itself (`templates/own-stream-check.py`).

## Write each test as what is sound

A test written as what is wrong ("the shares add up to more than 1", "a chance is below 0 or above 1", "the two
differ by more than the tolerance") is true of no value that is not a number: a missing value, the result of 0
divided by 0, passes every one of them. One project's check of its engine passed 832 sets of shares in which a share
was not a number. So write each test as what is sound, and fail everything else: the value is a number, and it is
inside its bounds; the two are both numbers, and they agree. In Python, `not (0 <= p <= 1)` fails a value that is not a
number where `p < 0 or p > 1` passes it. Among the faults every check is shown to catch (`AGENTS.md`, "A check is a
script"), plant a value that is not a number. When a project moves to a newer draft, its own checks are read once for
this (`upgrade.md`, step 4).

**One table of what to expect.** A project with many settings states the same counts in several places (19
settings, 25 variants, 49 parameters, each asserted in five builders and a check), and adding one means the same
edit in each; a missed one fails only at the full check. Keep such counts in one small table of the project,
`inputs/expected-counts.csv` (`what,count,why`), and have every builder and check read the number from it
(`kit_common.expected("variants")`, which stops with the table's name when the row is missing). A count changes in
one place, with its reason beside it.

## A check added after Gate 4

A check written after the lead signed Gate 4 (the parity check of a browser copy of the engine, a test a reviewer
asked for) has no row in the signed validation report, and the signed report is not edited. It goes in the full
check like any other, and it is reported in a section of the report's builder named "Checks added since Gate 4" (for a
report written by hand: in `reports/validation/added-checks.md`), with the date, what it tests and its result, and
is named in the Gate 5 form. Gate 4 is due again, and the report is built again and signed as a new version, when
a later check fails or shows a limit the signed report does not state, when a correction changes a result the
report quotes, or when the lead asks. A later check that passes and changes nothing the report says does not reopen
the gate.

## When a check must change

- A check that counts things ("at least 15 sections") goes out of date when the design changes. Test for the named
  things that must be there.
- When the lead changes a rule, change the check with it in the same piece of work, and show once that the new check
  fails on a page or a run that breaks the rule.
- A check that fails after a change is first read as a finding about the change. Change the check only if what it
  tested is no longer wanted, and say so in the report.

## After corrections to a legacy model

The reproduction checks stay in the full check for good. They run with every correction off. A separate check tests
the corrections (see `route-legacy.md`, "After the audit"). The validation report says which results are those of the
model as built and which are those of the corrected model.

- **A null test that fails on the model as built and passes with the corrections on** has two results, one for each
  model, and both are kept: the as-built copy of the check holds the recorded failure (`RECORDED`, with its
  finding), the corrected model has its own copy with none, and the row in `reports/null-tests.csv` gives both in
  its `result` ("as built: fails as recorded, finding 5; corrected: passes").
- **Pin the size of each correction.** "Each option changes what it says and nothing else" does not test how much it
  changes: a correction with a wrong constant passes it. Give each correction a check that ties its size to its
  description (a hand calculation for one patient or one cycle, or an exact property), and show that the check fails
  with a wrong number planted.
- **Direction and size, on the corrected model, in words.** For every option the lead is asked to choose (a
  correction, a structural choice), measure what it does to each headline comparison twice: alone on the model as
  built, and on the corrected model as a whole, where it can differ. Put both to the lead in the form, in the units
  of the result and as a share of it, and say in plain words which way it moves the result and whether that favours
  the intervention. An option you recommend that favours the intervention is labelled so, beside the
  recommendation. Write the direction and size into the decision's row in `decisions.md`, so that a later session
  reads it there and does not recall it.
- **A finding left open or accepted is sized where a quick run can size it.** "Effect: not measured" is not a size.
  Where one setting can show it, run it on the same simulated patients and write the difference beside the finding
  before the lead decides; where it cannot be sized, say why in the register.

## Independent review

Before the gate, start a fresh session on a different AI model and give it `playbooks/review.md` (who reviews, where
it works and what is recorded are in its first part, "When a second AI reviews, and how", the same for every review).
It reads the engine against the structure and the parameter table without the history of the build. Keep its record
in `reports/review/model-review-vN.md`. A modeller colleague should read the validation report.

What a reviewing session, or any helper agent, reports from reading is a claim, not a result. Enter the brief and
what came back in the activity log, check a sample of its claims by running them, and label the rest "by reading, not
run" wherever they are used (`AGENTS.md`). Name the reviewer in the validation report: the person, or the AI model,
who chose it and the date. A reviewer from another company's AI, given the files by the lead, counts as a different
model; record what it was given.

**Review findings before the gate.** They need not all be fixed before Gate 4 is signed, but none may be left
undecided. Under "Independent review" in the validation report, list every finding with what was done:

- checked by running and found not to hold: say what was run;
- fixed: the fix, and the check that now covers it;
- one that could change the results and is not fixed: the lead decides it in the Gate 4 form, one entry each, with
  "fix it before signing", "accept it, stated in Limits", or "later (say who and by when; the results it touches are
  marked)" as answers. Your recommendation is chosen; the lead changes it;
- matters of reporting or wording: fixed, or listed as not done.

For a legacy model, a finding about the model also goes into `reports/findings-register.csv`, under its own number.

The dashboard has a review of its own, by another AI model, before the lead judges it and before Gate 5
(`playbooks/review-dashboard.md`; `design/dashboard.md`, "Independent review by another AI"). It asks what a reader
is shown and can do; this review asks whether the model is right.

## Gate 4

The lead signs the validation report in a form (`tools/form.py`, `"gate": 4`, `"target": "reports/validation-report.md"`,
whose answers fill its "Gate 4 decisions" table). Start it from `templates/forms/gate4-validation.json`: the report,
what reproduces of a legacy model, who among people reviewed the results and for what (the clinical team for face
validity, statisticians for the comparison with an existing model, someone else, or nobody: only the lead knows, so
nothing is chosen; the release form's text on checks by people and the report on how AI was used take it from
here), the independent review, each finding of the review left to the lead, and the steps not done. Give the lead the report as a page to read, not as a file of
Markdown: `python tools/print_pages.py reports/validation-report.md --open` makes a PDF beside it (and a picture of each page,
which you look at first; where pictures cannot be opened, read `validation-report-pages/pages.txt`, which the tool
writes at every printing: `AGENTS.md`, "Looking at a picture can end the session") and opens it in the lead's browser; put it in the form's `"documents"`, so that the lead opens the report they are signing
from the form itself. An entry for a finding left to the lead is written in three plain parts, with what each
choice costs to run beside it (`AGENTS.md`, "How to write to people"). It lists what was checked, what was found, what was not checked and why.
After signing, write a row in `reports/results-of-record.csv` for each reported quantity (`6-analyse.md`, "The results
of record"), so the page reads the results the signed report describes.

## Common mistakes

- A fixed tolerance such as 2% on cost and QALYs only. It can pass a model whose events are wrong.
- Changing parameters until a check passes.
- Validating against the data the model was calibrated to.
- Trusting a replay alone. It proves the logic and says nothing about the engine's own random numbers.
- A null test on one average when the two runs share patients and could be compared column by column.
- Deciding by reading the model that a null test is not needed. Whether one applies is argued and decided; whether it
  passes is run.
- Dropping a null test, or its result, because it did not pass.

## With the Gate 4 form

Draft this stage's Methods section (in `reports/methods/methods-template.md`) and mark its key decisions; put both in
the form for "Fair as written" or "Change to" (`7-report.md`, "When it is written").

## Once Gate 4 is signed

A natural break: where the chat is long, recommend a new one and give the words that start it (`AGENTS.md`, "Picking
up and leaving off").
