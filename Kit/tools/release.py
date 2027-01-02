#!/usr/bin/env python3
"""Make the release once Gate 5 is signed: the steps after the signature, in one command, with no question to the lead.

    python tools/release.py               (tools/form.py wait runs it by itself when Gate 5 is signed)
    python tools/release.py --self-test

1. Refuses unless Gate 5 is signed as a release, and engine/ and inputs/ are as signed (a confirmation of values is not
   a change).
2. Builds again what takes its words from the signed release: the methods text (reports/methods/build_methods.py, which
   also builds the report on how AI was used), or that report alone where there is no methods builder, and the
   dashboard (dashboard/build.py).
3. Stops if a product the release names is missing.
4. Runs tools/check.py --gate (only two silent checks where a full pass already covers the engine and inputs; else every
   check they still need), records the work and saves. The save publishes the dashboard where the project has a website.
It stops at the first step that fails and says why. From then on no gate or form is signed again and no model or page
check runs, until engine/ or inputs/ change (kit_common.release_lock).
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from kit_common import (ROOT, ai_report_problems, gate5_record, model_covered, model_hashes, release_lock, release_problems,
                        release_row, released)


def note(root, key, value):
    """Keep `key` in the signed Gate 5 record (value None takes it back)."""
    path, rec = gate5_record(root)
    if rec is None:
        return
    if value is None:
        rec["signed"].pop(key, None)
    else:
        rec["signed"][key] = value
    path.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def make(root, run, problems):
    if not released(root):
        print("Not made: Gate 5 is not signed as a release (reports/release.md)."); return 1
    lock = release_lock(root)
    if lock and lock["changed"]:
        print(f"Not made: the engine or inputs changed since Gate 5 was signed ({', '.join(lock['changed'][:5])}): sign Gate 5 again."); return 1
    methods = root / "reports" / "methods" / "build_methods.py"
    builds = [["reports/methods/build_methods.py"] if methods.exists() else ["tools/ai_use_report.py", "build"]]
    if (root / "dashboard" / "build.py").exists():
        builds.append(["dashboard/build.py"])
    for b in builds:
        if not run(b):
            print(f"Not made: {' '.join(b)} failed (above). Correct it, then python tools/release.py."); return 1
    missing = problems()
    if missing:
        print("Not made:\n  " + "\n  ".join(missing)); return 1
    what = release_row("Release", root)
    note(root, "made", what)                           # before the check: a release not made fails it
    # --gate runs every check the released files still need (all of them where none covers the engine and inputs);
    # where they are covered, only the two silent ones
    if not run(["tools/check.py", "--gate"]):
        note(root, "made", None)
        print("Not made: a check failed (above). Correct it, then python tools/release.py."); return 1
    if model_covered(model_hashes(root), root):
        note(root, "checked", True)                    # so the lock holds on any of the lead's computers
    for step in (["tools/log.py", "did", f"Release made after Gate 5 was signed: {what}", "--not-done", "no model or page check after the release"],
                 ["tools/save.py", "--note", f"Released: {what}"]):
        if not run(step):
            note(root, "made", None)
            print(f"Not made: {' '.join(step[:2])} failed (above). Correct it, then python tools/release.py."); return 1
    print("Released. No gate or form is signed again, and no model or page check runs, until the engine or inputs change.")
    return 0


def self_test():
    d = Path(tempfile.mkdtemp(prefix="sheena-release-test-"))
    try:
        for x in ("engine", "inputs", "checks", "reports/forms", "dashboard"):
            (d / x).mkdir(parents=True)
        (d / "engine/model.py").write_text("x = 1\n"); (d / "dashboard/build.py").write_text("")
        ran, t = [], []
        run = lambda cmd: ran.append(cmd[0]) or True                 # noqa: E731
        signed = lambda: gate5_record(d)[1]["signed"]                # noqa: E731
        t.append(("not signed: nothing is built or saved", make(d, run, lambda: []) == 1 and ran == []))
        (d / "reports/release.md").write_text("| Release | Yes: release as v3 |\n\nApproved by: A. Lead  Date: x\n")
        (d / "reports/forms/g5.json").write_text(json.dumps({"id": "g5", "gate": 5}))
        (d / "reports/forms/g5.answers.json").write_text(json.dumps({"signed": {"version": 1, "model_sha": model_hashes(d)}}))
        t.append(("signed: builds, checks, records and saves, in that order, and notes the release as made",
                  make(d, run, lambda: []) == 0 and ran == ["tools/ai_use_report.py", "dashboard/build.py", "tools/check.py", "tools/log.py", "tools/save.py"]
                  and signed()["made"] == "Yes: release as v3"))
        t.append(("with no passing check on record, nothing is locked and the model is not marked checked", "checked" not in signed() and release_lock(d) is None))
        (d / "checks/last-check.json").write_text(json.dumps({"baseline": {"material": model_hashes(d)}}))
        t.append(("once a full pass covers the model it is marked checked, and the release holds",
                  make(d, run, lambda: []) == 0 and signed()["checked"] is True and release_lock(d)["changed"] == []))
        ran.clear()
        t.append(("a missing product stops before the save", make(d, run, lambda: ["no workbook"]) == 1 and "tools/save.py" not in ran))
        ran.clear()
        t.append(("a failing check stops before the save, and the release is not noted as made",
                  make(d, lambda c: c[0] != "tools/check.py" and run(c), lambda: []) == 1 and "tools/save.py" not in ran and "made" not in signed()))
        t.append(("a save that fails is not noted as made", make(d, lambda c: c[0] != "tools/save.py", lambda: []) == 1 and "made" not in signed()))
        ran.clear()
        (d / "engine/model.py").write_text("x = 2\n")
        t.append(("an engine changed since the signature is refused", make(d, run, lambda: []) == 1 and ran == []))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    for name, ok in t:
        print(("ok       " if ok else "PROBLEM  ") + name)
    print("self-test:", "a release is made only of a signed, checked model" if all(ok for _, ok in t) else "THE SELF-TEST FAILED")
    return 0 if all(ok for _, ok in t) else 1


def main():
    if "--self-test" in sys.argv[1:]:
        return self_test()
    if "-h" in sys.argv[1:] or "--help" in sys.argv[1:]:
        print(__doc__); return 0
    run = lambda cmd: (print("> " + " ".join(cmd), flush=True), subprocess.run([sys.executable, *cmd], cwd=ROOT).returncode == 0)[1]   # noqa: E731
    return make(ROOT, run, lambda: release_problems(ROOT) + ai_report_problems(ROOT))


if __name__ == "__main__":
    sys.exit(main())
