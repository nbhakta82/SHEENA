#!/usr/bin/env python3
"""Run part of an analysis on a cluster, from a saved and checked version, and bring its record back.

    python tools/cluster.py prepare RUN --version vN --jobs N --command "python engine/run.py ... --job {job}"
                            --scheduler lsf|slurm [--cores 8] [--memory-gb 8] [--hours 4] [--queue NAME] [--account NAME]
                            [--module NAME ...] [--checks A,B,...] [--array-limit N] [--with PATH ...] [--from PREVIOUS_RUN]
                            [--repo PATH_OR_URL]
    python tools/cluster.py rehearse RUN           (on the lead's computer, before the package is copied to the cluster)
    python tools/cluster.py fresh RUN              (on the lead's computer: unpack as the cluster would and try two jobs)
    python tools/cluster.py node-check RUN         (started by the check job on a compute node; not by hand)
    python tools/cluster.py job RUN --job I        (started by each cluster job; not by hand)
    python tools/cluster.py gather RUN --analysis probabilistic [--patients N] [--draws N] [--simulations N] [--purpose TEXT]
    python tools/cluster.py --self-test

prepare (on the lead's computer) writes cluster/RUN/: manifest.json (the run, the saved version and its commit, the
command, the number of jobs), setup.sh (run once on a login node: test that the folder can be written, then check out
exactly that version), check.sh (one job on a compute node: build the environment there from requirements.txt and run
the checks there), jobs.sh (one array job for the scheduler) and README.md (the steps, each saying which Terminal
window it goes in). The whole folder is copied to the cluster, into the project's folder there; no file names that
folder, so the same package works wherever it is put, and a change of folder needs no new package. Everything the run
makes on the cluster stays inside the copied folder: logs/, its own checkout of the project (project/, a fresh one for
each run, so a check that writes to the project's files cannot get in the way of the next run) and its environment
(env/). Submit the scripts from inside that folder.
The first package carries the version's history as project.bundle, which setup.sh clones (kept out of saved versions
by cluster/RUN/.gitignore); with --repo, the git data already on the cluster at that place is cloned instead.
The command must contain {job}, the job's number from 1 to N; each job must write its own output files.

A scheduler takes only so many jobs in one array (MAX_JOB_ARRAY_SIZE in LSF, often 4000). --array-limit N (4000 for
LSF unless given; none for Slurm unless given, where it is MaxArraySize less one; 0 for none) splits a longer run into
jobs-1.sh, jobs-2.sh, ..., which submit-jobs.sh submits together (a list that is refused does not stop the others).
Each job keeps its number from 1 to N and waits for the check job (LSF); anything that follows the run, such as an
email (none is sent by the package), must wait for every list.

--with PATH (repeatable) carries a file or folder that the jobs or the checks read and the saved version does not hold:
one inside the project goes to stored/ in the package and setup.sh puts it into the checkout; one elsewhere under the
home folder goes to home/, and check.sh and jobs.sh use that folder as the home folder on the cluster. Every one is
proved against its sum, the check job records its size and time of change, and a job refuses to start if they differ.
--from PREVIOUS_RUN sends only what changed since an earlier run whose folder is still on the cluster beside this one:
increment.bundle holds the new commits, and a stored file with the same sum as one of the earlier package's is not sent
again. assemble.sh (run by setup.sh, on the login node, with bash, git and sha256sum) puts them together there: the
earlier run's git data (its project.bundle, or its project/ checkout) plus the new commits become project.bundle,
proved by the commit, and every file is proved by its sum (SHA256SUMS). The copy and assemble.sh can both be run again
after a dropped connection. Keep PREVIOUS_RUN's folder on the cluster until this one is set up. With --with or --from,
cluster/RUN/.gitignore keeps the files and bundles out of saved versions.

fresh (on the lead's computer) copies the package to a scratch folder outside the project, sets it up there with its own
setup.sh from a fresh clone of the version (with --from, assemble.sh puts it together from a stand-in for the previous
run's folder), sets the home folder to one that holds only what the package carries, and runs the first and the last
job's command, whole (so with long jobs it takes long; it says how long that may be). It runs no checks (the check job
does that on the cluster), uses this computer's Python, writes nothing into the project's runs/, and removes the scratch
folder. It says what it put in place of what is on the cluster. The cluster's gate is not touched: only `job` has it.

The login node and the compute nodes of a cluster can run different systems (in one project a newer system on the
login node, whose python3 was a different, older Python on the compute nodes): an environment built on the login node
may not start on a compute node. So the environment is built, and the checks run, by a job on a compute node, with
the cluster's Python module loaded (--module, given to every script; ask the lead or the cluster's support which).
When the project's requirements.txt names playwright and the check job runs a dashboard check (the full check, or a
named one; compute nodes have no browser), check.sh also installs playwright's own Chromium into the run's folder
(browsers/), and check.sh and jobs.sh both set PLAYWRIGHT_BROWSERS_PATH to that folder.

rehearse (on the lead's computer, after prepare and after any change to the package) reads cluster/RUN/ and refuses,
saying what is wrong, unless setup.sh, check.sh and jobs.sh give each job everything listed under "What a job
requires" below: the same environment, the same modules, the same PLAYWRIGHT_BROWSERS_PATH, every file, and job
numbers that run from 1 to N. It runs
nothing on the cluster. prepare rehearses its own package; a project whose own script writes the package, or changes
it, runs rehearse before copying it.

With prepare --checks A,B,... (the usual way: only the checks the analysis rests on are run on the cluster, as playbooks/6-analyse.md,
"Which checks gate a cluster run", says; without the list the whole full check gates) node-check runs those scripts in place of the
whole full check, and a job starts when they passed there on the prepared commit.
Otherwise node-check (in check.sh) runs tools/check.py --full on the compute node and writes runs/RUN/node-check.json: the exit
code, the commit, the version, the node's system and Python, and the environment it ran in. A check that passes on the
lead's computer can still fail here: a stored reference made on one computer may hold only what that computer needed
(playbooks/5-verify.md).

job (on the cluster) refuses to start unless the files checked out are the manifest's commit, unchanged, and the check
job passed on a compute node with that commit, in the same environment (runs/RUN/node-check.json); a refusal names the
missing file and the command that makes it. It runs the command (a command starting with "python" runs the
environment's Python), then writes runs/RUN/jobs/job-NNNNN.json: the time, the exit code, the commit, the
version, the computer, the cores, the most memory held, and a fingerprint of the manifest (run, command, commit, number of
jobs, checks, stored files). A job that finished already under the same fingerprint is not run again.

What a job requires (check a project's own package script against this list; rehearse does)
RUNDIR is the run's folder on the cluster: the folder cluster/RUN/ was copied to, and the scripts are submitted from.
  RUNDIR/project/                              a checkout of the manifest's commit, unchanged (setup.sh)
  RUNDIR/project/cluster/RUN/manifest.json     a copy of the package's manifest.json (setup.sh)
  RUNDIR/env/                                  the environment, built on a compute node from project/requirements.txt
                                               by check.sh: python3 -m venv "$RUNDIR/env", then
                                               "$RUNDIR/env/bin/pip" install -r requirements.txt
  RUNDIR/browsers/                             only if requirements.txt names playwright and a dashboard check gates the
                                               run: check.sh and jobs.sh both
                                               export PLAYWRIGHT_BROWSERS_PATH="$RUNDIR/browsers", and check.sh runs
                                               "$RUNDIR/env/bin/python" -m playwright install chromium before the check
  RUNDIR/project/runs/RUN/node-check.json      written by check.sh, from RUNDIR/project:
                                               "$RUNDIR/env/bin/python" tools/cluster.py node-check RUN
                                               (exit code 0, the manifest's commit, the environment RUNDIR/env)
  jobs.sh                                      from RUNDIR/project: "$RUNDIR/env/bin/python" tools/cluster.py job RUN
                                               --job I; the same "module load" lines as check.sh; with LSF it waits
                                               for the check job: #BSUB -w "done(RUN-check)", check.sh being
                                               #BSUB -J RUN-check. More jobs than one array takes: jobs-1.sh,
                                               jobs-2.sh, ..., each the same, their numbers 1 to N between them
  RUNDIR/project/..., RUNDIR/home/             only with --with: the stored files in place (setup.sh), and check.sh and
                                               jobs.sh both export HOME="$RUNDIR/home" when files are under home/
  the command (manifest.json)                  starts with "python" (the environment's) or ../env/bin/python; every
                                               .py file it names is in the saved version

gather (on the lead's computer, after runs/RUN/ has been copied back) refuses unless every job from 1 to N is there
once, as this run's own record (job-NNNNN.json) with this manifest's fingerprint, finished with exit code 0, and ran the manifest's commit; then it writes one row to runs/run-log.csv with the version the
jobs ran (kit_common.record_run): in `seconds` the time on the clock from the first start to the last end (as for every
other run, so the time report reads it as it reads the others), and in the notes the job seconds added up, the number of
jobs and the cores per job. The cluster copy's own activity log is not brought back; the project's log records
the run.

See playbooks/6-analyse.md, "Running on a cluster". Uses only the Python standard library and git.
"""
import argparse
import collections
import datetime
import hashlib
import json
import os
import platform
import posixpath
import re
import shlex
import shutil
import site
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)


def stamp_now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


ARRAY_LIMIT = {"lsf": 4000, "slurm": 0}       # the most jobs in one array unless --array-limit says otherwise; 0 = no limit
GATED = ("engine", "inputs", "checks", "tools", "reference")

SCRIPTS = {
    "lsf": """#!/bin/bash
#BSUB -J {jobname}[1-{count}]
#BSUB -n {cores}
#BSUB -R "span[hosts=1] rusage[mem={memory_mb}]"
#BSUB -W {hhmm}
#BSUB -o logs/{logname}_%J_%I.out
#BSUB -e logs/{logname}_%J_%I.err
#BSUB -w "done({run}-check)"
{queue_line}{account_line}{module_lines}export NUMBA_NUM_THREADS={cores} OMP_NUM_THREADS={cores}
# Submitted from inside this run's folder on the cluster ("bsub < {script}" there); the folder is found, not written in.
RUNDIR="${{LS_SUBCWD:-$PWD}}"
{home_export}{pw_export}test -x "$RUNDIR/env/bin/python" || {{ echo "Not run: $RUNDIR/env/bin/python is missing. The check job builds it: in $RUNDIR, type {check_submit} and let it pass, then submit {script} again."; exit 2; }}
cd "$RUNDIR/project"
"$RUNDIR/env/bin/python" tools/cluster.py job {run} --job "{job_index}"
""",
    "slurm": """#!/bin/bash
#SBATCH --job-name={jobname}
#SBATCH --array=1-{count}
#SBATCH --cpus-per-task={cores}
#SBATCH --mem={memory_gb}G
#SBATCH --time={hhmm}:00
#SBATCH --output=logs/{logname}_%A_%a.out
{queue_line}{account_line}{module_lines}export NUMBA_NUM_THREADS={cores} OMP_NUM_THREADS={cores}
# Submitted from inside this run's folder on the cluster ("sbatch {script}" there); the folder is found, not written in.
RUNDIR="${{SLURM_SUBMIT_DIR:-$PWD}}"
{home_export}{pw_export}test -x "$RUNDIR/env/bin/python" || {{ echo "Not run: $RUNDIR/env/bin/python is missing. The check job builds it: in $RUNDIR, type {check_submit} and let it pass, then submit {script} again."; exit 2; }}
cd "$RUNDIR/project"
"$RUNDIR/env/bin/python" tools/cluster.py job {run} --job "{job_index}"
""",
}
SUBMIT = """#!/bin/bash
# Run on the cluster, from inside this folder, after the check job has been submitted{after}: bash submit-jobs.sh
# It submits every list of jobs; each job keeps its number from 1 to {jobs}, and one that finished is not run again.
# A list that is refused does not stop the others: each one refused is named with the command that submits it alone.
# This file sends no email. For one, type this after every list has been accepted:
#   {email}
cd "$(dirname "${{BASH_SOURCE[0]}}")" || exit 1
refused=0
send() {{ {send} || {{ echo "REFUSED: $1. When the cause is put right, submit it alone: {send_shown}"; refused=1; }}; }}
{submits}if [ "$refused" = 1 ]; then echo "Not every list was accepted. Do not run submit-jobs.sh again: it would send the accepted lists a second time."; exit 1; fi
"""
SETUP = """#!/bin/bash
# Run once on the cluster, on a login node, in the window logged in to the cluster: bash setup.sh, from inside this
# folder after it has been copied to the project's folder there. It makes logs/, its own checkout of the project
# (project/) and nothing outside this folder.
set -euo pipefail
RUNDIR="$(cd "$(dirname "${{BASH_SOURCE[0]}}")" && pwd)"
# Where the project's git data is on the cluster: the first argument, or the place named when the run was prepared.
REPO="${{1:-{repo}}}"
# First, that this account can write here: a group folder can be read-only for its members. If it cannot, copy this
# folder to one that can be written (ask the lead); the package does not need to be made again.
mkdir -p "$RUNDIR/logs" 2>/dev/null && touch "$RUNDIR/.sheena-write-test" 2>/dev/null && rm -f "$RUNDIR/.sheena-write-test" || {{
  echo "Cannot write to $RUNDIR from this account. Copy this folder to a folder that can be written (ask the lead), and run setup.sh there."; exit 1; }}
cd "$RUNDIR"
{assemble_line}# A fresh checkout for this run only: the check job writes to the project's files (its activity log), so a checkout
# shared between runs would not change version cleanly.
if [ ! -d project ]; then git clone -q "$REPO" project; fi
cd project
git fetch -q --tags
git checkout -q --detach {version}
test "$(git rev-parse HEAD)" = "{commit}" || {{ echo "The checkout is not the prepared commit {commit}"; exit 1; }}
{stored_line}mkdir -p "cluster/{run}"
cp "$RUNDIR/manifest.json" "cluster/{run}/manifest.json"
echo "Ready. In this window, from $RUNDIR: submit check.sh ({check_submit}); when it has passed, {jobs_word} ({submit})."
"""
ASSEMBLE = """#!/bin/bash
# Run on the cluster's login node (setup.sh runs it): puts together what was not sent and proves every file by its sum.
# Safe to run again after a dropped connection or a stop.   bash assemble.sh
set -euo pipefail
RUNDIR="$(cd "$(dirname "${{BASH_SOURCE[0]}}")" && pwd)"
cd "$RUNDIR"
if command -v sha256sum >/dev/null 2>&1; then SUM=(sha256sum); else SUM=(shasum -a 256); fi
{from_block}# every file that was sent or copied, against its sum on the computer the package was made on
if [ -s SHA256SUMS ] && ! "${{SUM[@]}}" -c SHA256SUMS >/dev/null 2>&1; then
  "${{SUM[@]}}" -c SHA256SUMS 2>&1 | grep -v ': OK$' | head || true
  echo "STOPPED: the files above are missing or not as prepared. Copy this folder again (the copy goes on where it stopped){again}."; exit 1; fi
echo "Proved $(wc -l < SHA256SUMS | tr -d ' ') files against their sums{code_note}."
"""
FROM_BLOCK = """# The previous run's folder; give another place with PREVIOUS=PATH bash setup.sh
PREV="${{PREVIOUS:-$RUNDIR/../{prev}}}"
test -d "$PREV" || {{ echo "STOPPED: the previous run's folder $PREV is not there. Give its place: PREVIOUS=PATH bash setup.sh"; exit 1; }}
# 1. the files that did not change, copied from the previous run's folder
if [ -s reuse.tsv ]; then
  while IFS=$'\\t' read -r sum from to; do
    if [ -f "$to" ] && [ "$("${{SUM[@]}}" < "$to" | cut -d' ' -f1)" = "$sum" ]; then continue; fi
    mkdir -p "$(dirname "$to")"
    cp "$PREV/$from" "$to" || {{ echo "STOPPED: $PREV/$from could not be copied. Prepare the run again without --from and send it whole."; exit 1; }}
  done < reuse.tsv
fi
# 2. the code: the previous run's git data and what is new in {version}, proved by the commit
if [ "$(git bundle list-heads project.bundle refs/tags/{version} 2>/dev/null | cut -d' ' -f1)" != "{commit}" ]; then
  SRC="$PREV/project.bundle"; test -f "$SRC" || SRC="$PREV/project"
  rm -rf assemble.git project.bundle.part
  git clone -q --bare "$SRC" assemble.git
  {fetch}git --git-dir=assemble.git rev-parse -q --verify refs/tags/{version} >/dev/null || git --git-dir=assemble.git tag {version} {commit}
  test "$(git --git-dir=assemble.git rev-parse '{version}^{{commit}}')" = "{commit}" || {{ echo "STOPPED: {version} put together here is not the prepared commit {commit}."; exit 1; }}
  git --git-dir=assemble.git bundle create project.bundle.part --all
  mv project.bundle.part project.bundle
  rm -rf assemble.git
fi
"""
FETCH = """git --git-dir=assemble.git fetch -q "$RUNDIR/increment.bundle" 'refs/tags/*:refs/tags/*' || {{ echo "STOPPED: $SRC does not hold what increment.bundle builds on. Prepare the run again without --from."; exit 1; }}
  """
CHECK = {
    "lsf": """#!/bin/bash
# One job on a compute node: builds the environment there and runs {check_short} there. {waits} for it.
#BSUB -J {run}-check
#BSUB -n {cores}
#BSUB -R "span[hosts=1] rusage[mem={memory_mb}]"
#BSUB -W {check_hhmm}
#BSUB -o logs/{run}-check_%J.out
#BSUB -e logs/{run}-check_%J.err
{queue_line}{account_line}{module_lines}set -euo pipefail
RUNDIR="${{LS_SUBCWD:-$PWD}}"
cd "$RUNDIR/project"
{home_export}{pw_export}python3 -m venv "$RUNDIR/env"
"$RUNDIR/env/bin/pip" install -q -r requirements.txt
{pw_install}"$RUNDIR/env/bin/python" tools/cluster.py node-check {run}
""",
    "slurm": """#!/bin/bash
# One job on a compute node: builds the environment there and runs {check_short} there. Submit {jobs_word} after it passes.
#SBATCH --job-name={run}-check
#SBATCH --cpus-per-task={cores}
#SBATCH --mem={memory_gb}G
#SBATCH --time={check_hhmm}:00
#SBATCH --output=logs/{run}-check_%j.out
{queue_line}{account_line}{module_lines}set -euo pipefail
RUNDIR="${{SLURM_SUBMIT_DIR:-$PWD}}"
cd "$RUNDIR/project"
{home_export}{pw_export}python3 -m venv "$RUNDIR/env"
"$RUNDIR/env/bin/pip" install -q -r requirements.txt
{pw_install}"$RUNDIR/env/bin/python" tools/cluster.py node-check {run}
""",
}
README = """# Cluster run {run}

Prepared {prepared} by `tools/cluster.py prepare` from saved version **{version}** (commit `{commit}`).
{jobs} jobs, {cores} cores and {memory_gb} GB each, at most {hours} hours each, {scheduler}.
Command run by job I (I from 1 to {jobs}): `{command}`

Two Terminal windows are used. **Mac window**: a Terminal window on your computer; its prompt shows your computer's
name. **Cluster window**: the window logged in to the cluster (`ssh USER@HOST`); its prompt shows the cluster's name.
Copying files (`scp`, `rsync`, `tar` through `ssh`) is always typed in a Mac window, never in the cluster window.
Below, USER@HOST is the cluster login and CLUSTER_FOLDER the project's folder on the cluster (both under "Computing" in
`decision-problem.md`). Nothing in this folder names CLUSTER_FOLDER, so it can go anywhere that can be written.

1. **Mac window**, in the project folder: check that the package gives each job what it needs, try jobs 1 and {jobs} here
   (`fresh` runs them whole and runs no checks: with long jobs it takes long), then copy this folder to the cluster.
   `python tools/cluster.py rehearse {run}`
   `python tools/cluster.py fresh {run}`
   `{copy_command}`
   {data_note}
2. **Cluster window**: {setup_step} If it cannot
   write, copy the folder somewhere that can be written (step 1 again); nothing needs to be prepared again.
3. **Cluster window**, in the same folder: `{check_submit}`. One job on a compute node builds the environment there
   (`env/`{browsers_note}) and runs {check_what} there. Watch it with `{watch}`. Do not go on if it fails: read
   `logs/{run}-check_*.out`.
4. **Cluster window**, in the same folder: `{submit}`. Each job refuses to run unless the check job passed.{lists_note}
5. **Mac window**, in the project folder, when every job has ended: **before copying**, make the list of the files and
   their sums on the cluster.
   `ssh USER@HOST "cd CLUSTER_FOLDER/{run}/project && find runs/{run} -type f -exec sha256sum {{}} + | LC_ALL=C sort -k2" > cluster/{run}/sums-from-cluster.txt`
6. **Mac window**, same folder: bring `runs/{run}/` back as one archive (thousands of small files time out with
   `scp -r`; one archive took about a minute in one project):
   `ssh USER@HOST "cd CLUSTER_FOLDER/{run}/project && tar -czf - runs/{run}" | tar -xzf -`
   Large per-patient files may stay on the cluster; name them in the run's notes. Leave them out on both sides, or they
   show as differences: add `--exclude='NAME'` to the `tar` that packs, and `! -name 'NAME'` to the `find` in steps 5 and 7.
7. **Mac window**, same folder: prove the copy is complete. Both lists are sorted the same way (`LC_ALL=C`): macOS and
   Linux otherwise sort file names differently. No output means every file arrived unchanged.
   `diff cluster/{run}/sums-from-cluster.txt <(find runs/{run} -type f -exec shasum -a 256 {{}} + | LC_ALL=C sort -k2)`
8. **Mac window**: `python tools/cluster.py gather {run} --analysis ...`. It refuses if a job is missing, failed or ran
   other files. Jobs that failed can be submitted again alone (step 4); a finished job is not run twice.

If commands through the shared connection stop working (the Mac slept, the VPN dropped, or its window was closed),
reconnect as in `playbooks/cluster-st-jude.md`, step 6; nothing on the cluster is lost.
"""
PW_EXPORT = """# Playwright's own Chromium, kept in this run's folder: the full check's dashboard checks need a browser, and compute
# nodes have none. check.sh and jobs.sh set the same folder.
export PLAYWRIGHT_BROWSERS_PATH="$RUNDIR/browsers"
"""
PW_INSTALL = """"$RUNDIR/env/bin/python" -m playwright install chromium
"""
HOME_EXPORT = """# The files the code reads under the home folder travel in the package (prepare --with): that folder is the home here.
export HOME="$RUNDIR/home"
"""
SETUP_STEP = ("`cd CLUSTER_FOLDER/{run} && bash setup.sh` (add the git data's path at the end if it is not\n"
              "   `{repo}`). It tests that the folder can be written, then makes this run's own checkout of {version}.")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_sums(path):
    """SHA256SUMS as {file path: sum}."""
    out = {}
    for line in path.read_text().splitlines() if path.exists() else []:
        if line.strip():
            s, name = line.split(None, 1)
            name = name.lstrip("*")
            out[name[2:] if name.startswith("./") else name] = s
    return out


def stored_files(root, commit, given):
    """[(place in the package, file on this computer)] for the --with paths, or a ValueError saying why one cannot go."""
    out = {}
    for g in given:
        path = Path(os.path.abspath(root / os.path.expanduser(g)))
        for base, top in ((root, "stored"), (Path(os.path.abspath(root)).resolve(), "stored"), (Path.home(), "home"), (Path.home().resolve(), "home")):
            try:
                rel = path.relative_to(base)
                break
            except ValueError:
                continue
        else:
            raise ValueError(f"{g} is neither inside the project nor under the home folder")
        if not rel.parts or not path.exists():
            raise ValueError(f"{g} does not exist" if rel.parts else f"{g} is the whole project or home folder; name the folders the code reads")
        files = [path] if path.is_file() else [Path(d) / n for d, _, names in os.walk(path, followlinks=True) for n in names]
        for f in sorted(files):
            if f.name == ".DS_Store" or "__pycache__" in f.parts:
                continue
            inside = (rel / f.relative_to(path)).as_posix() if f != path else rel.as_posix()
            if top == "stored":
                held = git(root, "rev-parse", "-q", "--verify", f"{commit}:{inside}").stdout.strip()
                if held:
                    if git(root, "hash-object", str(f)).stdout.strip() != held:
                        raise ValueError(f"{inside} differs from the saved version, which the cluster checks out; save first")
                    continue
                if inside.split("/")[0] in GATED and git(root, "check-ignore", "-q", inside).returncode != 0:
                    raise ValueError(f"{inside} is not in the saved version, and a job refuses such a file there; save it or leave it out")
            out[f"{top}/{inside}"] = f
    return sorted(out.items())


def needs_playwright(requirements):
    """True when requirements.txt names playwright itself (not a package whose name only contains it)."""
    return any(re.match(r"playwright\s*($|[=<>!~;\[@ ])", line.split("#")[0].strip(), re.I) for line in requirements.splitlines())


RUNDIR_SIGNS = r"LS_SUBCWD|SLURM_SUBMIT_DIR|BASH_SOURCE|\$PWD|\bpwd\b|\bdirname\b"    # a value that is the run's own folder
KEYWORDS = {"if", "then", "else", "elif", "fi", "do", "done", "while", "until", "!", "{", "}", "time", "exec", "srun", "command"}


def _resolve(path, cwd):
    """A path as the script would see it, the run's folder written /RUNDIR; None when it cannot be told."""
    if path is None:
        return None
    if "$" in path or "`" in path:
        return path            # a folder named by a variable the script does not set: shown as written
    if cwd is None and not path.startswith("/"):
        return None
    return posixpath.normpath(path if path.startswith("/") else posixpath.join(cwd, path))


def _env_of(python, cwd, active):
    """The environment a Python program belongs to: P for P/bin/python; the activated one, or the system's, for a bare python."""
    if "/" not in python:
        return active or "the system's Python"
    p = _resolve(python, cwd)
    return posixpath.dirname(posixpath.dirname(p)) if p else None


def script_view(text):
    """What a package's shell script does, as far as a job's needs go: the folder each command runs in, the environments it
    builds and uses, the modules it loads, the files it copies, the variables it exports. Simple variables are filled in;
    the run's folder (found from LS_SUBCWD, SLURM_SUBMIT_DIR, $PWD or the script's own place) is written /RUNDIR."""
    v = {"directives": [], "modules": [], "envs_made": [], "installs": [], "calls": [], "copies": [], "checkouts": []}
    vars_, exported, cwd, active = {}, set(), "/RUNDIR", None
    text = re.sub(r"\\\n", " ", text)

    def expand(s):
        def sub(mo):
            name = mo.group(1) or mo.group(3)
            if name in vars_:
                return vars_[name]
            return mo.group(2) if mo.group(2) is not None and "$" not in mo.group(2) else mo.group(0)
        return re.sub(r"\$\{(\w+)(?::-([^}]*))?\}|\$(\w+)", sub, s)

    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith(("#BSUB", "#SBATCH")):
            v["directives"].append(line)
            continue
        if not line or line.startswith("#"):
            continue
        mo = re.match(r"(export\s+)?([A-Za-z_]\w*)=(.*)$", line)
        if mo and re.search(RUNDIR_SIGNS, mo.group(3)):
            vars_[mo.group(2)] = "/RUNDIR"
            if mo.group(1):
                exported.add(mo.group(2))
            continue
        try:
            lx = shlex.shlex(expand(line), posix=True, punctuation_chars=True)
            lx.whitespace_split = True
            words = list(lx)
        except ValueError:
            continue
        commands, cur = [], []
        for w in words:
            if w and set(w) <= set("&|;()"):
                commands.append(cur); cur = []
            else:
                cur.append(w)
        commands.append(cur)
        for c in commands:
            while c and c[0] in KEYWORDS:
                c = c[1:]
            if not c:
                continue
            if c[0] == "export" or all(re.match(r"[A-Za-z_]\w*=", w) for w in c):
                for w in c[1:] if c[0] == "export" else c:
                    if "=" in w:
                        name, val = w.split("=", 1)
                        vars_[name] = (_resolve(val, cwd) or val) if name == "PLAYWRIGHT_BROWSERS_PATH" else val
                        if c[0] == "export":
                            exported.add(name)
                continue
            inline = {}
            while c and re.match(r"[A-Za-z_]\w*=", c[0]):
                name, val = c[0].split("=", 1)
                inline[name] = (_resolve(val, cwd) or val) if name == "PLAYWRIGHT_BROWSERS_PATH" else val
                c = c[1:]
            if not c:
                continue
            env_now = dict({n: vars_[n] for n in exported if n in vars_}, **inline)
            prog, args = c[0], c[1:]
            base = posixpath.basename(prog)
            if prog == "cd":
                cwd = _resolve(args[0], cwd) if args else "/RUNDIR"
            elif prog in ("module", "ml"):
                v["modules"] += [x for x in (args[1:] if args and args[0] in ("load", "add") else args if prog == "ml" else [])
                                 if not x.startswith("-")]
            elif prog in ("source", ".") and args and args[0].endswith("/bin/activate"):
                active = _env_of(args[0][: -len("/activate")] + "/python", cwd, None)
            elif prog == "conda" and args[:1] == ["activate"] and len(args) > 1:
                active = _resolve(args[1], cwd)
            elif prog in ("virtualenv",) or (prog == "uv" and args[:1] == ["venv"]) or (prog == "conda" and args[:1] == ["create"]):
                rest = args[1:] if prog != "virtualenv" else args
                if prog == "conda":
                    rest = [args[i + 1] for i in range(len(args) - 1) if args[i] in ("-p", "--prefix")]
                path = next((x for x in rest if not x.startswith("-")), None)
                v["envs_made"].append(_resolve(path, cwd))
            elif re.fullmatch(r"pip3?(\.\d+)?", base) and "install" in args:
                v["installs"].append(_env_of(prog[: -len(base)] + "python", cwd, active) if "/" in prog else active or "the system's Python")
            elif re.fullmatch(r"python(\d(\.\d+)?)?", base):
                env = _env_of(prog, cwd, active)
                if args[:2] == ["-m", "venv"]:
                    v["envs_made"].append(_resolve(next((x for x in args[2:] if not x.startswith("-")), None), cwd))
                elif args[:2] == ["-m", "pip"] and "install" in args:
                    v["installs"].append(env)
                elif args[:3] == ["-m", "playwright", "install"]:
                    v["calls"].append({"what": "playwright-install", "env": env, "cwd": cwd, "args": args, "vars": env_now})
                elif args and not args[0].startswith("-"):
                    script = _resolve(args[0], cwd)
                    v["calls"].append({"what": f"cluster.py {args[1]}" if posixpath.basename(args[0]) == "cluster.py" and len(args) > 1
                                       else args[0], "env": env, "cwd": cwd, "script": script, "args": args, "vars": env_now})
            elif prog == "cp" and len(args) >= 2:
                v["copies"].append(_resolve(args[-1], cwd))
            elif prog == "git":
                if args[:1] == ["-C"] and len(args) > 2:
                    where, args = _resolve(args[1], cwd), args[2:]
                else:
                    where = cwd
                if args[:1] == ["checkout"]:
                    v["checkouts"].append({"cwd": where, "args": args})
    return v


def _show(path):
    return "an unknown folder" if path is None else path.replace("/RUNDIR", "RUNDIR", 1) if path.startswith("/RUNDIR") else path


def array_problems(m, lists, views, jcalls, submit):
    """A list larger than the scheduler takes, an array or job number that does not give jobs 1 to N, or, with several
    lists, one that submit-jobs.sh does not send exactly once."""
    p = []
    limit = m.get("array_limit", ARRAY_LIMIT.get(m["scheduler"], 0))
    lsf, split = m["scheduler"] == "lsf", bool(m.get("job_lists"))
    var = "LSB_JOBINDEX" if lsf else "SLURM_ARRAY_TASK_ID"
    pattern = r"#BSUB\s+-J\s[^\[]*\[([^\]]*)\]" if lsf else r"#SBATCH\s+(?:--array[= ]|-a\s*)(\S+)"
    nxt = 1
    for x in lists:
        name = x["script"]
        found = [r for d in views[name]["directives"] for r in re.findall(pattern, d)]
        mo = re.fullmatch(r"(\d+)-(\d+)(?:%\d+)?", found[0]) if len(found) == 1 else None
        low, high = (int(mo.group(1)), int(mo.group(2))) if mo else (None, None)
        if limit and mo and high - low + 1 > limit:
            p.append(f"{name} asks for {high - low + 1} jobs in one list; the scheduler takes at most {limit} (prepare splits them; --array-limit)")
        numbers = set()                          # (variable, offset) of each job number given; None where it cannot be told
        for c in jcalls[name]:
            arg = c["args"][c["args"].index("--job") + 1] if "--job" in c["args"][:-1] else ""
            g = re.fullmatch(r"\$(?:\(\(\s*)?\$?\{?(LSB_JOBINDEX|SLURM_ARRAY_TASK_ID)\}?(?:\s*\+\s*(\d+))?(?:\s*\)\))?", arg)
            numbers.add((g.group(1), int(g.group(2) or 0)) if g else None)
        first, last = (x["first"], x["last"]) if split else (1, m["jobs"])
        if split:       # as prepare writes it: the array is 1 to its own size, and the offset gives each job its number
            wrong = (first != nxt or not mo or (low, high) != (1, last - first + 1) or numbers != {(var, first - 1)})
        else:           # a project's own script may number its array otherwise; only a result other than 1 to N is wrong
            wrong = any(n and n[0] != var for n in numbers)
            if not wrong and mo and len(numbers) == 1 and None not in numbers:
                offset = next(iter(numbers))[1]
                wrong = (low + offset, high + offset) != (1, m["jobs"])
        if wrong:
            p.append(f"{name} does not run exactly jobs {first} to {last}, each with its own number (from {var})")
        nxt = x["last"] + 1
    if split:
        if nxt != m["jobs"] + 1:
            p.append(f"the lists of jobs do not cover jobs 1 to {m['jobs']}")
        sent = re.findall(r"^\s*(?:send\s+|bsub\s*<\s*|sbatch\s+(?:[^#\n]*?\s)?)[\"']?(jobs[-\w]*\.sh)", submit or "", re.M)
        if sorted(sent) != sorted(x["script"] for x in lists):
            p.append("submit-jobs.sh is missing, or does not send each list of jobs exactly once (it sends "
                     f"{', '.join(sent) or 'none'})")
    return p


def package_problems(pkg, m, st, all_jobs):
    """The files of the package: the project's history where the package carries it, and for --with and --from every file
    as prepared, and the scripts using it."""
    p = []
    if m.get("bundle"):
        heads = subprocess.run(["git", "bundle", "list-heads", "project.bundle"], cwd=pkg, capture_output=True, text=True).stdout
        if f"{m['commit']} refs/tags/{m['version']}" not in heads:
            p.append(f"project.bundle is missing or does not hold {m['version']}; prepare a new run")
    if not (m.get("with") or m.get("from")):
        return p
    sums, reuse = read_sums(pkg / "SHA256SUMS"), {}
    for line in (pkg / "reuse.tsv").read_text().splitlines() if (pkg / "reuse.tsv").exists() else []:
        s, _, to = line.split("\t")
        reuse[to] = s
    if not (pkg / "assemble.sh").exists() or "assemble.sh" not in (pkg / "setup.sh").read_text():
        p.append("setup.sh does not run assemble.sh, which proves the files and puts together what was not sent")
    for name, s in sums.items():
        if reuse.get(name) == s:
            continue
        if not (pkg / name).is_file() or sha256(pkg / name) != s:
            p.append(f"{name} is missing from the package or is not as prepared; prepare a new run")
    for top in ("stored", "home"):
        extra = [f.relative_to(pkg).as_posix() for f in sorted((pkg / top).rglob("*"))
                 if f.is_file() and f.name != ".DS_Store" and f.relative_to(pkg).as_posix() not in sums]
        if extra:
            p.append(f"{extra[0]} is in the package but not in SHA256SUMS ({len(extra)} such files); give it with --with and prepare again")
    if m.get("from") and m.get("commit") != m.get("from_commit") and "increment.bundle" in sums and not (pkg / "increment.bundle").exists():
        p.append("increment.bundle is missing")
    if any(n.startswith("stored/") for n in sums) and "/RUNDIR/project" not in st["copies"]:
        p.append("setup.sh does not copy stored/ into RUNDIR/project (cp -R \"$RUNDIR/stored/.\" \"$RUNDIR/project/\")")
    if any(n.startswith("home/") for n in sums):
        for name, calls in all_jobs:
            if any(c["vars"].get("HOME") != "/RUNDIR/home" for c in calls):
                p.append(f"{name} does not set the home folder to the package's (export HOME=\"$RUNDIR/home\")")
    return p


def rehearse_problems(root, run):
    """Everything in cluster/RUN/ that would stop a job, in plain words; an empty list when the package is ready."""
    pkg = root / "cluster" / run
    mpath = pkg / "manifest.json"
    if not mpath.exists():
        return [f"cluster/{run}/manifest.json is missing (python tools/cluster.py prepare {run} ... writes it)"]
    m = json.loads(mpath.read_text())
    p = [f"manifest.json has no \"{x}\"" for x in ("run", "version", "commit", "jobs", "command", "scheduler") if x not in m]
    if p:
        return p
    if m["run"] != run:
        p.append(f"manifest.json is for the run {m['run']}, not {run}")
    tagged = git(root, "rev-parse", f"{m['version']}^{{commit}}").stdout.strip()
    if tagged != m["commit"]:
        p.append(f"manifest.json names commit {m['commit'][:12]}, but " + (f"the saved version {m['version']} here is {tagged[:12]}" if tagged
                 else f"git here has no tag {m['version']}"))
    lists = m.get("job_lists") or [{"script": "jobs.sh", "first": 1, "last": m["jobs"]}]
    scripts = [x["script"] for x in lists]
    views = {}
    for name in ["setup.sh", "check.sh", *scripts]:
        if (pkg / name).exists():
            views[name] = script_view((pkg / name).read_text())
        else:
            p.append(f"cluster/{run}/{name} is missing")
    if p:
        return p
    st, ck = views["setup.sh"], views["check.sh"]
    env, proj = "/RUNDIR/env", "/RUNDIR/project"
    tool = proj + "/tools/cluster.py"
    want = f"RUNDIR/project/cluster/{run}/manifest.json"
    if "/" + want not in st["copies"]:
        p.append(f"setup.sh does not copy manifest.json to {want}, which each job reads "
                 f"(cp \"$RUNDIR/manifest.json\" \"$RUNDIR/project/cluster/{run}/manifest.json\")")
    if not any(c["cwd"] == proj and (m["version"] in c["args"] or m["commit"] in c["args"]) for c in st["checkouts"]):
        p.append(f"setup.sh does not check out {m['version']} in RUNDIR/project (cd \"$RUNDIR/project\" && git checkout --detach {m['version']})")
    made = [x for x in ck["envs_made"]]
    if not made:
        p.append("check.sh builds no environment; the jobs need one at RUNDIR/env (python3 -m venv \"$RUNDIR/env\")")
    elif env not in made:
        p.append(f"check.sh builds the environment at {', '.join(_show(x) for x in made)}, but each job needs it at RUNDIR/env "
                 "(python3 -m venv \"$RUNDIR/env\")")
    if made and env not in ck["installs"]:
        p.append("check.sh does not install requirements.txt into RUNDIR/env (\"$RUNDIR/env/bin/pip\" install -r requirements.txt)")
    nchk = [c for c in ck["calls"] if c["what"] == "cluster.py node-check"]
    if not nchk:
        p.append(f"check.sh does not run node-check, so RUNDIR/project/runs/{run}/node-check.json is never written and every job "
                 f"refuses; from RUNDIR/project it must run: \"$RUNDIR/env/bin/python\" tools/cluster.py node-check {run}")
    for c in nchk:
        if c["env"] != env:
            p.append(f"check.sh runs node-check with the Python of {_show(c['env'])}, not RUNDIR/env/bin/python, so the check does not "
                     "test the environment the jobs use")
        if c["script"] != tool:
            p.append(f"check.sh runs {_show(c['script'])}, not RUNDIR/project/tools/cluster.py, so node-check.json is not written where "
                     f"the jobs read it (RUNDIR/project/runs/{run}/node-check.json)")
        if c["args"][2:3] != [run]:
            p.append(f"check.sh runs node-check for {' '.join(c['args'][2:3]) or 'no run'}, not {run}")
    jcalls = {name: [c for c in views[name]["calls"] if c["what"] == "cluster.py job"] for name in scripts}
    for name in scripts:
        if not jcalls[name]:
            p.append(f"{name} does not run \"$RUNDIR/env/bin/python\" tools/cluster.py job {run} --job I from RUNDIR/project")
        for c in jcalls[name]:
            if c["env"] != env:
                p.append(f"{name} runs the jobs with the Python of {_show(c['env'])}, but check.sh builds and checks RUNDIR/env; "
                         "use \"$RUNDIR/env/bin/python\"")
            if c["script"] != tool:
                p.append(f"{name} runs {_show(c['script'])}, not RUNDIR/project/tools/cluster.py")
            if c["args"][2:3] != [run] or "--job" not in c["args"]:
                p.append(f"{name} does not run the job for {run} with --job (tools/cluster.py job {run} --job I)")
        if sorted(ck["modules"]) != sorted(views[name]["modules"]):
            p.append(f"check.sh loads the modules {', '.join(ck['modules']) or 'none'}, {name} {', '.join(views[name]['modules']) or 'none'}; "
                     "an environment built with one Python does not start with another, so both load the same")
    all_jobs = [("check.sh's node-check", nchk), *jcalls.items()]
    req = git(root, "show", f"{m['commit']}:requirements.txt")
    if req.returncode == 0 and needs_playwright(req.stdout) and m.get("playwright", True):     # a run of named checks without a dashboard check installs no browser
        inst = [c for c in ck["calls"] if c["what"] == "playwright-install" and "chromium" in c["args"]]
        browsers = inst[0]["vars"].get("PLAYWRIGHT_BROWSERS_PATH") if inst else None
        if not inst or inst[0]["env"] != env:
            p.append("requirements.txt names playwright, but check.sh does not install its Chromium with the jobs' environment "
                     "(\"$RUNDIR/env/bin/python\" -m playwright install chromium); compute nodes have no browser")
        elif not browsers or not browsers.startswith("/RUNDIR/"):
            p.append(f"check.sh installs Chromium into {_show(browsers) if browsers else 'the home folder'}, not a folder inside "
                     "the run's folder (export PLAYWRIGHT_BROWSERS_PATH=\"$RUNDIR/browsers\" first)")
        else:
            if nchk and ck["calls"].index(inst[0]) > ck["calls"].index(nchk[0]):
                p.append("check.sh installs Chromium after node-check; install it first")
            for name, calls in all_jobs:
                for c in calls:
                    if c["vars"].get("PLAYWRIGHT_BROWSERS_PATH") != browsers:
                        p.append(f"{name} sets PLAYWRIGHT_BROWSERS_PATH to {_show(c['vars'].get('PLAYWRIGHT_BROWSERS_PATH')) if c['vars'].get('PLAYWRIGHT_BROWSERS_PATH') else 'nothing'}, "
                                 f"but Chromium is installed in {_show(browsers)}; export PLAYWRIGHT_BROWSERS_PATH=\"{_show(browsers).replace('RUNDIR', '$RUNDIR', 1)}\"")
    if m["scheduler"] == "lsf":
        name = next((shlex.split(d)[2] for d in ck["directives"] if d.startswith("#BSUB -J") and len(shlex.split(d)) > 2), None)
        for s in scripts:
            waits = [x for d in views[s]["directives"] if d.startswith("#BSUB -w") for x in re.findall(r"done\(([^)]+)\)", d)]
            if not name or name not in waits:
                p.append(f"{s} does not wait for the check job: check.sh needs #BSUB -J {run}-check and {s} "
                         f"#BSUB -w \"done({run}-check)\", or the jobs start before node-check.json exists")
    p += array_problems(m, lists, views, jcalls, (pkg / "submit-jobs.sh").read_text() if (pkg / "submit-jobs.sh").exists() else None)
    p += package_problems(pkg, m, st, all_jobs)
    words = shlex.split(m["command"])
    if words and "/" in words[0] and re.fullmatch(r"python(\d(\.\d+)?)?", posixpath.basename(words[0])):
        if _env_of(words[0], proj, None) != env:
            p.append(f"the command runs {words[0]}, a Python outside RUNDIR/env; start it with python (the jobs' environment) "
                     "or ../env/bin/python")
    for w in words:
        if w.endswith(".py") and "{" not in w and not w.startswith(("/", "..")) and git(root, "cat-file", "-e", f"{m['commit']}:{w}").returncode:
            p.append(f"the command names {w}, which is not in {m['version']}")
    return p


def rehearse(a, root):
    problems = rehearse_problems(root, a.run)
    if problems:
        print(f"Not ready: cluster/{a.run}/ would not give its jobs what they need (RUNDIR is the run's folder on the cluster):\n"
              + "\n".join(f"  - {x}" for x in problems)
              + "\nThe full list is under \"What a job requires\" in python tools/cluster.py --help and playbooks/cluster-st-jude.md. "
              f"Correct the package (or the project's own script that writes it, or prepare a new run) and rehearse again.")
        return 2
    m = json.loads((root / "cluster" / a.run / "manifest.json").read_text())
    scripts = " and ".join(x["script"] for x in m.get("job_lists", [])) or "jobs.sh"
    print(f"Rehearsed cluster/{a.run}/ ({m['version']}, {m['jobs']} jobs): setup.sh puts the manifest and {m['version']} in place, "
          f"check.sh builds RUNDIR/env and writes node-check.json, and {scripts} " + ("use" if m.get("job_lists") else "uses") + " the same environment"
          + (" and the same Chromium" if m.get("playwright") else "")
          + (f"; every job from 1 to {m['jobs']} is in one of the lists" if m.get("job_lists") else "") + ". Ready to copy to the cluster.")
    return 0


def prepare(a, root):
    import kit_common as k
    versions = [r.split(",")[0] for r in (root / "versions.csv").read_text().splitlines()[1:]] if (root / "versions.csv").exists() else []
    if a.version not in versions:
        print(f"Not prepared: {a.version} is not a saved version (versions.csv). Save first (tools/save.py)."); return 2
    commit = git(root, "rev-parse", f"{a.version}^{{commit}}").stdout.strip()
    if not commit:
        print(f"Not prepared: git has no tag {a.version}."); return 2
    if "{job}" not in a.command:
        print("Not prepared: the command must contain {job}, the job's number, so that each job does its own part."); return 2
    if a.jobs < 1:
        print("Not prepared: --jobs must be at least 1."); return 2
    out = root / "cluster" / a.run
    if (out / "manifest.json").exists():
        print(f"Not prepared: cluster/{a.run} exists already. Choose another run name."); return 2
    if a.array_limit is not None and a.array_limit < 0:
        print("Not prepared: --array-limit must be 0 (no limit) or more."); return 2
    limit = ARRAY_LIMIT[a.scheduler] if a.array_limit is None else a.array_limit
    prev = None
    if a.from_run:
        pm = root / "cluster" / a.from_run / "manifest.json"
        if not pm.exists():
            print(f"Not prepared: --from {a.from_run}: there is no cluster/{a.from_run}/manifest.json here."); return 2
        prev = json.loads(pm.read_text())
        if git(root, "cat-file", "-e", f"{prev['commit']}^{{commit}}").returncode:
            print(f"Not prepared: git here does not hold the commit of {a.from_run} ({prev['commit'][:12]}). Prepare without --from."); return 2
    try:
        stored = stored_files(root, commit, a.with_paths)
        sums = {place: sha256(f) for place, f in stored}
    except ValueError as err:
        print(f"Not prepared: --with: {err}."); return 2
    out.mkdir(parents=True)
    hhmm = f"{int(a.hours):02d}:{int(round((a.hours % 1) * 60)):02d}"
    req = git(root, "show", f"{commit}:requirements.txt")
    checks = [c.strip() for c in (a.checks or "").split(",") if c.strip()]
    gone = [c for c in checks if git(root, "cat-file", "-e", f"{commit}:{c}").returncode != 0]
    if gone or len(checks) != len(set(checks)):
        shutil.rmtree(out)
        print(f"Not prepared: --checks names a script that {a.version} does not hold, or names one twice: {gone or checks}."); return 2
    pw = req.returncode == 0 and needs_playwright(req.stdout) and (not checks or any("dashboard" in c for c in checks))
    m = {"run": a.run, "version": a.version, "commit": commit, "jobs": a.jobs, "command": a.command, "scheduler": a.scheduler,
         "cores": a.cores, "memory_gb": a.memory_gb, "hours": a.hours, "queue": a.queue, "account": a.account, "modules": a.module,
         "playwright": pw, "prepared": stamp_now(), "prepared_on": k.computer()}
    if checks:     # the lead's decision that only these gate the jobs on the cluster is recorded in the project's decisions.md
        m["checks"] = checks
    lists = [{"script": f"jobs-{i + 1}.sh", "first": s + 1, "last": min(s + limit, a.jobs)}
             for i, s in enumerate(range(0, a.jobs, limit))] if limit and a.jobs > limit else []
    if a.array_limit is not None or lists:
        m["array_limit"] = limit
    if lists:
        m["job_lists"] = lists
    if a.with_paths:
        m["with"] = [g.replace(str(Path.home()), "~", 1) for g in a.with_paths]
    if prev:
        m.update({"from": a.from_run, "from_version": prev["version"], "from_commit": prev["commit"]})
    if not prev:
        m.update({"repo": a.repo} if a.repo else {"bundle": True})
    if sums:
        m["stored"] = hashlib.sha256(json.dumps(sums, sort_keys=True).encode()).hexdigest()
    if "def manifest_fingerprint" in git(root, "show", f"{commit}:tools/cluster.py").stdout:     # the tool the jobs will run
        m["records_bound"] = True
    (out / "manifest.json").write_text(json.dumps(m, indent=1))
    lsf = a.scheduler == "lsf"
    bundle = not prev and not a.repo     # no git data named on the cluster: the package carries the version's history
    repo = "$RUNDIR/project.bundle" if prev or bundle else a.repo
    jobs_word = "every list of jobs" if lists else "jobs.sh"
    fill = dict(m, memory_mb=int(a.memory_gb * 1024), hhmm=hhmm, repo=repo, watch="bjobs" if lsf else "squeue --me",
                queue_line=(f"#BSUB -q {a.queue}\n" if lsf else f"#SBATCH --partition={a.queue}\n") if a.queue else "",
                account_line=(f"#BSUB -P {a.account}\n" if lsf else f"#SBATCH --account={a.account}\n") if a.account else "",
                submit="bash submit-jobs.sh" if lists else "bsub < jobs.sh" if lsf else "sbatch jobs.sh",
                check_submit="bsub < check.sh" if lsf else "sbatch check.sh",
                check_hhmm=f"{int(a.check_hours):02d}:{int(round((a.check_hours % 1) * 60)):02d}",
                module_lines="".join(f"{x}\n" for x in a.before) + "".join(f"module load {x}\n" for x in a.module),
                pw_export=PW_EXPORT if pw else "", pw_install=PW_INSTALL if pw else "",
                browsers_note=", and playwright's own Chromium in `browsers/`" if pw else "",
                jobs_word=jobs_word, lists_note="", tries=f"jobs 1 and {a.jobs}" if a.jobs > 1 else "job 1",
                check_what="the named checks (`--checks`), not the whole full check," if checks else "the full check",
                check_short="the named checks" if checks else "the full check", waits="Every list of jobs waits" if lists else "jobs.sh waits",
                home_export=HOME_EXPORT if any(n.startswith("home/") for n, _ in stored) else "",
                assemble_line='bash "$RUNDIR/assemble.sh"\n' if a.with_paths or prev else "",
                stored_line='cp -R "$RUNDIR/stored/." "$RUNDIR/project/"\n' if any(n.startswith("stored/") for n, _ in stored) else "",
                copy_command=f"scp -r cluster/{a.run} USER@HOST:CLUSTER_FOLDER/",
                data_note=f"The project's git data must also be on the cluster, so that `git clone \"{repo}\"` works there.",
                setup_step=SETUP_STEP.format(run=a.run, repo=repo, version=a.version))
    if a.with_paths or prev or bundle:
        fill["copy_command"] = f"rsync -a --partial cluster/{a.run} USER@HOST:CLUSTER_FOLDER/"
        fill["data_note"] += " If the copy stops, type it again: it goes on where it stopped."
    if bundle:
        fill["data_note"] = (f"The project's history up to {a.version} is in this folder (`project.bundle`), so nothing else has to be on the "
                             "cluster. If the copy stops, type it again: it goes on where it stopped.")
        fill["setup_step"] = (f"`cd CLUSTER_FOLDER/{a.run} && bash setup.sh`. It tests that the folder can be written, then makes this\n"
                              f"   run's own checkout of {a.version} from `project.bundle`.")
    if prev:
        fill["data_note"] = (f"Only what changed since {a.from_run} is in this folder, so {a.from_run}'s folder must still be on the cluster "
                             "beside it. If the copy stops, type it again: it goes on where it stopped.")
        fill["setup_step"] = (f"`cd CLUSTER_FOLDER/{a.run} && bash setup.sh`. It tests that the folder can be written, puts together\n"
                              f"   what was not sent from {a.from_run}'s folder and proves it (`assemble.sh`), then makes this run's own checkout of {a.version}.")
    if lists:
        names = [f"{a.run}-{i + 1}" for i in range(len(lists))]
        if lsf:
            email = (f"bsub -J {a.run}-ended" + (f" -q {a.queue}" if a.queue else "") + (f" -P {a.account}" if a.account else "")
                     + f" -w \"{' && '.join(f'ended({n})' for n in names)}\" -N -o logs/{a.run}-ended_%J.out \"echo all jobs of {a.run} have ended\"")
        else:
            email = ("sbatch" + (f" --partition={a.queue}" if a.queue else "") + (f" --account={a.account}" if a.account else "")
                     + f" --dependency=afterany:{':'.join(f'ID{i + 1}' for i in range(len(lists)))} --mail-type=END --wrap true")
        ids = "" if lsf else " (ID1, ID2, ...: the job numbers `sbatch` gave the lists)"
        fill["lists_note"] = (f" There are more jobs than the scheduler takes in one list ({limit}), so they go as {len(lists)} lists, "
                              "each job keeping its number (" + "; ".join(f"`{x['script']}`: {x['first']} to {x['last']}" for x in lists)
                              + "). A list that is refused does not stop the others: each one refused is named with the command that submits "
                              f"it alone. No email is sent. For one, type this after every list has been accepted{ids}: `{email}`. "
                              "Any other step that follows the run waits for every list in the same way.")
        send = 'bsub < "$1"' if lsf else 'sbatch "$1"'
        (out / "submit-jobs.sh").write_text(SUBMIT.format(
            after="" if lsf else " and has passed", jobs=a.jobs, email=email + ids, send=send, send_shown=send.replace('"', ""),
            submits="".join(f"send {x['script']}\n" for x in lists)))
    index = "$LSB_JOBINDEX" if lsf else "$SLURM_ARRAY_TASK_ID"
    for i, x in enumerate(lists or [{"script": "jobs.sh", "first": 1, "last": a.jobs}]):
        offset = x["first"] - 1
        (out / x["script"]).write_text(SCRIPTS[a.scheduler].format(**dict(
            fill, script=x["script"], count=x["last"] - offset, jobname=f"{a.run}-{i + 1}" if lists else a.run,
            logname=f"{a.run}_from{x['first']}" if lists else a.run,
            job_index=f"$(({index[1:]} + {offset}))" if offset else index)))
    reused = 0
    if a.with_paths or prev or bundle:
        (out / ".gitignore").write_text("# carried to the cluster, not saved with versions\nstored/\nhome/\n*.bundle\n")
    if bundle:
        r = git(root, "bundle", "create", str(out / "project.bundle"), f"refs/tags/{a.version}")
        if r.returncode:
            shutil.rmtree(out)
            print(f"Not prepared: git could not make the bundle of the project's history: {r.stderr.strip()}"); return 2
    if a.with_paths or prev:
        reuse, earlier = [], {}
        if prev:
            for name, s in read_sums(root / "cluster" / a.from_run / "SHA256SUMS").items():
                if name != "increment.bundle":
                    earlier.setdefault(s, name)
        for place, f in stored:
            if sums[place] in earlier:
                reuse.append(f"{sums[place]}\t{earlier[sums[place]]}\t{place}\n")
                continue
            (out / place).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, out / place)
        reused = len(reuse)
        new_commits = prev and git(root, "rev-list", "--count", commit, f"^{prev['commit']}").stdout.strip() != "0"
        if new_commits:
            r = git(root, "bundle", "create", str(out / "increment.bundle"), f"refs/tags/{a.version}", f"^{prev['commit']}")
            if r.returncode:
                shutil.rmtree(out)
                print(f"Not prepared: git could not make the bundle of what is new: {r.stderr.strip()}"); return 2
            sums["increment.bundle"] = sha256(out / "increment.bundle")
        (out / "SHA256SUMS").write_text("".join(f"{s}  {n}\n" for n, s in sums.items()))
        if reuse:
            (out / "reuse.tsv").write_text("".join(reuse))
        (out / "assemble.sh").write_text(ASSEMBLE.format(
            from_block=FROM_BLOCK.format(prev=a.from_run, version=a.version, commit=commit, fetch=FETCH.format() if new_commits else "") if prev else "",
            again="; if one comes from the previous run's folder, prepare again without --from" if prev else "",
            code_note=f", and the code at {a.version}" if prev else ""))
    (out / "setup.sh").write_text(SETUP.format(**fill))
    (out / "check.sh").write_text(CHECK[a.scheduler].format(**fill))
    (out / "README.md").write_text(README.format(**fill))
    problems = rehearse_problems(root, a.run)
    if problems:
        print(f"Prepared cluster/{a.run}/, but its jobs would not run:\n" + "\n".join(f"  - {x}" for x in problems)
              + f"\nCorrect this (often the command), remove cluster/{a.run}/ and prepare again."); return 2
    k.log_by_tool("note", f"cluster run {a.run} prepared: {a.jobs} jobs from {a.version} ({commit[:12]}), {a.scheduler}"
                  + (f", sending only what changed since {a.from_run}" if prev else ""))
    print(f"Prepared and rehearsed cluster/{a.run}/ from {a.version} ({commit[:12]}): {a.jobs} jobs"
          + (f" in {len(lists)} lists of at most {limit}" if lists else "")
          + (f", with playwright's own Chromium for the {'dashboard checks' if checks else 'full check'}" if pw else "")
          + (f"; on the cluster the jobs wait for {len(checks)} named checks, not for the whole full check" if checks else "")
          + (f"; only what changed since {a.from_run} is in it ({reused} of {len(stored)} stored files are taken from there)" if prev else "")
          + f". Next: try two jobs here (python tools/cluster.py fresh {a.run}), then cluster/{a.run}/README.md "
          "(copy the whole folder to the cluster; it works in any folder there)")
    if prev and prev.get("with") and not a.with_paths:
        print(f"Note: {a.from_run} carried stored files (--with {', '.join(prev['with'])}) and this run carries none; give --with again if the jobs need them.")
    return 0


def manifest_fingerprint(m):
    """One sum over what a job's result depends on, so that a record of another run, or of an earlier one with the same
    name, is not taken for this run's."""
    return hashlib.sha256(json.dumps([m.get(x) for x in ("run", "command", "commit", "jobs", "checks", "stored")]).encode()).hexdigest()


def of_this_manifest(d, m):
    """A record without the fingerprint comes from a saved version whose tool wrote none: it is taken only where the
    manifest does not say that the records of that version carry it."""
    if "manifest" in d:
        return d["manifest"] == manifest_fingerprint(m)
    return not m.get("records_bound")


def job_command(m, i):
    cmd = shlex.split(m["command"].replace("{job}", str(i)))
    if cmd and cmd[0] in ("python", "python3"):
        cmd[0] = sys.executable     # the environment's Python: on the cluster a bare python is the module's, without the packages
    return cmd


def unpack(root, m, pkg, scratch, env):
    """Set up a copy of the package in scratch as the cluster does: the git data cloned fresh, setup.sh, and for --from a
    stand-in for the previous run's folder. Returns the copy's folder and what was substituted for what is on the cluster;
    raises ValueError saying what failed."""
    here = scratch / m["run"]
    shutil.copytree(pkg, here)
    args, instead = [], "setup.sh cloned the package's own project.bundle; nothing was substituted."
    if m.get("from"):
        instead = (f"the folder of {m['from']} on the cluster was replaced by one made from this computer's git and files; whether that "
                   "folder is there and whole is not tried here.")
        prev = scratch / m["from"]
        prev.mkdir()
        r = git(root, "bundle", "create", str(prev / "project.bundle"), f"refs/tags/{m['from_version']}")
        if r.returncode or git(root, "rev-parse", f"{m['from_version']}^{{commit}}").stdout.strip() != m["from_commit"]:
            raise ValueError(f"git here does not give {m['from_version']} of {m['from']} as it was prepared")
        for line in (pkg / "reuse.tsv").read_text().splitlines() if (pkg / "reuse.tsv").exists() else []:
            s, old, new = line.split("\t")
            top, rel = new.split("/", 1)
            sources = [(root if top == "stored" else Path.home()) / rel, root / "cluster" / m["from"] / old, *root.glob(f"cluster/*/{new}")]
            source = next((f for f in sources if f.is_file() and sha256(f) == s), None)
            if not source:
                raise ValueError(f"{new} was to be taken from {m['from']}'s folder, but no file here is the same any more; prepare the run again")
            (prev / old).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, prev / old)
    elif not (here / "project.bundle").exists():
        args = [str(scratch / "git-data.bundle")]
        instead = (f"setup.sh was given a bundle of {m['version']} made from this computer in place of the git data on the cluster "
                   f"({m.get('repo') or 'as the script names it'}); whether that holds {m['version']} is not tried here.")
        r = git(root, "bundle", "create", args[0], f"refs/tags/{m['version']}")
        if r.returncode:
            raise ValueError(f"git could not make a bundle of {m['version']}: {r.stderr.strip()}")
    elif not m.get("bundle"):
        args = [str(here / "project.bundle")]
    r = subprocess.run(["bash", "setup.sh", *args], cwd=here, capture_output=True, text=True, env=env)
    if r.returncode:
        raise ValueError("setup.sh stopped:\n" + "\n".join("    " + x for x in (r.stdout + r.stderr).strip().splitlines()[-30:]))
    return here, instead


def fresh(a, root):
    """Unpack the package as the cluster would, outside the project, and try the first and the last job. No checks, and
    nothing is written into the project's runs/. The gate of `job` is not used and not changed: only the command is run."""
    import kit_common as k
    problems = rehearse_problems(root, a.run)
    if problems:
        print(f"Not tried: cluster/{a.run}/ is not ready:\n" + "\n".join(f"  - {x}" for x in problems)); return 2
    pkg = root / "cluster" / a.run
    m = json.loads((pkg / "manifest.json").read_text())
    scratch = Path(tempfile.mkdtemp(prefix="sheena-fresh-")).resolve()
    jobs = sorted({1, m["jobs"]})
    failed = []
    most = len(jobs) * (m.get("hours") or 0)
    if most:
        print(f"Running {len(jobs)} whole job(s) on this computer. The run allows each job up to {m['hours']:g} h on the cluster, so this "
              f"can take up to about {most:g} h (this computer may be faster or slower)."
              + (f" If the jobs really are long and this could pass {k.LONG_RUN_HOURS} hours, stop and agree it with the lead first "
                 "(playbooks/6-analyse.md, \"Long runs\")." if most > k.LONG_RUN_HOURS else ""), flush=True)
    try:
        (scratch / "home").mkdir()
        env = dict(os.environ, HOME=str(scratch / "home"), USERPROFILE=str(scratch / "home"), PYTHONDONTWRITEBYTECODE="1",
                   PYTHONUSERBASE=site.getuserbase(),       # packages installed for this user are still found; no data file is
                   NUMBA_NUM_THREADS=str(min(m.get("cores") or 1, os.cpu_count() or 1)),
                   OMP_NUM_THREADS=str(min(m.get("cores") or 1, os.cpu_count() or 1)))
        env.pop("PYTHONPATH", None)                         # it could lead back to the project folder
        try:
            here, instead = unpack(root, m, pkg, scratch, env)
        except ValueError as err:
            print(f"FAILED  unpacking cluster/{a.run}/: {err}"); return 2
        print(f"ok      unpacked cluster/{a.run}/ as the cluster would: {m['version']} ({m['commit'][:12]}) from a fresh clone, "
              "with what the package carries and no other home folder")
        print(f"note    {instead}")
        if (here / "home").is_dir():
            env.update(HOME=str(here / "home"), USERPROFILE=str(here / "home"))
        project = here / "project"
        for i in jobs:
            cmd = job_command(m, i)
            if cmd and re.search(r"(^|/)env/bin/python(\d(\.\d+)?)?$", cmd[0]):
                cmd[0] = sys.executable
            t0 = time.time()
            try:
                if any(str(root) in w for w in cmd):
                    raise OSError("the command names this computer's project folder, which the cluster does not have")
                r = subprocess.run(cmd, cwd=project, capture_output=True, text=True, env=env)
                code, out = r.returncode, r.stdout + r.stderr
            except OSError as err:
                code, out = 127, str(err)
            print(f"{'ok    ' if code == 0 else 'FAILED'}  job {i}: exit {code}, {time.time() - t0:.0f} s", flush=True)
            if code:
                failed.append(i)
                print("\n".join("    " + x for x in out.strip().splitlines()[-30:]))
        changed = git(project, "status", "--porcelain", "--", "engine", "inputs").stdout.strip()
        if changed:
            failed.append("files")
            print(f"FAILED  a job changed files of engine/ or inputs/, so on the cluster later jobs would refuse to run:\n{changed}")
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
        if scratch.exists():
            print(f"The scratch folder could not be removed; remove it by hand: {scratch}")
    result = "failed" if failed else "passed"
    k.log_by_tool("note", f"fresh copy of cluster run {a.run} tried ({', '.join(f'job {i}' for i in jobs)}): {result}; no checks run")
    print(f"{'NOT READY' if failed else 'Passed'}: {len(jobs)} job(s) of {m['jobs']} tried in a fresh copy, then removed. No checks were run "
          "(the check job runs them on the cluster). Not tried here: the cluster's system, modules and a freshly built environment.")
    return 1 if failed else 0


def job(a, root):
    import resource
    import kit_common as k
    rundir = root.parent
    mpath = root / "cluster" / a.run / "manifest.json"
    if not mpath.exists():
        print(f"Not run: {mpath} is missing. It is a copy of the package's manifest.json, which setup.sh puts there: "
              f"cd \"{rundir}\" && bash setup.sh"); return 2
    m = json.loads(mpath.read_text())
    if not 1 <= a.job <= m["jobs"]:
        print(f"Not run: job {a.job} is outside 1 to {m['jobs']}."); return 2
    rec = root / "runs" / a.run / "jobs" / f"job-{a.job:05d}.json"
    if rec.exists() and (old := json.loads(rec.read_text())).get("exit_code") == 0:
        if old.get("run") == a.run and old.get("job") == a.job and of_this_manifest(old, m):
            print(f"Job {a.job} finished already; not run again."); return 0
        print(f"The record of job {a.job} found there is of another run, command or set of files; running the job.")
    check_submit = "bsub < check.sh" if m.get("scheduler") == "lsf" else "sbatch check.sh"
    resubmit = f"cd \"{rundir}\" && {check_submit}, and submit the jobs again when it has passed"
    head = git(root, "rev-parse", "HEAD").stdout.strip()
    version = k.current_version()
    if head != m["commit"]:
        print(f"Not run: the files in {root} are commit {head[:12] or 'unknown'}, not the prepared {m['commit'][:12]} ({m['version']}). "
              f"Put the prepared version back: cd \"{root}\" && git checkout -q --detach {m['version']}; then {resubmit}."); return 2
    if version.endswith("unsaved changes"):
        print(f"Not run: the engine or the inputs in {root} differ from {m['version']} (git status there shows which). "
              f"Undo the change: cd \"{root}\" && git checkout -- engine inputs; then {resubmit}."); return 2
    limited = bool(m.get("checks"))
    kept = GATED
    if limited and git(root, "status", "--porcelain", "--", *kept).stdout.strip():
        print(f"Not run: a file of {', '.join(kept)} in {root} is not as saved in {m['version']} (git status there shows which). "
              f"Put the saved files back: cd \"{root}\" && git checkout -- {' '.join(kept)}; then {resubmit}."); return 2
    if limited and version in (m["version"], m["version"] + " + unchecked changes"):
        version = m["version"]      # the prepared commit with engine and inputs unchanged (tested above); what passed here is in node-check.json
    if version != m["version"]:
        print(f"Not run: the full check has not passed on these files ({version}; the record is {root / 'checks' / 'last-check.json'}). "
              f"The check job runs it: {resubmit}."); return 2
    nc = root / "runs" / a.run / "node-check.json"
    ncd = json.loads(nc.read_text()) if nc.exists() else {}
    here_env = str(Path(sys.prefix).resolve())
    if not nc.exists():
        print(f"Not run: {nc} is missing. The check job (check.sh) writes it, by running in {root}: "
              f"\"{rundir / 'env' / 'bin' / 'python'}\" tools/cluster.py node-check {a.run}. Make it: {resubmit}."); return 2
    if ncd.get("checks") != m.get("checks"):
        print(f"Not run: {nc} is not of the checks this run's manifest names ({len(m.get('checks') or []) or 'the whole full check'}). Make it again: {resubmit}."); return 2
    if limited and ncd.get("fingerprint") != k.fingerprint():
        print(f"Not run: the files in {root} are not the ones the named checks passed on ({nc}). Make it again: {resubmit}."); return 2
    if ncd.get("exit_code") != 0 or ncd.get("commit") != m["commit"]:
        print(f"Not run: {nc} says the check job did not pass with {m['commit'][:12]} (exit {ncd.get('exit_code')}, commit "
              f"{str(ncd.get('commit'))[:12]}). Read logs/{a.run}-check_*.out in {rundir}, correct the cause, then {resubmit}."); return 2
    if ncd.get("environment") and ncd["environment"] != here_env:
        print(f"Not run: this job runs in the environment {here_env}, but the check job passed in {ncd['environment']} ({nc}). "
              f"Jobs and check must use the same one, {rundir / 'env'}: run the job with {rundir / 'env' / 'bin' / 'python'} "
              f"(jobs.sh), or {resubmit}."); return 2
    if m.get("with"):
        now, then = stored_stamp(root), ncd.get("stored")
        if now != then:
            changed = sorted(n for n in set(now) | set(then or {}) if (then or {}).get(n) != now.get(n))
            print(f"Not run: files carried with --with are not as the check job saw them ({len(changed)}; first: {(changed or ['none recorded'])[0]}). "
                  f"Put the prepared files back (copy the folder again if one was edited, then bash setup.sh in {rundir}), then {resubmit}."); return 2
    cmd = job_command(m, a.job)
    started, t0 = stamp_now(), time.time()
    code = subprocess.call(cmd, cwd=root)
    seconds = round(time.time() - t0, 1)
    peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    rec.parent.mkdir(parents=True, exist_ok=True)
    data = {"run": a.run, "job": a.job, "manifest": manifest_fingerprint(m), "exit_code": code, "seconds": seconds, "started": started, "ended": stamp_now(),
            "commit": head, "version": version, "gate": f"{len(m['checks'])} named checks" if limited else "the full check", "checks": m.get("checks"),
            "computer": k.computer(), "host": socket.gethostname().split(".")[0],
            "system": platform.platform(),
            "cores": int(os.environ.get("NUMBA_NUM_THREADS") or os.cpu_count() or 0),
            "peak_memory_gb": round(peak / (2**30 if sys.platform == "darwin" else 2**20), 2)}
    tmp = rec.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1))
    tmp.replace(rec)
    print(f"Job {a.job}: exit {code}, {seconds} s")
    return code


def stored_places(root):
    """Where each file carried with --with lies on the cluster, with its sum: stored/ is copied into the checkout, home/ is
    the jobs' home folder."""
    out = {}
    for name, s in read_sums(root.parent / "SHA256SUMS").items():
        top, _, rel = name.partition("/")
        if top in ("stored", "home"):
            out[name] = ((root if top == "stored" else root.parent / "home") / rel, s)
    return out


def stored_stamp(root):
    """Size and time of change of each carried file: cheap for every job to compare with what the check job saw."""
    stats = {name: f.stat() if f.is_file() else None for name, (f, _) in stored_places(root).items()}
    return {name: [st.st_size, st.st_mtime_ns] if st else None for name, st in stats.items()}


def not_as_prepared(root):
    if not (root.parent / "SHA256SUMS").exists():
        return [f"{root.parent / 'SHA256SUMS'} (missing)"]
    return [name for name, (f, s) in stored_places(root).items() if not f.is_file() or sha256(f) != s]


def node_check(a, root):
    import kit_common as k
    mpath = root / "cluster" / a.run / "manifest.json"
    if not mpath.exists():
        print(f"Not checked: {mpath} is missing. It is a copy of the package's manifest.json, which setup.sh puts there: "
              f"cd \"{root.parent}\" && bash setup.sh"); return 2
    m = json.loads(mpath.read_text())
    head = git(root, "rev-parse", "HEAD").stdout.strip()
    results = []
    out = root / "runs" / a.run / "node-check.json"
    out.unlink(missing_ok=True)             # an earlier pass does not stand while the check runs again, or if this run of it is cut short
    kept = GATED
    dirty = lambda: git(root, "status", "--porcelain", "--", *kept).stdout.strip()      # noqa: E731
    carried, altered = bool(m.get("with")), []
    if head != m["commit"]:
        code = 2
        print(f"Not checked: the files here are {head[:12] or 'unknown'}, not the prepared {m['commit'][:12]}.")
    elif carried and (altered := not_as_prepared(root)):
        code = 2
        print(f"Not checked: {len(altered)} file(s) carried with --with are not as prepared (first: {altered[0]}). Copy the folder again "
              f"and run bash setup.sh in {root.parent}.")
    elif m.get("checks") and dirty():
        code = 2
        print(f"Not checked: a file of {', '.join(kept)} is not as saved in {m['version']}:\n{dirty()}")
    elif m.get("checks"):
        for c in m["checks"]:
            t0 = time.time()
            r = subprocess.run([sys.executable, c], cwd=root, capture_output=True, text=True)
            results.append({"check": c, "passed": r.returncode == 0, "seconds": round(time.time() - t0, 1)})
            print(("PASS  " if r.returncode == 0 else "FAIL  ") + f"{c}  ({results[-1]['seconds']} s)", flush=True)
            if r.returncode != 0:
                print("\n".join("      " + x for x in (r.stdout + r.stderr).strip().splitlines()[-40:]), flush=True)
        code = 0 if results and all(x["passed"] for x in results) else 1
        if code == 0 and dirty():
            code = 2
            print(f"Not passed: a check changed a file of {', '.join(kept)}:\n{dirty()}")
        print(f"\n{sum(x['passed'] for x in results)} of {len(results)} named checks passed (the checks this run was prepared with; the whole full check is not run here).")
    else:
        code = subprocess.call([sys.executable, "tools/check.py", "--full"], cwd=root)
    stamp = stored_stamp(root) if carried else None     # taken before the sums are read, so a change in between is still seen
    if carried and code == 0 and (altered := not_as_prepared(root)):
        code = 2
        print(f"Not passed: the check changed a file carried with --with (first: {altered[0]}).")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"run": a.run, "exit_code": code, "commit": head, "version": k.current_version(), "checked": stamp_now(),
                               "host": socket.gethostname().split(".")[0], "system": platform.platform(),
                               "python": platform.python_version(), "environment": str(Path(sys.prefix).resolve()),
                               "playwright_browsers": os.environ.get("PLAYWRIGHT_BROWSERS_PATH", ""), **({"stored": stamp} if carried else {}),
                               **({"checks": m["checks"], "results": results, "fingerprint": k.fingerprint()} if m.get("checks") else {})}, indent=1))
    print(f"Check on {socket.gethostname().split('.')[0]} ({platform.platform()}, Python {platform.python_version()}): "
          + ("passed." if code == 0 else f"FAILED (exit {code}). The jobs will not run."))
    return code


def gather(a, root):
    import kit_common as k
    mpath = root / "cluster" / a.run / "manifest.json"
    if not mpath.exists():
        print(f"Not recorded: no cluster/{a.run}/manifest.json (tools/cluster.py prepare)."); return 2
    m = json.loads(mpath.read_text())
    recs, stray = {}, []
    for p in sorted((root / "runs" / a.run / "jobs").glob("job-*.json")):
        try:
            d = json.loads(p.read_text())
            i = d["job"]
        except (ValueError, KeyError, TypeError):
            stray.append(p.name); continue
        # the name follows from the job's number, so each job can have only one record
        if d.get("run") != a.run or type(i) is not int or not 1 <= i <= m["jobs"] or p.name != f"job-{i:05d}.json":
            stray.append(p.name); continue
        recs[i] = d
    missing = [i for i in range(1, m["jobs"] + 1) if i not in recs]
    failed = sorted(i for i, d in recs.items() if d.get("exit_code") != 0)
    other = sorted(i for i, d in recs.items() if d.get("commit") != m["commit"] or d.get("version") != m["version"] or d.get("checks") != m.get("checks")
                   or not of_this_manifest(d, m))
    problems = []
    if stray:
        problems.append(f"{len(stray)} files in runs/{a.run}/jobs/ are not this run's own record of one of jobs 1 to {m['jobs']} (another "
                        f"run's, a number outside the run, a copy or unreadable; move them out; first: {stray[:10]})")
    if missing:
        problems.append(f"{len(missing)} of {m['jobs']} jobs have no record (first: {missing[:10]})")
    if failed:
        problems.append(f"{len(failed)} jobs did not finish with exit code 0 (first: {failed[:10]})")
    if other:
        problems.append(f"{len(other)} jobs ran other files than {m['version']} ({m['commit'][:12]}) or another command, job count or stored files than "
                        f"the manifest names, or were let through by other checks than it names (first: {other[:10]})")
    if problems:
        again = (" Once no job is waiting or running, every list can be submitted again (bash submit-jobs.sh): a finished job is not run twice."
                 if m.get("job_lists") else "")
        print("Not recorded: " + "; ".join(problems) + ". Submit those jobs again, copy their records back, and gather again." + again)
        return 1
    secs = sum(d["seconds"] for d in recs.values())
    starts = [datetime.datetime.fromisoformat(d["started"]) for d in recs.values()]
    ends = [datetime.datetime.fromisoformat(d["ended"]) for d in recs.values()]
    clock = (max(ends) - min(starts)).total_seconds()
    comp = collections.Counter(d["computer"] for d in recs.values()).most_common(1)[0][0]
    cores = collections.Counter(d["cores"] for d in recs.values()).most_common(1)[0][0]
    peak = max(d.get("peak_memory_gb") or 0 for d in recs.values())
    note = (f"cluster run: {m['jobs']} jobs ({m['scheduler']}), {cores} cores each; `seconds` is the time on the clock from the first "
            f"start to the last end; {secs:,.0f} job seconds added up ({secs / 3600:,.1f} job hours); most memory in one job {peak} GB; "
            f"prepared {m['prepared'][:16]}"
            + (f"; on the cluster the jobs waited for {len(m['checks'])} named checks, not the whole full check: {', '.join(m['checks'])}" if m.get("checks") else ""))
    k.record_run(a.run, a.analysis, clock, patients=a.patients, draws=a.draws, simulations=a.simulations, cores=cores, jobs=m["jobs"], job_seconds=secs,
                 purpose=a.purpose or f"{a.analysis} on a cluster", settings=f"command: {m['command']}", output_folder=f"runs/{a.run}",
                 notes=(a.notes + "; " if a.notes else "") + note, computer_name=f"cluster: {comp}", version=m["version"])
    print(f"Recorded {a.run}: {m['jobs']} jobs from {m['version']}, {clock:,.0f} s on the clock ({secs:,.0f} job seconds added up, in the notes).")
    print("Next: offer the lead the duplicate copies and finished rehearsals for removal, once compared (playbooks/6-analyse.md, \"Tidy the copies\").")
    return 0


def self_test_split_from_fresh(tmp, env, sh, cl, tests):
    """More jobs than one array takes, --with and --from, and fresh; in the scratch project self_test made."""
    pkg = tmp / "cluster"
    read = lambda *p: (tmp.joinpath(*p)).read_text() if tmp.joinpath(*p).exists() else ""
    ok = cl("prepare", "s1", "--version", "v2", "--jobs", "5", "--command", "python engine/part.py {job}", "--scheduler", "lsf",
            "--array-limit", "2").returncode == 0
    third = read("cluster", "s1", "jobs-3.sh")
    tests.append(("more jobs than one array takes: several arrays, each waiting for the check, each job keeping its number",
                  ok and not (pkg / "s1/jobs.sh").exists() and "#BSUB -J s1-3[1-1]" in third and 'done(s1-check)' in third
                  and '--job "$((LSB_JOBINDEX + 4))"' in third and "send jobs-3.sh" in read("cluster", "s1", "submit-jobs.sh")
                  and 'ended(s1-1) && ended(s1-2) && ended(s1-3)' in read("cluster", "s1", "README.md") and cl("rehearse", "s1").returncode == 0))
    f = pkg / "s1/jobs-2.sh"
    good = read("cluster", "s1", "jobs-2.sh")
    f.write_text(good.replace('"$((LSB_JOBINDEX + 2))"', '"$LSB_JOBINDEX"'))
    r = cl("rehearse", "s1")
    f.write_text(good)
    tests.append(("rehearse refuses a list whose jobs would not have their own numbers",
                  r.returncode == 2 and "jobs-2.sh does not run exactly jobs 3 to 4" in r.stdout))

    def refused(name, old, new, said):
        f_ = pkg / "s1" / name
        was = read("cluster", "s1", name)
        f_.write_text(was.replace(old, new))
        r_ = cl("rehearse", "s1")
        f_.write_text(was)
        return old in was and r_.returncode == 2 and said in r_.stdout
    tests.append(("rehearse refuses a list with a shifted array range, or the other scheduler's variable",
                  refused("jobs-3.sh", "[1-1]", "[5-5]", "jobs-3.sh does not run exactly jobs 5 to 5")
                  and refused("jobs-2.sh", "LSB_JOBINDEX", "SLURM_ARRAY_TASK_ID", "jobs-2.sh does not run exactly jobs 3 to 4")))
    tests.append(("rehearse refuses a submit-jobs.sh that leaves a list out or sends one twice",
                  refused("submit-jobs.sh", "send jobs-3.sh\n", "", "exactly once")
                  and refused("submit-jobs.sh", "send jobs-3.sh\n", "send jobs-3.sh\nsend jobs-3.sh\n", "exactly once")))
    (tmp / "stand-in").mkdir()
    (tmp / "stand-in/bsub").write_text('#!/bin/sh\nj=$(grep "^#BSUB -J" -)\ncase "$j" in *s1-2*) exit 1;; esac\necho "$j" >> "$ACCEPTED"\n')
    os.chmod(tmp / "stand-in/bsub", 0o755)
    r = subprocess.run(["bash", str(pkg / "s1/submit-jobs.sh")], capture_output=True, text=True,
                       env=dict(env, PATH=f"{tmp / 'stand-in'}{os.pathsep}{os.environ['PATH']}", ACCEPTED=str(tmp / "stand-in/accepted")))
    took = read("stand-in", "accepted")
    tests.append(("a refused list does not stop the later ones, and is named with the command that submits it alone",
                  r.returncode == 1 and "s1-1[" in took and "s1-3[" in took and "bsub < jobs-2.sh" in r.stdout))
    ok = cl("prepare", "s2", "--version", "v2", "--jobs", "4700", "--command", "python engine/part.py {job}", "--scheduler", "lsf").returncode == 0
    one = cl("prepare", "s3", "--version", "v2", "--jobs", "4000", "--command", "python engine/part.py {job}", "--scheduler", "lsf").returncode == 0
    f = pkg / "s3/jobs.sh"
    if one:
        f.write_text(f.read_text().replace("[1-4000]", "[1-4001]"))
    r = cl("rehearse", "s3")
    tests.append(("LSF's limit of 4000 is the default, and a larger array is refused", ok and one and "[1-700]" in read("cluster", "s2", "jobs-2.sh")
                  and "+ 4000" in read("cluster", "s2", "jobs-2.sh") and not (pkg / "s2/jobs.sh").exists()
                  and r.returncode == 2 and "at most 4000" in r.stdout))
    # the second list, run as the cluster runs it, with a stand-in for the environment
    cluster = tmp / "on-the-cluster"

    def stand_in_env(folder):
        (folder / "env/bin").mkdir(parents=True)
        (folder / "env/bin/python").write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} \"$@\"\n")
        os.chmod(folder / "env/bin/python", 0o755)
    ok = (pkg / "s1/manifest.json").exists()
    if ok:
        shutil.copytree(pkg / "s1", cluster / "s1")
        stand_in_env(cluster / "s1")
        r_ = lambda *c, **kw: subprocess.run(list(c), capture_output=True, text=True, **kw)
        ok = r_("bash", str(cluster / "s1/setup.sh"), str(tmp), env=env).returncode == 0
        ok = ok and r_("../env/bin/python", "tools/cluster.py", "node-check", "s1", cwd=cluster / "s1/project", env=env).returncode == 0
    if ok:
        (cluster / "s1/project/runs/r1").mkdir(parents=True)
        r = subprocess.run(["bash", "jobs-2.sh"], cwd=cluster / "s1", capture_output=True, text=True,
                           env=dict(env, LS_SUBCWD=str(cluster / "s1"), LSB_JOBINDEX="2"))
        rec = cluster / "s1/project/runs/s1/jobs"
        ok = r.returncode == 0 and sorted(x.name for x in rec.glob("*.json")) == ["job-00004.json"]
    tests.append(("the second list's second job runs and records itself as job 4", ok))

    # --with and --from: stored files inside the project and under the home folder, and a later version
    home = Path(tempfile.mkdtemp(prefix="sheena-cluster-test-home-"))
    (home / "ModelKit-data/p").mkdir(parents=True)
    (home / "ModelKit-data/p/d.txt").write_text("data\n")
    (tmp / "runs/earlier").mkdir(parents=True)
    (tmp / "runs/earlier/s.txt").write_text("stored\n")
    (tmp / "runs/earlier/big file.bin").write_text("unchanged " * 1000)
    (tmp / "engine/read.py").write_text("import sys, pathlib\nj = sys.argv[1]\n"
                                        "text = (pathlib.Path.home() / 'ModelKit-data/p/d.txt').read_text() + pathlib.Path('runs/earlier/s.txt').read_text()\n"
                                        "out = pathlib.Path('runs/out'); out.mkdir(parents=True, exist_ok=True)\n(out / f'{j}.txt').write_text(text)\n")

    def save(v):
        with (tmp / "versions.csv").open("a") as f_:
            f_.write(f"{v},2026-12-14T08:00,test,1 of 1 passed\n")
        sh("git", "add", "-A"); sh("git", "commit", "-qm", v); sh("git", "tag", v)
    save("v3")
    scratch = tmp / "scratch-area"
    scratch.mkdir()
    env2 = dict(env, HOME=str(home), USERPROFILE=str(home), TMPDIR=str(scratch))
    cl2 = lambda *c: subprocess.run([sys.executable, "tools/cluster.py", *c], cwd=tmp, capture_output=True, text=True, env=env2)
    base = ("--jobs", "3", "--command", "python engine/read.py {job}", "--scheduler", "lsf")
    stored = ("--with", "runs/earlier", "--with", "~/ModelKit-data/p")
    r = cl2("prepare", "f1", "--version", "v3", *base, "--with", "tools/cluster.py", "--with", "/etc/hosts")
    (tmp / "engine/part.py").write_text("changed, not saved\n")
    r2 = cl2("prepare", "f1", "--version", "v3", *base, "--with", "engine/part.py")
    sh("git", "checkout", "--", "engine/part.py")
    tests.append(("--with refuses a path outside the project and home, and a file that differs from the saved version",
                  r.returncode == 2 and "neither" in r.stdout and r2.returncode == 2 and "differs from the saved version" in r2.stdout
                  and not (pkg / "f1").exists()))
    ok = cl2("prepare", "f1", "--version", "v3", *base, *stored).returncode == 0
    tests.append(("--with carries the stored files and the home files, with their sums, and both scripts use the package's home folder",
                  ok and (pkg / "f1/stored/runs/earlier/s.txt").exists() and (pkg / "f1/home/ModelKit-data/p/d.txt").exists()
                  and len(read_sums(pkg / "f1/SHA256SUMS")) == 3 and 'export HOME="$RUNDIR/home"' in read("cluster", "f1", "jobs.sh")
                  and 'export HOME="$RUNDIR/home"' in read("cluster", "f1", "check.sh") and cl2("rehearse", "f1").returncode == 0))
    before = sorted(str(p) for p in (tmp / "runs").rglob("*"))
    r = cl2("fresh", "f1")
    tests.append(("fresh unpacks the package and runs the first and last job, with no checks, leaving no scratch folder and nothing in runs/",
                  r.returncode == 0 and "ok      job 1" in r.stdout and "ok      job 3" in r.stdout and "No checks were run" in r.stdout
                  and not list(scratch.iterdir()) and before == sorted(str(p) for p in (tmp / "runs").rglob("*"))))
    ok = cl2("prepare", "f2", "--version", "v3", *base, "--with", "runs/earlier").returncode == 0
    r = cl2("fresh", "f2")
    tests.append(("fresh shows a job that reads a file the package does not carry, and says which",
                  ok and r.returncode == 1 and "FAILED  job 1" in r.stdout and "d.txt" in r.stdout and not list(scratch.iterdir())))

    (tmp / "runs/earlier/s.txt").write_text("stored, changed\n")
    with (tmp / "engine/read.py").open("a") as f_:
        f_.write("# a later version\n")
    save("v4")
    v4 = sh("git", "rev-parse", "v4").stdout.strip()
    ok = cl2("prepare", "f3", "--version", "v4", *base, *stored, "--from", "f1").returncode == 0
    reuse = read("cluster", "f3", "reuse.tsv")
    tests.append(("--from sends the new commits and only the stored files that changed",
                  ok and (pkg / "f3/increment.bundle").exists() and (pkg / "f3/stored/runs/earlier/s.txt").exists()
                  and not (pkg / "f3/stored/runs/earlier/big file.bin").exists() and not (pkg / "f3/home").exists()
                  and "big file.bin" in reuse and "d.txt" in reuse and len(read_sums(pkg / "f3/SHA256SUMS")) == 4))
    tmp_ignore = read(".gitignore")
    (tmp / ".gitignore").write_text(tmp_ignore.replace("cluster/\n", ""))
    ign = sh("git", "check-ignore", "cluster/f3/increment.bundle", "cluster/f3/stored/runs/earlier/s.txt").stdout
    (tmp / ".gitignore").write_text(tmp_ignore)
    tests.append(("the package's stored files and bundles are not saved with versions", ign.count("\n") == 2))

    def set_up(run, *args):
        shutil.rmtree(cluster / run, ignore_errors=True)
        shutil.copytree(pkg / run, cluster / run)
        return subprocess.run(["bash", "setup.sh", *args], cwd=cluster / run, capture_output=True, text=True, env=env2)
    at = lambda run: subprocess.run(["git", "rev-parse", "HEAD"], cwd=cluster / run / "project", capture_output=True, text=True).stdout.strip()
    ok = ok and set_up("f1", str(tmp)).returncode == 0
    r = set_up("f3") if ok else None
    r2 = subprocess.run(["bash", "setup.sh"], cwd=cluster / "f3", capture_output=True, text=True, env=env2) if ok else None
    tests.append(("on the cluster the new run is put together from the previous one and proved, and setup can be run again",
                  ok and r.returncode == 0 and "Proved 4 files" in r.stdout and r2.returncode == 0 and at("f3") == v4
                  and (cluster / "f3/project/runs/earlier/s.txt").read_text() == "stored, changed\n"
                  and (cluster / "f3/home/ModelKit-data/p/d.txt").read_text() == "data\n" and (cluster / "f3/project.bundle").exists()))
    if ok:
        (cluster / "f3/stored/runs/earlier/s.txt").write_text("stored, cut sh")
        r = subprocess.run(["bash", "assemble.sh"], cwd=cluster / "f3", capture_output=True, text=True, env=env2)
    tests.append(("a file that did not arrive whole stops the assembly", ok and r.returncode == 1 and "STOPPED" in r.stdout))
    r = cl2("fresh", "f3")
    tests.append(("fresh tries a --from package by putting it together as the cluster would", r.returncode == 0 and "ok      job 3" in r.stdout
                  and not list(scratch.iterdir())))
    # a previous run made without a bundle of its own: its checkout is the base
    ok = cl2("prepare", "f4", "--version", "v4", *base, "--from", "r4").returncode == 0 and set_up("r4", str(tmp)).returncode == 0
    r = set_up("f4") if ok else None
    ok2 = cl2("prepare", "f5", "--version", "v4", *base, "--from", "f4").returncode == 0
    r2 = set_up("f5") if ok2 else None
    tests.append(("--from a run prepared the usual way, and from a run of the same version, put the code together",
                  ok and r.returncode == 0 and at("f4") == v4 and ok2 and not (pkg / "f5/increment.bundle").exists()
                  and r2.returncode == 0 and at("f5") == v4))

    # the first package needs no git data put on the cluster beforehand; --repo still names it where it is there already
    r = set_up("f2")
    ok = r.returncode == 0 and at("f2") == sh("git", "rev-parse", "v3").stdout.strip()
    ok2 = cl("prepare", "s4", "--version", "v4", "--jobs", "1", "--command", "python engine/part.py {job}", "--scheduler", "lsf",
             "--repo", "/srv/project.git").returncode == 0
    tests.append(("a package carries the version's history unless --repo names git data on the cluster, and it is not saved with versions",
                  ok and ok2 and (pkg / "f2/project.bundle").exists() and "*.bundle" in read("cluster", "f2", ".gitignore")
                  and not (pkg / "s4/project.bundle").exists() and "/srv/project.git" in read("cluster", "s4", "setup.sh")))

    # --with files after the check job
    def on_cluster(*c):
        return subprocess.run(["../env/bin/python", "tools/cluster.py", *c], cwd=cluster / "f1/project", capture_output=True, text=True,
                              env=dict(env2, HOME=str(cluster / "f1/home")))

    def altered(path, job_):
        f_ = cluster / "f1" / path
        f_.write_text(f_.read_text() + "x")
        return on_cluster("job", "f1", "--job", job_)
    ok = set_up("f1", str(tmp)).returncode == 0
    if ok:
        stand_in_env(cluster / "f1")
        ok = on_cluster("node-check", "f1").returncode == 0 and on_cluster("job", "f1", "--job", "1").returncode == 0
    if ok:
        r = altered("project/runs/earlier/s.txt", "2")
        r2 = on_cluster("node-check", "f1")
        shutil.copy(pkg / "f1/stored/runs/earlier/s.txt", cluster / "f1/project/runs/earlier/s.txt")
        ok = (r.returncode == 2 and "stored/runs/earlier/s.txt" in r.stdout and r2.returncode == 2 and "not as prepared" in r2.stdout
              and on_cluster("node-check", "f1").returncode == 0 and on_cluster("job", "f1", "--job", "2").returncode == 0)
    if ok:
        r = altered("home/ModelKit-data/p/d.txt", "3")
        ok = r.returncode == 2 and "home/ModelKit-data/p/d.txt" in r.stdout and not (cluster / "f1/project/runs/f1/jobs/job-00003.json").exists()
    tests.append(("a --with file changed after the check job stops the jobs, in the checkout or under home/; the check job refuses it too", ok))
    shutil.rmtree(home, ignore_errors=True)


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="sheena-cluster-test-"))
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    try:
        for name in ("kit_common.py", "cluster.py", "check.py"):
            (tmp / "tools").mkdir(exist_ok=True)
            shutil.copy(TOOLS / name, tmp / "tools" / name)
        for d in ("checks/fast", "engine", "inputs", "runs"):
            (tmp / d).mkdir(parents=True)
        (tmp / "STATUS.md").write_text("# Status\n")
        (tmp / "checks/fast/ok.py").write_text("print('ok')\n")
        (tmp / "engine/part.py").write_text("import sys, pathlib\nj = sys.argv[1]\npathlib.Path(f'runs/r1/out-{j}.txt').write_text(sys.executable)\n"
                                            "sys.exit(3 if j == '99' else 0)\n")
        (tmp / "inputs/x.csv").write_text("a\n1\n")
        (tmp / "requirements.txt").write_text("numpy==2.0.2\n# only for the dashboard checks\nplaywright==1.60.0\n")
        (tmp / ".gitignore").write_text("checks/last-check.json\ncluster/\nruns/*/\n")
        (tmp / "versions.csv").write_text("version,saved,note,checks\nv1,2026-12-12T08:00,test,1 of 1 passed\n")
        sh = lambda *c: subprocess.run(list(c), cwd=tmp, capture_output=True, text=True, env=env)
        sh("git", "init", "-q"); sh("git", "add", "-A"); sh("git", "commit", "-qm", "v1"); sh("git", "tag", "v1")
        sh(sys.executable, "tools/check.py", "--full")
        (tmp / "runs/r1").mkdir()
        cl = lambda *c: sh(sys.executable, "tools/cluster.py", *c)
        cmd = "python engine/part.py {job}"
        tests = [("an unsaved version is refused", cl("prepare", "r1", "--version", "v9", "--jobs", "3", "--command", cmd, "--scheduler", "lsf").returncode == 2),
                 ("a command without {job} is refused", cl("prepare", "r1", "--version", "v1", "--jobs", "3", "--command", "python x.py", "--scheduler", "lsf").returncode == 2)]
        ok = cl("prepare", "r1", "--version", "v1", "--jobs", "3", "--command", cmd, "--scheduler", "lsf", "--queue", "standard",
                "--module", "python/3.9").returncode == 0
        js, st = (tmp / "cluster/r1/jobs.sh").read_text() if ok else "", (tmp / "cluster/r1/setup.sh").read_text() if ok else ""
        tests.append(("prepare writes an LSF array of 3 jobs that runs this tool", ok and "#BSUB -J r1[1-3]" in js and "#BSUB -q standard" in js
                      and "tools/cluster.py job r1" in js))
        ck = (tmp / "cluster/r1/check.sh").read_text() if ok else ""
        tests.append(("setup tests that the folder can be written, then checks out exactly the saved version",
                      "Cannot write to" in st and st.index("sheena-write-test") < st.index("git clone")
                      and "git checkout -q --detach v1" in st and sh("git", "rev-parse", "v1").stdout.strip() in st and "venv" not in st))
        tests.append(("the check job builds the environment and runs the full check on a compute node, with the module loaded",
                      "#BSUB -J r1-check" in ck and "module load python/3.9" in ck and ck.index("module load") < ck.index("venv")
                      and "cluster.py node-check r1" in ck and "module load python/3.9" in js and 'done(r1-check)' in js))
        rd = (tmp / "cluster/r1/README.md").read_text() if ok else ""
        pkg = "".join((tmp / "cluster/r1" / n).read_text() for n in ("jobs.sh", "check.sh", "setup.sh", "README.md")) if ok else ""
        tests.append(("no file of the package names the cluster's folder; logs go inside the run's own folder",
                      ok and "FOLDER_ON_THE_CLUSTER" not in pkg and "#BSUB -o logs/r1_" in js and "LS_SUBCWD" in js and "BASH_SOURCE" in st))
        tests.append(("each run makes its own checkout and environment inside its folder", ok and "git clone -q \"$REPO\" project" in st
                      and '"$RUNDIR/env/bin/python"' in js and "env-v1" not in pkg))
        tests.append(("the README says which window each step goes in, and brings results back as one archive with sorted checksums",
                      rd.count("**Mac window**") >= 4 and rd.count("**Cluster window**") >= 3 and "tar -czf - runs/r1" in rd
                      and rd.count("LC_ALL=C sort") == 2))
        pwx = 'export PLAYWRIGHT_BROWSERS_PATH="$RUNDIR/browsers"'
        tests.append(("with playwright in requirements.txt, check.sh installs its Chromium in the run's folder before the check, "
                      "and both scripts set the same PLAYWRIGHT_BROWSERS_PATH", ok and pwx in ck and pwx in js
                      and ck.index(pwx) < ck.index("pip\" install") < ck.index("-m playwright install chromium") < ck.index("node-check r1")
                      and js.index(pwx) < js.index("cluster.py job")))
        rh = cl("rehearse", "r1")
        tests.append(("rehearse accepts the package prepare writes", rh.returncode == 0 and "Ready to copy" in rh.stdout))

        def rehearse_with(name, old, new):
            f = tmp / "cluster/r1" / name
            good_ = f.read_text()
            f.write_text(good_.replace(old, new))
            r_ = cl("rehearse", "r1")
            f.write_text(good_)
            return r_
        r_ = rehearse_with("check.sh", "$RUNDIR/env", "$RUNDIR/env-v1")
        tests.append(("rehearse refuses a check job that builds the environment somewhere other than the jobs use",
                      r_.returncode == 2 and "RUNDIR/env-v1" in r_.stdout and "jobs.sh runs the jobs with the Python of" not in r_.stdout))
        r_ = rehearse_with("check.sh", "tools/cluster.py node-check r1", "tools/check.py --full")
        tests.append(("rehearse refuses a check job that runs the check without writing node-check.json",
                      r_.returncode == 2 and "runs/r1/node-check.json is never written" in r_.stdout))
        r_ = rehearse_with("jobs.sh", pwx, "")
        tests.append(("rehearse refuses jobs that do not set the check job's PLAYWRIGHT_BROWSERS_PATH",
                      r_.returncode == 2 and "jobs.sh sets PLAYWRIGHT_BROWSERS_PATH to nothing" in r_.stdout))
        r_ = rehearse_with("jobs.sh", "module load python/3.9", "module load python/3.11")
        tests.append(("rehearse refuses jobs that load other modules than the check job", r_.returncode == 2 and "python/3.11" in r_.stdout))
        r_ = rehearse_with("check.sh", '"$RUNDIR/env/bin/python" tools/cluster.py node-check r1',
                           'source "$RUNDIR/env/bin/activate"\npython tools/cluster.py node-check r1')
        tests.append(("rehearse accepts a project's own script that activates the same environment", r_.returncode == 0))
        if ok:
            # the package copied to a folder that cannot be written: setup stops at once, before any git
            fake = tmp / "fake-folder"
            shutil.copytree(tmp / "cluster/r1", fake / "r1")
            os.chmod(fake / "r1", 0o555)
            r_ = subprocess.run(["bash", str(fake / "r1" / "setup.sh"), str(tmp)], capture_output=True, text=True)
            os.chmod(fake / "r1", 0o755)
            tests.append(("setup stops at once in a folder that cannot be written", r_.returncode == 1 and "Cannot write" in r_.stdout
                          and not (fake / "r1" / "project").exists()))
            # the same package copied to a folder that can be written: setup checks out the saved version there
            r_ = subprocess.run(["bash", str(fake / "r1" / "setup.sh"), str(tmp)], capture_output=True, text=True, env=env)
            tests.append(("the same package, copied anywhere writable, sets up there without being made again", r_.returncode == 0
                          and (fake / "r1/project/cluster/r1/manifest.json").exists() and (fake / "r1/logs").is_dir()))
            r_ = subprocess.run(["bash", "jobs.sh"], cwd=fake / "r1", capture_output=True, text=True, env=dict(env, LS_SUBCWD=str(fake / "r1")))
            tests.append(("jobs.sh without the environment stops, naming the missing file and the command that builds it",
                          r_.returncode == 2 and f"{fake / 'r1'}/env/bin/python is missing" in r_.stdout and "bsub < check.sh" in r_.stdout))
        r_ = cl("job", "r1", "--job", "1")
        tests.append(("a job refuses to run before the check job has passed, naming the missing file and the command that makes it",
                      r_.returncode == 2 and not (tmp / "runs/r1/jobs/job-00001.json").exists()
                      and f"{tmp / 'runs/r1/node-check.json'} is missing" in r_.stdout and "bsub < check.sh" in r_.stdout
                      and "tools/cluster.py node-check r1" in r_.stdout))
        r_ = cl("job", "r9", "--job", "1")
        tests.append(("a job without its manifest names the file and setup.sh", r_.returncode == 2
                      and f"{tmp / 'cluster/r9/manifest.json'} is missing" in r_.stdout and "bash setup.sh" in r_.stdout))
        nc = cl("node-check", "r1")
        tests.append(("the check job records its pass, the node's system and Python", nc.returncode == 0
                      and json.loads((tmp / "runs/r1/node-check.json").read_text())["exit_code"] == 0
                      and "python" in json.loads((tmp / "runs/r1/node-check.json").read_text())))
        ncp = tmp / "runs/r1/node-check.json"
        ncgood = ncp.read_text()
        ncp.write_text(ncgood.replace(json.dumps(str(Path(sys.prefix).resolve())), json.dumps("/elsewhere/env")))
        r_ = cl("job", "r1", "--job", "1")
        ncp.write_text(ncgood)
        tests.append(("a job refuses an environment other than the one the check passed in", r_.returncode == 2
                      and "/elsewhere/env" in r_.stdout and not (tmp / "runs/r1/jobs/job-00001.json").exists()))
        ok2 = cl("prepare", "r2", "--version", "v1", "--jobs", "5", "--command", cmd, "--scheduler", "slurm").returncode == 0
        tests.append(("the Slurm form is written too", ok2 and "#SBATCH --array=1-5" in (tmp / "cluster/r2/jobs.sh").read_text()))
        tests.append(("jobs 1 and 2 run and record themselves", cl("job", "r1", "--job", "1").returncode == 0 and cl("job", "r1", "--job", "2").returncode == 0
                      and json.loads((tmp / "runs/r1/jobs/job-00001.json").read_text())["exit_code"] == 0))
        tests.append(("a command starting with python runs the environment's Python",
                      (tmp / "runs/r1/out-1.txt").exists() and (tmp / "runs/r1/out-1.txt").read_text() == sys.executable))
        tests.append(("gather refuses while job 3 is missing, and records nothing", cl("gather", "r1", "--analysis", "probabilistic").returncode == 1
                      and not (tmp / "runs/run-log.csv").exists()))
        (tmp / "engine/part.py").write_text((tmp / "engine/part.py").read_text() + "# changed\n")
        tests.append(("a job refuses files that differ from the saved version", cl("job", "r1", "--job", "3").returncode == 2
                      and not (tmp / "runs/r1/jobs/job-00003.json").exists()))
        sh("git", "checkout", "--", "engine/part.py")
        tests.append(("job 3 runs once the files are the saved version again", cl("job", "r1", "--job", "3").returncode == 0))
        tests.append(("a finished job is not run twice", "not run again" in cl("job", "r1", "--job", "3").stdout))
        p3 = tmp / "runs/r1/jobs/job-00003.json"
        good = p3.read_text()
        p3.write_text(good.replace('"version": "v1"', '"version": "v2"'))
        tests.append(("gather refuses a job record from another version", cl("gather", "r1", "--analysis", "probabilistic").returncode == 1))
        p3.write_text(good)

        def refused_with(name, text):
            f = p3.parent / name
            f.write_text(text)
            r_ = cl("gather", "r1", "--analysis", "probabilistic")
            f.write_text(good) if f == p3 else f.unlink()
            return r_.returncode == 1 and name in r_.stdout and not (tmp / "runs/run-log.csv").exists()
        tests.append(("gather refuses another run's record, a number outside 1 to N, and a second copy of a record",
                      refused_with("job-00003.json", good.replace('"run": "r1"', '"run": "zz"'))
                      and refused_with("job-00004.json", good.replace('"job": 3', '"job": 4'))
                      and refused_with("job-00003 2.json", good)))

        m1p = tmp / "cluster/r1/manifest.json"
        m1 = m1p.read_text()
        older = {k_: v for k_, v in json.loads(good).items() if k_ != "manifest"}
        p3.write_text(json.dumps(older))
        unbound = cl("gather", "r1", "--analysis", "probabilistic")
        m1p.write_text(json.dumps({k_: v for k_, v in json.loads(m1).items() if k_ != "records_bound"}))
        skipped = cl("job", "r1", "--job", "3")
        p3.write_text(good)
        m1p.write_text(m1.replace("part.py {job}", "part.py {job} again"))         # the same run name and commit, another command
        earlier = cl("gather", "r1", "--analysis", "probabilistic")
        rerun = cl("job", "r1", "--job", "3")
        rewritten = json.loads(p3.read_text()).get("manifest")
        m1p.write_text(m1)
        p3.write_text(good.replace('"run": "r1"', '"run": "zz"'))
        foreign = cl("job", "r1", "--job", "3")
        good = p3.read_text()
        tests.append(("a record of an earlier command or another run is neither skipped over nor gathered; one without the fingerprint "
                      "is taken only where the manifest does not ask for it",
                      unbound.returncode == 1 and "not run again" in skipped.stdout and earlier.returncode == 1
                      and "another command" in earlier.stdout and "not run again" not in rerun.stdout and rerun.returncode == 0
                      and rewritten not in (None, json.loads(good)["manifest"]) and "not run again" not in foreign.stdout
                      and json.loads(good)["run"] == "r1" and not (tmp / "runs/run-log.csv").exists()))
        r = cl("gather", "r1", "--analysis", "probabilistic", "--patients", "100000", "--draws", "3", "--simulations", "1")
        import csv
        rows = list(csv.DictReader((tmp / "runs/run-log.csv").open())) if (tmp / "runs/run-log.csv").exists() else []
        tests.append(("gather writes one run-log row with the jobs' version, the cluster and the number of jobs", r.returncode == 0 and len(rows) == 1
                      and rows[0]["version"] == "v1" and rows[0]["computer"].startswith("cluster:") and "3 jobs" in rows[0]["notes"]))
        if rows:
            recs = [json.loads(q.read_text()) for q in sorted((tmp / "runs/r1/jobs").glob("job-*.json"))]
            clock = (max(datetime.datetime.fromisoformat(d["ended"]) for d in recs)
                     - min(datetime.datetime.fromisoformat(d["started"]) for d in recs)).total_seconds()
            tests.append(("the run log's seconds is the time on the clock; the job seconds added up are in the notes",
                          abs(float(rows[0]["seconds"]) - clock) < 0.11 and "job seconds added up" in rows[0]["notes"]))
        cl("prepare", "r3", "--version", "v1", "--jobs", "1", "--command", "python engine/part.py 99 {job}", "--scheduler", "lsf")
        cl("node-check", "r3")
        cl("job", "r3", "--job", "1")
        tests.append(("a job whose command fails is recorded as failed, and gather refuses it",
                      json.loads((tmp / "runs/r3/jobs/job-00001.json").read_text())["exit_code"] == 3
                      and cl("gather", "r3", "--analysis", "probabilistic").returncode == 1))
        # a saved version whose requirements do not name playwright: no browser is installed
        (tmp / "requirements.txt").write_text("numpy==2.0.2\n")
        with (tmp / "versions.csv").open("a") as f:
            f.write("v2,2026-12-13T08:00,test,1 of 1 passed\n")
        sh("git", "commit", "-qam", "v2"); sh("git", "tag", "v2")
        ok4 = cl("prepare", "r4", "--version", "v2", "--jobs", "2", "--command", cmd, "--scheduler", "lsf").returncode == 0
        pk4 = "".join((tmp / "cluster/r4" / n).read_text() for n in ("jobs.sh", "check.sh")) if ok4 else ""
        tests.append(("without playwright in requirements.txt, no browser is installed and the package still rehearses",
                      ok4 and "PLAYWRIGHT" not in pk4 and "playwright install" not in pk4 and cl("rehearse", "r4").returncode == 0))
        # named checks in place of the whole full check on the cluster (prepare --checks): a project's own decision
        r_ = cl("prepare", "r5", "--version", "v2", "--jobs", "1", "--command", cmd, "--scheduler", "lsf", "--checks", "checks/fast/ok.py,checks/fast/none.py")
        tests.append(("named checks: a script the saved version does not hold is refused, and nothing is left", r_.returncode == 2 and not (tmp / "cluster/r5").exists()))
        ok5 = cl("prepare", "r5", "--version", "v2", "--jobs", "1", "--command", cmd, "--scheduler", "lsf", "--checks", "checks/fast/ok.py").returncode == 0
        m5 = json.loads((tmp / "cluster/r5/manifest.json").read_text()) if ok5 else {}
        tests.append(("named checks: the manifest holds them, and the package rehearses", ok5 and m5.get("checks") == ["checks/fast/ok.py"] and cl("rehearse", "r5").returncode == 0))
        said = "".join((tmp / "cluster/r5" / n).read_text() for n in ("check.sh", "README.md")) if ok5 else ""
        tests.append(("named checks: check.sh and the README say so, not that the full check runs",
                      said.count("named check") >= 2 and "full check there" not in said and "tools/cluster.py fresh r5" in said))
        (tmp / "checks/last-check.json").unlink(missing_ok=True)          # as on a cluster: the full check has never run on these files
        r_ = cl("job", "r5", "--job", "1")
        tests.append(("named checks: a job does not run before the check job has passed", r_.returncode == 2 and "node-check.json" in r_.stdout))
        nc5 = cl("node-check", "r5")
        d5 = json.loads((tmp / "runs/r5/node-check.json").read_text()) if (tmp / "runs/r5/node-check.json").exists() else {}
        tests.append(("named checks: the check job runs them and not the full check, and records each", nc5.returncode == 0 and d5.get("exit_code") == 0
                      and d5.get("checks") == ["checks/fast/ok.py"] and [x["passed"] for x in d5.get("results", [])] == [True]
                      and not (tmp / "checks/last-check.json").exists() and "1 of 1 named checks passed" in nc5.stdout))
        r_ = cl("job", "r5", "--job", "1")
        j5 = json.loads((tmp / "runs/r5/jobs/job-00001.json").read_text()) if (tmp / "runs/r5/jobs/job-00001.json").exists() else {}
        tests.append(("named checks: the job then runs, and its record says what gated it", r_.returncode == 0 and j5.get("exit_code") == 0
                      and j5.get("version") == "v2" and j5.get("gate") == "1 named checks"))
        g5 = cl("gather", "r5", "--analysis", "probabilistic")
        tests.append(("named checks: gather records the run and names the checks in its note", g5.returncode == 0
                      and "named checks, not the whole full check: checks/fast/ok.py" in (tmp / "runs/run-log.csv").read_text()))
        ok6 = cl("prepare", "r6", "--version", "v2", "--jobs", "1", "--command", cmd, "--scheduler", "lsf", "--checks", "checks/fast/ok.py,engine/part.py").returncode == 0
        nc6 = cl("node-check", "r6")            # engine/part.py run without a job number fails
        r_ = cl("job", "r6", "--job", "1")
        tests.append(("named checks: a named check that fails stops every job", ok6 and nc6.returncode == 1 and "FAIL  engine/part.py" in nc6.stdout
                      and "PASS  checks/fast/ok.py" in nc6.stdout and r_.returncode == 2 and not (tmp / "runs/r6/jobs/job-00001.json").exists()))
        ok8 = cl("prepare", "r8", "--version", "v2", "--jobs", "1", "--command", cmd, "--scheduler", "lsf", "--checks", "checks/fast/ok.py").returncode == 0
        (tmp / "checks/fast/ok.py").write_text("print('changed')\n")
        nc8 = cl("node-check", "r8")
        tests.append(("named checks: the check job does not run on files that are not as saved", ok8 and nc8.returncode == 2 and "is not as saved" in nc8.stdout))
        (tmp / "checks/fast/ok.py").write_text("print('ok')\n")
        nc8 = cl("node-check", "r8")
        (tmp / "checks/fast/ok.py").write_text("print('changed after the check')\n")
        r_ = cl("job", "r8", "--job", "1")
        (tmp / "checks/fast/ok.py").write_text("print('ok')\n")
        tests.append(("named checks: a file changed after the check job passed stops the job", nc8.returncode == 0 and r_.returncode == 2 and "is not as saved" in r_.stdout
                      and not (tmp / "runs/r8/jobs/job-00001.json").exists()))
        m8p = tmp / "cluster/r8/manifest.json"
        m8 = m8p.read_text()
        m8p.write_text(json.dumps(dict(json.loads(m8), checks=["checks/fast/ok.py", "engine/part.py"])))
        r_ = cl("job", "r8", "--job", "1")
        m8p.write_text(m8)
        r2 = cl("job", "r8", "--job", "1")
        tests.append(("named checks: a manifest whose list is not the one the check job ran stops the job; with the list as it was, the job runs",
                      r_.returncode == 2 and "is not of the checks" in r_.stdout and r2.returncode == 0))
        cl("node-check", "r6")
        tests.append(("the check job takes back an earlier pass when it runs again and fails", json.loads((tmp / "runs/r6/node-check.json").read_text())["exit_code"] == 1
                      and "out.unlink(missing_ok=True)" in (tmp / "tools/cluster.py").read_text()))
        ok7 = cl("prepare", "r7", "--version", "v1", "--jobs", "1", "--command", cmd, "--scheduler", "lsf", "--checks", "checks/fast/ok.py").returncode == 0
        pk7 = "".join((tmp / "cluster/r7" / n).read_text() for n in ("jobs.sh", "check.sh")) if ok7 else ""
        tests.append(("named checks: where requirements.txt names playwright and no dashboard check is named, no browser is installed and the package rehearses",
                      ok7 and "playwright install" not in pk7 and cl("rehearse", "r7").returncode == 0))
        self_test_split_from_fresh(tmp, env, sh, cl, tests)
        for name, passed in tests:
            print(("ok       " if passed else "PROBLEM  ") + name)
        bad = sum(not p for _, p in tests)
        print(f"{len(tests) - bad} of {len(tests)} cases pass.")
        return 0 if bad == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    if "--self-test" in sys.argv[1:]:
        return self_test()
    import kit_common as k
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("prepare"); p.add_argument("run"); p.add_argument("--version", required=True); p.add_argument("--jobs", type=int, required=True)
    p.add_argument("--command", required=True); p.add_argument("--scheduler", choices=sorted(SCRIPTS), required=True)
    p.add_argument("--cores", type=int, default=8); p.add_argument("--memory-gb", type=float, default=8); p.add_argument("--hours", type=float, default=4)
    p.add_argument("--queue", default=""); p.add_argument("--account", default="")
    p.add_argument("--module", action="append", default=[], help="a module every script loads first (the cluster's Python), repeatable")
    p.add_argument("--before", action="append", default=[], help="a line every script runs before it loads a module, repeatable: where the cluster "
                   "needs its module system switched on or cleared first (for example \"source /etc/profile.d/modules.sh\" and \"module purge\")")
    p.add_argument("--checks", default="", help="check scripts, by path and separated by commas, that gate the jobs on the cluster in place of the whole "
                   "full check (the checks the analysis rests on: playbooks/6-analyse.md, 'Which checks gate a cluster run'; record the list in decisions.md); "
                   "without it the whole full check gates them")
    p.add_argument("--check-hours", type=float, default=2, help="the time limit of the job that runs the full check on the cluster (2 hours unless given)")
    p.add_argument("--array-limit", type=int, default=None, help="the most jobs the scheduler takes in one array (4000 for LSF unless given, no limit "
                   "for Slurm unless given: its MaxArraySize less one; 0 for no limit); a longer run is split into several arrays")
    p.add_argument("--with", dest="with_paths", action="append", default=[], metavar="PATH", help="a file or folder the jobs or checks read that the "
                   "saved version does not hold, inside the project or under the home folder, repeatable")
    p.add_argument("--from", dest="from_run", default="", metavar="PREVIOUS_RUN", help="send only what changed since this run, whose folder is still "
                   "on the cluster beside the new one")
    p.add_argument("--repo", default="", help="the project's git data where it is on the cluster already (a path or address); without it "
                   "(and without --from) the package carries the version's history as project.bundle")
    p.add_argument("--cluster-folder", default="", help=argparse.SUPPRESS)   # no longer used: the package finds its folder
    j = sp.add_parser("job"); j.add_argument("run"); j.add_argument("--job", type=int, required=True)
    n = sp.add_parser("node-check"); n.add_argument("run")
    r = sp.add_parser("rehearse"); r.add_argument("run")
    f = sp.add_parser("fresh"); f.add_argument("run")
    g = sp.add_parser("gather"); g.add_argument("run"); g.add_argument("--analysis", choices=k.ANALYSES, required=True)
    g.add_argument("--patients", default=""); g.add_argument("--draws", default=""); g.add_argument("--simulations", default=1)
    g.add_argument("--purpose", default=""); g.add_argument("--notes", default="")
    a = ap.parse_args()
    return {"prepare": prepare, "rehearse": rehearse, "fresh": fresh, "job": job, "node-check": node_check, "gather": gather}[a.cmd](a, k.ROOT)


if __name__ == "__main__":
    sys.exit(main())
