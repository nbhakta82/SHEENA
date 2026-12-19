#!/usr/bin/env python3
"""Run part of an analysis on a cluster, from a saved and checked version, and bring its record back.

    python tools/cluster.py prepare RUN --version vN --jobs N --command "python engine/run.py ... --job {job}"
                            --scheduler lsf|slurm [--cores 8] [--memory-gb 8] [--hours 4] [--queue NAME] [--account NAME]
                            [--module NAME ...]
    python tools/cluster.py rehearse RUN           (on the lead's computer, before the package is copied to the cluster)
    python tools/cluster.py node-check RUN         (started by the check job on a compute node; not by hand)
    python tools/cluster.py job RUN --job I        (started by each cluster job; not by hand)
    python tools/cluster.py gather RUN --analysis probabilistic [--patients N] [--draws N] [--simulations N] [--purpose TEXT]
    python tools/cluster.py --self-test

prepare (on the lead's computer) writes cluster/RUN/: manifest.json (the run, the saved version and its commit, the
command, the number of jobs), setup.sh (run once on a login node: test that the folder can be written, then check out
exactly that version), check.sh (one job on a compute node: build the environment there from requirements.txt and run
the full check there), jobs.sh (one array job for the scheduler) and README.md (the steps, each saying which Terminal
window it goes in). The whole folder is copied to the cluster, into the project's folder there; no file names that
folder, so the same package works wherever it is put, and a change of folder needs no new package. Everything the run
makes on the cluster stays inside the copied folder: logs/, its own checkout of the project (project/, a fresh one for
each run, so a check that writes to the project's files cannot get in the way of the next run) and its environment
(env/). Submit the scripts from inside that folder.
The command must contain {job}, the job's number from 1 to N; each job must write its own output files.
The login node and the compute nodes of a cluster can run different systems (in one project a newer system on the
login node, whose python3 was a different, older Python on the compute nodes): an environment built on the login node
may not start on a compute node. So the environment is built, and the full check run, by a job on a compute node, with
the cluster's Python module loaded (--module, given to every script; ask the lead or the cluster's support which).
When the project's requirements.txt names playwright (the full check's dashboard checks need a browser, and compute
nodes have none), check.sh also installs playwright's own Chromium into the run's folder (browsers/), and check.sh and
jobs.sh both set PLAYWRIGHT_BROWSERS_PATH to that folder.

rehearse (on the lead's computer, after prepare and after any change to the package) reads cluster/RUN/ and refuses,
saying what is wrong, unless setup.sh, check.sh and jobs.sh give each job everything listed under "What a job
requires" below: the same environment, the same modules, the same PLAYWRIGHT_BROWSERS_PATH, and every file. It runs
nothing on the cluster. prepare rehearses its own package; a project whose own script writes the package, or changes
it, runs rehearse before copying it.

node-check (in check.sh) runs tools/check.py --full on the compute node and writes runs/RUN/node-check.json: the exit
code, the commit, the version, the node's system and Python, and the environment it ran in. A check that passes on the
lead's computer can still fail here: a stored reference made on one computer may hold only what that computer needed
(playbooks/5-verify.md).

job (on the cluster) refuses to start unless the files checked out are the manifest's commit, unchanged, and the check
job passed on a compute node with that commit, in the same environment (runs/RUN/node-check.json); a refusal names the
missing file and the command that makes it. It runs the command (a command starting with "python" runs the
environment's Python), then writes runs/RUN/jobs/job-NNNNN.json: the time, the exit code, the commit, the
version, the computer, the cores and the most memory held. A job that finished already is not run again.

What a job requires (check a project's own package script against this list; rehearse does)
RUNDIR is the run's folder on the cluster: the folder cluster/RUN/ was copied to, and the scripts are submitted from.
  RUNDIR/project/                              a checkout of the manifest's commit, unchanged (setup.sh)
  RUNDIR/project/cluster/RUN/manifest.json     a copy of the package's manifest.json (setup.sh)
  RUNDIR/env/                                  the environment, built on a compute node from project/requirements.txt
                                               by check.sh: python3 -m venv "$RUNDIR/env", then
                                               "$RUNDIR/env/bin/pip" install -r requirements.txt
  RUNDIR/browsers/                             only if requirements.txt names playwright: check.sh and jobs.sh both
                                               export PLAYWRIGHT_BROWSERS_PATH="$RUNDIR/browsers", and check.sh runs
                                               "$RUNDIR/env/bin/python" -m playwright install chromium before the check
  RUNDIR/project/runs/RUN/node-check.json      written by check.sh, from RUNDIR/project:
                                               "$RUNDIR/env/bin/python" tools/cluster.py node-check RUN
                                               (exit code 0, the manifest's commit, the environment RUNDIR/env)
  jobs.sh                                      from RUNDIR/project: "$RUNDIR/env/bin/python" tools/cluster.py job RUN
                                               --job I; the same "module load" lines as check.sh; with LSF it waits
                                               for the check job: #BSUB -w "done(RUN-check)", check.sh being
                                               #BSUB -J RUN-check
  the command (manifest.json)                  starts with "python" (the environment's) or ../env/bin/python; every
                                               .py file it names is in the saved version

gather (on the lead's computer, after runs/RUN/ has been copied back) refuses unless every job from 1 to N is there,
finished with exit code 0, and ran the manifest's commit; then it writes one row to runs/run-log.csv with the version the
jobs ran (kit_common.record_run): in `seconds` the time on the clock from the first start to the last end (as for every
other run, so the time report reads it as it reads the others), and in the notes the job seconds added up, the number of
jobs and the cores per job. The cluster copy's own activity log is not brought back; the project's log records
the run.

See playbooks/6-analyse.md, "Running on a cluster". Uses only the Python standard library and git.
"""
import argparse
import collections
import datetime
import json
import os
import platform
import posixpath
import re
import shlex
import shutil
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


SCRIPTS = {
    "lsf": """#!/bin/bash
#BSUB -J {run}[1-{jobs}]
#BSUB -n {cores}
#BSUB -R "span[hosts=1] rusage[mem={memory_mb}]"
#BSUB -W {hhmm}
#BSUB -o logs/{run}_%J_%I.out
#BSUB -e logs/{run}_%J_%I.err
#BSUB -w "done({run}-check)"
{queue_line}{account_line}{module_lines}export NUMBA_NUM_THREADS={cores} OMP_NUM_THREADS={cores}
# Submitted from inside this run's folder on the cluster ("bsub < jobs.sh" there); the folder is found, not written in.
RUNDIR="${{LS_SUBCWD:-$PWD}}"
{pw_export}test -x "$RUNDIR/env/bin/python" || {{ echo "Not run: $RUNDIR/env/bin/python is missing. The check job builds it: in $RUNDIR, type {check_submit} and let it pass, then submit jobs.sh again."; exit 2; }}
cd "$RUNDIR/project"
"$RUNDIR/env/bin/python" tools/cluster.py job {run} --job "$LSB_JOBINDEX"
""",
    "slurm": """#!/bin/bash
#SBATCH --job-name={run}
#SBATCH --array=1-{jobs}
#SBATCH --cpus-per-task={cores}
#SBATCH --mem={memory_gb}G
#SBATCH --time={hhmm}:00
#SBATCH --output=logs/{run}_%A_%a.out
{queue_line}{account_line}{module_lines}export NUMBA_NUM_THREADS={cores} OMP_NUM_THREADS={cores}
# Submitted from inside this run's folder on the cluster ("sbatch jobs.sh" there); the folder is found, not written in.
RUNDIR="${{SLURM_SUBMIT_DIR:-$PWD}}"
{pw_export}test -x "$RUNDIR/env/bin/python" || {{ echo "Not run: $RUNDIR/env/bin/python is missing. The check job builds it: in $RUNDIR, type {check_submit} and let it pass, then submit jobs.sh again."; exit 2; }}
cd "$RUNDIR/project"
"$RUNDIR/env/bin/python" tools/cluster.py job {run} --job "$SLURM_ARRAY_TASK_ID"
""",
}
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
# A fresh checkout for this run only: the check job writes to the project's files (its activity log), so a checkout
# shared between runs would not change version cleanly.
if [ ! -d project ]; then git clone -q "$REPO" project; fi
cd project
git fetch -q --tags
git checkout -q --detach {version}
test "$(git rev-parse HEAD)" = "{commit}" || {{ echo "The checkout is not the prepared commit {commit}"; exit 1; }}
mkdir -p "cluster/{run}"
cp "$RUNDIR/manifest.json" "cluster/{run}/manifest.json"
echo "Ready. In this window, from $RUNDIR: submit check.sh ({check_submit}); when it has passed, jobs.sh ({submit})."
"""
CHECK = {
    "lsf": """#!/bin/bash
# One job on a compute node: builds the environment there and runs the full check there. jobs.sh waits for it.
#BSUB -J {run}-check
#BSUB -n {cores}
#BSUB -R "span[hosts=1] rusage[mem={memory_mb}]"
#BSUB -W {check_hhmm}
#BSUB -o logs/{run}-check_%J.out
#BSUB -e logs/{run}-check_%J.err
{queue_line}{account_line}{module_lines}set -euo pipefail
RUNDIR="${{LS_SUBCWD:-$PWD}}"
cd "$RUNDIR/project"
{pw_export}python3 -m venv "$RUNDIR/env"
"$RUNDIR/env/bin/pip" install -q -r requirements.txt
{pw_install}"$RUNDIR/env/bin/python" tools/cluster.py node-check {run}
""",
    "slurm": """#!/bin/bash
# One job on a compute node: builds the environment there and runs the full check there. Submit jobs.sh after it passes.
#SBATCH --job-name={run}-check
#SBATCH --cpus-per-task={cores}
#SBATCH --mem={memory_gb}G
#SBATCH --time={check_hhmm}:00
#SBATCH --output=logs/{run}-check_%j.out
{queue_line}{account_line}{module_lines}set -euo pipefail
RUNDIR="${{SLURM_SUBMIT_DIR:-$PWD}}"
cd "$RUNDIR/project"
{pw_export}python3 -m venv "$RUNDIR/env"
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

1. **Mac window**, in the project folder: check that the package gives each job what it needs, then copy this folder
   to the cluster.
   `python tools/cluster.py rehearse {run}`
   `scp -r cluster/{run} USER@HOST:CLUSTER_FOLDER/`
   The project's git data must also be on the cluster, so that `git clone "{repo}"` works there.
2. **Cluster window**: `cd CLUSTER_FOLDER/{run} && bash setup.sh` (add the git data's path at the end if it is not
   `{repo}`). It tests that the folder can be written, then makes this run's own checkout of {version}. If it cannot
   write, copy the folder somewhere that can be written (step 1 again); nothing needs to be prepared again.
3. **Cluster window**, in the same folder: `{check_submit}`. One job on a compute node builds the environment there
   (`env/`{browsers_note}) and runs the full check there. Watch it with `{watch}`. Do not go on if it fails: read
   `logs/{run}-check_*.out`.
4. **Cluster window**, in the same folder: `{submit}`. Each job refuses to run unless the check job passed.
5. **Mac window**, in the project folder, when every job has ended: bring `runs/{run}/` back as one archive (thousands of
   small files time out with `scp -r`; one archive took about a minute in one project):
   `ssh USER@HOST "cd CLUSTER_FOLDER/{run}/project && tar -czf - runs/{run}" | tar -xzf -`
   Large per-patient files may stay on the cluster (add `--exclude` to the first `tar`); name them in the run's notes.
6. **Mac window**, same folder: prove the copy is complete. Both lists are sorted the same way (`LC_ALL=C`): macOS and
   Linux otherwise sort file names differently. No output means every file arrived unchanged.
   `diff <(ssh USER@HOST "cd CLUSTER_FOLDER/{run}/project && find runs/{run} -type f -exec sha256sum {{}} + | LC_ALL=C sort -k2") <(find runs/{run} -type f -exec shasum -a 256 {{}} + | LC_ALL=C sort -k2)`
7. **Mac window**: `python tools/cluster.py gather {run} --analysis ...`. It refuses if a job is missing, failed or ran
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
    views = {}
    for name in ("setup.sh", "check.sh", "jobs.sh"):
        if (pkg / name).exists():
            views[name] = script_view((pkg / name).read_text())
        else:
            p.append(f"cluster/{run}/{name} is missing")
    if p:
        return p
    st, ck, jb = views["setup.sh"], views["check.sh"], views["jobs.sh"]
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
    jcalls = [c for c in jb["calls"] if c["what"] == "cluster.py job"]
    if not jcalls:
        p.append(f"jobs.sh does not run \"$RUNDIR/env/bin/python\" tools/cluster.py job {run} --job I from RUNDIR/project")
    for c in jcalls:
        if c["env"] != env:
            p.append(f"jobs.sh runs the jobs with the Python of {_show(c['env'])}, but check.sh builds and checks RUNDIR/env; "
                     "use \"$RUNDIR/env/bin/python\"")
        if c["script"] != tool:
            p.append(f"jobs.sh runs {_show(c['script'])}, not RUNDIR/project/tools/cluster.py")
        if c["args"][2:3] != [run] or "--job" not in c["args"]:
            p.append(f"jobs.sh does not run the job for {run} with --job (tools/cluster.py job {run} --job I)")
    if sorted(ck["modules"]) != sorted(jb["modules"]):
        p.append(f"check.sh loads the modules {', '.join(ck['modules']) or 'none'}, jobs.sh {', '.join(jb['modules']) or 'none'}; "
                 "an environment built with one Python does not start with another, so both load the same")
    req = git(root, "show", f"{m['commit']}:requirements.txt")
    if req.returncode == 0 and needs_playwright(req.stdout):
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
            for name, calls in (("check.sh's node-check", nchk), ("jobs.sh", jcalls)):
                for c in calls:
                    if c["vars"].get("PLAYWRIGHT_BROWSERS_PATH") != browsers:
                        p.append(f"{name} sets PLAYWRIGHT_BROWSERS_PATH to {_show(c['vars'].get('PLAYWRIGHT_BROWSERS_PATH')) if c['vars'].get('PLAYWRIGHT_BROWSERS_PATH') else 'nothing'}, "
                                 f"but Chromium is installed in {_show(browsers)}; export PLAYWRIGHT_BROWSERS_PATH=\"{_show(browsers).replace('RUNDIR', '$RUNDIR', 1)}\"")
    if m["scheduler"] == "lsf":
        name = next((shlex.split(d)[2] for d in ck["directives"] if d.startswith("#BSUB -J") and len(shlex.split(d)) > 2), None)
        waits = [x for d in jb["directives"] if d.startswith("#BSUB -w") for x in re.findall(r"done\(([^)]+)\)", d)]
        if not name or name not in waits:
            p.append(f"jobs.sh does not wait for the check job: check.sh needs #BSUB -J {run}-check and jobs.sh "
                     f"#BSUB -w \"done({run}-check)\", or the jobs start before node-check.json exists")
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
    print(f"Rehearsed cluster/{a.run}/ ({m['version']}, {m['jobs']} jobs): setup.sh puts the manifest and {m['version']} in place, "
          "check.sh builds RUNDIR/env and writes node-check.json, and jobs.sh uses the same environment"
          + (" and the same Chromium" if m.get("playwright") else "") + ". Ready to copy to the cluster.")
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
    out.mkdir(parents=True)
    hhmm = f"{int(a.hours):02d}:{int(round((a.hours % 1) * 60)):02d}"
    req = git(root, "show", f"{commit}:requirements.txt")
    pw = req.returncode == 0 and needs_playwright(req.stdout)
    m = {"run": a.run, "version": a.version, "commit": commit, "jobs": a.jobs, "command": a.command, "scheduler": a.scheduler,
         "cores": a.cores, "memory_gb": a.memory_gb, "hours": a.hours, "queue": a.queue, "account": a.account, "modules": a.module,
         "playwright": pw, "prepared": stamp_now(), "prepared_on": k.computer()}
    (out / "manifest.json").write_text(json.dumps(m, indent=1))
    fill = dict(m, memory_mb=int(a.memory_gb * 1024), hhmm=hhmm, repo=a.repo, watch="bjobs" if a.scheduler == "lsf" else "squeue --me",
                queue_line=(f"#BSUB -q {a.queue}\n" if a.scheduler == "lsf" else f"#SBATCH --partition={a.queue}\n") if a.queue else "",
                account_line=(f"#BSUB -P {a.account}\n" if a.scheduler == "lsf" else f"#SBATCH --account={a.account}\n") if a.account else "",
                submit="bsub < jobs.sh" if a.scheduler == "lsf" else "sbatch jobs.sh",
                check_submit="bsub < check.sh" if a.scheduler == "lsf" else "sbatch check.sh",
                check_hhmm=f"{int(a.check_hours):02d}:{int(round((a.check_hours % 1) * 60)):02d}",
                module_lines="".join(f"{x}\n" for x in a.before) + "".join(f"module load {x}\n" for x in a.module),
                pw_export=PW_EXPORT if pw else "", pw_install=PW_INSTALL if pw else "",
                browsers_note=", and playwright's own Chromium in `browsers/`" if pw else "")
    (out / "jobs.sh").write_text(SCRIPTS[a.scheduler].format(**fill))
    (out / "setup.sh").write_text(SETUP.format(**fill))
    (out / "check.sh").write_text(CHECK[a.scheduler].format(**fill))
    (out / "README.md").write_text(README.format(**fill))
    problems = rehearse_problems(root, a.run)
    if problems:
        print(f"Prepared cluster/{a.run}/, but its jobs would not run:\n" + "\n".join(f"  - {x}" for x in problems)
              + f"\nCorrect this (often the command), remove cluster/{a.run}/ and prepare again."); return 2
    k.log_by_tool("note", f"cluster run {a.run} prepared: {a.jobs} jobs from {a.version} ({commit[:12]}), {a.scheduler}")
    print(f"Prepared and rehearsed cluster/{a.run}/ from {a.version} ({commit[:12]}): {a.jobs} jobs"
          + (", with playwright's own Chromium for the full check" if pw else "") + f". Next: cluster/{a.run}/README.md "
          "(copy the whole folder to the cluster; it works in any folder there)")
    return 0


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
    if rec.exists() and json.loads(rec.read_text()).get("exit_code") == 0:
        print(f"Job {a.job} finished already; not run again."); return 0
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
    if version != m["version"]:
        print(f"Not run: the full check has not passed on these files ({version}; the record is {root / 'checks' / 'last-check.json'}). "
              f"The check job runs it: {resubmit}."); return 2
    nc = root / "runs" / a.run / "node-check.json"
    ncd = json.loads(nc.read_text()) if nc.exists() else {}
    here_env = str(Path(sys.prefix).resolve())
    if not nc.exists():
        print(f"Not run: {nc} is missing. The check job (check.sh) writes it, by running in {root}: "
              f"\"{rundir / 'env' / 'bin' / 'python'}\" tools/cluster.py node-check {a.run}. Make it: {resubmit}."); return 2
    if ncd.get("exit_code") != 0 or ncd.get("commit") != m["commit"]:
        print(f"Not run: {nc} says the check job did not pass with {m['commit'][:12]} (exit {ncd.get('exit_code')}, commit "
              f"{str(ncd.get('commit'))[:12]}). Read logs/{a.run}-check_*.out in {rundir}, correct the cause, then {resubmit}."); return 2
    if ncd.get("environment") and ncd["environment"] != here_env:
        print(f"Not run: this job runs in the environment {here_env}, but the check job passed in {ncd['environment']} ({nc}). "
              f"Jobs and check must use the same one, {rundir / 'env'}: run the job with {rundir / 'env' / 'bin' / 'python'} "
              f"(jobs.sh), or {resubmit}."); return 2
    cmd = shlex.split(m["command"].replace("{job}", str(a.job)))
    if cmd and cmd[0] in ("python", "python3"):
        cmd[0] = sys.executable     # the environment's Python: on the cluster a bare python is the module's, without the packages
    started, t0 = stamp_now(), time.time()
    code = subprocess.call(cmd, cwd=root)
    seconds = round(time.time() - t0, 1)
    peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    rec.parent.mkdir(parents=True, exist_ok=True)
    data = {"run": a.run, "job": a.job, "exit_code": code, "seconds": seconds, "started": started, "ended": stamp_now(),
            "commit": head, "version": version, "computer": k.computer(), "host": socket.gethostname().split(".")[0],
            "system": platform.platform(),
            "cores": int(os.environ.get("NUMBA_NUM_THREADS") or os.cpu_count() or 0),
            "peak_memory_gb": round(peak / (2**30 if sys.platform == "darwin" else 2**20), 2)}
    tmp = rec.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1))
    tmp.replace(rec)
    print(f"Job {a.job}: exit {code}, {seconds} s")
    return code


def node_check(a, root):
    import kit_common as k
    mpath = root / "cluster" / a.run / "manifest.json"
    if not mpath.exists():
        print(f"Not checked: {mpath} is missing. It is a copy of the package's manifest.json, which setup.sh puts there: "
              f"cd \"{root.parent}\" && bash setup.sh"); return 2
    m = json.loads(mpath.read_text())
    head = git(root, "rev-parse", "HEAD").stdout.strip()
    code = subprocess.call([sys.executable, "tools/check.py", "--full"], cwd=root) if head == m["commit"] else 2
    if head != m["commit"]:
        print(f"Not checked: the files here are {head[:12] or 'unknown'}, not the prepared {m['commit'][:12]}.")
    out = root / "runs" / a.run / "node-check.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"run": a.run, "exit_code": code, "commit": head, "version": k.current_version(), "checked": stamp_now(),
                               "host": socket.gethostname().split(".")[0], "system": platform.platform(),
                               "python": platform.python_version(), "environment": str(Path(sys.prefix).resolve()),
                               "playwright_browsers": os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "")}, indent=1))
    print(f"Check on {socket.gethostname().split('.')[0]} ({platform.platform()}, Python {platform.python_version()}): "
          + ("passed." if code == 0 else f"FAILED (exit {code}). The jobs will not run."))
    return code


def gather(a, root):
    import kit_common as k
    mpath = root / "cluster" / a.run / "manifest.json"
    if not mpath.exists():
        print(f"Not recorded: no cluster/{a.run}/manifest.json (tools/cluster.py prepare)."); return 2
    m = json.loads(mpath.read_text())
    recs = {}
    for p in sorted((root / "runs" / a.run / "jobs").glob("job-*.json")):
        d = json.loads(p.read_text())
        recs[d["job"]] = d
    missing = [i for i in range(1, m["jobs"] + 1) if i not in recs]
    failed = sorted(i for i, d in recs.items() if d.get("exit_code") != 0)
    other = sorted(i for i, d in recs.items() if d.get("commit") != m["commit"] or d.get("version") != m["version"])
    problems = []
    if missing:
        problems.append(f"{len(missing)} of {m['jobs']} jobs have no record (first: {missing[:10]})")
    if failed:
        problems.append(f"{len(failed)} jobs did not finish with exit code 0 (first: {failed[:10]})")
    if other:
        problems.append(f"{len(other)} jobs ran other files than {m['version']} ({m['commit'][:12]}) (first: {other[:10]})")
    if problems:
        print("Not recorded: " + "; ".join(problems) + ". Submit those jobs again, copy their records back, and gather again.")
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
            f"prepared {m['prepared'][:16]}")
    k.record_run(a.run, a.analysis, clock, patients=a.patients, draws=a.draws, simulations=a.simulations, cores=cores, jobs=m["jobs"], job_seconds=secs,
                 purpose=a.purpose or f"{a.analysis} on a cluster", settings=f"command: {m['command']}", output_folder=f"runs/{a.run}",
                 notes=(a.notes + "; " if a.notes else "") + note, computer_name=f"cluster: {comp}", version=m["version"])
    print(f"Recorded {a.run}: {m['jobs']} jobs from {m['version']}, {clock:,.0f} s on the clock ({secs:,.0f} job seconds added up, in the notes).")
    return 0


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
    p.add_argument("--check-hours", type=float, default=2, help="the time limit of the job that runs the full check on the cluster (2 hours unless given)")
    p.add_argument("--repo", default="PATH_OR_URL_OF_THE_PROJECT_GIT_DATA_ON_THE_CLUSTER")
    p.add_argument("--cluster-folder", default="", help=argparse.SUPPRESS)   # no longer used: the package finds its folder
    j = sp.add_parser("job"); j.add_argument("run"); j.add_argument("--job", type=int, required=True)
    n = sp.add_parser("node-check"); n.add_argument("run")
    r = sp.add_parser("rehearse"); r.add_argument("run")
    g = sp.add_parser("gather"); g.add_argument("run"); g.add_argument("--analysis", choices=k.ANALYSES, required=True)
    g.add_argument("--patients", default=""); g.add_argument("--draws", default=""); g.add_argument("--simulations", default=1)
    g.add_argument("--purpose", default=""); g.add_argument("--notes", default="")
    a = ap.parse_args()
    return {"prepare": prepare, "rehearse": rehearse, "job": job, "node-check": node_check, "gather": gather}[a.cmd](a, k.ROOT)


if __name__ == "__main__":
    sys.exit(main())
