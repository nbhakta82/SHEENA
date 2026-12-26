#!/usr/bin/env python3
"""Run a command and keep the computer awake until it finishes.

    python tools/awake.py COMMAND [ARGS...]
    python tools/awake.py --estimate-hours H [--decided "who, when: what was chosen"] COMMAND [ARGS...]
    python tools/awake.py --wait-for-others HOURS COMMAND [ARGS...]      start when no other SHEENA run is in progress
    python tools/awake.py --others                                        what else is running on this computer, and its load
    python tools/awake.py --self-test

With --estimate-hours above kit_common.LONG_RUN_HOURS (4; the lead's range is 4 to 6 hours of this computer), the run
is refused unless --decided records the lead's choice (run it here, and when; or why not the cluster). The estimate
and the decision go into the activity log with the run (playbooks/6-analyse.md, "Long runs").

macOS uses caffeinate, Linux uses systemd-inhibit, Windows asks the system not to sleep.
If none is available the command still runs. Calls inside a call do not stack.
The command, how long it took, the most memory it held and how it ended are entered in the project's activity log
(tools/log.py); tools/time_report.py reads them. A script named in the command that changed while it ran is named at
the end: on a Mac, parts started later may have used the new file.
While the command runs, a marker in ~/.sheena/running/ tells the sessions of other projects on this computer that a
long run is in progress (tools/check.py --full writes one too). Before starting, awake.py says what else is running
and whether the computer is busy: two long runs at once slow each other, and a time measured then is not the engine's.
With --wait-for-others the command starts when the other runs have ended, or after HOURS at the latest.
A laptop with the lid closed, or on battery, may still sleep: keep it open and plugged in for long runs.
Uses only the Python standard library.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import time

FLAG = "MODELKIT_AWAKE"


def keep_awake(cmd):
    if os.environ.get(FLAG):
        return subprocess.call(cmd)
    env = dict(os.environ)
    env[FLAG] = "1"
    if sys.platform == "darwin" and shutil.which("caffeinate"):
        print("Keeping this computer awake while this runs (caffeinate).", flush=True)
        return subprocess.call(["caffeinate", "-i", "-m", "-s", "--"] + cmd, env=env)
    if sys.platform.startswith("linux") and shutil.which("systemd-inhibit"):
        print("Keeping this computer awake while this runs (systemd-inhibit).", flush=True)
        return subprocess.call(["systemd-inhibit", "--what=idle:sleep", "--who=SHEENA", "--why=long run",
                                "--mode=block"] + cmd, env=env)
    if os.name == "nt":
        import ctypes
        keep, system = 0x80000000, 0x00000001
        print("Keeping this computer awake while this runs.", flush=True)
        ctypes.windll.kernel32.SetThreadExecutionState(keep | system)
        try:
            return subprocess.call(cmd, env=env)
        finally:
            ctypes.windll.kernel32.SetThreadExecutionState(keep)
    print("No keep-awake tool was found; running the command without it.", flush=True)
    return subprocess.call(cmd, env=env)


def peak_memory_gb():
    """The most memory the command and what it started held at one time, where the system reports it (not on Windows)."""
    try:
        import resource
        peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        return round(peak / (2**30 if sys.platform == "darwin" else 2**20), 2)      # bytes on macOS, kilobytes on Linux
    except (ImportError, OSError, ValueError):
        return None


def split_options(argv):
    """The awake.py options come before the command: --estimate-hours H, --decided TEXT, --wait-for-others HOURS."""
    opts, i = {}, 0
    while i < len(argv) and argv[i] in ("--estimate-hours", "--decided", "--wait-for-others"):
        if i + 1 >= len(argv):
            raise ValueError(f"{argv[i]} needs a value")
        opts[argv[i][2:]] = argv[i + 1]
        i += 2
    return opts, argv[i:]


def long_run_refusal(opts):
    """The message refusing a long run that has no recorded decision, or None if the run may start."""
    try:
        from kit_common import LONG_RUN_HOURS, LONG_RUN_HOURS_UPPER
    except ImportError:
        LONG_RUN_HOURS, LONG_RUN_HOURS_UPPER = 4, 6
    if "estimate-hours" not in opts:
        return None
    try:
        hours = float(opts["estimate-hours"])
    except ValueError:
        return f"--estimate-hours must be a number of hours, not {opts['estimate-hours']!r}"
    if hours <= LONG_RUN_HOURS or opts.get("decided", "").strip():
        return None
    return (f"Not started: the estimate is {hours:g} hours on this computer, above {LONG_RUN_HOURS} hours (the lead's range is "
            f"{LONG_RUN_HOURS} to {LONG_RUN_HOURS_UPPER}). Put the choice to the lead first (playbooks/6-analyse.md, \"Long runs\"): "
            "run it here (when, kept awake and plugged in), run it on a computing cluster if the lead has one (tools/cluster.py; see \"Computing\" in decision-problem.md), or make it smaller "
            "(fewer patients per draw if the convergence check allows). Then run again with --decided \"who, when: what\".")


def script_prints(cmd):
    """{script named in the command: its SHA-256}: a script edited during its run can change the parts started later."""
    out = {}
    for a in cmd:
        if a.lower().endswith((".py", ".sh", ".r")) and os.path.isfile(a):
            with open(a, "rb") as f:
                out[a] = hashlib.sha256(f.read()).hexdigest()
    return out


def self_test():
    import tempfile
    tests = []
    for argv, refused in ((["--estimate-hours", "30", "true"], True), (["--estimate-hours", "30", "--decided", "lead, 12 Dec: run here overnight", "true"], False),
                          (["--estimate-hours", "3", "true"], False), (["true"], False), (["--estimate-hours", "many", "true"], True)):
        opts, cmd = split_options(argv)
        tests.append((f"{' '.join(argv)}: {'refused' if refused else 'allowed'}", (long_run_refusal(opts) is not None) == refused and cmd == ["true"]))
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--estimate-hours", "9", sys.executable, "-c", "open('ran', 'w')"],
                           cwd=d, capture_output=True, text=True)
        tests.append(("a refused run does not run its command and exits 3", r.returncode == 3 and not os.path.exists(os.path.join(d, "ran"))))
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--help"], cwd=d, capture_output=True, text=True,
                           env=dict(os.environ, MODELKIT_AWAKE="1"))
        tests.append(("--help prints the usage and runs nothing", r.returncode == 0 and "keep the computer awake" in r.stdout))
        marks = os.path.join(d, "home", ".sheena", "running")
        env = dict(os.environ, HOME=os.path.join(d, "home"), USERPROFILE=os.path.join(d, "home"))
        os.makedirs(os.path.join(d, "home"))
        seen = ("import os, sys; m = os.path.join(os.path.expanduser('~'), '.sheena', 'running'); "
                "open('marks', 'w').write(str(len(os.listdir(m)) if os.path.isdir(m) else 0))")
        r = subprocess.run([sys.executable, os.path.abspath(__file__), sys.executable, "-c", seen], cwd=d, capture_output=True, text=True, env=env)
        tests.append(("while the command runs a marker says so, and it is gone when the command ends",
                      r.returncode == 0 and open(os.path.join(d, "marks")).read() == "1" and os.listdir(marks) == []))
        other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(4)"])
        import threading                               # collect it as soon as it ends: a finished child not yet collected still answers as running,
        threading.Thread(target=other.wait, daemon=True).start()      # and the wait below then ran to its full limit (36 s) instead of about 5
        os.makedirs(marks, exist_ok=True)
        with open(os.path.join(marks, f"{other.pid}.json"), "w") as f:
            f.write('{"pid": %d, "project": "/x/Other", "model": "Other model", "what": "the full check", "started": "2026-01-01T10:05:00"}' % other.pid)
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--others"], cwd=d, capture_output=True, text=True, env=env)
        tests.append(("--others names a run in progress in another project", "the full check in Other model" in r.stdout))
        t0 = time.time()
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--wait-for-others", "0.01", sys.executable, "-c", "pass"], cwd=d, capture_output=True, text=True, env=env)
        other.wait()
        took = time.time() - t0
        tests.append(("--wait-for-others waits for it (or for the time given) before starting, and starts once it has ended",
                      r.returncode == 0 and "Waiting for: the full check in Other model" in r.stdout and 2 < took < 20))
        with open(os.path.join(d, "edits.py"), "w") as f:
            f.write("open(__file__, 'a').write('# edited while running\\n')\n")
        r = subprocess.run([sys.executable, os.path.abspath(__file__), sys.executable, "edits.py"], cwd=d, capture_output=True, text=True)
        tests.append(("a script changed while it ran is named at the end", "edits.py changed while this ran" in r.stdout))
    for name, ok in tests:
        print(("ok       " if ok else "PROBLEM  ") + name)
    bad = sum(not ok for _, ok in tests)
    print(f"{len(tests) - bad} of {len(tests)} cases pass.")
    return 0 if bad == 0 else 1


def main():
    if sys.argv[1:] == ["--self-test"]:
        return self_test()
    if sys.argv[1:2] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    try:
        opts, cmd = split_options(sys.argv[1:])
    except ValueError as err:
        print(err); return 2
    if cmd == ["--others"]:
        from kit_common import busy_lines
        print("\n".join(busy_lines()) or "No other SHEENA run is in progress on this computer, and it is not busy.")
        return 0
    if not cmd:
        print("Usage: python tools/awake.py [--estimate-hours H [--decided TEXT]] [--wait-for-others HOURS] COMMAND [ARGS...]")
        return 2
    refusal = long_run_refusal(opts)
    if refusal:
        print(refusal)
        return 3
    nested = bool(os.environ.get(FLAG))
    try:
        from kit_common import Running, busy_lines, other_runs
    except ImportError:                                # the tool still runs the command without the kit's helpers
        Running = busy_lines = other_runs = None
    if not nested and other_runs:
        if "wait-for-others" in opts:
            try:
                limit = time.time() + float(opts["wait-for-others"]) * 3600
            except ValueError:
                print(f"--wait-for-others must be a number of hours, not {opts['wait-for-others']!r}"); return 2
            waited = False
            while other_runs() and time.time() < limit:
                if not waited:
                    print("Waiting for: " + "; ".join(f"{d.get('what')} in {d.get('model')}" for d in other_runs()), flush=True)
                waited = True
                time.sleep(5)
        for line in busy_lines():
            print(f"NOTE  {line}. This run will be slower, and so will the other.", flush=True)
    t0 = time.time()
    before = script_prints(cmd)
    if Running and not nested:
        with Running(" ".join(cmd)[:120]):
            code = keep_awake(cmd)
    else:
        code = keep_awake(cmd)
    after = script_prints(cmd)
    changed = sorted(a for a in before if after.get(a) != before[a])
    if changed:
        print(f"NOTE  {', '.join(changed)} changed while this ran: parts started after the change may have used the new file. "
              "Check which, or run again.", flush=True)
    if not nested:                                     # the outermost call records the run in the activity log
        try:
            from kit_common import log_by_tool
            log_by_tool("run", " ".join(cmd), exit_code=code, seconds=round(time.time() - t0, 1), peak_memory_gb=peak_memory_gb(),
                        estimate_hours=opts.get("estimate-hours", ""), decided=opts.get("decided", ""),
                        not_done=f"{', '.join(changed)} changed during the run" if changed else "")
        except Exception as err:                       # noqa: BLE001
            print(f"Warning: the run was not entered in the activity log ({err}).")
    return code


if __name__ == "__main__":
    sys.exit(main())
