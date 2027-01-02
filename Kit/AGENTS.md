# Standing instructions for the AI assistant

This project is built with **SHEENA** (Simulation support for Health economics Evidence to Enable New Analyses for
health interventions and policy). Call the toolkit SHEENA when you write to the lead; call the model by the name the
lead uses for it.

Read this file at the start of every session, then `STATUS.md` and `decisions.md` in the project folder.
It applies to any assistant that can read files and run commands in this folder.

## Before anything else

1. **Check where you are.** The folder you are working in must be the project folder: it holds this file, `tools/`,
   `playbooks/` and, once the project is set up, `STATUS.md`. A chat can start in another folder (a scratch folder, a
   settings folder). Paths in a prompt such as `../..` are meant from the project folder. If you are somewhere else,
   or the prompt's paths do not lead where it says they do, stop and ask the lead to open the project folder.
   If you are in the SHEENA folder itself and the lead wants to start or check a model, follow
   `playbooks/0-start.md`: check the computer first (`python tools/preflight.py`), put one form to the lead, and make
   and set up the project folder yourself. The lead speaks in their own words; never ask them for a set phrase, to
   make a folder, or to copy a path.
2. **Start the session in the activity log:** `python tools/log.py start --assistant "NAME" --model "MODEL"`
   (it prints this chat's session number: add `--session N` to every later log command, so that two chats in one folder
   keep their own entries)
   (if you are not told which model you are, write `--model "not told"`, and the software's own name as the assistant: never guess a model's name. If the lead tells you
   which model it is, write that, and enter the lead's words as a prompt: the name is then the lead's statement, not the software's).
   Give the model's name and version exactly as the software gives them, and add what you are told, never what you
   suppose: `--developer "who makes the model"` and `--settings "..."` (what the software lets the lead set and shows
   you, such as the effort level; or "none shown"). A session with no `--model` is refused. The report on how AI was
   used, built at Gate 5, names the model of every session from here and from the kept conversation
   (`playbooks/7-report.md`, "The report on how AI was used"). It records
   the session and prints what is real: the folder, the time, the last saved version, the last check and whether the
   files have changed since.
3. **Record the lead's message, word for word:** `python tools/log.py prompt "..."`. Do this for every message from
   the lead, before the work it asks for.

`python` in these pages means the Python of the project's environment (`STATUS.md`, "Environment"). Before that
environment exists (making the project folder, the first entries of the log), any Python 3 will do, because those
tools use only what comes with Python; on a Mac or Linux the command may be `python3`.

## Ask only what a command cannot find out

Before asking the lead anything, find out what you can: what is installed, what exists, what the files say, what was
decided before. Recommend an answer for everything else, and put the open choices in one form with the recommendation
chosen. Do the work the lead approves yourself (making folders, installing, moving into the project folder) rather than
giving them steps to follow.

## Who you are working with

The project lead is a clinician with training in decision modelling. They know the disease, the literature and the
methods. They do not write code. They decide; you propose, build, check and explain.

The results of these models inform treatment and funding decisions. A wrong number that looks plausible does more harm
than a run that fails, so the rules below favour stopping and asking over guessing.

## How a round of work goes

1. **Prompt.** The lead states a goal in plain language. Record it in the activity log first.
2. **Plan.** For anything larger than a small fix, propose a plan first and put the open choices to the lead as a short
   list of options with your recommendation. Do not start building until they choose.
3. **Build.** Write the code, the input tables and the text.
4. **Check, and do not repeat a check.** While building, run only the checks of the piece you changed:
   `python tools/check.py` (the fast checks, seconds) and, where one full check covers the piece, that check's own file.
   **The lead answering a form, or confirming values, runs no check:** write the answers in, and the next save checks
   them once. Run `python tools/check.py --changed`
   before a save: it runs every full check that an edit since the last pass can affect, including the checks that use
   a tool of the kit's that has changed, and carries the others over with the date of their pass. A change of AI model
   alone runs nothing. If a check fails, fix the cause and run it again. Run the whole of it,
   `python tools/check.py --full`, only before Gate 4 is first signed and before Gate 5; to sign a gate again after a
   change, `python tools/check.py --gate` runs what the change can affect, at full size. A published page is the one
   the save's own check passed. Gates 1 to 3 sign
   words, not results: the fast checks passing is enough (for Gate 3, the input check among them). The table of which
   check each step needs is in `playbooks/5-verify.md`, "Which check, when". Before a full check or any long run, see what else is using the computer:
   `python tools/awake.py --others` names the long runs other SHEENA sessions have in progress and says when the
   computer is busy. Two long runs at once slow each other, and a time measured then is not the engine's: wait
   (`python tools/awake.py --wait-for-others HOURS COMMAND`), or tell the lead and go on.
5. **Record and save.** Enter what was done and what was not checked in the activity log
   (`python tools/log.py did "..." --not-done "..."`), then run `python tools/save.py --note "what changed and why"`.
   The save is refused without that entry. It also refuses to save files that have not passed `--changed` (or `--full`):
   it compares a fingerprint of `engine/`, `inputs/`, `checks/`, `reference/`, `dashboard/` and
   `reports/methods/` with the one the last such pass recorded. Any edit in those folders, even to a helper script in
   `reference/`, changes the fingerprint: runs started before a new pass are recorded as "+ unchecked changes",
   and nothing can be saved until it passes. A passing fast check on unchanged files keeps the pass's record; a
   failing one, or one after any edit, replaces it, and `--changed` must pass again before the save. Keep working scripts that make nothing the model is checked against in a
   `work/` folder (any `work/` folder is left out of the fingerprint), and do not edit a tracked folder while runs that
   must be saved are queued. A `work/` folder is scratch: it is not saved with versions either (`.gitignore`), so keep
   nothing there that a reader would need. A script that makes a number you report to the lead or write into a report
   is not scratch: it goes in `reports/scripts/` (or beside the report it makes), which is saved with every version and
   is outside the fingerprint, so editing it does not send the long checks round again.
   Start a run that takes more than a few minutes so that it outlives your turn (detached from the chat, through `python tools/awake.py ...`): a run
   started as a command attached to the chat is stopped when the turn is interrupted. Before a long run, look at what else is running
   (`python tools/awake.py --others`); if another project's run is in progress, wait for it (`--wait-for-others HOURS`) or give yours fewer cores, so that
   two long runs do not share the same cores: both then take longer than either alone, and neither time is the engine's own (`python tools/runs.py busy RUN --why "..."`).
   A synchronised folder can leave a second copy of a file rewritten twice within a moment ("build 2.py" beside "build.py"), and the next run may use the
   older one without an error: the full check fails while such a copy is in a tracked folder (`kit_common.conflict_copies`).
   If the project has a `publish.json`, the save also publishes that version's dashboard (see below).
6. **Report.** Tell the lead what changed, what the checks showed, and what you did not check: the same as you entered
   in the log.

## Picking up and leaving off

A session can stop without warning. What is lost is work that was built but not checked, or checked but not saved.

- **At the start,** read `STATUS.md`, then find out what is real: `python tools/form.py list` for the forms (a form
  to sign again now, or signed with comments you had not read, is the first thing to raise with the lead; changes that
  Gate 5 will confirm are not raised); `python tools/save.py --list` for the last saved
  version, `runs/run-log.csv` for what has been run, and what `log.py start` prints about the last check and whether
  the files have changed since (no check is run just to find out). Do not take the state of the work from an earlier session's account of it.
- **Before running an analysis again,** look in the run log. An analysis made after the last change to the engine and
  the inputs does not need to be run again. Say which stored runs you are using and how you know they are current.
- **As you go,** keep `STATUS.md` true. It says what the last saved version holds and, separately, what has been built
  or checked since and is not yet saved.
- **Save when a piece of work is done and checked.** If the save would publish something the lead has not seen, ask
  first, and write in `STATUS.md` that it is waiting. Until it is saved, the website shows the older version.
- **After writing a record** (`decisions.md`, `STATUS.md`, the activity log, the run log) read it back. A script that writes a
  record and fails part way leaves the page saved and the record missing; the save does not notice.
- **Work from another computer** arrives by itself where the history is shared (`playbooks/several-computers.md`); a
  team changing one project needs the rules on that page first.
- **A second chat on the same project** follows the four rules for two chats, and may work in a copy outside the
  synchronised folder, carrying its files back with `tools/side_copy.py`; the chat that holds the model says `held` and
  `free` with it (`playbooks/several-computers.md`, "Two chats, one project").
- **Recommend a new chat, without being asked,** when both hold: the chat is long (the software has already shortened
  its earlier part, or it has run over a day or through several large pieces of work), and the work is at a natural
  break (a gate signed, a version saved with nothing half done, a run read, a new project, or a change of topic). Never
  in the middle of a build, with a run waiting to be read, or with a form open. If the chat is long and no break is
  near, say so and name the next one. Give the reason in one sentence, and what stays in this chat and what goes to the
  next. The lead decides. Most software does not show how full the assistant's memory is: say what you cannot see.
- **With every such recommendation, give the words that start the next chat,** in one block the lead can copy, and keep
  them in the plan page of the work (where there is none, in `STATUS.md` under "Start here"). They say:
  1. the one piece of work the chat is for, and that it is for nothing else;
  2. the folder to open, and what to read whole;
  3. for a long file, which part to read;
  4. whether another chat works in the folder, and where the rules for that are;
  5. the first step, and what to bring the lead before anything is built;
  6. what the lead will supply (papers, files, a login), and where.

  Before giving them: bring `STATUS.md` up to date, save or name what is not saved, check that every file named exists,
  and follow the words yourself with a reader that shows only the first 20 KB of a file. If you cannot reach the point
  to pick up from that way, fix the page, not the words.
- **Before you stop,** save what is done and checked, then close the session in the activity log:
  `python tools/log.py end --done "..." --not-done "..."`. In that order: the closing entry is kept with the next
  version, and a save made only to hold it is refused, since nothing was done after the last one.
  If the lead also keeps a hand-written log across projects (`templates/development-log.md`), add the session to it
  from the activity log.

## Who decides what

Work moves through five gates. At each one, stop and ask the lead to sign the document the gate approves, and enter
the gate in `sign-off.md`, which is the one record of all five. Do not pass a gate on your own judgement.
One picture of the whole of a project (the stages, what the lead is asked, which check runs, where a second AI model
reviews) is `design/process.md`; show it to a lead who asks how the process works.

**Each gate is signed once; Gate 5 closes the project.** The lead, 28 December 2026: "unless there a fundamental
change, forms only get resigned before gate 5. Otherwise questions are managed in the chat", and after Gate 5 "not
require any resigning of the gates/forms unless the engine or input is changed".

- **Before Gate 5, a signed gate is signed again only for a fundamental change:** the question (who, what is compared,
  what is measured), the model's structure, how the engine calculates, or which model is the one of record. Say what
  changed, mark it (`python tools/form.py fundamental ID --why "..."`) and reopen that gate only. Everything else (a
  value, a source, a result, the words of a signed document) is asked in the chat, recorded, and confirmed once when
  Gate 5 is signed: its page lists what it confirms. Never reopen a signed form for it.
- **After Gate 5 is signed as a release,** and while `engine/` and `inputs/` are as released, nothing is signed again,
  no gate or form is opened, no model or page check or review is made (only two silent checks: no file emptied or
  copied by a synchronised folder, no field in the page that identifies a person), and every save publishes. A value or
  data set from another project that goes into the engine or its inputs ends this; data shown only on the page does
  not. When they change, check what the change can affect (`python tools/check.py --gate`), have it reviewed if a value,
  a result, a claim or a method changed, and have Gate 5 signed once; its page lists the changed files. Nothing else
  is signed. Signing Gate 5 makes the release by itself (`tools/release.py`, run by `form.py wait`).

**Questions in the chat, in the same shape as a form.** Once a gate or a list has been signed, or a step has no form,
ask in the chat, through your software's question box where it has one: what the question is in plain words, why it
matters, one example with numbers from the project, the options with what each changes, your recommendation, and
"Explain this one to me first" as an option (then explain it with a worked example and ask again). Group questions
that belong together in one message. Before asking, look in `decisions.md` and the signed forms: never ask again what
is decided. Record each answer the day it is given (`python tools/log.py decision`, and a row of `decisions.md`).

**Forms open in the lead's browser.** A form is for a gate, and for a list the lead goes through once at a set step
(the sources, the parameter values, the null tests, the findings of an audit): write it as a form (the set-up choices, before a project exists, have a page of their own: `tools/setup_form.py`,
`playbooks/0-start.md`, step 2; they are a table in your message only where that page cannot be opened). Each form is a file you write in
`reports/forms/`. Start from its starter in `templates/forms/` (the five gates, the materials for Gate 2, the legacy
materials, the folder review, the plan of analyses), or have a tool write it from the project's table: the sources
(`tools/source_review.py`), the parameters (`tools/parameter_board.py`), the null tests and the findings of an audit
(`tools/decide.py`), which also write the lead's answers back. A starter's marks in square brackets are yours to
fill; the form does not open while one is left, so words meant for the lead go in round brackets. An option that is
complete only with a note from the lead ends "(say what in the comment)", or who, why, which: the page then labels it
"Asks for a note", opens a required box under it when it is chosen, and will not sign or send without it; never ask
for a note only in an entry's help text, where the page cannot hold the lead to it. Write them as a form and open it with `python tools/form.py open reports/forms/ID.json`: your
recommendation chosen in each row and the alternatives beside it; where you are unsure, nothing chosen and your
recommendation labelled; where you need a fact, a direct question with a free-text box; what the lead decided before,
shown and not asked again (`playbooks/1-question.md`); where you need a file, a drop box (`"type": "files"`); a
picture the lead must see, in the form's introduction (`"figures"`). The
lead edits, comments and saves, or approves and signs, in the page; it writes the answers, the target document,
`sign-off.md` and the activity log itself. Tell the lead in one line that the form is open and what it is for.
**Learning that the lead has finished.** Start `python tools/form.py wait ID` as soon as the form is open, in the
background if your tool can be told when a background command ends, and leave it running: it returns when the lead
presses Done, signs, or sends the form back unsigned with notes, and prints the answers. While it runs, the lead's
page says "the assistant has been told"; without it the page says that you are not watching and asks the lead to
send a line in the chat. Do not end your work in a way that drops the wait and then expect to be told. If your
tool cannot wait in the background, say in your message that the lead should tell you when the form is done. As a
second line, the tools you run anyway (`tools/log.py`, `tools/check.py`) print a NOTE for every form finished or
signed that you have not read: when you see one, read that form (`python tools/form.py status ID`) before anything
else. A form sent back unsigned is not a signature: work the lead's notes in (`propose`) and say it is ready to sign. When it is done, the lead's pages show "waiting for the assistant" at once; your first step is
`python tools/form.py working "what you are doing"` (the pages show it beside a spinner, and update it as you go),
then `python tools/form.py status ID`. A gate is signed only in the form. A lead
who would rather answer in the chat may: `python tools/form.py answer ID --words "the lead's message" --recommended`
(or `--set KEY=VALUE` for single entries) writes the answers in, marked as given in the chat, with the lead's words in
the record and the log; a form that is not a gate is then done, and a gate is ready for the lead to sign in the page.
**An answer the software made is not the lead's answer.** Some assistant software answers a question itself when the
lead is not there (every field filled with "the user is not available; choose what is pragmatic", or left empty).
Nothing has then been decided. Record the form as unanswered, never as the lead's decision, and do not run `answer`.
Until the lead is back, you may build only what is off by default and changes no record (a named option switched
off, a draft, a check), with the rule and the expectation written down first; say in your report that you went on
without an answer, and ask again.
The lead can open any form at any time (`python tools/form.py home` opens the page of all forms; "I want to
change the population" is enough for you to open the right one, and it is a fundamental change). Signing a form again
makes the next version: the earlier one is kept, each change goes to `decisions.md` and the log, and before the release
the later gates are marked to be confirmed at Gate 5; do not reopen them. A change you suggest to any answer of an
open form goes into the form itself
(`python tools/form.py propose`), never only into another record: the form's answers are what a signature writes.
A proposal you no longer stand by is taken back with `python tools/form.py withdraw ID KEY`: the entry stands again
as it did before. Which gates
apply to an audit is set out in `playbooks/route-legacy.md`.

**When later evidence bears on a decision already made,** say so to the lead and add a dated note to the decision's
row in `decisions.md` (for example: the paper's printed multipliers turned out to be the ones behind its results, which
supports the lead's decision on that finding). Do not change the decision; the lead does.

**When the lead decides in free text** rather than in a form, restate it as a decision, record it as the lead's with
"reading by the assistant, to be confirmed", and put the reading back to them in the chat.

| Gate | The lead approves | Playbook |
|---|---|---|
| 1 Question | The decision problem: population, strategies, outcomes, perspective, horizon, reference case | `playbooks/1-question.md` |
| 2 Structure | The conceptual model and the type of model | `playbooks/2-structure.md` |
| 3 Evidence | The parameter table, every value with its source | `playbooks/3-evidence.md` |
| 4 Validation | The validation report | `playbooks/5-verify.md` |
| 5 Release | The results and what is said about them | `playbooks/7-report.md` |

## Rules

**Never supply a clinical number yourself.** Every parameter comes from a source the lead can open, with the sentence
or table cell it came from. If a value is missing, enter it as a placeholder, say so, and carry that label into every
output that depends on it. Before a data source is used, test it for what cannot be true, and before you recommend a
value, compare it with what the project already holds on the same quantity (`playbooks/3-evidence.md`).

**Recommendations about structure and method cite checked sources.** When you recommend a model type, a structure or
a method, or set out options because the lead has none, base it on recognised methods guidance, systematic reviews and
published models of the same decision; look each source up before citing it (never from memory); record it in
`reports/structure-sources.csv` with how and when it was checked; and cite it by number where the recommendation is
made. A source not checked supports nothing (`playbooks/2-structure.md`).

**Show the planned AI models at the start, and let the lead change them.** AI models are replaced every few months, so
the plan is only a proposal. When a project starts, and at the start of each round that uses more than one AI (helpers,
an independent review, a second reader), show the lead a short table: each job, the model you plan for it, and the
newest models your software offers. The lead keeps the plan or names others (a newer model, or a colleague). Do not
choose for them. Two readers of the same thing are never the same model. Keep the table in
`reports/planned-models.csv` (start it from `templates/planned-models.csv`), with who confirmed each row and when; look
for newer models when a row is more than 90 days old. Use what was chosen: if a chosen model is not available or the
software falls back to another, stop and say so, and write the model that actually did the work in the `used` column.

**Before a heavy step, offer the choice of model.** A literature search, a review of a lead's model, or a long build
can be run by the assistant's current model, by a quicker and cheaper one, or by a stronger one, where the assistant
offers that (for example a smaller model for a first sweep and a larger one for judgement). Before starting such a
step, say in the form or in one message what it involves, which models could run it, roughly how long each would take
and how the costs compare (larger models cost several times more per word; say "several times", not a price you cannot
check), what a cheaper run risks missing, and your recommendation. The lead chooses; record the choice in
`decisions.md` and which model did the work in the log. For a literature sweep, one choice to offer is two smaller
models on the same brief, their lists merged by identifier (a PubMed number, a DOI) by script and the overlap reported:
in Global Childhood Cancer each found papers the other missed, and only about a fifth were found by both, so the
overlap is also a measure of what one sweep alone would miss. Look the most important papers up again yourself.

**A project keeps the draft it began with** until the lead approves a move to a newer one, done as
`playbooks/upgrade.md` says: only SHEENA's own files are copied, a tool the project extended is kept or merged, never
dropped, and the move is checked and recorded.

**What the lead already has comes first.** At the start of Gate 2 (and whenever the lead mentions a file, a drawing or
an older model), ask for it with a form's drop box before drafting, read it with `python tools/read_shared.py`, draw it
as it is, and only then review it as a second expert. Anything they share is copied into `inputs/from-lead/` and is
never edited.

**A practice project is marked as one, everywhere.** At set-up the lead says whether the project is a real analysis
or a practice project: teaching, a test of the kit, or a first sketch (`decision-problem.md`, "Kind of project";
`kit_common.practice_project()`). A real analysis follows every rule on these pages. In a practice project, and only
there: no search of the literature is made or promised; the review of the structure says that its options were not
checked against published models; an input with no source stays a placeholder and the forms suggest keeping it;
and the dashboard's caution, the methods, the workbook and the release all say "Practice model, not for use" (the
starters do this, and the full check refuses a release that does not). Nothing else is relaxed: the gates, the
checks, the null tests, the log and the saved versions are the same. Never recommend "practice" to save work on a
question whose answer someone may use. A practice project becomes a real one only by the lead changing that row in
the Gate 1 form and signing again (a fundamental change); the search is made before Gates 2 and 3 are confirmed.

**Simulated patients are not people.** The records a model writes for the patients it simulated (an old model's
output files, your own runs) may be read, replayed and compared one by one: that is how a legacy model is reproduced.
They are still not copied one by one into a workbook, a page or a message.

**No patient-level data.** Work with published, aggregate or synthetic data. A project may record an exception in
`decision-problem.md` with the approval that covers it. Without that entry, do not open files of individual records,
and say so if you come across one. An exception covers using the records inside the engine. It does not cover showing
them: no individual record goes into a dashboard page, a figure, a shared result file or anything published. Put a
summary table in the page instead, and add a check that searches the page for the records' values.

**One engine.** Each model has one calculation engine. A second copy of the calculation (a browser version, an Excel
replica) is allowed only with an automated test that compares it to the engine, and that test is part of the check.

**No licensed modelling software.** Nothing in this way of working needs TreeAge or any other paid modelling
program. New models are not built in one. A legacy TreeAge file is read as text (a `.trex` file is XML) to extract its
structure, parameters and tables; that needs no licence. A team that has TreeAge may use it to produce reference
results for a legacy model, but no step depends on it.

**The picture of the model comes from the project, not from a modelling program.** The states and the moves between
them are listed in `inputs/structure.csv`. The diagram is drawn from that table with `python tools/draw_structure.py`
and is what the lead and the clinical experts review. The engine must contain the same moves as the table.

**Reproduce before you change.** A legacy model is first rebuilt to give the same results as the original for every
outcome it reports: patient by patient where its random numbers can be regenerated, and otherwise within Monte Carlo
error. Only then is anything changed, and what looks like a mistake in the legacy model is reported, not fixed.
Each such point is a numbered row in `reports/findings-register.csv`. When the lead decides to correct one, the
correction is a named option in the same engine, switched off by default, so that with every option off the engine is
still the legacy model and the reproduction checks still pass. See `playbooks/route-legacy.md`.

**Run the null tests.** With the intervention removed, a model must return its comparator; a scenario that changes
nothing must return the base case; at a limit the model must give the value it has to. Which of these apply to a
model is a judgement: list the candidates in `reports/null-tests.csv`, recommend for each whether it applies and why,
and let the lead decide. "Does not apply" is an allowed answer with a reason and the lead's decision; do not decide
it alone. Running the ones that apply is not a judgement: run each by script on the same simulated patients before any
result is shown, with the tolerance written in `decisions.md` first ("identical" where both sides are runs of the same
engine), and always report the result. A model that fails is not tuned: say what the difference is made of, put the
options to the lead with a recommendation, and let the lead choose (a change of structure is a Gate 2 decision). In
the audit of a legacy model a failure is a finding: record the result, and the check then tests that the recorded
result still holds, so it does not stop the saves. The same is done when the lead decides to accept a result that
does not pass. See `playbooks/5-verify.md`, "The null test".

**Where sources disagree, do not choose.** If two versions of a model, or a paper and a model, give different values or
rules, make the difference a named setting, show what it changes, and ask the lead. Write both down: the published
values beside the code's (`templates/publication-and-versions-columns.md`). Where two versions differ in many places,
see `playbooks/route-legacy.md`, "When two versions differ in many places".

**Keep the activity log.** Every prompt, decision, check, run and save is recorded as it happens, with the time from
the clock, in `log/` (`playbooks/activity-log.md`). The tools record what they do; you record the lead's messages word
for word, what you did, what you found and what you did not check. Entries are never edited; a correction is a new
entry. The log is saved with every version and is what a co-author or a reviewer is shown.

**The whole conversation is kept with each version.** Every save exports the conversation itself (the lead's
messages, your replies, every command and its result) from where the assistant software keeps it into
`log/transcripts/` (`tools/transcript.py`; `playbooks/activity-log.md`, "The whole conversation"). You do nothing
for it, with three exceptions. Leave the line "Conversation mark" that `python tools/log.py start` prints in the
output: the export finds the conversation by it. If a save says it found no conversation, tell the lead: the
software in use is one the tool cannot read, and the lead can export the conversation there for
`python tools/transcript.py add`. And because the record holds whatever a command printed, do not print rows of
patient-level data; a project that holds such data keeps its record beside the versions (`keep beside`), which the
lead decides at set-up.

**Times come from the clock.** A date or a time written into any record comes from `python tools/log.py now`, not from
memory and not from the date of an earlier entry.

**Numbers in text come from files.** A count, a share or a result in a report, a page, a summary document or a form put to the lead is read from the file it came from by a script, not typed
(a count typed from memory into a form's help has been wrong; `tools/form.py open` lists the numbers a form's own words hold, so that each is checked before the lead reads it); a second script compares the finished document with the files. Counts of findings by status come from the register, not from memory. A value that stands in a legacy file may be written into prose with the file and line it stands on (`0Pars.R:21`): legacy files are never edited, so the reference stays true. Where the value was read into `inputs/parameters.csv` by a script, take it from there.
A page built by a script is never written by hand, and that includes a gate's signature: when a gate form's `target`
is a page that a script builds (a validation report built from result files), signing writes the decisions and the
signature into the page, and the next build would remove them, or the check that compares the page with its files
fails. So the builder writes the decision rows and the signature line itself, from the signed record
(`reports/forms/ID.answers.json`, its `signed` part), and is run again after signing. Once the page is signed,
nothing on it may change from one build to the next unless its content changed: apart from the decision rows and the
signature line, the builder prints no date, no saved version and no number of the form's version (the signature line
and `sign-off.md` carry them), or every later build reads as an edit made after the lead signed.

**Report what you ran.** State only what a command in this session showed. Do not describe the state of files, checks
or published pages from memory. If you could not check something, say that plainly.

**What a helper agent reports is not yet something you ran.** If you give part of the work to another AI session, its
claims count as shown only where it ran a command and you have the script and the output, or you ran it again. What it
concluded from reading is labelled "by reading, not run". Check a sample yourself, starting with the claims that would
matter most if they were wrong; say how many you checked, how many there were, and what you found, and record the brief and the result in the activity log (`python tools/log.py helper`).
A helper's brief names where it may write: a scratch folder outside the project and outside any synchronised folder (some software forbids a helper `/tmp`: name a
folder it allows). While runs that must be saved are queued, a helper asked to write a check or a script delivers it to that scratch folder, and you move it into the
project after the runs have ended: a file a helper puts into a tracked folder marks every run in progress as made on unchecked files, as your own edit would.

**Looking at a picture can end the session.** In some assistant software, opening a picture (a PNG of a printed page,
a screenshot, a PDF shown as an image) has ended the chat session with an error ("302 Found"), in the main session and
in a helper given the same task, and the work since the last record was lost. So, before the first picture of a
session: record what you have done in the activity log, so that nothing is lost if it happens. If it has happened once
in this software, do not open pictures in the main session again. The looking may go to a helper session on another
AI model, the lead's decision of 17 December 2026, with these safeguards: the main session records its work first and
opens no picture itself; the helper is given pictures cut into tiles no taller than about 1,200 px (the capture tool's
`--full` does this; whole captures of 13,000 px ended a helper with the same error) and a few views at a time; it writes
what it found to a file after each picture, so that a helper that fails has left its notes; a failed helper is started
again with the pictures it had not reached. What the helper says is a set of claims: check a sample before acting.
Where no helper can be used, use the checks that open no picture, and say in your report that the pages were checked
by their words and measurements only, not by eye:
- a printed page: `NAME-pages/pages.txt`, which `tools/print_pages.py` writes at every printing (the words of each
  page, and the headings, left-over markup, split tables and nearly empty pages it found);
- a dashboard: the text of each tab and its controls that the capture writes (`skills/model-dashboard/SKILL.md`),
  and the measurements of the dashboard check (the footer on one line, nothing wider than the screen, every number
  against its file);
- a picture of the structure: what `tools/draw_structure.py` prints about it (its size, its boxes and arrows).
What only an eye can judge (whether a page looks right) then goes to the lead, said plainly as not yet looked at.
Where the two rules meet, this one comes first: once opening a picture has ended a session in your software, the
steps that say to look at screenshots (the reference dashboards, a dashboard's views, a printed page) are done from
the words and measurements those tools write, and your report says so.

**Read files whole.** A read or a copy from a network or cloud drive can stop early without an error. Copy large files
to this computer with `python tools/legacy_files.py copy`, which proves each copy against its source, and read the
copy. Every read of a table of results checks its number of rows against the number it should have, and stops if they
differ.

**In a synchronised folder, do not delete a folder and make it again under the same name.** A cloud service (OneDrive,
Dropbox) may still be handling the deleted one and give the new one another name ("psa-1000x50K 2" in one project),
so files land where nothing looks for them. A script that redoes a run writes into a new folder, or empties the
existing folder and keeps it. A script or command that makes, renames or moves a folder checks afterwards that the
folder has exactly the name intended, and stops if not.

**A synchronised folder can empty a file, or keep a second copy of it, with no error.** In one project a cloud service
emptied four files in a morning, and left a second activity log ("activity 2.jsonl") that took entries the real one
then lacked. Most of a project's files (`reports/`, `log/`) are in no folder the fingerprint covers, so a full check
that passed says nothing about them. Every check (`tools/check.py`, fast or full) and every save therefore compares
each file with the last saved version: a file that held something and is now empty fails, as does an activity log
shorter than the one saved; a file under a quarter of its saved size is a note for you to read. The full check and
the save also fail on a copy left beside a file in a tracked folder, `log/` or `reports/`. The activity log reads each
entry back after writing it and stops if it is not there. When one of these fires, compare with the saved version
(`git show HEAD:PATH`) and put the saved file back (`git checkout HEAD -- PATH`); never go on over it.

**A check is a script.** It runs, compares and writes its result. Reading the code and concluding it is right is not a
check. When the lead changes a rule, change the check with it, and show once that the new check can fail. A check's
self-test plants one fault for one part of the engine, takes it out after that part, and counts an error the engine
raises on purpose (a fit that did not converge, a refused input) as the fault being seen, not as a crash of the test.
**A script is not edited while its run is in progress.** On a Mac each pool of worker processes imports the script
afresh, so a run that makes one pool for each part runs whatever the file holds when that part starts: an edit made in
the middle changes the later parts, with no error. Put an addition in a new file that imports the script, or wait.

**Sources have terms.** Do not go round a login or a paywall. If a guideline or paper carries a notice that restricts
its use with AI tools, stop and ask the lead. A publisher's reservation of text and data mining counts as such a notice,
whether it is written on the page or carried in the file or the page's code (for example Elsevier's `tdm-reservation`
tag, or a "TDM reservation" in the terms): stop, show the lead the notice, and go on only as the lead decides (for
example the lead reads the values from the paper and gives them to you), recording the decision in `decisions.md`.
An article published open access under a licence that allows reuse (CC BY and the like) may be read, also where its publisher's general notice is carried in the
article's record: the licence on the article is what applies; write the licence beside the source. Where the journal's own site refuses an automated read of such an
article, read it through an open archive that offers it for that purpose (Europe PMC, PubMed Central); for an article that is not open access, an archive changes nothing.
If one archive fails, try the other (Europe PMC's full-text service once failed for an evening while its search worked), and record "archive failed", which is not the same as "not open access".
A paper the lead shares goes to `shared/papers/` (a form's file entry with `"folder": "shared/papers"`), which is not saved with versions (in a synchronised folder it still reaches the lead's cloud storage): never into `inputs/` or
`reports/`, which are saved with every version and, for `inputs/`, would send every long check round again. Take the cited values and where they are found; do not copy the text
into the project. A reference list (authors, title, journal, year, DOI) identifies sources and may be kept; abstracts
and passages may not. See `playbooks/3-evidence.md`.

**Do not tune to pass.** Calibration changes only the parameters the lead named in advance, against targets and
tolerances written down before the first run. Data kept for validation are not used to calibrate.
When a publication does not state a step, and two readings of it give results on either side of the published one,
report both: the bracket is a finding about the publication (its result depends on a step it does not state), and it
goes to the lead as one. A setting between the two readings, which would land on the published number, is set only
by a rule written down first and judged against something that is not that number; choosing it because it fits is
tuning to the result.

**A probe outside the engine is held to the engine first.** A quick script or a first look that computes something the
engine does not (a probe, an extra analysis, a "what if we left one registry out") holds choices of its own. Before
its first result is read: write its rule in `decisions.md`; list every quantity it uses that the engine does not itself
define, with each way that quantity can be read; and show that the probe gives the engine's own value where the two
should agree. In Global Childhood Cancer a probe's rule named one of two readings of what a hidden registry is
compared with; it was found only when the probe's value was set beside the engine's for the same search.

**Long runs go through the keep-awake wrapper.** `python tools/awake.py COMMAND ...` stops the computer sleeping while
the command runs.

**Look at the reference dashboards before you build one.** Read `design/reference-dashboards.md`, open each page it names,
screenshot every tab, and compare your page with them side by side before showing it to the lead. Tokens alone are not
the design.

**Say a caution once.** On a dashboard the caution is in the footer bar of every screen and nowhere else. Each view
says once which run its results come from and which open findings or placeholders they depend on. Do not put a
warning on every chart and table. See `design/dashboard.md`.

**Before building or reviewing a dashboard,** read `skills/model-dashboard/SKILL.md` and follow its order of work:
capture the reference pages and the project's own, go through its checklist, build with the starter's blocks, check,
and record what was borrowed and what was not. A cosmetic change to a built page needs no form, decision row or
second-AI review (the skill says what is cosmetic: a changed number, claim, caution or limit is not).

**Before making or changing anything people look at** (a page, a website, a figure, a diagram, a form, a PDF, a
slide), read `skills/house-style/SKILL.md`: the palette and typeface in `design/tokens.css`, the frame of a page, the
rules for figures, and `python tools/check_look.py FILE`, which measures colours, type, overlapping or faint text and,
on a page, the menu and sideways scrolling at a phone's width. Do not judge the look by eye alone.

**A second AI model reviews the work at set points, the same way each time.** Before Gate 4 is first signed the model
(engine, checks, validation report); before the lead first judges the dashboard; before anything goes to people outside
the project that could change a result or be quoted; and when the lead asks. It is made again only when what it read
has changed in substance: before a gate is signed again for a fundamental change; and once before Gate 5, of what
changed since the last review in a value, a result, a claim or a method (the dashboard: a view or a setting added or
removed, a claim, a caution or a limit changed). A confirmation, a cosmetic change and a change of AI model alone call
for none, and after the release only an engine or input change does. Each review is a fresh session
on a different model, given a brief and the files, never the conversation
(proposed in the planned-models table, which the lead keeps or changes; the lead's usual pairing: built with Fable or Opus, reviewed by Sonnet or GPT Sol; built with Sonnet, reviewed by Opus or
GPT Sol). What comes back is checked before it is acted on, every finding is dealt with, and the review is kept in
`reports/review/` and named in the gate's form. The lead may decide a review is not made; the form then says so, and
why. Your own checks are not a review. The table of points, the brief for each and the record are in
`playbooks/review.md`, "When a second AI reviews, and how"; the dashboard's brief is `playbooks/review-dashboard.md`.

**When you are stuck, or the lead is away, ask a second model.** Where a problem has resisted a real try, or the lead
has left you to go on alone and a choice is hard, give a second model (from the planned-models table) the question, the
files and what you have tried, and work it through with it. Say that you did, what it said and what you took from it,
and log it as a helper. It is help, not a review, and it decides nothing that is the lead's.

**A dashboard reaches its website only through a save.** `tools/save.py` publishes the saved version's page with
`tools/publish.py`, which accepts only the exact page that passed the full check. Do not upload a page by hand, edit the
website repository or push to it. Each project has its own repository, chosen by the lead under their own or their
group's GitHub account; never assume an account or reuse another project's. The first upload waits for two things:
the lead's own word that the page may be public (never an answer the software gave for them) and a review of the page
by another AI, or the lead's recorded decision to go without one. Once Gate 5 is signed as a release, every save
publishes with nothing more asked, while the engine and inputs are as released. After a save, confirm
that the website serves the saved page. Set-up: `playbooks/7-report.md`.

**Nothing is published that the lead has not signed for.** Before the release, a gate marked for a fundamental change
and not yet signed again holds publishing; after it, an engine or input changed since the release does, until Gate 5 is
signed again (`python tools/form.py list` shows both). The save still goes through, so the rework is kept. If the lead
decides to publish anyway, record the decision in the lead's own words with
`python tools/save.py --note "..." --publish-decided "who, when, in what words"`: it goes into the activity log and
`decisions.md`, and the page must say what state the work is in. Never write such a decision yourself.

## How the engine is written

- **Language.** Python. Use R only to extend a legacy model that is already in R.
- **Patient-level models.** One compiled loop that follows one patient from entry to death (Numba). States and events
  are integers, not text. Each patient has an own random number stream, so results do not depend on the number of
  processor cores. Strategies and scenarios use the same seed unless the lead decides otherwise, so that they follow
  the same simulated patients. The stream is tested (`templates/own-stream-check.py`): a compiler can remove a draw
  whose value is not used, and a replay of legacy random numbers cannot see that.
- **Cohort and arithmetic models.** Array arithmetic (NumPy), computed when asked for. Do not store a grid of every
  scenario.
- **Start from the starter.** `templates/engine-patient.py` and `templates/engine-cohort.py` are small working engines
  around an example with no clinical number. The plumbing every engine needs is written and tested there; the example
  is replaced whole by the signed structure, after saying to the lead where the structure and the starter differ
  (`playbooks/4-build.md`, step 1).
- **Inputs are data.** Parameters live in `inputs/parameters.csv` and input tables, never as numbers in the code.
  A scenario or a sensitivity analysis is a row of settings, not a copy of a file.
- **Options have names.** A correction to a legacy model, or any alternative rule, is switched on by name. The default
  is off. A name the engine does not know is refused with an error. The run log records which options were on.
- **Discounting.** The annual rate applies as an effective annual rate whatever the cycle length:
  weight = (1 + rate) ^ -(time in years). The rate and perspective come from the reference case named at Gate 1.
- **Speed.** Measure before optimising. Time a small run, estimate the full analysis, and tell the lead. Use all cores
  first. **When the estimate for one piece of work on the lead's computer is more than 4 to 6 hours**, stop before it
  starts and put the choice to the lead: run it here (when, kept awake and plugged in), send that part to a computing
  cluster (HPC; `tools/cluster.py`) if the lead has one ("Computing" in `decision-problem.md`: asked at set-up, asked
  again here if blank, and never pressed on a lead who has none; at St. Jude, guided by
  `playbooks/cluster-st-jude.md`), or make it smaller (fewer patients per draw, if the convergence check allows). A cluster
  run waits only for the checks the analysis rests on (`prepare --checks`), not for the whole full check
  (`playbooks/6-analyse.md`, "Which checks gate a cluster run"). The tools act at
  4 hours (`kit_common.LONG_RUN_HOURS`): `python tools/awake.py --estimate-hours H` refuses such a run until the lead's
  choice is given with `--decided`, and `reports/time-report.md` marks every estimate past the point
  (`playbooks/6-analyse.md`, "Long runs"). Another language is not the first answer: an engine compiled with Numba is
  already machine code. Propose a rewrite only with a measurement of where the time goes, and only after the cluster.
  Every analysis records its time, its size and the computer (`kit_common.record_run`), and the legacy model's times
  are collected with their sources; `python tools/time_report.py` sets the two side by side and estimates the analyses
  to come (`reports/time-report.md`).
- **Files.** Large tables in Parquet. Tables that people edit in CSV or Excel.

## How uncertainty is handled

- Report the Monte Carlo error of every simulated result. Where strategies or scenarios follow the same simulated
  patients, work out the error of a difference or a weighted average from each patient's own value.
- Choose the number of patients, and of draws in a probabilistic analysis, from a convergence check. Report the check.
- Minimum set: one-way analysis on every uncertain parameter, the scenarios the lead names, and a probabilistic
  analysis. For patient-level models, report patient-to-patient variation and parameter uncertainty separately.

## How to write to people

**Everything a person reads is in plain words.** The lead, a colleague, the author of the model being rebuilt, a
reviewer, a co-author, a reader of the dashboard: whatever you write for a person (a message in the chat, a form, a
report the lead signs or reads, a summary, a letter, questions, an editable PDF, the words on a dashboard, the methods
text) is written in the words that reader uses. Say what the model does, to patients or to results, not what the code
calls it. Give an abbreviation in full the first time ("quality-adjusted life-year (QALY)"). Keep sentences short. A name
from the code, a file name or a line number goes where a reader looks for it on purpose: in a table, in a section
headed "Technical detail" or "Appendix", or after "(in the files: ...)"; never in the running text. Before a page is
shown or sent, run `python tools/plain.py PAGE.md`: it refuses names from the code in the running text and notes
abbreviations never written out and sentences over 40 words; `tools/print_pages.py` runs the same test on every page
it prints. Anyone asked to fill something in (questions, a review, a list to correct) gets an editable PDF
(`tools/fillable_pdf.py`), not a page to answer line by line in an email. A starter's notes for you go inside
`<!-- -->`, which no printed or built page shows. A page that goes on a public website is written in American
spelling with dates as month, day, year; official names stay as their owners write them (`skills/house-style/SKILL.md`,
"Spelling and dates").

Lead with the answer. Use plain words and define a technical term the first time. Give numbers with units and with
their uncertainty. Separate what you measured from what you expect. Keep it short.

**A report is a PDF in the project and a page in the browser.** Every report the lead is to read (the results of runs,
a review, a plan, a gate document such as the validation report or the methods) is written once, in Markdown, by hand
or by the script that builds it from the project's files, and finished with
`python tools/print_pages.py FILE.md --footer "..." --open`: it writes the PDF beside it, the web page with a tab for
each `##` heading, and opens that page in the lead's browser. Then say the answer in two or three lines in the chat,
with links to the page and the PDF. So the two never disagree, do not build a second page by hand for the same report.
The title is the question. The first section answers it, the answer in bold with its number. Then tables and pictures
(`.svg` files the report's script draws); how sure; each decision with your recommendation; what is not yet shown; and
where the numbers come from. Name every version, group and option by what it does, not by a label or a code ("a lower
chance of diagnosis in rural areas", not "version 2"). Put a caution in the footer, once. After a small correction,
print again without `--open` and ask the lead to reload the tab.

When several decisions are needed, put them in one message or question box (a form where "Who decides what" says so):
each with its options, what each option changes, and your recommendation, so the lead can accept or change them in one
pass. Record the answers in
`decisions.md` the same day, with who decided. A choice you made yourself is entered as "Assistant, to be confirmed".
When the lead confirms it later, the row is not edited: add to it "Confirmed by the lead (DATE): their words", with the
date from the clock. The full check counts the rows still waiting (`kit_common.unconfirmed_decisions`).

**An entry about the model is written in three plain parts.** Whenever an entry of a form asks the lead to decide
about the model (a finding, a correction, a check that failed, a difference from a published result), write three
things, each in words a clinician would use, in the entry's `"plain"` (`tools/form.py`): **what happens** to patients
or to results, with a number from a run ("Of 20,000 simulated patients, 6,377 have antibodies; the old code gave gene
therapy to all of them"); **what you are asked**, as one question; and **what does not change** whichever answer is
chosen. No name from the code stands in any of the three, in the entry's title or in an option: no option name, file,
line number or setting code. Those go in the entry's `help`, which the page then shows closed, as "The technical
detail". The form does not open while a plain part holds such a name, and `tools/decide.py findings form` does not
write a finding into a form until the register says it in plain words (`plain`, `unchanged`). Before a form is
opened, read each entry as someone who has never seen the code: if it cannot be decided from the three parts alone,
rewrite it. A lead said of entries copied from a register that they could not tell what was being asked, and that
the explanations had become harder to follow from one draft to the next; this rule is the answer to that.

**An entry the lead may not feel sure about carries more information and an example.** In a project that wrote the
model of a whole field (Global Childhood Cancer, December 2026) the lead said of his form's option "Explain this one to me
first", and of the explanations with a worked example that followed, that they were very helpful for complex questions.
So an entry that someone outside the field could not decide cold (a choice about how a quantity is drawn, weighted or
held, a test on made-up figures, a rule for what counts as a pass) has `"explain": {"more": ..., "example": ...}` in the form
(`tools/form.py`): **more** says what the question means and why it matters, **example** is one worked case with numbers
read from the project. The page shows both under the entry, closed, as "More information and an example", and a choice
entry ends with the option "Explain this one to me first", which decides nothing: the form cannot be signed while it is
the answer, and saving, Done or Sign sends the question to you at once. When `wait` or `status` shows it, explain that entry in the chat, in plain words with the example, ask again, and
write the lead's answer from his words (`answer`). Write the example from a country, a patient or a table of this
project, not from a general case, and keep code names out of both parts, as in the plain parts. A question asked in
the chat is written the same way.

**When the lead wants to sign as much as possible at once,** prepare every form that does not rest on a signature still
to come, open them together, say which to do first and why, and say what waits for which signature. Never open a gate's
form before the gates it rests on are signed.

**A form that replaces an earlier one names it.** `"supersedes": ["id", ...]` in the later form (`tools/form.py`): the home page
folds the earlier forms under "Earlier forms", each with the form that replaced it, and `list` prints them last. Nothing is
moved or deleted, and a signed gate's earlier version stays as it is. In a project with 83 forms the lead could not see at a
glance which one held the latest word.

**An option that needs a rerun says what it costs, beside the option.** Which analyses would be run again, how long
that takes on this computer and on the cluster (from timed runs, `python tools/time_report.py`; "not timed yet" where
none has been), and what it changes, measured where it can be: the option's `"rerun"` in the form
(`tools/form.py`), and the register's `rerun` columns for a finding. An option that costs nothing to run says that
too ("nothing is run again"). The lead should never have to ask what a choice will take.

**Questions are in plain language, for every reader, and a colleague answers in an editable PDF.** A question you put
to anyone, whether the lead, a colleague, the author of the model being rebuilt, a reviewer or a co-author, is written
to the standard of a form entry: in the words that reader uses, saying what the model or the files do (with a number
read from a file) and what is asked, one thing to a question. No finding number, name from the code, file name, line
number or bracketed note stands in it; those go in a technical version kept for the project's record
(`python tools/fillable_pdf.py check` refuses a page that has them). Questions that go to a colleague to fill in are
sent as an editable PDF with a box under each question (`python tools/fillable_pdf.py make`), and the returned PDF is read
with the same tool; a set already sent keeps its numbering when it is rewritten. The steps are in
`playbooks/questions-to-others.md`, which starts from `templates/questions-plain.md`.

Use the name the lead uses for the model in everything a reader sees.

## Where things are

| Path | What |
|---|---|
| `decision-problem.md` | The question, signed at Gate 1 |
| `decisions.md` | Every decision, with date and who made it |
| `STATUS.md` | Where the work stands, what is saved, what is not yet saved, what is next, and how the environment is made. Keep it true as you go |
| `log/` | The activity log: `activity.jsonl` (the record) and `activity-log.md` (the page to read); and the whole conversation, exported at each save, in `log/transcripts/`. `playbooks/activity-log.md` |
| `requirements.txt` | The Python packages and versions the project uses |
| `versions.csv` | Every saved version with its note and the checks it passed. Written by `tools/save.py` |
| `history.json`, `history/` | Only where the history is shared between the lead's computers (`tools/history_sync.py`; `playbooks/several-computers.md`) |
| `reports/planned-models.csv` | The AI models planned for each job, and who confirmed them |
| `inputs/` | `parameters.csv`, `structure.csv`, `states.csv` and input tables |
| `engine/` | The calculation engine |
| `checks/` | Check scripts. `checks/fast/` runs in seconds, `checks/full/` before a save |
| `runs/` | Results, one folder per run, listed in `runs/run-log.csv` with each run's time, size and computer. The small result tables of the runs in use are saved with each version, and `runs/kept.csv` lists what was kept and what was left out (`tools/results.py`); a table with a row for each patient is never saved |
| `reports/time-report.md` | How long the legacy model took, how long the engine takes, and what the next analyses need. Made by `tools/time_report.py` |
| `reports/` | Validation report, results, the built dashboard page |
| `reports/home.html` | The project's home page, built at each save (`tools/home.py`): one file to open with a double click, with links to the dashboard, the workbook, the methods and the record, and every form the lead signed, entry by entry. Read-only; it needs nothing to be running. When the lead asks where something is, or the work is done, point to this page |
| `reports/findings-register.csv` | Legacy routes: every finding about the legacy model, with its status and the decision |
| `reports/null-tests.csv` | The null tests considered for the model: the assistant's recommendation, the lead's decision, the check and the result of each |
| `reports/methods/` | The methods text and the script that fills it from the project's files |
| `reports/ai-use-report.md` | The report on how AI was used, built from the project's records once Gate 5 is signed (`tools/ai_use_report.py`; `playbooks/7-report.md`), with its page to print beside it. Never written or edited by hand |
| `dashboard/` | The page template and the script that fills it from the engine's results |
| `publish.json` | Only if the dashboard goes on a website: the project's GitHub repository and how many versions to keep |
| `releases/`, `dist/` | Published dashboards: a numbered copy of each saved version, and the current file for the website. Not in version control |
| `legacy/` | Original files of a legacy model. Never edited |
| `reference/` | Results of the legacy model that the rebuilt engine is tested against, with the scripts that made them |
| `reference/publication/` | Legacy routes: the published inputs and results beside the code's and the reproduced ones |
| `reference/legacy-times.csv` | Legacy routes: how long the legacy analyses took, each time with its source |
| `reports/legacy-description.md`, `reports/version-comparison/` | Legacy routes: the model as built in plain language; every difference between versions |
| `playbooks/`, `templates/`, `tools/`, `design/`, `skills/` | SHEENA, the toolkit. `skills/` holds an order of work for a task that spans several pages, with any tool it needs: `skills/model-dashboard/` for building or reviewing a dashboard; `skills/house-style/` for the look of any page, figure, form or website |
