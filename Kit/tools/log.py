#!/usr/bin/env python3
"""The project's activity log: every prompt, decision, analysis and save, in the order they happened.

The log is kept for transparency: a co-author, a journal or a reviewer can read what was asked, what was done, what was
run and what was not checked. It lives in the project (log/activity.jsonl), is saved with every version, and is turned
into a page to read (log/activity-log.md) at every save.

At the start of every session:
    python tools/log.py start --assistant "NAME" --model "MODEL"    records the session and prints where the project stands
                 [--developer "WHO MAKES THE MODEL"] [--settings "..."]
        NAME is the software you work in (for example GitHub Copilot in VS Code); MODEL is the model's name and version
        exactly as the software gives it, or "not told" (never a guess); --settings holds what the software lets the
        lead set and shows you (for example the effort or reasoning level), or "none shown". The report on how AI was
        used (tools/ai_use_report.py) takes the models from here and from the kept conversation.

On every message from the lead, before anything else:
    python tools/log.py prompt "the lead's message, word for word"
    python tools/log.py prompt --file FILE                          a long message (FILE may be - for standard input)

`start` prints this chat's session number. Give it to every later command, --session N, so that two chats in one folder
do not file entries under each other's session and AI model. For the tools that write their own entries (check.py,
save.py, awake.py), put SHEENA_SESSION=N in front of the command. Without a number, an entry goes to the newest session.

As the work goes:
    python tools/log.py plan "what is proposed"
    python tools/log.py decision "what was decided" --by lead --ref "form field or message"
        add --key --question "what was to be decided" --options "one; another" for a decision a reader of the model must know
    python tools/log.py did "what was done" --files "a; b" --run "the command" --result "numbers copied from its output"
    python tools/log.py finding "what was found" --ref 12
    python tools/log.py helper "the brief given to a helper agent" --result "what it reported" --checked "how that was checked"
                 [--model "THE HELPER'S MODEL"]    the model the helper ran on, where you chose it or were told it
    python tools/log.py note "anything else a reader should know"
    python tools/log.py correct 17 "what entry 17 should have said"   entries are never edited; a correction is a new entry
    python tools/log.py recover "log/activity 2.jsonl"   write back the entries that only a copy left by a synchronised
                                                         folder holds: each as a new entry, with the lost entry word for word
    python tools/log.py end --done "..." --not-done "what was not done or not checked"

    --by lead | assistant      who decided (a choice of the assistant's is "assistant", to be confirmed by the lead)
    --not-done "..."           may be added to any entry

The tools write their own entries: check.py (each check run), save.py (each version, and whether it is published),
awake.py (long runs), new_project.py, and kit_common.record_run (each analysis, called by the script that runs it). save.py refuses to save while the log does not say what was done or decided since the last save.

Reading it:
    python tools/log.py now        the time on the clock, for dates written into other records
    python tools/log.py show 20    the last 20 entries
    python tools/log.py verify     no entry was changed or removed after it was written (each entry is tied to the one before
                                   it, and the log must still begin with the log saved in the last version; the entries
                                   added since the last save are tied only once another entry follows them)
    python tools/log.py build      writes log/activity-log.md
    python tools/log.py stats      counts for the methods statement on how the AI assistant was used
    python tools/log.py --self-test

Times come from the computer's clock. Never write into the log a password, a token, or a record of an individual patient.
Uses only the Python standard library.
"""
import argparse
import csv
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from kit_common import ACTIVITY, READABLE, ROOT, WRITTEN, fingerprint, form_news, log_event, log_problems, model_name, now, read_log, read_stamp

LABEL = {"prompt": "Prompt", "plan": "Plan", "did": "Done", "decision": "Decision", "finding": "Finding",
         "helper": "Helper agent", "note": "Note", "correct": "Correction", "end": "End of session",
         "session": "Session started", "setup": "Project set up", "check": "Check", "save": "Saved", "run": "Run kept awake",
         "analysis": "Analysis run"}
EXTRA = (("model", "Model"), ("question", "Question"), ("options", "Options"), ("by", "By"), ("ref", "Reference"), ("files", "Files"), ("run", "Command"), ("result", "Result"),
         ("checked", "How it was checked"), ("done", "Done"), ("not_done", "Not done or not checked"),
         ("attached", "Attached"))


def when(iso, date=True):
    t = datetime.datetime.fromisoformat(iso)
    return t.strftime("%a %d %B %Y, %H:%M") if date else t.strftime("%H:%M")


def draft():
    try:
        m = re.search(r"^Draft ([0-9.]+)", (ROOT / "KIT-STATUS.md").read_text(encoding="utf-8"), re.M)
        return m.group(1) if m else ""
    except OSError:
        return ""


def last_version():
    try:
        rows = list(csv.DictReader((ROOT / "versions.csv").open(newline="", encoding="utf-8")))
        return rows[-1] if rows else None
    except OSError:
        return None


def where_things_stand():
    """Printed at the start of a session: what is real, from the files, not from an earlier account."""
    out = [f"Project folder: {ROOT}"]
    try:
        here = Path.cwd().resolve()
        if here != ROOT and ROOT not in here.parents:
            out.append(f"WARNING: this command was run from {here}, which is outside the project folder. "
                       "Paths in a prompt are relative to the project folder. If the lead meant another folder, stop and ask.")
    except OSError:
        pass
    out.append(f"Time on the clock: {now()}")
    try:                                               # printed so that this conversation holds it: tools/transcript.py finds the project's conversations by it
        import transcript
        out.append(f"Conversation mark: {transcript.mark()} (the record of this conversation is exported at each save; playbooks/activity-log.md)")
    except Exception:                                  # noqa: BLE001  a project without the tool, or a log folder that cannot be written
        pass
    if draft():
        out.append(f"SHEENA draft in this project: {draft()}")
    v = last_version()
    out.append(f"Last saved version: {v['version']} ({v['saved']}): {v['note'][:160]}" if v else "No version saved yet.")
    stamp = read_stamp()
    if stamp:
        current = "the files have not changed since" if stamp.get("fingerprint") == fingerprint() else "THE FILES HAVE CHANGED SINCE"
        n_ok = sum(r["passed"] for r in stamp.get("results", []))
        out.append(f"Last check: {stamp.get('level')}, {n_ok} of {len(stamp.get('results', []))} passed, {stamp.get('when')}; {current}.")
    else:
        out.append("No check has been run on this computer.")
    g = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True)
    if g.returncode == 0:
        n = len([x for x in g.stdout.splitlines() if x.strip()])
        out.append(f"Files changed since the last save: {n}." if n else "Nothing has changed since the last save.")
    else:
        out.append("This folder is not under version control yet (playbooks/0-start.md, \"Set up the software\").")
    entries = read_log()
    prompts = [e for e in entries if e["kind"] == "prompt"]
    out.append(f"Activity log: {len(entries)} entries, {len(prompts)} prompts"
               + (f"; the last prompt was on {when(prompts[-1]['time'])}." if prompts else "."))
    out += [f"PROBLEM with the activity log: {p}" for p in log_problems()]
    out += [f"NOTE  {line}" for line in form_news()]
    out.append("Next: read STATUS.md and decisions.md, then log the lead's message: python tools/log.py prompt \"...\"")
    return "\n".join(out)


# ---------------------------------------------------------------- the page to read
def run_log_rows(root=None):
    """The number of analyses in runs/run-log.csv: the file itself, since a run gathered from a cluster or corrected in
    place is a row there and may have no entry of its own in the activity log."""
    try:
        with open((Path(root) if root else ROOT) / "runs" / "run-log.csv", newline="", encoding="utf-8") as f:
            return sum(1 for r in csv.DictReader(f) if (r.get("run") or "").strip())
    except OSError:
        return 0


def register_rows(root=None):
    """The number of findings in reports/findings-register.csv (0 if there is none): the register is the count a reader
    wants; the log's own entries about findings can be fewer."""
    try:
        with open((Path(root) if root else ROOT) / "reports" / "findings-register.csv", newline="", encoding="utf-8") as f:
            return sum(1 for r in csv.DictReader(f) if (r.get("n") or r.get("finding") or "").strip())
    except OSError:
        return 0


def counts(entries):
    kinds = {}
    for e in entries:
        kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
    sessions = [e for e in entries if e["kind"] == "session"]
    who = sorted({" ".join(x for x in (e.get("assistant", ""), f"({e['model']})" if e.get("model") else "") if x) for e in sessions} - {""})
    checks = [e for e in entries if e["kind"] == "check"]
    decisions = [e for e in entries if e["kind"] == "decision"]
    rows = [("Period", f"{when(entries[0]['time'])} to {when(entries[-1]['time'])}" if entries else "no entries"),
            ("Sessions", f"{len(sessions)}" + (f"; assistants: {'; '.join(who)}" if who else "")),
            ("Prompts from the lead", str(kinds.get("prompt", 0))),
            ("Decisions recorded", f"{len(decisions)}: {sum(1 for d in decisions if d.get('by') == 'lead')} by the lead, "
                                   f"{sum(1 for d in decisions if d.get('by') == 'assistant')} by the assistant (to be confirmed), "
                                   f"{sum(1 for d in decisions if d.get('by') not in ('lead', 'assistant'))} other"),
            ("Pieces of work recorded as done", str(kinds.get("did", 0))),
            ("Findings entered in this log as they were found", str(kinds.get("finding", 0))) if not register_rows() else
            ("Findings in the register (reports/findings-register.csv)", f"{register_rows()}; {kinds.get('finding', 0)} entered in this log as they were found"),
            ("Check runs", f"{len(checks)}: {sum(1 for c in checks if c.get('level') == 'full')} full, "
                           f"{sum(1 for c in checks if not c.get('passed'))} with a failing check"),
            ("Versions saved", str(kinds.get("save", 0))),
            ("Analyses recorded in the run log", str(run_log_rows())),
            ("Runs through the keep-awake wrapper (tools/awake.py)", str(kinds.get("run", 0))),
            ("Uses of a helper agent", str(kinds.get("helper", 0))),
            ("Corrections of earlier entries", str(kinds.get("correct", 0)))]
    problems = log_problems()
    rows.append(("The log itself", "no entry changed or removed after it was written" if not problems else "PROBLEM: " + problems[0]))
    return rows


def line(e, corrected, heading=None):
    k = e["kind"]
    head = f"- {when(e['time'], date=False)} · **{LABEL.get(k, k)}**"
    if k == "check":
        text = f"{e.get('level', '')}: {e.get('n_passed', '?')} of {e.get('n_checks', '?')} passed"
        if e.get("failed"):
            text += "; failed: " + ", ".join(e["failed"])
    elif k == "save":
        text = f"{e.get('version', '')}: {e.get('text', '')} ({e.get('checks', '')}{'; dashboard published' if e.get('published') else ''})"
    elif k == "correct":
        text = f"of entry {e.get('of')}: {e.get('text', '')}"
    elif k == "run":
        text = f"`{e.get('text', '')}`: finished with code {e.get('exit_code')} after {e.get('seconds')} s"
        if e.get("peak_memory_gb"):
            text += f", peak memory {e['peak_memory_gb']} GB"
    elif k == "setup":
        text = f"{e.get('text', '')} SHEENA draft {e.get('draft', 'not recorded')}."
    elif k == "analysis":
        size = " x ".join(str(x) for x in (f"{e['patients']} patients" if e.get("patients") else "", f"{e['draws']} draws" if e.get("draws") else "",
                                           f"{e['simulations']} simulations" if e.get("simulations") not in (None, "", 1) else "") if x)
        text = f"{e.get('text', '')} ({e.get('analysis', '')}{'; ' + size if size else ''}): {e.get('seconds')} s, from {e.get('version', '')}; see runs/run-log.csv"
    else:
        text = e.get("text", "")
    text = " ".join(str(text).split())
    extras = [f"{label}: {' '.join(str(e[key]).split())}" for key, label in EXTRA
              if e.get(key) and not (k == "run" and key == "run")]
    if k == "session":
        extras = [x for x in (e.get("assistant"), e.get("model"), f"developer: {e['developer']}" if e.get("developer") else "",
                              f"settings: {e['settings']}" if e.get("settings") else "", e.get("note")) if x]
    out = f"{head} {text}".rstrip()
    if heading and e.get("session") != heading:
        out += f" *(session {e.get('session')})*"
    if extras:
        out += " — " + "; ".join(extras)
    out += f" [{e['n']}]"
    if e["n"] in corrected:
        out += f" *(corrected by entry {', '.join(str(x) for x in corrected[e['n']])})*"
    return out


def table(path, title, keep):
    try:
        rows = list(csv.DictReader(path.open(newline="", encoding="utf-8")))
    except OSError:
        return []
    if not rows:
        return []
    cols = [c for c in keep if c in rows[0]]
    cell = lambda v: " ".join(str(v or "").replace("|", "/").split())      # noqa: E731
    out = ["", f"## {title}", "", f"From `{path.relative_to(ROOT)}`.", "", "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    return out + ["| " + " | ".join(cell(r.get(c)) for c in cols) + " |" for r in rows]


def build():
    entries = read_log()
    corrected = {}
    for e in entries:
        if e["kind"] == "correct" and e.get("of"):
            corrected.setdefault(e["of"], []).append(e["n"])
    out = [f"# Activity log: {model_name()}", "",
           "Every prompt from the project lead, every decision, check, analysis and saved version, in the order they happened.",
           "Made by `python tools/log.py build` from `log/activity.jsonl`; do not edit this page.", "",
           "- **Prompt** is the lead's message, word for word. Typos are kept.",
           "- **Done**, **Plan**, **Finding**, **Note** and **End of session** were written by the AI assistant at the time.",
           "- **Check**, **Saved**, **Run kept awake** and **Analysis run** were written by the tools themselves.",
           "- **Helper agent** is a brief the assistant wrote for another AI session, with what came back and how it was checked.",
           "- A **Correction** is a new entry; the entry it corrects is left as written.",
           "- Times are from the computer's clock. The number in square brackets is the entry's number in `log/activity.jsonl`.",
           "- Decisions are listed in full in `decisions.md`; findings in `reports/findings-register.csv`.",
           "", "## Summary", "", "| | |", "|---|---|"]
    out += [f"| {a} | {b} |" for a, b in counts(entries)]
    n_prompt = 0
    heading = None
    if entries and entries[0]["kind"] != "session":
        out += ["", "## Before the first session", ""]
    for e in entries:
        k = e["kind"]
        if k == "session":
            heading = e.get("session")
            who = ", ".join(x for x in (e.get("assistant"), e.get("model")) if x)
            out += ["", f"## Session {e.get('session')} · {when(e['time'])}" + (f" · {who}" if who else ""), ""]
            if e.get("note"):
                out.append(f"- {e['note']} [{e['n']}]")
        elif k == "prompt":
            n_prompt += 1
            other = f" · session {e.get('session')}" if heading and e.get("session") != heading else ""
            out += ["", f"### Prompt {n_prompt} · {when(e['time'])} [{e['n']}]{other}", ""]
            out += ["> " + x if x.strip() else ">" for x in str(e.get("text", "")).splitlines()] or [">"]
            if e.get("attached"):
                out += ["", f"Attached: {e['attached']}"]
            if e["n"] in corrected:
                out += ["", f"*(corrected by entry {', '.join(str(x) for x in corrected[e['n']])})*"]
            out.append("")
        else:
            out.append(line(e, corrected, heading))
    out += table(ROOT / "versions.csv", "Saved versions", ("version", "saved", "note", "checks"))
    out += table(ROOT / "runs" / "run-log.csv", "Analyses run",
                 ("run", "date", "version", "purpose", "settings", "seed", "patients", "draws", "seconds", "status", "superseded_by", "notes"))
    READABLE.parent.mkdir(exist_ok=True)
    READABLE.write_text("\n".join(out) + "\n", encoding="utf-8")
    return len(entries)


# ---------------------------------------------------------------- self-test
def self_test():
    """In a scratch project: entries are added in order, a save is allowed only when the log is up to date, and a changed
    entry is found."""
    import shutil
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="sheena-log-test-"))
    try:
        (tmp / "tools").mkdir()
        for name in ("kit_common.py", "log.py"):
            shutil.copy(Path(__file__).resolve().parent / name, tmp / "tools" / name)
        refused = subprocess.run([sys.executable, str(tmp / "tools" / "log.py"), "start", "--assistant", "x"], cwd=tmp, capture_output=True, text=True)
        not_a_project = refused.returncode == 2 and not (tmp / "log").exists()
        (tmp / "STATUS.md").write_text("# Status\n")

        def run(*args, stdin=None):
            return subprocess.run([sys.executable, str(tmp / "tools" / "log.py"), *args], cwd=tmp, capture_output=True, text=True, input=stdin)

        def ready():
            r = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, 'tools'); import kit_common as k; print(k.log_ready_for_save()[0])"],
                               cwd=tmp, capture_output=True, text=True)
            return r.stdout.strip() == "True"
        tests = [("in a folder that is not a project (no STATUS.md), start is refused and no log is made", not_a_project)]
        tests.append(("before the log is started, a save is not allowed", not ready()))
        tests.append(("start records a session", run("start", "--assistant", "test assistant", "--model", "test model").returncode == 0))
        tests.append(("with no prompt, a save is not allowed", not ready()))
        run("prompt", "--file", "-", stdin="rebuild the model\nand tell me what you find | with a pipe")
        tests.append(("with a prompt but nothing done, a save is not allowed", not ready()))
        run("decision", "use the 2020 version", "--by", "lead", "--ref", "form: version_of_record=r2020")
        tests.append(("with a prompt and a decision by the lead, a save is allowed (an approval is work worth saving)", ready()))
        run("did", "rebuilt the engine", "--files", "engine/model.py", "--result", "0 of 500,000 patients differ", "--not-done", "the uncertainty analysis")
        tests.append(("with a prompt and what was done, a save is allowed", ready()))
        tests.append(("verify passes on an untouched log", run("verify").returncode == 0))
        tests.append(("show prints the last entries", run("show", "3").returncode == 0 and "rebuilt the engine" in run("show").stdout))
        run("correct", "4", "0 of 1,500,000 patients differ")
        tests.append(("a correction names the entry it corrects", json.loads((tmp / "log" / "activity.jsonl").read_text().splitlines()[-1]).get("of") == 4))
        tests.append(("an unknown entry number is refused", run("correct", "99", "x").returncode != 0))
        tests.append(("build writes the page", run("build").returncode == 0 and "rebuild the model" in (tmp / "log" / "activity-log.md").read_text()))
        page = (tmp / "log" / "activity-log.md").read_text()
        tests.append(("the page keeps the prompt word for word and marks the corrected entry", "> and tell me what you find | with a pipe" in page and "corrected by entry 5" in page))
        lines = (tmp / "log" / "activity.jsonl").read_text().splitlines()
        (tmp / "log" / "activity.jsonl").write_text("\n".join([lines[0], lines[1].replace("rebuild", "rebuilt")] + lines[2:]) + "\n")
        tests.append(("a changed entry is found by verify", run("verify").returncode != 0))
        tests.append(("and then a save is not allowed", not ready()))
        (tmp / "log" / "activity.jsonl").write_text("\n".join(lines[:2] + lines[3:]) + "\n")
        tests.append(("a removed entry is found by verify", run("verify").returncode != 0))
        (tmp / "log" / "activity.jsonl").write_text("\n".join(lines) + "\n")
        tests.append(("a session with no model named is refused, and says that \"not told\" is an answer",
                      run("start", "--assistant", "second assistant").returncode == 2 and "not told" in run("start", "--assistant", "second assistant").stdout))
        run("start", "--assistant", "second assistant", "--model", "not told", "--developer", "a developer", "--settings", "none shown")
        last = json.loads((tmp / "log" / "activity.jsonl").read_text().splitlines()[-1])
        tests.append(("a session keeps the developer and the settings it was given", last.get("developer") == "a developer" and last.get("settings") == "none shown"))
        unmarked = run("decision", "x", "--by", "lead", "--key").returncode
        run("decision", "the refit is the headline", "--by", "lead", "--key", "--question", "which results lead the page?", "--options", "the refit; the replication")
        kept = json.loads((tmp / "log" / "activity.jsonl").read_text().splitlines()[-1])
        tests.append(("a key decision keeps its question and options, and is refused without a question",
                      unmarked == 2 and kept.get("key") is True and kept.get("question") == "which results lead the page?"
                      and kept.get("options") == "the refit; the replication"))
        run("helper", "read the engine for mistakes", "--result", "none found", "--checked", "by reading, not run", "--model", "another model")
        tests.append(("a helper's entry keeps the model it ran on", json.loads((tmp / "log" / "activity.jsonl").read_text().splitlines()[-1]).get("model") == "another model"))
        run("did", "work in a new session with no prompt recorded")
        tests.append(("in a new session, a save is not allowed until that session's prompt is recorded", not ready()))
        run("prompt", "carry on")
        tests.append(("and is allowed once it is", ready()))
        whole = (tmp / "log" / "activity.jsonl").read_text().splitlines()
        (tmp / "log" / "activity 2.jsonl").write_text("\n".join(whole + ['{"n": 99, "kind": "save", "time": "2026-12-16T10:05:00", "text": "v3"}']) + "\n")
        r = run("recover", "log/activity 2.jsonl")
        last = json.loads((tmp / "log" / "activity.jsonl").read_text().splitlines()[-1])
        tests.append(("recover writes back, as a new entry, an entry that only a copy of the log holds, and the log stays sound",
                      r.returncode == 0 and last["kind"] == "note" and "entry 99 (save" in last["text"] and '"text": "v3"' in last["text"]
                      and run("verify").returncode == 0 and "holds no entry" in run("recover", "log/activity 2.jsonl").stdout))
        (tmp / "log" / "activity 2.jsonl").unlink()
        run("prompt", "the first words of the next conversation, logged before its start entry")
        run("start", "--assistant", "third assistant", "--model", "not told")
        run("did", "work in the session that the prompt opened")
        tests.append(("a prompt logged just before the session's start entry counts as that session's prompt", ready()))
        run("did", "more work"); run("start", "--assistant", "fourth assistant", "--model", "not told"); run("did", "work with no prompt near the start")
        why = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, 'tools'); import kit_common as k; print(k.log_ready_for_save()[1])"],
                             cwd=tmp, capture_output=True, text=True).stdout
        tests.append(("otherwise the refusal names the cause: the last prompt was logged before this session's start entry",
                      not ready() and "was logged before this session's start entry" in why))
        run("prompt", "carry on again")
        newest = json.loads((tmp / "log" / "activity.jsonl").read_text().splitlines()[-1])["session"]
        run("did", "the first chat goes on after a second chat started", "--session", str(newest - 1))
        mine = json.loads((tmp / "log" / "activity.jsonl").read_text().splitlines()[-1])
        unknown = run("did", "x", "--session", str(newest + 5)).returncode
        run("start", "--assistant", "fifth assistant", "--model", "not told")
        after = json.loads((tmp / "log" / "activity.jsonl").read_text().splitlines()[-1])
        tests.append(("a chat that names its session keeps it, an unknown number is refused, and the next session number follows the newest",
                      mine["session"] == newest - 1 and unknown == 2 and after["session"] == newest + 1))

        def ready_for(n):
            return subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, 'tools'); import kit_common as k; print(k.log_ready_for_save({n})[0])"],
                                  cwd=tmp, capture_output=True, text=True).stdout.strip() == "True"
        run("did", "work by the chat with the new session, which has no prompt yet")
        run("prompt", "from the chat before", "--session", str(newest))
        tests.append(("a save asks for the prompt of its own chat's session, not of another's", ready_for(newest) and not ready_for(newest + 1)))
        run("prompt", "carry on once more")
        if shutil.which("git"):                  # what the chain cannot see, the log saved with the last version can
            g = lambda *args: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=tmp, capture_output=True, text=True)      # noqa: E731
            g("init", "-q", "."); g("add", "-A"); g("commit", "-q", "-m", "v1"); g("tag", "v1")
            whole = (tmp / "log" / "activity.jsonl").read_text().splitlines()
            (tmp / "log" / "activity.jsonl").write_text("\n".join(whole[:-1]) + "\n")
            tests.append(("after a save, removing the newest entry is found", run("verify").returncode != 0))
            (tmp / "log" / "activity.jsonl").write_text("\n".join(whole[:-1] + [whole[-1].replace("carry on", "carry off")]) + "\n")
            tests.append(("after a save, changing the newest entry is found", run("verify").returncode != 0))
            (tmp / "log" / "activity.jsonl").write_text("\n".join(whole) + "\n")
            tests.append(("and the untouched log is sound again", run("verify").returncode == 0))
        (tmp / "runs").mkdir(exist_ok=True)
        (tmp / "runs" / "run-log.csv").write_text("run,date\nbase,2026-01-01\npsa,2026-01-02\ncluster,2026-01-03\n")
        tests.append(("the summary counts the analyses in the run log itself, not the log's entries about them",
                      run_log_rows(tmp) == 3 and run_log_rows(tmp / "none") == 0))
        for name, ok in tests:
            print(("ok       " if ok else "PROBLEM  ") + name)
        good = all(ok for _, ok in tests)
        print("self-test:", "the log records, refuses and detects as it should" if good else "THE SELF-TEST FAILED")
        return 0 if good else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def recover(copy, session=None):
    """Write back, as new entries, the entries that only a copy of the log holds (kit_common.log_only_in_copy). The lost
    entry cannot go back in its place: the entries after it are tied to the ones before them, and a number may already
    be taken. So each is a new entry of kind "note" that holds the lost one word for word, with its number and time;
    the copy is then moved out of log/ by hand, and the record says where the entry came from."""
    f = (ROOT / copy) if copy and not Path(copy).is_absolute() else Path(copy or "")
    if not copy or not f.is_file() or f.resolve() == ACTIVITY.resolve():
        print('Give the copy: python tools/log.py recover "log/activity 2.jsonl"'); return 2
    from kit_common import RECOVERED, log_lines_held
    have = log_lines_held(ACTIVITY)
    lost = [x.strip() for x in f.read_text(encoding="utf-8").splitlines() if x.strip() and x.strip() not in have]
    if not lost:
        print(f"{copy} holds no entry that the log lacks: it can be deleted."); return 0
    for x in lost:
        try:
            e = json.loads(x)
            head = f"entry {e.get('n')} ({e.get('kind')}, {e.get('time')})"
        except ValueError:
            head = "a line that is not an entry"
        log_event("note", f"Recovered from {f.name}, a copy a synchronised folder left beside the log: {head}, which the log had lost. "
                          f"{RECOVERED}{x}", ref=str(f.name), session=session)
    print(f"Written back as {len(lost)} new entr{'y' if len(lost) == 1 else 'ies'}. Now move {copy} out of the project (it is in no version), "
          "and run python tools/log.py verify.")
    return 0


def main():
    if "--self-test" in sys.argv[1:]:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("start", "now", "show", "verify", "build", "stats", "recover") + WRITTEN)
    ap.add_argument("words", nargs="*")
    ap.add_argument("--file", help="read the text from this file (- for standard input)")
    ap.add_argument("--session", type=int, help="this chat's session number, as `start` printed it")
    ap.add_argument("--key", action="store_true", help="a decision a reader of the model must know (the methods text lists these)")
    ap.add_argument("--question", help="with --key: what was to be decided")
    ap.add_argument("--options", help="with --key: the options considered, separated by ;")
    for flag in ("assistant", "model", "developer", "settings", "by", "ref", "files", "run", "result", "checked", "done", "not-done", "attached"):
        ap.add_argument("--" + flag)
    a = ap.parse_args()
    c = a.command
    if c == "now":
        print(now()); return 0
    if c == "verify":
        problems = log_problems()
        print("\n".join("PROBLEM: " + p for p in problems) if problems else f"The activity log is sound: {len(read_log())} entries, none changed or removed after it was written.")
        return 1 if problems else 0
    if c == "build":
        print(f"Wrote {READABLE.relative_to(ROOT)} from {build()} entries."); return 0
    if c == "recover":
        return recover(a.words[0] if a.words else "", a.session)
    if c == "stats":
        for name, value in counts(read_log()):
            print(f"{name}: {value}")
        return 0
    if c == "show":
        n = int(a.words[0]) if a.words else 20
        for entry in read_log()[-n:]:
            print(line(entry, {}).replace("**", "")[2:].replace(" · ", "  ", 1), "\n   " + when(entry["time"]) if entry["kind"] in ("session", "prompt") else "")
        return 0
    if c == "start":
        if not a.assistant:
            print("Say which assistant is working: python tools/log.py start --assistant \"NAME\" --model \"MODEL\""); return 2
        if not ACTIVITY.exists() and not (ROOT / "STATUS.md").exists():
            print(f"Not started: {ROOT} is not a project folder (it has no STATUS.md). If this is the SHEENA folder itself, make a "
                  "project first: python tools/new_project.py \"PATH/Project name\" --route ... (playbooks/0-start.md).")
            return 2
        if not (a.model or "").strip():                # the report on how AI was used names the model of every session
            print("Say which model you are, as the software names it: --model \"MODEL\". If the software does not tell you, "
                  "write --model \"not told\": never guess a model's name."); return 2
        if (ROOT / "history.json").exists() and (ROOT / "tools" / "history_sync.py").exists():  # before the log is added to
            r = subprocess.run([sys.executable, str(ROOT / "tools" / "history_sync.py"), "pull"], cwd=ROOT, capture_output=True, text=True)
            print((r.stdout + r.stderr).strip(), flush=True)
            if r.returncode != 0:
                return 1
        number = log_event("session", "", assistant=a.assistant, model=a.model.strip(), developer=a.developer, settings=a.settings, note=" ".join(a.words), draft=draft())["session"]
        print(where_things_stand())
        print(f"This chat is session {number}: add --session {number} to every log command (SHEENA_SESSION={number} in front of check.py, save.py and awake.py).")
        return 0
    # an entry written by the assistant
    words = list(a.words)
    fields = {"by": a.by, "ref": a.ref, "files": a.files, "run": a.run, "result": a.result, "checked": a.checked,
              "done": a.done, "not_done": a.not_done, "attached": a.attached}
    if c == "helper" and a.model:                      # which model the helper agent ran on (tools/ai_use_report.py)
        fields["model"] = a.model
    if c == "correct":
        if not words or not words[0].isdigit() or not 1 <= int(words[0]) <= len(read_log()):
            print("Say which entry is corrected: python tools/log.py correct 17 \"what entry 17 should have said\""); return 2
        fields["of"] = int(words.pop(0))
    if a.file:
        text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    else:
        text = " ".join(words)
    text = text.strip("\n")
    if not text.strip() and not (c == "end" and (a.done or a.not_done)):
        print(f"Nothing to record: python tools/log.py {c} \"...\""); return 2
    if not ACTIVITY.exists():
        print("The activity log has not been started: python tools/log.py start --assistant \"NAME\" --model \"MODEL\""); return 2
    asked = str(a.session if a.session is not None else os.environ.get("SHEENA_SESSION", "")).strip()
    if asked and not any(x["kind"] == "session" and str(x.get("session")) == asked for x in read_log()):
        print(f"No session {asked} was started: use the number `python tools/log.py start` printed in this chat."); return 2
    if a.by:
        a.by = a.by.strip().lower()                    # "Lead" and "lead" are the same person
        fields["by"] = a.by
    if c == "decision" and a.by not in ("lead", "assistant"):
        print("Say who decided: --by lead, or --by assistant for a choice of your own that the lead has yet to confirm."); return 2
    if a.key:
        if c != "decision" or not (a.question or "").strip():
            print("A key decision is logged as: python tools/log.py decision \"what was chosen and why\" --by lead --key "
                  "--question \"what was to be decided\" --options \"one; another\""); return 2
        fields.update(key=True, question=a.question.strip(), options=a.options)
    if a.session is not None and not any(x["kind"] == "session" and x.get("session") == a.session for x in read_log()):
        print(f"No session {a.session} was started: use the number `python tools/log.py start` printed in this chat."); return 2
    e = log_event(c, text, session=a.session, **fields)
    print(f"Recorded as entry {e['n']} at {e['time']}.")
    for note in form_news():                           # a form the lead finished or signed that the assistant has not read
        print(f"NOTE  {note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
