# Moving a project to a newer draft of SHEENA

**Purpose.** Take a newer draft's tools and pages into a project without touching the project's own work, and without
losing what the project added to a tool.

A project folder is a copy of the whole kit made when it began (`tools/new_project.py`). Its draft is in its own
`KIT-STATUS.md`; the newer draft is in the SHEENA folder's. Staying on the older draft is allowed: say so in
`decisions.md`, with the reason, and the draft stays named on every page the project publishes.

## The assistant does

1. **Name both drafts.** Read the line of each `KIT-STATUS.md` (the project's and SHEENA's) that begins "Draft". Read every "Changes in
   draft …" section in between, and list for the lead, in plain words, what would change for this project: new or
   changed rules, tools, checks, forms.
   **If the lead names a draft and the SHEENA folder holds another** (the lead asks for the draft of last week; the
   folder has moved on twice since), do not choose for them. List the drafts that can be had: the SHEENA folder's
   own, and any earlier draft kept as a zip file near it (look in the folder that holds the SHEENA folder, and in its
   development log folder, for files named "Kit as it was before draft …"). Say what the later drafts add, give your
   recommendation, and move only once the lead has said which.
2. **Sort the files.** SHEENA's own files are `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`,
   `README.md`, `KIT-STATUS.md`, `playbooks/`, `templates/`, `design/`, `skills/` and `tools/`. Everything else is the project's
   (the engine, `inputs/`, `checks/`, `reference/`, `reports/`, `runs/`, `log/`, `STATUS.md`, `decisions.md`,
   `sign-off.md`, `decision-problem.md`) and is never copied over.
3. **Find what the project changed in SHEENA's files.** Compare each of SHEENA's files in the project with the same
   file in the project's own draft, where that draft is still at hand (a saved copy, or the project's first saved
   version in git), not with the newer draft. A file the project never changed is replaced. A file it changed (a tool
   it extended, a page it added a rule to) is not replaced blindly:
   - if the newer draft did not change that file either, keep the project's file;
   - if both changed it, merge: take the newer draft's file and put the project's additions back, or, where they
     cannot be merged cleanly, keep the project's version under its own name (for example the tool's name with "_project" added),
     take the newer draft's file, and say which the project uses;
   - never drop a project's addition without the lead's decision.
   List every such file and what was done with it.
   **What a tool now requires.** A tool can change what it needs from a project between drafts (a path, a file a
   command must have written first) without the project's own scripts knowing: in one project the cluster tool's jobs
   came to need an environment in another place and a record written on a compute node, the project's own package
   script did not provide them, and every job of an array was lost, twice. Each draft's "Changes in draft ..." in
   `KIT-STATUS.md` has a row headed "What a tool now requires" where this happens. Search the project's own scripts
   (`reports/scripts/`, `engine/`, `cluster/`, `checks/`) for every call to a tool named there, and bring each into
   line before the next run that uses it; for the cluster, `python tools/cluster.py rehearse RUN` tests a package on
   this computer before it is copied.
   A project that takes `tools/transcript.py` and the newer `tools/save.py` keeps the record of the conversation
   from its next save on (`playbooks/activity-log.md`, "The whole conversation"). Add the two lines for `work/` and
   `log/transcripts-local/` from `templates/gitignore` to the project's `.gitignore`. Before the `work/` line goes in,
   look at what the project's `work/` folders hold: from then on they are not saved with versions. A script that
   makes a number reported to the lead or written into a report is not scratch: move it to `reports/scripts/` first
   (`AGENTS.md`, step 5 of a round of work), and change what calls it. Versions saved before the move do not hold
   such scripts if they were in `work/` (earlier drafts left `work/` out): say in `STATUS.md` that those versions
   cannot rebuild those numbers alone, and where the scripts were. Ask the lead where the record
   is to be kept if the project holds patient-level data (`python tools/transcript.py keep beside --why "..." --by lead`).
   Conversations from before are not found by the mark; one started in the project folder is, while the software
   still holds it. Add the line for `reports/forms/.seen.json` from `templates/gitignore` too.
   A project that takes `tools/results.py` and the newer `tools/save.py` saves the small result tables of its runs
   in use with each version from its next save on (`6-analyse.md`, "What a saved version holds of the results").
   Before that save, run `python tools/results.py` and read the list with the lead: what would be kept, and what is
   left out and why. A table with a row for each patient that the list would keep (one the tool does not recognise:
   no patient column, an unusual number of rows) is renamed so that its name says what it holds, and the builds
   that read it are changed to the new name, before the save.
   A form started from a newer starter fills rows that the project's older copies of `reports/structure.md`,
   `reports/parameters.md` or `reports/validation-report.md` may lack: add the rows from the template before opening
   it (the form tool names each missing row).
4. **Put in place what the newer draft expects.** A newer draft can add project files that its pages and checks then
   rely on: list every file that `playbooks/0-start.md` and `tools/new_project.py` put in a new project in the newer
   draft, and put in place each one the project lacks, from `templates/`. None of them is optional because the
   project began on an older draft. For example `reports/null-tests.csv` (from `templates/null-tests.csv`):
   `5-verify.md`, `review.md` and the full check depend on it; for a project that lacks it, the null tests are then
   proposed to the lead as in `5-verify.md` before the next save. Say which files were added.
   A placed file can trip the project's own checks (a check that lists every file allowed in `inputs/` does not know a
   table the move has just put there). Add the new names to the project's own lists; that is expected, and is not a
   finding.
   **The order of the work in this step.** Step 4 asks for some changes to the project's own files (its checks, its
   engine's count of problems, its dashboard). Make them in this order, so that each is checked once: (1) place the
   files and copy the newer draft's tools (step 5's copy); (2) run `python tools/check.py --changed` once, which says
   what the move alone has done; (3) make the corrections to the project's checks and engine, each shown as below;
   (4) bring the dashboard's new parts in and build it; (5) run `--changed` again, which runs what (3) and (4) touched.
   A move need not end with `--full`: the next Gate 4 or Gate 5 runs it.
   - **A check that is placed for the first time may fail on what the project already holds.** The input check
     (`templates/input-check.py`) asks every row of `inputs/parameters.csv` for a quote; a row that stands for a whole
     table quotes what names the table in its source (`templates/parameters-columns.md`, "What a table row quotes").
     Fill the quotes by a script that reads them from the sources, not by hand.
   - **The model's name is one cell.** The tools take the name from the row "Name of the model in text that readers
     see" of `decision-problem.md`, whole. If the project's cell also says who named it and when, the name on every
     page becomes that whole sentence: keep the name alone in the cell and put who and when in a row of their own.
   - **The findings register gains columns** (`templates/findings-register-columns.md`): `plain`, `unchanged`,
     `measured_on` and the three `rerun` columns. Add them to the project's register. A finding still open needs
     `plain` (and, about the model or an input, `unchanged`) before it is next put to the lead; findings already
     decided may be left as they are.
   - **A file that is the target of a gate the route does not sign** is still put in place and stays unsigned. In an
     audit Gates 1 to 3 are not signed (`route-legacy.md`, "Gates on this route"), so `reports/structure.md` and
     `reports/parameters.md` are placed and never signed: write one line at the top of each saying so and where the
     content is (`reports/legacy-description.md`; `inputs/parameters.csv`). If the audit becomes an update, they are
     then signed as any Gate 2 and Gate 3.
   - **Where the project already holds the content of a newly placed table in tables of its own** (an older
     comparison of versions, an earlier list of findings), do not leave the new table empty beside them and do not
     retype them. Write a script, kept in the project beside the table, that maps the old tables into the new
     columns, and write "not recorded" in a column the old tables never held. The old tables stay.
   - **"Forward only".** If the lead asks for the move to change nothing that is already recorded, the new files are
     still placed, and each says in its first row or line that entries before the move are in the older table it
     names. Record the lead's words in `decisions.md`. What stays as it was, and why, is listed for the lead.
   - **Packages.** Compare `templates/requirements.txt` with the project's `requirements.txt`. A package the newer
     draft's tools or starters need and the project lacks (for example `playwright`, for the dashboard check) is
     installed into the project's environment at the version the template names and added to the project's
     `requirements.txt`. Say which were added. A project's own pinned versions are not changed.
   - **Questions to others.** `questions-to-others.md` asks for questions in plain language and, for a colleague to fill in,
     an editable PDF (`tools/fillable_pdf.py`; it needs `reportlab` and `pypdf`, added under "Packages"). Questions already
     sent are not rewritten unless the lead asks; the next set follows the page. A project's own script that wrote such
     questions is kept, and read beside the tool.
   - **Starters the project has made its own** (`dashboard/build.py`, `dashboard/template.html`, the checks in
     `checks/`, `reports/build_workbook.py`, `reports/methods/`) are the project's files and are not replaced. They
     fall behind without a word unless someone looks: one project kept its dashboard template and check from an early
     starter through three moves, and five faults the current starter's tests catch reached its published page. So
     look, at every move. Before the project's `templates/` folder is replaced, copy it to `work/templates-before/`.
     After the newer files are in, `python tools/starters.py changed work/templates-before` lists every starter
     that changed between the two drafts, the project's file made from each, and writes each change to
     `work/starters-diff/` to be read. A copy that is still the old starter is replaced by the new one; a copy the
     project has changed gets what it needs brought in, as a change of its own, checked and saved; say for each which
     it was. `python tools/starters.py` then shows where every copy stands, and names the tests of the starter's
     dashboard check that the project's own check lacks; the full check prints a note until it lacks none.
   - **The project's own checks are read once for tests that a value that is not a number passes** (`5-verify.md`,
     "Write each test as what is sound"): a test written as "below 0 or above 1" or "differs by more than" is true of
     no such value, so the check passes it. Rewrite each as what is sound (a number, and within its bounds) and plant
     a value that is not a number among the faults the check is shown to catch. A long check with no way of planting
     a fault (no self-test) is shown at the level of the expression instead: the old test passes a value that is not
     a number, the new one fails it, in two lines run by Python; say so in the record, and give the check a self-test
     when it is next changed.
   - **The pictures of the structure are drawn again** (`python tools/draw_structure.py`, with the strategies and
     titles as before). Pictures drawn by early drafts could not be read for a model whose states all exchange
     patients, and nothing looked at them. The tool now reports each picture's size and warns of one too wide to
     read; the full check notes a picture drawn by an earlier tool or older than its table. Look at each new
     picture (or, where pictures cannot be opened, read the size and the lists the tool prints), and show them to
     the lead if they differ from what the lead last saw.
   - **The view of the structure and its values.** A dashboard made from an older starter has no such view. Bring
     it into the project's own files: the function `structure_view()` and its two lines in `views()` from
     `templates/dashboard-build.py`; the part of `templates/dashboard-template.html` between "The structure and every
     value in it" and `function block`, the line that calls it at the top of `block`, and the styles that begin
     `.sp `; and the newer `templates/dashboard-check.py` as `checks/full/30_dashboard.py`, with the project's own
     settings and additions put back. Fill in `applies_to` in `inputs/parameters.csv` where it is empty, so each
     value has its place. Then build, check and have the page reviewed again (`review-dashboard.md`): its views changed.
   - **The report on how AI was used** (`7-report.md`, "The report on how AI was used"). An older project needs
     seven things to get it. (1) Four rows in the table of `reports/release.md`, above "Funding": `AI models`,
     `Why AI was used`, `Data and the AI provider`, `Checks by people`. (2) The four entries with those rows in the
     project's Gate 5 form: `python tools/ai_use_report.py form` writes them into a form that is already written
     (above "Funding"), each with its starting text from the records. (3) In
     `reports/methods/methods-template.md`, under "Use of an AI assistant", a line `{{ai_models}}` above the list
     from the activity log and a line `{{ai_report}}` below it. (4) In `reports/methods/build_methods.py`,
     `import ai_use_report` and `**ai_use_report.methods_fields(ROOT)` in what `fields()` returns; and, after the
     methods text is written, `python tools/ai_use_report.py build` once Gate 5 is signed (the newer starter runs it
     itself). (5) One run of `python tools/transcript.py export`, which writes `log/transcripts/models.csv` from the
     conversations already kept. (6) The agreement under which the lead uses the assistant software, asked once and
     recorded in the lead's words: `python tools/ai_use_report.py agreement "..."`. (7) The row `Review of the
     results by people` in the "Gate 4 decisions" table of `reports/validation-report.md`, with its entry in the
     Gate 4 form from `templates/forms/gate4-validation.json`, if Gate 4 is still to be signed; a project past
     Gate 4 is not made to sign it again for this, and the lead adds who reviewed the results in the Gate 5 text.
     From the next session on, start each session with the model as the software gives
     it (`AGENTS.md`), and say in each entry whether work was run or read (`activity-log.md`).
     **What will read "Not reported", because it was never recorded:** the model of any session that said "not
     told" or nothing, where no kept conversation covers it; the model's developer and settings; how many pieces of
     work were run and how many only read, where the entries say neither; and, in a project released before this,
     the lead's four answers, until Gate 5 is opened and signed again. A project already released must build the
     report at the move (the full check asks for it): tell the lead which rows read "Not reported" and offer to open
     Gate 5 again for the four answers. In such a project, add the four rows and the four entries (1 and 2) only
     when the lead opens Gate 5 again: `reports/release.md` is a page the lead signed, and a row added to it is a
     change after signing, which the full check reports until it is signed again. Never fill an answer in from what
     the lead said elsewhere.
   - **The record of results.** Copy `templates/results-of-record.csv` to `reports/`, and write a row for each reported
     quantity from the signed validation report (`6-analyse.md`, "The results of record"). A table the page's builder
     writes by its own script names its sources with `made_from()`.
   - **The view "How AI was used".** A dashboard made from an older starter has no such view. Bring into the
     project's `dashboard/build.py` the function `ai_view()` from `templates/dashboard-build.py`, and add the view
     it gives to what `views()` returns, last (the starter does it in three lines before `return out`; where a
     project's `views()` returns a list, end the list with `+ [v for v in [ai_view()] if v]`), and into `checks/full/30_dashboard.py` the setting `AI_VIEW`, the function
     `ai_check()` and its call at the end of `files_check()` from `templates/dashboard-check.py`. The view needs no
     change to the page's template. Then build, check and have the page reviewed again: its views changed.
   - **The engine is the project's own** and is never replaced by a starter engine (`templates/engine-patient.py`,
     `templates/engine-cohort.py`). Read the starter beside it once, for two things an older engine may lack, and
     put what is found to the lead as a finding: whether the record of random numbers given to the check of the
     streams holds only what the engine asked for (`4-build.md`, step 2), and whether a chance that is not a number
     is counted as a problem (a test written as "below 0 or above 1" lets it through).
     A correction to what the engine counts as a problem, and nothing else, may be made at once when a test shows
     that it changes no result: run the base case before and after, on enough patients that every state, strategy
     and setting is reached (2,000 patients for each was enough in one project), show that every output is
     identical, and show that the new count can fire (plant a chance that is not a number: the count goes from 0
     to some). Then make the change and report it to the lead with both tests. Anything that changes a result, or that cannot be shown to
     change none, waits for the lead as a finding.
5. **Copy and check.** Copy the newer draft's files in. Run `python tools/check_kit.py --quick`: the kit's tools were
   tested when the draft was released (`tools/kit-manifest.json` holds what passed), so it tests this computer's
   Python and browser and only the tools the project changed or merged, in a minute or so. Then
   `python tools/check.py --changed`: it runs every full check whose own files changed and every check that imports a
   tool of the kit's that changed in the move, and carries the rest. A record of a pass made under an earlier draft did
   not keep the tools' fingerprints, so the first `--changed` after such a move runs every check that imports a
   tool. A gate signed again takes `--gate`, and Gate 5 runs `--full` (`5-verify.md`, "Which check, when"). A project
   already released stays released at the move: the model it released is the saved version its Gate 5 names, so while
   its engine and inputs are unchanged, nothing is checked or signed again (tell the lead so). Where the
   project's `checks/reads.json` is missing or lists few of its checks, offer to add a line for each full check (then
   one `--full` to prove them), a `--quick` version for each that takes more than about 3 minutes, and, only where none
   reads or writes a file another writes, `"_side_by_side"`. A check that now
   fails because the newer draft checks more is a finding about the project, not a reason to keep the older tool:
   report it. The newer check also compares every
   file with the last saved version: a file it reports as emptied, or a copy left by a synchronised folder in
   `log/` or `reports/`, is put right from the saved version before anything else (`AGENTS.md`, "A synchronised
   folder can empty a file").
6. **Record.** One row in `decisions.md` (from draft …, to draft …, the files kept or merged, the lead's approval), a
   note in the log (`python tools/log.py note "..."`), a line in `STATUS.md` under "Where things stand" (moved from
   draft … to draft …, and when; the project's draft itself is on the line of its own `KIT-STATUS.md` that begins "Draft"), then save.

Do not move a project to a newer draft in the middle of an analysis whose runs are not finished: finish, save, then move.

## The lead provides

Approval of the move (or the decision to stay), after reading the list of what would change.
