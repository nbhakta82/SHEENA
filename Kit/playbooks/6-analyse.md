# 6 Analyse

**Purpose.** Produce the results the question asks for, with their uncertainty.

## The assistant does

1. **Base case.** Each strategy with the parameters of the signed table (Gate 3): the confirmed values, and any placeholders the lead signed as placeholders, which every result that depends on them then names. Report outcomes with Monte Carlo error. For
   cost-effectiveness: costs, effects, incremental results, and the frontier.
2. **One-way sensitivity.** Every uncertain parameter across its range. Show the ten with the largest effect and flag
   any that change the preferred strategy.
3. **Scenarios.** The structural and policy scenarios the lead named, in `inputs/scenarios.csv` (copied from
   `templates/scenarios.csv`; columns in `templates/scenarios-columns.md`): one row per setting that differs from the
   base case, a parameter's new value or `option:NAME` set `on`. The engine refuses a setting it does not know.
   A run may name several scenarios together (`A+B`): their settings are merged, the options they switch on are
   combined, two scenarios that set the same parameter are refused, and the run log records the combined name.
   An engine started from the Kit's starters (`4-build.md`, step 1) runs the scenarios named after `--scenario`,
   separated by commas, in one run with one table of results, which is the form the dashboard's starter reads.
4. **Probabilistic analysis.** Draw the parameters from their distributions and rerun.
   - The starter engines do the plain case (`--draws N`): each value drawn from the distribution of its own row,
     every strategy on the same draw, one row for each draw and strategy written to `draws.csv`. The points below are
     the project's to add to it: the sizes, the shares drawn together (the starter refuses a row that names such a set,
     so that it is not left at its central value), the tables of the value of information, and the convergence table.
   - Choose the number of draws and the number of patients per draw from a convergence check. A probabilistic analysis
     averages over draws, so each draw usually needs far fewer patients than the base case.
   - Use the same patients and random numbers across strategies within a draw, so differences between strategies are
     not noise.
   - Size it from a pilot of a few dozen draws: compare the Monte Carlo standard error of one draw with the standard
     deviation between draws, and say the ratio as it is (for example "one tenth"), not only as a share of variance.
   - If every draw uses the same seed, the Monte Carlo error is largely shared by all draws: it shifts the mean and
     both limits together. Report it next to the interval.
   - Report intervals and the probability each strategy is preferred across thresholds. With three or more
     strategies, also say at each threshold which strategy has the highest expected net benefit: it is not always the
     one most often preferred. Offer the lead the expected loss of each strategy and the value of perfect information
     as an entry of the form that puts the plan of analyses to them (`templates/forms/analysis-plan.json`: the
     analyses, the scenarios, the size of the runs, the thresholds, these two, and any run over four hours; a form of
     its own at this step, since Gate 3 is signed by now); they are worked out from the same draws at no extra run.
     `kit_common.value_of_information(costs, effects, thresholds)` gives all of these from the draws, one row for each
     threshold and strategy; the run writes them to a table in its folder, so the workbook and the dashboard show
     them from the file. The thresholds are the lead's. For a patient-level model say beside them that chance error
     within a draw pulls the probabilities towards an even split and makes the value of information too high.
   - Probabilities that leave one state are drawn together (`3-evidence.md`, "Probabilities that share a state"):
     the engine takes the sets from `kit_common.dirichlet_sets()`, and the check of the run calls
     `kit_common.joint_draw_problems` on the draws.
   - **The headline result is the base case** (every input at its central value), and the mean of the probabilistic
     analysis is always reported beside it, each named for what it is. The two are the same when results respond to
     the inputs in a straight line and differ when they do not. Compare them by script, for the extra cost and the
     extra effect of each strategy on the frontier: the difference between the base case and the probabilistic mean
     beside the standard error of that mean (in a patient-level model, with the chance error of the base case too).
     Go to the lead, with the two results side by side and what each is, in two cases: a difference larger than twice
     that error, or the two preferring different strategies; and whenever the reference case signed at Gate 1 asks
     for the probabilistic result. The lead then decides which leads, and the decision goes in `decisions.md`. Do not
     switch the headline yourself.
   - **A cohort model** has no Monte Carlo error within a draw, so the points above about patients per draw and shared
     seeds do not apply. Size the number of draws from the standard error of the mean incremental cost and effect as
     draws are added (for example after 10, 25, 50 and 100), written by the run to a convergence table, and stop when
     it is small beside the differences the lead cares about.
   - One draw is shared by every strategy. Where the engine refuses a parameter a run does not read, let the
     probabilistic run pass the whole draw (which names a run reads can depend on the drawn values), and keep the
     refusal for scenarios and one-way runs.
5. **Subgroups** named at Gate 1.
6. **Placeholders and open findings.** Any result that depends on a placeholder input or an open finding says which.
   On a dashboard this is said once per view, not on every chart.
7. **Legacy routes, after corrections:** the model as built, each correction alone, and all together, on the same
   simulated patients; and one sensitivity analysis for each decision the lead kept but was unsure of.

## Incremental results

When one strategy costs less and gives more effect than another, say that it dominates and leave the ratio out. A
negative cost per QALY means nothing and reads like a result ("Gene vs Pro, -5,503,535 per QALY" was printed by one
project before this rule). Write the ratio only when both the cost and the effect are higher, or both lower, and say
which. `kit_common.icer_text(d_cost, d_effect)` returns the words to use; tables, the workbook and the dashboard take
them from it.

**Three or more strategies.** Order them by cost and take out, first, every strategy that another dominates (costs no
less, gives no more) and then every strategy that a mix of two others beats (extended dominance: its ratio is higher
than that of the next, more effective strategy). A ratio is given only between neighbours on what is left, the
frontier. `kit_common.frontier([(name, cost, effect), ...])` does this and returns, for each strategy, its status, what
it is compared with and the words to print. Never compare every strategy with the cheapest one and call the results
incremental.

## Standard errors when strategies share patients

Runs that follow the same simulated patients are not independent. The standard error of a difference between two
strategies, or of a weighted average of several scenarios, is worked out from each patient's own difference or
weighted result, not by combining the standard errors of the separate runs.

## Runs come from a saved version

An analysis whose results will be reported is run after `python tools/save.py`, so the run log names the version.
The analysis script writes "unsaved" or "unchecked changes" in the log when that is the case.

A later version that changes only the page or the text uses the stored runs. An analysis is current if it was made
after the last change to anything it is computed from: the engine, the inputs, the reference files, the tools it uses
and the scripts that make its numbers. The run log gives the version it was run from. Since then,
`git diff --stat vN -- engine inputs reference tools reports/scripts` and
`git status --short -- engine inputs reference tools reports/scripts` (files not yet saved) should show nothing; where
one lists a file the run does not use, say which and why. Say which stored runs a version uses.
If there is doubt, run the shortest analysis again and compare its files with the stored ones byte for byte. A run made
only to compare keeps its line in the run log, with `comparison only` in the `status` column
(`python tools/runs.py comparison-only RUN --reason "..."`); its output folder may be removed. A value in the run log
that was recorded wrongly (the cores of one cluster job where a hundred jobs ran, a time in another unit) is corrected
with `python tools/runs.py correct RUN COLUMN VALUE --why "..."`: the old value stays in the row's notes. Never edit the
run log by hand.

Every result shown to a reader says which run it comes from: a full run, an uncertainty analysis with fewer patients
per draw, or a live run in the browser.

A run that turns out to be wrong, or is replaced, stays in the run log, marked `superseded` with the run that replaces
it (`python tools/runs.py supersede`; `4-build.md`, step 4). `STATUS.md` names the runs in use. Each run has a name of
its own: name a run with the version it was made from (`base-v3`, `psa-v3`), so that the run made again from a newer
version has its name ready (`base-v4`) and the earlier one stays in the log beside it.

## The results of record

Some results exist more than once: a fit made again, a validation run after a correction. The older files stay where
they are, and nothing on them says they were replaced. In one project a public page showed the limits of an earlier fit
(7 of 9 met) while the signed report described the later one (3 of 9). It did so for days, and every check passed,
because each compared the page with the file the builder named.

So keep one record of which folder or file holds the result of record for each reported quantity:
`reports/results-of-record.csv` (copied from `templates/results-of-record.csv`; columns in
`templates/results-of-record-columns.md`).

- **Write it when the lead signs.** At each signature, a row for every quantity the signed text reports: the validation
  report at Gate 4, the runs released at Gate 5. A result made again after that is not the result of record until the
  lead has signed it: the row is changed then, and not before. A row for work the lead has not signed yet leaves
  `signed_by` empty.
- **Name the narrowest place.** Where a folder holds both the old file and the new one, name the file or the newer
  folder.
- **Read through it.** The dashboard's builder takes the path from the record (`kit_common.of_record`), not from a path
  typed into it, and a script that writes a table for the page does the same and says what it read (`made_from`).
- **Give the headline counts.** Where the report states a count ("3 of 9 limits met"), put its words in the row and say
  where the page shows it. The dashboard check then reads both and compares them.

The dashboard check fails a result table read from a place the record does not name, a count that differs from the
signed report's, and a record that names a run since marked `superseded`. A project without the record is checked as
before.

## When the engine changes

A change to the engine or the inputs needs two saves, because results are run from a saved version and the page must
equal the logged runs.

1. Build the change and its checks. The page still shows the earlier runs and says so. Check and save.
2. Run the analyses from that saved version.
3. Rebuild the page from the new runs, check and save again.

Do the second save in the same piece of work. Between the two, the saved and published page shows results from before
the change: tell the lead before the first save, and write in `STATUS.md` that the second is pending. Do not stop in
between without saying so.

## Checks are not repeated

In one project the same checks ran up to five times for one change: by hand, to see what each check reads, in the save,
in a fresh copy of the cluster package and on the cluster. The lead stopped the work: "we have got to stop running full
checks on everything every time" (22 December 2026). The rule for every project:

- **While building,** run only the checks of the piece just changed.
- **At a save,** `python tools/check.py --changed`.
- **Before a cluster run,** in the fresh copy, unpack and try two jobs (`python tools/cluster.py fresh RUN`), with no
  checks. The check job on the cluster runs the named checks, and no job starts unless they pass.
- **Every check** (`python tools/check.py --full`) only before Gate 4 is first signed and before Gate 5; a gate signed
  again after a change takes `--gate` (what the change can affect, at full size).

## Speed

Time one draw first and tell the lead how long the full analysis will take. Run long analyses through
`python tools/awake.py`, which also records how long each took and the most memory it held. It says, before it starts,
which long runs other SHEENA sessions have in progress on this computer and whether the computer is busy
(`python tools/awake.py --others` asks without running anything): a run timed beside another project's is slower than
the engine, and a full check beside one took twice as long. Wait for the other run
(`python tools/awake.py --wait-for-others HOURS COMMAND`) or tell the lead and say in the run's notes that the
computer was shared. Before a large analysis,
show the lead `reports/time-report.md` (`python tools/time_report.py`): what the legacy model took, what the engine
takes now, and the estimate for the analysis planned. After it, the report holds the measured time. If the estimate is
longer than the lead accepts, propose in this order: fewer patients per draw (if convergence allows), all processor
cores, a cluster running the same code (if the lead has one; "Long runs", below).

## A probabilistic analysis in parts, and what is drawn

- **Continuing a run that stopped part way.** Give each draw its own stream, seeded by the run's seed and the
  draw's number (never by the order in which draws happened to run), and write each finished draw to the run's
  folder as it ends. A run that stopped is then continued from the first draw not written, and parts made at
  different times, or by different jobs, combine into the same result as one run. The check of the run reads the
  parts whole and requires every draw exactly once.
- **A range whose base value sits at one end.** A range taken from another model or setting can have this model's
  base value at its edge, or outside it; the mean of the draws then sits far from the base case and the
  probabilistic result with it. The input check requires the value to lie inside its range; where it lies at an end,
  say so to the lead with what the draws will do, before the run, and record the lead's choice of range.
- **A setting that describes care is not an uncertainty.** Which price list a site uses, or which utility set, is a
  fact about a place or a choice of the analysis: it is a scenario or a site's setting and is not drawn. Only what
  is uncertain about a value is given a distribution. Where the two are mixed in one row, split them.

## Long runs

The lead set the point at **4 to 6 hours of the lead's own computer** for one piece of work (12 December 2026, from the
hemophilia B audit: its probabilistic analysis of 1,000 draws was estimated at about 1½ days on an 8-core laptop at
100,000 patients per draw, and 8 days at 500,000). The tools act at 4 hours (`kit_common.LONG_RUN_HOURS`). Above it:

1. **Before the work starts,** show the lead the estimate (`reports/time-report.md`, which marks it) and the choices
   in one form, with your recommendation:
   - **Run it here:** when (overnight, a weekend), through `python tools/awake.py --estimate-hours H --decided "..."`,
     plugged in and with the lid open. A laptop under load for hours may slow down as it heats; compare the time of
     the first draws with the estimate and tell the lead if it is slower.
   - **Send that part to a cluster** ("Running on a cluster", below), **only if the lead has one.** Read "Computing" in
     `decision-problem.md`. If it names a cluster, this is usually the recommendation: it finishes sooner and leaves
     the lead's computer free. It suits the probabilistic analysis, analyses that will be repeated (the model as built,
     the corrected model, other versions), and replaying large original files stored near the cluster. If the entry
     is blank, ask in the same form whether the lead has access to a computing cluster (HPC), with "No", "St. Jude
     HPC (guided)" and "Another cluster" as answers, and record the answer there. If it says none, leave this choice out and recommend one of the other two; do not
     ask again in this project unless the lead raises it. A cluster's data rules also apply: if "Computing" says the
     project's data may not go there, leave it out too.
   - **Make it smaller:** fewer patients per draw, chosen from the convergence check, never against it.
2. **Record the lead's choice** in `decisions.md` and give it to `awake.py` with `--decided`; `awake.py` refuses a run
   whose estimate is past the point without it, and enters the estimate and the choice in the activity log.
3. **Whatever is chosen,** write the results of each draw or job as it finishes, so a run that stops can restart where
   it stopped; keep summaries for each draw rather than every patient of every draw (per-patient files of 1,000 draws of
   a large model can fill a laptop's disk: about 120 GB in the hemophilia B estimate). Keep per-patient files for a
   few draws only, and name them in the run log.
4. **Another language is not the answer to a long run.** An engine compiled with Numba is already machine code: in the
   hemophilia B audit it was about 11 times faster than the legacy R code on one core and 60 times on eight, and eight
   cores gave about 5 times one. Measure where the time goes before proposing a rewrite, and propose one only if the
   measurement shows a gain that a cluster cannot give.
5. **Before starting a long step, look for what was left behind.** In one project a check left running in a scratch copy
   started new workers for an hour and slowed every save. `python tools/awake.py --others` names only the long runs
   started through the kit and says when the computer is busy. So also list the processes older than a few minutes that
   name the project's folder, its environment or a scratch copy of it (macOS and Linux: `ps -axo pid,etime,command`;
   Windows: Task Manager). Stop only your own, by process number (`kill PID`), never by name. If you cannot tell whose
   a process is, ask the lead.

## Running on a cluster

The same code, from a saved version, with the same checks, recorded as one row of the run log.

**At St. Jude,** follow `playbooks/cluster-st-jude.md`: it gives these steps with St. Jude's scheduler, VPN, storage
and support described (the address and paths come from the lead), and the commands for the lead to type. For another cluster, the steps are:

**Before the first job: the folder and the access.** Do this when a long run is coming, not before; recording the
folder at planning is enough until then.

- **The first login.** Ask the lead for the cluster's address, their user name and the scheduler; the
  research-computing site usually has them. From off campus a VPN is often needed: a connection that opens and then
  closes before the password prompt usually means the VPN is not connected. The lead logs in once, by hand, to show
  the account works. Record what the lead saw as the lead's observation, not as something you ran.
- **One folder of the project's own.** Clusters usually give a group folder that the whole group shares and that may
  hold other studies, including patient data. Results go into one new subfolder, named for the project, that the lead
  agrees to. Look at nothing else in the group folder: do not list it or read from it. Record the rule in
  `decisions.md` ("Assistant, to be confirmed" until the lead says yes).
- **Both names of the folder.** A group folder is often also reachable from the lead's computer as a network share
  (for example `smb://SERVER/Groups/GROUP` on the laptop for `/PATH/TO/GROUP` on the cluster). Record both
  under "Computing" in `decision-problem.md`. Find the cluster path from the share path the lead already uses (the
  research-computing site often has a table of share paths and their cluster paths), or ask the cluster's support.
  Do not search the cluster's storage for it: guessed listings miss a folder under a slightly different name, and
  list other groups' folders. A matching name does not show they are the same storage. Prove it once:
  write a small marker file from the cluster into the project's subfolder and read it from the share (and the other
  way). Until it is proven, bring results back by copying them, not by assuming they appear on the share.
- **Write access and room.** Check from the cluster that the lead's account can write to the subfolder, and how much
  space it has (the cluster's quota command). Compare with the estimate of what the run will write (summaries per
  draw; per-patient files only for a few draws).
- **Whose login.** At first the lead logs in to the cluster themselves, in their own window, and you give the commands
  to type. A way for you to send commands through the lead's login (for example an SSH connection the lead opens and
  lets you reuse) is set up with the lead when jobs are about to run: the lead connects the VPN, opens the connection with a command
  you give, and types the password themselves. It is never set up by storing a password, and it is closed when the
  work is done. Begin with one short test job before the full set. The lead can close the cluster window (`exit`) whenever nothing is running.
- **A loop that watches the jobs never tries to log in by itself.** When the shared connection has gone, a plain `ssh`
  starts a new login, and a loop repeats it. Give every command in the loop the lead's `ControlPath` and
  `-o BatchMode=yes -o ProxyCommand=false` (for `rsync`, inside `-e`): it uses the lead's connection or fails at once.
  The loop then says the connection is gone, waits for the lead to open it again, and goes on.

**Which checks gate a cluster run.** Only the checks the analysis rests on, not the whole full check. In the Global
Childhood Cancer project (20 December 2026) the whole full check on a compute node took 15 to 19 minutes (it builds the
environment, downloads a browser for the dashboard's checks, then runs every check) and stopped one run three times: twice
for checks of the dashboard page, which the analysis does not use, once for a null test of the model, which it does. The
lead's words: "I do not understand why we need to run full checks every time we submit jobs on the cluster, especially
when parts of the full check have no bearing on the job being submitted". So:

- **What gates the jobs:** the fast checks, the full checks that read what the job's code reads (its engine, the inputs
  it loads, and the null tests of that engine), and the check of the job's own outputs. Derive the list from what the
  job's code reads and from `checks/reads.json`, not by hand from memory: the risk is a check left off by mistake. Leave
  out the dashboard's checks, the other models' replays and reports, and with them the browser. Put the list in
  `decisions.md` as the assistant's reading, to be confirmed by the lead, and pass it as `prepare --checks`. For an
  example, the fit of the new model in that project waited for 10 of its 46 checks, and later for 11: they passed on the
  cluster in 622 seconds, against 15 to 19 minutes for the whole check, and 3,600 jobs started about 11 minutes after
  submission (the whole run took about 40 minutes).
- **What does not change:** every save still passes the checks its change can affect (`--changed`); a cluster run still
  comes from a saved version; every copy is still proved file by file; the whole full check still runs before Gate 4 is
  first signed and before Gate 5. The cluster's job records say which checks gated the run, and `gather` refuses a job let through by other checks.
- **The risk, said plainly:** a fault that shows only on the cluster's processor, in a check that is left out, is not
  seen there; it shows when someone runs the full check on another computer. Two faults of a dashboard page were found
  that way. If the lead wants cover, the rest of the full check can run there too, reported and not required.
- **Try two jobs in a fresh copy on the lead's computer before sending the package:**
  `python tools/cluster.py fresh RUN`. It unpacks the package as the cluster does (the version cloned fresh, the stored
  files, and a home folder that holds only what the package carries), runs the first and the last job, and removes the
  copy. A file the package does not carry is then missed here and not only there. It runs no checks ("Checks are not
  repeated", above): a fault that only a check would find now shows on the cluster and costs one more login, a risk the
  lead accepted. It uses this computer's Python and system, so it does not stand for the check job.
- **A change by another chat or model of the same project does not gate this run** once the list is named, but it still
  travels in the saved version. Say so to that chat: a page or a second model in the same project is no reason for the
  analysis to wait.

1. **Split the work** into independent jobs: draws of a probabilistic analysis, strategies, scenarios, or files to
   replay. Each job writes its own output files, named by its number; no two jobs write the same file. Because each
   patient has an own random stream (`4-build.md`), results do not depend on how the work is split.
2. **Prepare** on the lead's computer, from a saved version:
   `python tools/cluster.py prepare RUN --version vN --jobs N --command "python engine/... --job {job}" --scheduler lsf`
   (or `slurm`). It writes `cluster/RUN/`: a manifest with the version and its commit, `setup.sh`, `check.sh`,
   `jobs.sh` and the steps in `README.md`, each step saying which Terminal window it goes in. Ask the lead for the
   cluster's folder, account and queue; do not guess them, and do not use another project's. No file of the package
   names the cluster's folder: the whole of `cluster/RUN/` is copied there, and the scripts find where they are when
   they run, so a change of folder needs no new package.
   Have the folder proven writable from the lead's account first (a marker file, as above): a group folder can be
   read-only to its members. `setup.sh` tests it again and stops if it cannot write; the package is then copied to a
   folder that can be written, not made again.
   - **The project's history** travels in the first package (`project.bundle`, kept out of saved versions), so nothing
     else has to be put on the cluster first. `--repo PATH` names git data that is there already.
   - **More jobs than the scheduler takes in one array** (4,000 on LSF unless `--array-limit` says otherwise): `prepare`
     writes several arrays and `submit-jobs.sh`, which submits them all. A refused array does not stop the others, and
     is named with the command that submits it alone. Each job keeps its number from 1 to N and waits for the check.
     The package sends no email: its `README.md` gives the line to type for one, after every array has been accepted.
     Any other step that follows the run waits for every array.
   - **Files the version does not hold** that the jobs or the checks read: `--with PATH`, repeatable, for a file or
     folder in the project or under the lead's home folder. They travel in the package, proved by their sums, and are
     not saved with versions. The check job proves them and notes each one's size and time, and a job refuses to start
     if one has changed since.
   - **Send only what changed:** `--from PREVIOUS_RUN`, while that run's folder is still on the cluster. The package
     holds the new commits and the changed files; `setup.sh` puts the rest together from the earlier folder on the login
     node and proves all of it. Copy it with `rsync --partial`: after a dropped connection the same command goes on.
   - Then try two jobs in a fresh copy: `python tools/cluster.py fresh RUN`. They run whole, and it says how long that
     may take at most.
3. **Set up once on the cluster** (`setup.sh`, on a login node, from inside the copied folder): test the folder, then
   make this run's own checkout of the saved version inside it. Each run has its own checkout, its own environment
   and its own logs, all inside its folder: the check job writes to the project's files (its activity log), so one
   checkout shared by several runs would not move cleanly to the next version.
4. **The check job** (`check.sh`, one job on a compute node): it builds the environment from `requirements.txt` there
   and runs the named checks there (`prepare --checks`, above), or `python tools/check.py --full` if none were named.
   Reusing the environment (it took 8 minutes and 6 GB each run) was done by hand in one project and is not yet in
   `tools/cluster.py`: rebuild the environment only when the list of packages changes, and prove every file after.
   Starting from the last run's unchanged files is `prepare --from` (step 2). The login node, where you type, and the compute nodes, where jobs
   run, can run different systems: an environment built on the login node may not start on a compute node (in one
   project the login node's `python3` was an older Python on the compute nodes). Load the cluster's Python module in
   every script (`prepare --module NAME`; ask the lead or the cluster's support which). Submit nothing else until the
   check job passes: it shows that the computers the jobs run on give the project's results. A check that passes on the
   lead's computer and fails here is a finding about the check or the engine, not bad luck (`5-verify.md`, "Exact
   checks against stored values").
5. **Submit** `jobs.sh` (or `bash submit-jobs.sh`, for several arrays). Each job runs `tools/cluster.py job`, which refuses files that are not the prepared commit or
   whose check job has not passed, and records its own time, exit code, computer, system, cores and memory.
6. **Bring back** `runs/RUN/` (the job records and the outputs). **First make the checksum list on the cluster,** before
   any copying, so that every file can be proved against what the jobs wrote however many tries the copy takes. Then
   copy, as one archive streamed through `ssh` (`ssh USER@HOST "cd ... && tar -czf - runs/RUN" | tar -xzf -`, in a
   window on the lead's computer). Large per-patient files may stay on the cluster, named in the run's notes: leave the
   same files out of the list and the copy, or they show as differences. If the connection drops during the copy, do
   not start again: resume with `rsync --partial` through the same connection, which keeps what has arrived (in one
   project the connection dropped several times and 1,081 files came back this way, each proved). Copying thousands of
   small files one by one (`scp -r`) can time out: in the hemophilia B project 2,101 files timed out with `scp -r` and
   came back as one archive in 59 seconds. Then make the same list on the lead's computer and compare the two, both
   sorted with `LC_ALL=C sort` (macOS and Linux otherwise sort file names differently). The package's `README.md` has
   the commands (steps 5 to 7).
   Then run `python tools/cluster.py gather RUN --analysis ...`. It refuses while a job is missing, failed or ran other
   files, and otherwise writes one row of the run log with the version the jobs ran: the time on the clock in
   `seconds`, as for every run, the cores of one job in `cores`, the number of jobs in `jobs` and their run time
   added up in `job_seconds`, so the time report and the methods text say "100 jobs of 8 cores each" and not "8
   cores". A run gathered before these columns existed is corrected with `python tools/runs.py correct`. Failed jobs are submitted again alone; a
   finished job does not run twice.
   - **Tidy the copies once the results are in.** After `gather` accepts a run, compare the working copy with the
     project's copy file by file, then offer the lead the duplicates and finished rehearsal folders for removal, with
     their sizes and the proof; archive the job logs in `cluster/job-logs/`. Delete nothing without the lead's yes.
   - **Read large results where they are.** When results are large or the connection slow, run the saved version's own
     reading scripts on the cluster, as a job, and bring back their small tables. Then copy the files, prove them, run
     the same reading on the lead's computer and compare. A difference is a finding.
   - **A rule for passing a test is a script, written before the results arrive.** Where a test must pass before the
     real results are looked at, record the rule in `decisions.md`, write it as a script, and try it on a good example
     and on a spoiled one: it must pass the first and refuse the second. Run it after the jobs (on a cluster it can be
     queued behind them), and let the real results be opened only if it passes.
7. **The rules go with the work.** Patient-level data go to a cluster only if `decision-problem.md` records an approval
   that covers it. The cluster copy's activity log is not the project's: the project's log records the run when it is
   gathered. The scheduler's own job logs can be added to the time report (`python tools/time_report.py joblog`).


## Jobs on a cluster and the run log

Jobs that run at the same time never write `runs/run-log.csv`: `kit_common.record_run` is not made for several
writers. A job writes its results and its own times into the run's folder and no row; `python tools/cluster.py
gather` then records the run once, from all of them (`playbooks/cluster-st-jude.md`). Where the cluster needs its
module system switched on or cleared before a module is loaded, give the lines with `--before`; where the full
check takes longer than two hours there, give its limit with `--check-hours`.

## Output

Report every loss or gain against the comparator. If the model has a null-test result that is not zero, report it with
the results and say which structure the results come from (`5-verify.md`, "The null test").

Result tables in `runs/`, logged in `runs/run-log.csv`, and figures in `reports/`.

**What a saved version holds of the results.** At each save the small result tables of the runs in use (not
superseded, not a comparison only) are saved with the version, where they are in `runs/RUN/`: tables and small
records (`.csv`, `.tsv`, `.json`, `.txt`, `.md`) of up to 5 MB each. A copy of the version taken on another computer
can then build its dashboard and workbook again and compare them with their tables. Never saved: a table with one row
for each simulated patient, whatever its size, and files that are not tables (Parquet, arrays); those stay on the
computer that made them, or on the cluster. `runs/kept.csv`, saved with the version, lists every file of the runs
in use: kept or not, its size and fingerprint, and why it was left out. So write each summary a reader will be shown
as a table of its own in the run's folder, apart from the per-patient output, and give a per-patient file a name
that says so (`patients.parquet`, `patients-A.csv`). `python tools/results.py` shows what the next save would keep.
A probabilistic analysis writes one table with a row for each draw, not only a file for each draw or each job: a run
that adds hundreds of small files to every version is named by the save (`tools/results.py`), and its script is
then changed to write the one table and to keep the single files in a folder of their own outside the run's output
folder.
