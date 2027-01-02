# Guided: running on the St. Jude cluster

For a lead at St. Jude who chose "St. Jude HPC (guided)" in the set-up form or the long-run form. It fills in
`playbooks/6-analyse.md` ("Running on a cluster") with what is known about St. Jude's cluster, so the lead is told what to do
in order instead of being asked for things they may not know. Everything else in that section still applies: a saved
version, the checks the analysis rests on passing on the cluster (`6-analyse.md`, "Which checks gate a cluster run"), `tools/cluster.py` for the jobs, and nothing else in a group folder
looked at.

What follows was learnt in one project (December 2026) and from the job scripts of the hemophilia B model (2020). The
items marked *check* are not confirmed. Correct this page when the lead or HPC support says otherwise. Never write the cluster's
address, the storage paths, a lead's user name, group folder or password here: this page is shared publicly. The
address and paths come from the lead, from St. Jude's research-computing intranet site, or from the assistant's own
private notes for that lead. Those go only in the project's
`decision-problem.md`, under "Computing".

## What is known

| Item | Value |
|---|---|
| Address | HOST below: the cluster's address, from the lead or the research-computing intranet site. Reached by SSH: `ssh USER@HOST` (USER is the lead's St. Jude user name) |
| Scheduler | LSF (`bsub` to submit, `bjobs` to see jobs, `bkill` to stop one); `tools/cluster.py ... --scheduler lsf` |
| Queues | `standard`, and `priority` for shorter urgent work: both used by the 2020 hemophilia B jobs (*check* that they are still current) |
| Jobs in one array | At most 4,000 (`MAX_JOB_ARRAY_SIZE`, shown by `bparams -a`): in one project 4,700 were refused after the check job had been taken. `prepare` splits a longer run into several arrays |
| Off campus | The hospital VPN must be connected. Without it the connection opens and then closes before the password prompt |
| Group storage | A group's folder on the cluster is also reached from a laptop as a network share, and the two paths follow a fixed pattern (seen for one group; *check* for each group, see step 3). SHARE and CLUSTER_PATH below stand for the two |
| Help | HPC support, through the research-computing intranet site; it has held weekly office hours (*check* the site for current times) |
| No account? | The lead asks research computing for one; nothing below can be done until they have it |

## The steps, in order

Do steps 1 and 2 when the project is set up or when the first long run is planned, steps 3 to 6 when a long run is
coming. Put each step to the lead as one short message with the exact command to type, and record the lead's answer
under "Computing" in `decision-problem.md` (with the date) and in the activity log as what the lead reported.

1. **Record the choice.** Under "Computing": St. Jude HPC, LSF, its address, VPN needed off campus. Ask for the
   lead's user name only when step 2 needs it.
2. **First login, by the lead.** "Connect the VPN if you are off campus, open Terminal, type
   `ssh USER@HOST`, and enter your password. Tell me if you see a welcome message and a prompt, then type
   `exit`." A connection closed before the password prompt means the VPN is not connected; if it still fails with the
   VPN, the lead writes to HPC support. Record "the lead logged in on (date)".
3. **Find the group's folder from the share the lead already uses.** Ask: "Which network folder does your group use
   on your laptop?" (in Finder, Go > Connect to Server; on Windows, a mapped drive). If it follows
   the usual pattern, the cluster path follows from it (the lead or the assistant's private notes have the pattern).
   Otherwise use the
   research-computing site's table of share paths and cluster paths, with the lead's say-so to read it, or ask HPC
   support. Do not search the cluster's storage with listings: a guessed listing in one project found nothing, and
   listings show other groups' folders.
4. **One subfolder for the project, agreed with the lead,** for example `CLUSTER_PATH/sheena/PROJECT`. The
   group's folder may hold other studies and patient data: look at nothing outside the project's subfolder. Record the
   rule in `decisions.md`.
5. **Prove the folder, from the lead's login.** The lead types, on the cluster:
   `mkdir -p SUBFOLDER && date > SUBFOLDER/sheena-marker.txt && cat SUBFOLDER/sheena-marker.txt`
   and then opens `sheena-marker.txt` in the share on the laptop. The same date in both shows that the cluster folder
   and the share are the same storage, and that the account can write there. Ask HPC support how much room the group
   has (*check*: the quota command was not yet confirmed), and compare it with what the run will write. Record "same
   storage, writable, checked on (date)". Until this is done, results come back by copying them (`scp` or `rsync`).
6. **The connection you work through, opened by the lead.** When jobs are about to run, the lead connects the VPN and
   types, in Terminal on the laptop:

   `ssh -o ServerAliveInterval=30 -o ControlMaster=yes -o ControlPersist=8h -o ControlPath=~/.ssh/sheena-%r@%h USER@HOST`

   and enters their password. That window stays open. Through that connection, without a password, you then run
   `ssh -o ControlPath=~/.ssh/sheena-%r@%h USER@HOST 'COMMAND'`. Say what each command does before you
   run it. Close it when the work is done: `ssh -o ControlPath=~/.ssh/sheena-%r@%h -O exit USER@HOST`. Never
   store the lead's password or set up a key without the lead asking.

   **The connection drops** when the laptop sleeps, the VPN disconnects, or that window is closed (five times in the
   hemophilia B project). The sign is that your commands ask for a password or hang, or that
   `ssh -o ControlPath=~/.ssh/sheena-%r@%h -O check USER@HOST` says no master is running. Jobs already submitted keep
   running on the cluster; nothing is lost. Tell the lead what happened in one line and ask them to reconnect the VPN
   if needed and type the same command as above again. Before a long wait, suggest the lead keeps the laptop awake
   (plugged in, lid open) if you will need the connection afterwards: with the lid closed everything on the laptop
   pauses, including your connection, and in one project a failure sat unseen for four hours. Opening the connection with
   `-o ServerAliveInterval=30` added held for 51 minutes, against 12 without it (one project, 20 December 2026). If the group's
   folder is mounted on the laptop (step 5), job records and kept results can be read from the mount without the connection;
   submitting still needs it.

   **A loop that watches the jobs must never try to log in by itself.** Every command in it carries the lead's
   `ControlPath` and `-o BatchMode=yes -o ProxyCommand=false`, for example
   `ssh -o ControlPath=~/.ssh/sheena-%r@%h -o BatchMode=yes -o ProxyCommand=false USER@HOST 'bjobs'`: with the lead's
   connection open it works, and without it it fails at once, with no login attempt. The loop then waits for the lead to
   connect again, and goes on.

## Then the general steps

Continue with "Running on a cluster" in `playbooks/6-analyse.md`, with these values:

- `python tools/cluster.py prepare RUN --version vN --jobs N --command "..." --scheduler lsf --queue standard`. Copy
  the whole `cluster/RUN/` folder into the subfolder from step 4 (the package's `README.md` gives the commands, each with
  the window it goes in); no file of the package names the subfolder.
- A run of more than 4,000 jobs is split by `prepare` into several arrays, submitted together with
  `bash submit-jobs.sh`; each job keeps its number. If one array is refused, the others are still submitted and the
  refused one is named with its own command. No email is sent: the package's `README.md` gives the line to type for one,
  which waits for every array (`-w "ended(RUN-1) && ended(RUN-2)"`).
- While the last run's folder is still in the subfolder, send only what changed: `--from PREVIOUS_RUN`, with `--with PATH`
  for the files the version does not hold (`6-analyse.md`, "Running on a cluster", step 2). Copy with
  `rsync -a --partial` through the connection from step 6; after a drop, the same command goes on. `setup.sh` puts the
  rest together on the login node, with `git` and `sha256sum` only, and proves it. In one project the whole package took
  more than half an hour to copy on a slow evening; sending only what changed took under two minutes.
- Copy it only after step 5 has shown the subfolder can be written. In one project the group's folder itself was
  read-only to the lead's account (only some subfolders could be written); the package had then to be made again,
  which a package that names no folder no longer needs.
- The login nodes and the compute nodes run different system versions, so the system `python3` differs between them
  and an environment built on a login node did not start on a compute node. Load the cluster's Python module in every
  script: `--module python/3.9.9` worked on the compute nodes in December 2026 (*check* with `module avail python`).
  The environment needs the module loaded when it runs too, which `jobs.sh` does.
- Say in each instruction which Terminal window the command goes in: the one logged in to the cluster, or a new one
  on the laptop (copying files with `scp` or `rsync` runs on the laptop).
- Before copying, on the laptop: `python tools/cluster.py rehearse RUN`. It reads `cluster/RUN/` and refuses, saying
  what is wrong, unless `setup.sh`, `check.sh` and `jobs.sh` give each job everything in "What a job requires" below.
  `prepare` rehearses its own package; run it again after any change to the package, and always when the project's own
  script wrote the package. The hemophilia B project's own script built the environment where the jobs did not look
  for it: the check job passed and every job was lost, twice.
- Then `python tools/cluster.py fresh RUN`: it unpacks the package on the laptop as the cluster would, tries the first
  and the last job, and removes the copy. The two jobs run whole, so with long jobs it takes long (it says how long at
  most). It runs no checks (`6-analyse.md`, "Checks are not repeated").
- Run `setup.sh` on a login node through the connection from step 6, from inside the copied folder, then submit
  `check.sh` (`bsub < check.sh`, from the same folder): it
  builds the environment and runs the checks the run was prepared with on a compute node (`--checks`; the
  whole full check only if none were named). `jobs.sh` (or each array of a split run) waits for it
  (`done(RUN-check)`), and each job refuses to run unless it passed; a job that refuses names the missing file and the command that makes it.
  If the check fails, no job runs, but an "all jobs have ended" email still comes where one was asked for: say so, so
  that the lead does not take the email for results.
- **The dashboard checks need a browser, and compute nodes have none.** When the project's `requirements.txt` names
  playwright and a dashboard check gates the run, `check.sh` installs playwright's own Chromium into the run's folder (`browsers/`) after the packages, and
  `check.sh` and `jobs.sh` both set `PLAYWRIGHT_BROWSERS_PATH` to that folder. Without it the full check fails on the
  compute node and no job runs. The download is made from the compute node, as the packages are (*check*: if a node
  cannot reach the internet, or Chromium does not start for want of a system library, the check job's log says so; ask
  HPC support).
- **One short test job first:** prepare the run with `--jobs 1` and a small size (a few draws), submit it with
  `bsub < jobs.sh`, watch it with `bjobs`, and check that its record comes back and `gather` accepts it. Then prepare
  and submit the full set.
- Bring `runs/RUN/` back from the subfolder (through the share if step 5 proved it, otherwise as one archive through
  `ssh`). Make the checksum list on the cluster before the copy starts, then copy, then compare, with both lists sorted
  with `LC_ALL=C`: the package's `README.md`, steps 5 to 7. The shared connection can drop during a copy, and a copy
  resumed with `rsync --partial` is then proved file by file against that list (`6-analyse.md`, "Running on a
  cluster", step 6). Then run
  `python tools/cluster.py gather RUN --analysis ...`. When the results are large or the connection slow, read them on
  the cluster first and bring back the small tables (same section and step).
- LSF writes each job's time and memory at the top of its output. Add them to the time report with
  `python tools/time_report.py joblog logs/RUN_*.out --add`.

## What a job requires (check a project's own package script against this)

`tools/cluster.py prepare` writes a package that meets every line; a project whose own script writes or changes the
package must meet them too, and `python tools/cluster.py rehearse RUN` checks them on the laptop. RUNDIR is the run's
folder on the cluster: the folder `cluster/RUN/` was copied to, and the scripts are submitted from. No line names the
cluster's own folders: RUNDIR is found when the script runs (`LS_SUBCWD`, or the script's own place in `setup.sh`).

| Path or file | What it is | Made by |
|---|---|---|
| `RUNDIR/project/` | a checkout of the manifest's commit, unchanged | `setup.sh` |
| `RUNDIR/project/cluster/RUN/manifest.json` | a copy of the package's `manifest.json` | `setup.sh` |
| `RUNDIR/env/` | the environment, built on a compute node from `project/requirements.txt`: `python3 -m venv "$RUNDIR/env"`, then `"$RUNDIR/env/bin/pip" install -r requirements.txt` | `check.sh` |
| `RUNDIR/browsers/` | only when `requirements.txt` names playwright and a dashboard check gates the run (the whole full check, or a named dashboard check): `export PLAYWRIGHT_BROWSERS_PATH="$RUNDIR/browsers"` in both `check.sh` and `jobs.sh`, and `"$RUNDIR/env/bin/python" -m playwright install chromium` in `check.sh` before the check | `check.sh` |
| `RUNDIR/project/runs/RUN/node-check.json` | the check's record: exit code 0, the manifest's commit, the environment `RUNDIR/env`. Written by `"$RUNDIR/env/bin/python" tools/cluster.py node-check RUN`, run from `RUNDIR/project` (running `tools/check.py --full` alone does not write it) | `check.sh` |
| each job | `"$RUNDIR/env/bin/python" tools/cluster.py job RUN --job I`, run from `RUNDIR/project`, with the same `module load` lines as `check.sh`; with LSF, `#BSUB -w "done(RUN-check)"`, `check.sh` being `#BSUB -J RUN-check` | `jobs.sh`, or `jobs-1.sh`, `jobs-2.sh`, ... (more than one array takes; together they run 1 to N, each job once) |
| each job's record, `RUNDIR/project/runs/RUN/jobs/job-NNNNN.json` | carries a fingerprint of the manifest (run, command, commit, number of jobs, checks, stored files): a finished job is skipped, and `gather` takes it, only where that matches. Records written by a saved version whose tool had no fingerprint are taken as before | each job |
| stored files and `RUNDIR/home/` | only with `--with`: files under `stored/` copied into `RUNDIR/project/`; with files under `home/`, `export HOME="$RUNDIR/home"` in both `check.sh` and the job scripts; every file proved against `SHA256SUMS`, and unchanged since the check job (a job refuses otherwise) | `setup.sh` (which runs `assemble.sh`) |
| `RUNDIR/project.bundle` | the version's history, which `setup.sh` clones: carried in the first package unless `--repo` names git data already on the cluster; with `--from`, put together on the cluster | `prepare`, or `assemble.sh` |
| the command (`manifest.json`) | starts with `python` (the job then uses the environment's Python) or `../env/bin/python`; every `.py` file it names is in the saved version | `prepare` |

## Not yet tried

The split into several arrays, `--with`, `--from` and `fresh` follow what one project did by hand with its own scripts;
no run has yet used them on this cluster as `tools/cluster.py` writes them. Note here what the first one shows.

The Global Childhood Cancer packages (December 2026) were made with `tools/cluster.py prepare` and then changed by the
project's own script, and their check jobs and jobs ran `tools/cluster.py node-check` and `job` on this cluster. A package
exactly as `prepare` writes it has not been tried there. The hemophilia B project
(December 2026) submitted through its own package script, which taught the three points above (folder, system,
module) and that its exact random-number check failed on a compute node (`5-verify.md`, "Exact checks against stored
values"). The first project that submits `prepare`'s own package should correct this page: queues, the quota command,
whether the share and the cluster folder were the same storage, and anything that went wrong.
