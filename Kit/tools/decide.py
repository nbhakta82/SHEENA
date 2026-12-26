#!/usr/bin/env python3
"""Put a table of proposals to the lead as a form, and write the lead's decisions back into the table.

    python tools/decide.py null-tests form [--id null-tests] [--all]      the null tests (reports/null-tests.csv)
    python tools/decide.py null-tests apply [--id null-tests]
    python tools/decide.py findings form [--id audit-decisions] [--only 3,6]   the findings of an audit
    python tools/decide.py findings apply [--id audit-decisions]              (reports/findings-register.csv)
    python tools/decide.py --self-test

Two of the project's tables hold one proposal on each row for the lead to decide: which null tests apply
(playbooks/5-verify.md, "Which null tests apply") and what is done about each finding of an audit
(playbooks/route-legacy.md, "After the audit: decisions and corrections"). `form` writes the form from the table, one
entry for each row still to decide, so that nothing is copied by hand and no row is left out. `apply` reads the
finished form and writes each decision into its row, with who decided and when, adds a row for each to decisions.md,
and enters them in the activity log as the lead's decisions. It changes nothing else, and refuses while the lead has
not pressed Done.

null-tests
    One entry for each row whose `applies` is empty (--all: every row, to decide again). The assistant's
    recommendation (`recommendation`: apply, or does not apply, with `recommendation_reason`) is chosen. Where the
    assistant itself recommends that a test does not apply, its reason is shown and the lead need not write one; a
    lead who decides against a recommendation says why in the comment. A last entry asks whether a test is missing.
    apply   `applies` yes or no, `decided_by` "Lead (form ID)", `decided_on`; the lead's comment in `note`.

findings
    One entry for each finding whose status is `open` (--only: those numbers, whatever their status). The choices:
        Correct it                  the model is changed       -> status decided (a finding about reporting or
                                                                  housekeeping: resolved)
        Keep it, as a limitation    stated, not changed        -> accepted
        It is right as it is        checked, nothing to change -> resolved
        Not yet: someone must be asked (say who in the comment) -> stays open; the note names who is asked
    Nothing is chosen for the lead unless the register has the optional columns `recommendation` (correct, keep,
    right, ask or already) and `recommendation_reason`; then that choice is selected and the reason shown. `already`
    adds a fifth choice, "It is already corrected, by an earlier decision" (the reason names the decision), for a
    finding that a setting the lead chose before has corrected: confirmed, it becomes `corrected` and nothing is built.
    Every entry is written in three plain parts, from the register (templates/findings-register-columns.md):
        `plain`      what happens, in words a clinician would use; its first sentence is the entry's title. Required.
        `plain`      (after its first sentence) what it changes, in plain words, with a number from a run.
        `effect`     the technical record of what it changes, shown under the entry; `measured_on` names the run. If
                     that run has since been replaced in runs/run-log.csv, the entry says so in plain words: the
                     number was not measured on the model as it now is.
        `unchanged`  what stays as it is whichever is chosen. Required for a finding about the model or an input.
        `rerun`, `rerun_here`, `rerun_cluster`
                     which analyses a correction means running again ("none" if none), and how long on this computer
                     and on the cluster, from timed runs (tools/time_report.py): shown beside "Correct it".
    The register's own text (`finding`, `note`), which may name code, is under each entry as "The technical detail".
    `form` refuses while a finding to be asked has no `plain` (or, for the model or an input, no `unchanged`), or
    either holds words from the code; it notes a finding with no `rerun`. Edit the form before opening it to add a choice that fits one finding only
    ("Use the paper's 3%"): a choice this tool does not know is written as the lead's decision, and the status is
    left for the assistant to set.
    apply   `status`, `decision`, `decided_by` "Lead (form ID)", `decided_on`; for "not yet", the note.

Uses only the Python standard library.
"""
import argparse
import csv
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_common as k  # noqa: E402

ROOT = k.ROOT
YES, NO, NO_WHY = "Yes, apply it", "No, it does not apply", "No, it does not apply (say why in the comment)"
CORRECT, KEEP, RIGHT, ASK = ("Correct it", "Keep it as it is, and state it as a limitation", "It is right as it is: nothing to change",
                             "Not yet: someone must be asked first (say who in the comment)")
ALREADY = "It is already corrected, by an earlier decision"
REC = {"correct": CORRECT, "keep": KEEP, "right": RIGHT, "ask": ASK, "already": ALREADY}
KIND_WORDS = {"same engine": "two runs of this model that must give the same answer",
              "outside comparator": "this model against something outside it (a life table, a published curve)",
              "identity": "the model at a limit, against the value it must then give"}


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        return [{c: (v or "").strip() for c, v in row.items() if c} for row in r if any((v or "").strip() for v in row.values())], list(r.fieldnames or [])


def write(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def add_note(row, text):
    old = row.get("note", "")
    if text and text not in old:
        row["note"] = (old + " " if old else "") + text


# ---------------------------------------------------------------- null tests
def null_form(rows, form_id="null-tests", every=False):
    items, shown = [], [r for r in rows if every or not r.get("applies")]
    for r in shown:
        rec_no = r.get("recommendation", "").lower().startswith("does not")
        why = r.get("recommendation_reason", "")
        items.append({
            "key": f"n__{r['id']}", "type": "choice", "other": False,
            "label": f"{r['id']}: {r.get('null', '')}",
            "options": [{"value": YES, "detail": "I write its check and run it before any result is shown"},
                        {"value": NO if rec_no else NO_WHY, "detail": ("For the reason I give below; add your own in the comment if it differs" if rec_no else
                                                                         "It stays in the table with your reason, so a reader sees it was considered")}],
            "recommended": NO if rec_no else YES,
            "help": (f"What kind of test: {KIND_WORDS.get(r.get('kind', '').lower(), r.get('kind', ''))}.\n" if r.get("kind") else "")
                    + (f"Compared with: {r['compared_with']}.\n" if r.get("compared_with") else "")
                    + (f"How close the two must be: {r['tolerance']}.\n" if r.get("tolerance") else "")
                    + (f"My recommendation: {'it does not apply' if rec_no else 'apply it'}" + (f", because {why[0].lower() + why[1:]}" if why else "") + "."
                       if r.get("recommendation") else "I have no recommendation written for this one.")})
        if not r.get("recommendation"):
            items[-1].pop("recommended")
            items[-1]["unsure"] = "No recommendation is written for this test."
    items.append({"key": "missing", "type": "longtext", "optional": True, "label": "A test I have not listed",
                  "help": "If the model should give a known answer in some other case (a treatment that does nothing, a price of zero, "
                          "everyone treated), say it here and I will add it and ask you about it. Leave it empty otherwise."})
    return {"id": form_id, "title": "Which null tests apply",
            "intro": f"A null test asks the model a question whose answer is known before it runs: with the treatment taken away it must give back "
                     f"the comparator; a change that changes nothing must give back the base case. Below {'is the one' if len(shown) == 1 else 'are the ' + str(len(shown))} "
                     "I can think of for this model, with my recommendation chosen. You decide which apply. “It does not apply” is an "
                     "allowed answer when the test would be empty for this model; “it would fail” is not a reason, since a test expected "
                     "to fail is the one to run.",
            "next": "I write a check for each test you say applies, run them all before any result is shown, and report each result in the "
                    "validation report. The ones that do not apply stay in the table with the reason.",
            "items": items}, len(shown)


def null_apply(rows, rec, today, form_id="null-tests"):
    ans, done, decisions, extra = rec.get("answers", {}), [], [], ""
    for r in rows:
        a = ans.get(f"n__{r['id']}")
        if not a or not a.get("value"):
            continue
        v, c = a["value"], (a.get("comment") or "").strip()
        yes = v == YES
        r["applies"], r["decided_by"], r["decided_on"] = ("yes" if yes else "no"), f"Lead (form {form_id})", today
        rec_no = r.get("recommendation", "").lower().startswith("does not")
        against = bool(r.get("recommendation")) and (yes == rec_no)
        if c:
            add_note(r, f"Lead ({today}): {c}")
        elif against:
            add_note(r, f"Lead decided against the recommendation ({today}); no reason given.")
        done.append(f"{r['id']}: {'applies' if yes else 'does not apply'}" + (" (against the recommendation)" if against else "") + (f"; lead: {c}" if c else ""))
        decisions.append((f"Null test {r['id']} ({r.get('null', '')}): {'applies' if yes else 'does not apply'}",
                          "apply; does not apply", c or (r.get("recommendation_reason", "") if not against else "not given")))
    extra = ((ans.get("missing") or {}).get("value") or "").strip()
    return done, decisions, extra


# ---------------------------------------------------------------- findings of an audit
def run_note(run, root=None):
    """What to say about the run a finding's effect was measured on: nothing if that run is still in use; otherwise
    (in plain words for the lead, with the runs' names for the technical detail) that it has been replaced or is not
    in the run log, so the effect shown is not the current model's."""
    if not run:
        return ""
    log = Path(root or ROOT) / "runs" / "run-log.csv"
    try:
        rows, _ = read(log)
    except OSError:
        return ""
    row = next((r for r in rows if r.get("run") == run), None)
    if row is None:
        return ("These numbers come from an earlier run of the model that is no longer on record: they have not been measured again",
                f"Measured on run {run}, which runs/run-log.csv no longer holds.")
    status = row.get("status", "").lower()
    if status in k.RUN_STATUSES:
        by = row.get("superseded_by", "")
        return ("These numbers come from an earlier run of the model, which has since been replaced: they have not been measured again on the model as it now is",
                f"Measured on run {run}, since replaced" + (f" by run {by}" if by else "") + ".")
    return ""


def findings_problems(shown):
    """What stops a finding being put to the lead (problems), and what the assistant should still add (notes). A lead
    asked for this: entries that copied a finding's technical text could not be decided on, and an option that meant
    a rerun did not say what it cost."""
    problems, notes = [], []
    for r in shown:
        light = r.get("kind", "").lower() in ("reporting", "housekeeping")
        if not r.get("plain"):
            problems.append(f"finding {r['n']}: no `plain`. Say what happens in words a clinician would use (to patients, or to results), "
                            "the first sentence short enough to be the entry's title, then a number from a run")
        elif not light and ". " not in r["plain"].strip().rstrip("."):
            problems.append(f"finding {r['n']}: `plain` is one sentence. After the first, which becomes the title, say what it changes in plain words, with a "
                            "number from a run (\"drug Z then costs about 400 more for each patient\"), or that no run has measured it: the register's "
                            "`effect` is the technical record and is shown only under the entry")
        if not light and not r.get("unchanged"):
            problems.append(f"finding {r['n']}: no `unchanged`. Say what stays as it is whichever the lead chooses (the base case, the results already signed)")
        for col in ("plain", "unchanged"):
            words = k.code_words(r.get(col, ""))
            if words:
                problems.append(f"finding {r['n']}: `{col}` holds words from the code ({', '.join(words[:4])}). Say what they do; the names stay in `finding` and `note`")
        if not light and not r.get("rerun"):
            notes.append(f"finding {r['n']}: no `rerun`. The form will say that what a correction costs to run has not been worked out; "
                         "fill `rerun` (which analyses, or \"none\"), `rerun_here` and `rerun_cluster` from timed runs (python tools/time_report.py)")
        elif not light and r["rerun"].lower() != "none" and not r.get("rerun_here"):
            notes.append(f"finding {r['n']}: `rerun` names analyses and `rerun_here` gives no time: the form will say it has not been timed")
    return problems, notes


def findings_form(rows, form_id="audit-decisions", only=None, root=None):
    shown = [r for r in rows if (r["n"] in only if only else r.get("status", "").lower() == "open")]
    order = {"reporting": 0, "housekeeping": 0}              # those that need no clinical decision first
    shown.sort(key=lambda r: order.get(r.get("kind", "").lower(), 1))
    items = []
    for r in shown:
        light = r.get("kind", "").lower() in ("reporting", "housekeeping")
        effect = r.get("effect", "")
        measured = bool(effect) and not effect.lower().startswith("not measured")
        said = r.get("plain", "")
        first, _, rest = said.partition(". ")
        rest = rest.strip() + ("." if rest.strip() and rest.strip()[-1] not in ".!?" else "")
        rerun = r.get("rerun", "")
        correct = {"value": CORRECT, "detail": ("It is reported correctly from now on; the model itself does not change" if light else
                                                "I build the correction so that it can be switched on or off, test it, and show you what it changes before it is switched on")}
        if not light and rerun and rerun.lower() != "none":
            correct["rerun"] = {"what": rerun, "here": r.get("rerun_here") or "not timed yet"}
            if r.get("rerun_cluster"):
                correct["rerun"]["cluster"] = r["rerun_cluster"]
        elif not light:
            correct["detail"] += ("; no analysis already run has to be run again" if rerun.lower() == "none" else
                                  ". Which analyses would then have to be run again, and how long that takes, has not been worked out yet")
        item = {"key": f"f__{r['n']}", "type": "choice", "other": False,
                "label": f"Finding {r['n']}: {(first.rstrip('.') if said else r.get('finding', ''))}",
                "options": [correct,
                            {"value": KEEP, "detail": "Nothing changes and nothing is run again; the validation report and the methods name it as a limitation"},
                            {"value": RIGHT, "detail": "Checked and found to be as intended; it is recorded as settled"},
                            {"value": ASK, "detail": "It stays open, with the name of the person who is asked, and every result that depends on it says so"}],
                "help": (f"The finding as the register has it: {r.get('finding', '')}\n" if said else "")
                        + f"Kind of finding: {r.get('kind') or 'not stated'}.\n"
                        + ((f"What it changes, measured on its own, as the register has it: {effect.rstrip('.')}.\n" if measured else
                            "What it changes has not been measured on its own.\n") if said else "")
                        + (f"Note: {r['note']}\n" if r.get("note") else "")}
        stale = run_note(r.get("measured_on", ""), root) if measured else ""
        if stale:
            item["help"] += stale[1] + "\n"
        happens = " ".join(x for x in (rest or ("Nothing in the model changes; only what is reported about it." if light else ""),
                                       "" if measured or light else "No run has measured this on its own yet.",
                                       stale[0] + "." if stale else "") if x)
        asked = "What should be done about it: correct it, keep it and state it as a limitation, record that it is right as it is, or have someone asked first."
        rec_key = r.get("recommendation", "").lower()
        why = r.get("recommendation_reason", "")
        if rec_key == "already":                         # corrected before, by a setting the lead chose: confirmed, not built again
            item["options"].insert(0, {"value": ALREADY, "detail": (why[0].upper() + why[1:]) if why else "The earlier decision is named in the note"})
            asked = "Whether this is, as I read it, already corrected by a decision you made earlier; or, if not, what should be done about it."
        rec = REC.get(rec_key)
        if rec:
            item["recommended"] = rec
            mine = f"My recommendation: {rec.split(':')[0].split(' (')[0].split(',')[0].lower()}" + (f", because {why[0].lower() + why[1:]}" if why else "") + "."
            asked += " " + mine
            item["help"] += mine
        else:
            item["unsure"] = "This one is yours to decide; I have not chosen."
        if said:
            item["plain"] = {"happens": happens, "asked": asked,
                             "unchanged": r.get("unchanged") or "The model and every result stay as they are; only what is reported about them changes."}
        else:                                            # a register with no plain wording (the caller is told, and does not open the form)
            item["help"] += ("" if measured else "What it changes has not been measured yet.\n") + (f"What it changes, measured on its own: {effect}.\n" if measured else "")
        items.append(item)
    return {"id": form_id, "title": "What to do about each finding",
            "intro": f"The audit found {len(rows)} point{'s' if len(rows) != 1 else ''} about the model; {len(shown)} "
                     f"{'is' if len(shown) == 1 else 'are'} for you to decide here. Findings about how results were reported come first: they need no "
                     "clinical decision. Each says what happens, what you are "
                     "asked, and what does not change; the technical detail is under each, closed. For each: correct it, keep it and "
                     "state it as a limitation, record that it is right as it is, or say who has to be asked. “I do not know” is a fine answer: choose "
                     "“not yet” and name the person. The full description of each finding is in the description of the model, under the same number.",
            "next": "I record each decision, build the corrections you chose as options that are off until you have seen what each changes, and "
                    "keep open what is waiting for someone.",
            "items": items}, len(shown)


def findings_apply(rows, rec, today, form_id="audit-decisions"):
    ans, done, decisions, for_assistant = rec.get("answers", {}), [], [], []
    for r in rows:
        a = ans.get(f"f__{r['n']}")
        if not a or not a.get("value"):
            continue
        v, c = a["value"], (a.get("comment") or "").strip()
        light = r.get("kind", "").lower() in ("reporting", "housekeeping")
        if v == ASK:
            r["status"] = "open"
            add_note(r, f"Waiting for an answer ({today}): {c or 'the lead did not say from whom'}")
            done.append(f"finding {r['n']}: stays open; {c or 'nobody named'}")
            decisions.append((f"Finding {r['n']} ({r.get('finding', '')}): not decided; someone must be asked first", "correct; keep; right as it is; ask", c or "not given"))
            continue
        status = {CORRECT: "resolved" if light else "decided", KEEP: "accepted", RIGHT: "resolved", ALREADY: "resolved" if light else "corrected"}.get(v)
        said = {CORRECT: "Correct it" + (" in what is reported" if light else " in the corrected model"), KEEP: "Keep it as it is, stated as a limitation",
                RIGHT: "Right as it is; no change",
                ALREADY: "Already corrected by an earlier decision" + (f" ({r['recommendation_reason']})" if r.get("recommendation_reason") else "")}.get(v, v)
        r["decision"] = said + (f". Lead: {c}" if c else "")
        r["decided_by"], r["decided_on"] = f"Lead (form {form_id})", today
        if status:
            r["status"] = status
        else:                                          # a choice written into the form for this finding only
            for_assistant.append(f"finding {r['n']}: the lead chose \"{v}\"; set its status in reports/findings-register.csv (decided, accepted or resolved)")
        done.append(f"finding {r['n']}: {r['status']}; {r['decision']}")
        followed = REC.get(r.get("recommendation", "").lower()) == v and r.get("recommendation_reason")
        decisions.append((f"Finding {r['n']} ({r.get('finding', '')}): {said}", "correct; keep; right as it is; ask",
                          c or (r["recommendation_reason"] if followed else "the lead's choice in the form")))
    return done, decisions, for_assistant


# ---------------------------------------------------------------- shared
def record(decisions, today, form_id, root=None):
    """A row of decisions.md for each decision."""
    p = Path(root or ROOT) / "decisions.md"
    if not p.exists() or not decisions:
        return
    cell = lambda s: str(s).replace("|", "/").replace("\n", " ")      # noqa: E731
    lines = [x for x in p.read_text(encoding="utf-8").rstrip("\n").splitlines() if x.strip() != "| | | | | |"]
    lines += [f"| {today} | {cell(what)} | {cell(options)} | {cell(why)} | Lead (form {form_id}) |" for what, options, why in decisions]
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")


def finished(form_id, root=None):
    f = Path(root or ROOT) / "reports" / "forms" / f"{form_id}.answers.json"
    try:
        rec = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return rec if rec.get("done") else None


def self_test():
    tests = []
    nulls = [{"id": "N1", "null": "With the drug never given, the drug arm equals usual care", "kind": "same engine", "compared_with": "usual care", "tolerance": "identical",
              "recommendation": "apply", "recommendation_reason": "The drug is the only difference between the arms", "applies": "", "note": ""},
             {"id": "N2", "null": "With no deaths from the disease, survival equals the life table", "kind": "outside comparator", "compared_with": "a life table",
              "tolerance": "", "recommendation": "does not apply", "recommendation_reason": "The model has no life table: other deaths are one fixed rate", "applies": "", "note": ""},
             {"id": "N3", "null": "A price of zero gives a drug cost of zero", "kind": "identity", "compared_with": "0", "tolerance": "identical", "recommendation": "",
              "recommendation_reason": "", "applies": "", "note": ""},
             {"id": "N4", "null": "Decided before", "kind": "identity", "applies": "yes", "decided_by": "Lead", "recommendation": "apply", "note": ""}]
    form, n = null_form([dict(r) for r in nulls])
    by = {i["key"]: i for i in form["items"]}
    tests.append(("the form holds one entry for each null test still to decide, and one for a test that is missing; a test decided before is not asked again",
                  n == 3 and list(by) == ["n__N1", "n__N2", "n__N3", "missing"]))
    tests.append(("the recommendation is chosen; where the assistant itself recommends against, its reason is shown and the lead need not write one",
                  by["n__N1"]["recommended"] == YES and by["n__N2"]["recommended"] == NO and "because the model has no life table" in by["n__N2"]["help"]
                  and "comment" not in by["n__N2"]["recommended"] and by["n__N1"]["options"][1]["value"] == NO_WHY))
    tests.append(("a test with no recommendation written has nothing chosen", "recommended" not in by["n__N3"] and by["n__N3"]["unsure"]))
    rows = [dict(r) for r in nulls]
    done, dec, extra = null_apply(rows, {"answers": {"n__N1": {"value": YES}, "n__N2": {"value": YES, "comment": "run it against the fixed rate"},
                                                     "n__N3": {"value": NO_WHY, "comment": "the drug is free in this setting"},
                                                     "missing": {"value": "Everyone treated at once"}}}, "2026-12-15")
    tests.append(("the lead's decisions go into the table with who and when, the comment into the note, and a decision against the recommendation is said",
                  [r["applies"] for r in rows] == ["yes", "yes", "no", "yes"] and rows[0]["decided_by"] == "Lead (form null-tests)" and rows[0]["decided_on"] == "2026-12-15"
                  and "run it against the fixed rate" in rows[1]["note"] and "against the recommendation" in done[1] and rows[3]["decided_by"] == "Lead"))
    tests.append(("a test the lead adds is handed to the assistant, and each decision is a row for decisions.md", extra == "Everyone treated at once" and len(dec) == 3))
    tmp = Path(tempfile.mkdtemp(prefix="sheena-decide-test-"))
    (tmp / "reports").mkdir()
    cols = ["id", "null", "kind", "compared_with", "tolerance", "recommendation", "recommendation_reason", "applies", "decided_by", "decided_on", "check", "result", "finding", "note"]
    write(tmp / "reports" / "null-tests.csv", rows, cols)
    probs, _ = k.null_test_notes(tmp / "reports" / "null-tests.csv", tmp)
    tests.append(("the table as written passes the full check's reading of it (every decision has a name, every 'no' a reason)", probs == []))
    (tmp / "decisions.md").write_text("# Decisions\n\n| Date | Decision | Options considered | Reason | Decided by |\n|---|---|---|---|---|\n| | | | | |\n")
    record(dec, "2026-12-15", "null-tests", tmp)
    page = (tmp / "decisions.md").read_text()
    tests.append(("decisions.md gets a row for each, and its empty row is gone", page.count("| 2026-12-15 |") == 3 and "| | | | | |" not in page and "Lead (form null-tests)" in page))
    finds = [{"n": "1", "finding": "The code discounts at 3.5%, the paper says 3%", "kind": "model", "status": "open", "effect": "extra cost 8,338 to 8,656", "note": "",
              "recommendation": "correct", "recommendation_reason": "The paper is the version of record"},
             {"n": "2", "finding": "A table is labelled per patient and is a total", "kind": "reporting", "status": "open", "effect": "Not measured", "note": ""},
             {"n": "3", "finding": "Mortality rises 8% a year with no source", "kind": "input", "status": "open", "effect": "", "note": ""},
             {"n": "4", "finding": "Settled earlier", "kind": "model", "status": "corrected", "effect": "", "note": ""},
             {"n": "5", "finding": "A special case", "kind": "model", "status": "open", "effect": "", "note": ""}]
    form, n = findings_form([dict(r) for r in finds])
    keys = [i["key"] for i in form["items"]]
    tests.append(("the findings form asks about each open finding, those about reporting first, and not about one already settled",
                  n == 4 and keys == ["f__2", "f__1", "f__3", "f__5"]))
    f1, f3 = form["items"][1], form["items"][2]
    tests.append(("a recommendation in the register is chosen with its reason and the measured effect shown; without one nothing is chosen for the lead",
                  f1["recommended"] == CORRECT and "because the paper is the version of record" in f1["help"] and "8,338" in f1["help"]
                  and "recommended" not in f3 and f3["unsure"]))
    rows = [dict(r) for r in finds]
    done, dec, fa = findings_apply(rows, {"answers": {"f__1": {"value": CORRECT}, "f__2": {"value": CORRECT}, "f__3": {"value": ASK, "comment": "Anna, who wrote the code"},
                                                      "f__5": {"value": "Use the paper's 3%"}}}, "2026-12-15")
    tests.append(("correct a finding about the model: decided; about reporting: resolved; not yet: it stays open and the note names who is asked",
                  [r["status"] for r in rows] == ["decided", "resolved", "open", "corrected", "open"] and "Anna" in rows[2]["note"] and not rows[2].get("decided_by")
                  and rows[0]["decided_by"] == "Lead (form audit-decisions)"))
    tests.append(("a choice written for one finding only is kept as the lead's decision, and its status is left to the assistant",
                  rows[4]["decision"] == "Use the paper's 3%" and len(fa) == 1 and "finding 5" in fa[0]))
    write(tmp / "reports" / "findings-register.csv", rows, ["n", "finding", "kind", "status", "effect", "decision", "decided_by", "decided_on", "note"])
    back, _ = read(tmp / "reports" / "findings-register.csv")
    tests.append(("the register is written back with its own columns only", back[0]["status"] == "decided" and "recommendation" not in back[0]))
    form, n = findings_form([dict(r) for r in rows], only={"4"})
    tests.append(("a finding can be put to the lead again by its number", n == 1 and form["items"][0]["key"] == "f__4"))
    pr, no = findings_problems([dict(r) for r in finds if r["status"] == "open"])
    tests.append(("a register that says nothing in plain words is not put to the lead: each finding needs `plain`, and one about the model `unchanged`",
                  sum("no `plain`" in x for x in pr) == 4 and sum("no `unchanged`" in x for x in pr) == 3 and len(no) == 3))
    (tmp / "runs").mkdir()
    write(tmp / "runs" / "run-log.csv", [{"run": "fit-1", "status": "superseded", "superseded_by": "fit-2"}, {"run": "fit-2", "status": ""}], ["run", "status", "superseded_by"])
    plain = [dict(finds[0], plain="Costs and benefits in later years count for less than the paper says. Over a lifetime that lowers the cost of treatment",
                  unchanged="The order of the strategies; survival and counts of events", rerun="every analysis", rerun_here="about 3 hours",
                  rerun_cluster="about 10 minutes", measured_on="fit-1"),
             dict(finds[1], plain="One table says per patient and shows the total for all patients"),
             dict(finds[2], plain="Deaths rise by 8% a year, and no source says so", unchanged="The base case", rerun="none", effect="extra cost 12", measured_on="fit-2"),
             dict(finds[4], plain="The option discount_rate is read twice", unchanged="Everything", recommendation="already",
                  recommendation_reason="the 3% rate chosen on 2 December does it")]
    pr, no = findings_problems(plain)
    tests.append(("with them it is; words from the code in a plain part are refused, as is a finding about the model said in one sentence with no number; "
                  "a finding with no rerun worked out is noted",
                  len(pr) == 3 and sum("finding 5" in x for x in pr) == 2 and any("discount_rate" in x for x in pr) and any("finding 3: `plain` is one sentence" in x for x in pr)
                  and len(no) == 1 and "finding 5" in no[0]))
    form, n = findings_form(plain, root=tmp)
    by = {i["key"]: i for i in form["items"]}
    f1 = by["f__1"]
    tests.append(("the entry's title is the first plain sentence; what happens carries the measured effect; the register's text is the technical detail",
                  f1["label"] == "Finding 1: Costs and benefits in later years count for less than the paper says"
                  and f1["plain"]["happens"].startswith("Over a lifetime that lowers the cost of treatment.") and "8,338" not in f1["plain"]["happens"]
                  and "as the register has it: extra cost 8,338 to 8,656" in f1["help"]
                  and "The code discounts at 3.5%" in f1["help"] and "3.5%" not in f1["label"] and "because the paper is the version of record" in f1["plain"]["asked"]
                  and f1["plain"]["unchanged"].startswith("The order of the strategies")))
    tests.append(("an effect measured on a run since replaced says so; one measured on a run in use does not",
                  "an earlier run of the model, which has since been replaced" in f1["plain"]["happens"] and "fit-1" not in f1["plain"]["happens"]
                  and "Measured on run fit-1, since replaced by run fit-2." in f1["help"] and "earlier run" not in by["f__3"]["plain"]["happens"]))
    tests.append(("\"Correct it\" says what it costs to run: which analyses, and how long here and on the cluster; \"none\" says nothing is run again; "
                  "a finding about reporting has no rerun and a standard line on what does not change",
                  f1["options"][0]["rerun"] == {"what": "every analysis", "here": "about 3 hours", "cluster": "about 10 minutes"}
                  and "rerun" not in by["f__3"]["options"][0] and "no analysis already run has to be run again" in by["f__3"]["options"][0]["detail"]
                  and "rerun" not in by["f__2"]["options"][0] and by["f__2"]["plain"]["unchanged"].startswith("The model and every result stay")))
    f5 = by["f__5"]
    rows5 = [dict(r) for r in plain]
    done, dec, fa = findings_apply(rows5, {"answers": {"f__5": {"value": ALREADY}}}, "2026-12-16")
    tests.append(("a finding already corrected by an earlier decision has that choice, selected, and confirming it marks it corrected with nothing to build",
                  f5["options"][0]["value"] == ALREADY and f5["recommended"] == ALREADY and len(f5["options"]) == 5 and len(by["f__1"]["options"]) == 4
                  and rows5[3]["status"] == "corrected" and "the 3% rate chosen on 2 December" in rows5[3]["decision"] and fa == []))
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    for name, ok in tests:
        print(("ok       " if ok else "PROBLEM  ") + name)
    good = all(ok for _, ok in tests)
    print("self-test:", "tables are put to the lead and the decisions written back as they should be" if good else "THE SELF-TEST FAILED")
    return 0 if good else 1


def main():
    if "--self-test" in sys.argv[1:]:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("table", choices=("null-tests", "findings"))
    ap.add_argument("command", choices=("form", "apply"))
    ap.add_argument("--id")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    nulls = a.table == "null-tests"
    path = ROOT / "reports" / ("null-tests.csv" if nulls else "findings-register.csv")
    form_id = a.id or ("null-tests" if nulls else "audit-decisions")
    if not path.exists():
        print(f"Not found: {path.relative_to(ROOT)}."); return 2
    rows, cols = read(path)
    key = "id" if nulls else "n"
    if any(not r.get(key) for r in rows) or len({r.get(key) for r in rows}) != len(rows):
        print(f"Not done: every row of {path.relative_to(ROOT)} needs its own `{key}`."); return 2
    spec_path = ROOT / "reports" / "forms" / f"{form_id}.json"
    if a.command == "form":
        only = {x.strip() for x in a.only.split(",") if x.strip()}
        if only - {r[key] for r in rows}:
            print("Not done: no row numbered " + ", ".join(sorted(only - {r[key] for r in rows}))); return 2
        spec, n = null_form(rows, form_id, a.all) if nulls else findings_form(rows, form_id, only)
        if not nulls and n:
            shown = [r for r in rows if (r["n"] in only if only else r.get("status", "").lower() == "open")]
            problems, notes = findings_problems(shown)
            if problems:
                print(f"Not written: {len(problems)} thing{'s' if len(problems) != 1 else ''} the lead could not decide on as written "
                      "(templates/findings-register-columns.md, `plain` and `unchanged`):\n  " + "\n  ".join(problems)); return 2
            for x in notes:
                print("NOTE  " + x)
        if not n:
            print("Nothing to decide: " + ("every null test has the lead's decision (--all asks again)." if nulls else
                                           "no finding is open (--only N asks about a finding again).")); return 0
        if finished(form_id) and not (a.all or only):
            print(f"Not written: the form {form_id} holds answers that were not applied or belong to an earlier round. Apply them "
                  f"(python tools/decide.py {a.table} apply), or give this round a name of its own (--id {form_id}-2)."); return 2
        spec_path.parent.mkdir(parents=True, exist_ok=True)
        spec_path.write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {spec_path.relative_to(ROOT)}: {n} to decide. Read it, then open it: python tools/form.py open {form_id}")
        return 0
    rec = finished(form_id)
    if not rec:
        print(f"Not applied: the lead has not finished the form {form_id} (Done not pressed)."); return 2
    today = k.now()[:10]
    if nulls:
        done, decisions, extra = null_apply(rows, rec, today, form_id)
        for_assistant = [f"the lead names a test that is not listed: \"{extra}\". Add it as a new row and ask about it (python tools/decide.py null-tests form --id {form_id}-2)"] if extra else []
    else:
        done, decisions, for_assistant = findings_apply(rows, rec, today, form_id)
    write(path, rows, cols)
    record(decisions, today, form_id)
    if k.log_started():
        for what, _, why in decisions:
            k.log_event("decision", what + (f". Reason: {why}" if why else ""), by="lead", ref=f"reports/forms/{form_id}.answers.json")
    (ROOT / "reports" / "forms" / f"{form_id}.answers.json").write_text(json.dumps(dict(rec, applied=k.now()), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Written to {path.relative_to(ROOT)}, decisions.md and the activity log:")
    for x in done:
        print("  " + x)
    for x in for_assistant:
        print("For the assistant: " + x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
