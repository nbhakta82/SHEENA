#!/usr/bin/env python3
"""Forms the lead fills in and signs in their browser, which save themselves into the project.

    python tools/form.py open gate1-question     open one form (reports/forms/gate1-question.json) in the browser
    python tools/form.py home                    open the project's page of all forms
    python tools/form.py list                    every form: not started, draft, signed (and which version), to sign again
    python tools/form.py fundamental gate2-structure --why "a module for brain tumors was added"
                                                 mark a signed gate to be signed again now, for a fundamental change
    python tools/form.py status gate1-question   the answers and comments; marks the comments as read by the assistant
    python tools/form.py propose gate1-question population "new wording" --why "your comment folded in"
    python tools/form.py withdraw gate1-question population    take that proposal back: the entry stands as before
    python tools/form.py answer new-parameters --words "go ahead with all of them" --recommended
    python tools/form.py answer audit-decisions --words "fix 3, keep 6" --set f__3="Correct it" --set f__6="Keep it ..."
                                                 write the lead's answers in from their words in the chat (below)
    python tools/form.py working "message"       the lead's pages show the assistant working on it ("" clears it)
    python tools/form.py wait gate3-plan         wait until the lead presses Done or signs; run it in the background
    python tools/form.py stop                    close the forms' page
    python tools/form.py --self-test

The assistant writes a form as a JSON file in reports/forms/ (the questions, its recommendation for each, and the
alternatives), then opens it. The lead sees a page in the SHEENA look, with the recommendations already chosen. Where
the assistant is unsure, nothing is chosen: its recommendation is labelled and the lead picks. Where it needs to know
something more, it asks a question with a free-text box under the answer. What the lead decided before is shown and not
asked again. Each entry shows whether it is done; the top says what is left before signing.

One page per project lists every form (the home page), with its state, and opens any of them. A signed form says when
and by whom it was signed and which version it is. Signing it again makes the next version; the earlier version is kept
(reports/forms/ID.vN.answers.json) and each change (old answer, new answer) is written to decisions.md and the activity log.

When a form is signed again (the lead, 28 December 2026: "unless there a fundamental change, forms only get resigned
before gate 5"):
  - before the release, only a fundamental change (the question, the model's structure, how the engine calculates, which
    model is of record) has its gate signed again at once: mark it with `fundamental`, then reopen. Every other change
    is put to the lead in the chat, and signing Gate 5 confirms it: the Gate 5 page lists what it confirms, and Gate 5
    also clears the marks on the other forms;
  - after the release (Gate 5 signed, kit_common.release_lock), no form is signed again while engine/ and inputs/ are
    as released; when they change, only Gate 5 is, and its page lists the changed files. `wait` makes the release
    (tools/release.py) as soon as Gate 5 is signed.

When the assistant has a change to suggest for one answer (a lead's comment folded in, a typing error corrected), it
puts the new wording in the form with `propose`: the entry shows it already chosen, marked "Proposed" with the reason,
and the signed answer below it, so the lead only checks and signs. Never put a change in another record only: signing
the form again writes the form's answers over the target document.
A form whose answers are the same as its last signed version cannot be signed again (there is nothing new to sign),
except when something has changed since that the signature confirms. Signing keeps a fingerprint of the target document;
if the document is edited afterwards, `list` and the form say so, and Gate 5 confirms it.

Before signing, the page asks for confirmation when the lead has written comments the assistant has not yet read
(`status` marks them read): a comment is a note to the assistant and does not change the answer it sits under. Signing
anyway is allowed; the comments are then listed in the record as unread at signing.

What a save writes:
  - reports/forms/ID.answers.json: the answers, the lead's comments, which recommendations were accepted, and, once
    signed, the signed answers with the version, the name and the time from the clock;
  - the activity log: the lead's answers and comments, as a prompt (they are the lead's words);
on signing, also:
  - the target file named in the form (for Gate 1, decision-problem.md): each row of its table, and the signature line.
    If the target is a page that a script builds, the builder must write those rows and the signature from the signed
    record (ID.answers.json, "signed"), or its next build removes them (AGENTS.md, "Numbers in text come from files");
  - sign-off.md: a row for the gate and version;
  - the activity log: the gate signed, as a decision by the lead, with what changed since the last version;
  - for a version after the first: decisions.md, one row per change; and, before the release, a mark on the later
    gates' forms that Gate 5 confirms.
A form cannot be signed while an answer is empty (an entry marked unsure has no answer until the lead picks one), a
question is unanswered, or an answer that asks for a note has none.

An answer that asks for a note. An option whose words end "(say what in the comment)", "(say who in the comment)",
"(say why in a comment)" and so on is complete only with a note from the lead. Write the option that way and the page
does the rest: the words in brackets are not shown in the option, which carries the label "Asks for a note"; when the
lead chooses it a box opens directly under it, named for what the brackets ask ("Say what (required)"); and the note
goes into the document's row with the answer. Begin the brackets with say, tell or write, and end them with "comment".

Notes to the assistant at signing. A comment under an entry, and the reply to a question under an entry that has its
own answer, are notes to the assistant: they do not change the entry. If the lead signs while one is new to the
assistant, a panel by the button gives two choices: "Sign as it stands" (the entries are signed as they are; the
assistant reads the notes afterwards) or "Send to the assistant first, unsigned" (nothing is signed; the assistant is
told, works the notes in and says when the form is ready). A note that the chosen answer itself asks for, and the
reply to an entry that is only a question, are the lead's answer and never raise the panel.

Answers given in the chat. A lead may answer in the chat instead of the page. `answer` writes those answers into the
form's record: --recommended gives every entry not yet answered the assistant's recommendation (an entry the assistant
did not choose for stays empty), --set KEY=VALUE one entry's answer, --note KEY=TEXT the note an answer asks for,
--reply KEY=TEXT the reply to a question. --words is required and holds the lead's message as they wrote it; it is
kept in the record ("chat") and the log, and each answer written this way is marked as given in the chat. A form that
is not a gate is then recorded as done once nothing is missing. A gate is never signed this way: its answers are
filled in and the lead signs in the page. Only the lead's own words count. If the software answers for a lead who is
not there (an automatic reply, an empty answer, "choose what you think best"), nothing has been decided: do not run
`answer`; go on only with what needs no decision, and ask again.

The three plain parts. An entry that asks the lead to decide about the model (a finding, a correction, a failed
check, a difference from a published result) carries "plain": {"happens": what happens to patients or to results, with
a number from a run; "asked": the one thing the lead is asked; "unchanged": what stays as it is whichever is chosen}.
The page shows the three under the entry's title, and the entry's "help" below them, closed, as "The technical
detail". All three are required once "plain" is there. `open` refuses a form whose plain parts hold words from the
code (a name with an underscore, a file name, a line number), and notes such words anywhere else the lead reads.

More information and an example. A decision about the model, or any entry the lead may not feel sure about, can carry
"explain": {"more": what the question means and why it matters, in plain words, "example": one worked example with real
numbers from the project, "ask": true (the default)}. The page shows a closed "More information and an example" under the
entry's title, so the lead can read it without leaving the form, and it ends by pointing to the last option. A choice entry with "explain" also gets the last option
"Explain this one to me first", which decides nothing: the form cannot be signed or sent as answered while it is the
answer; saving, Done or Sign then sends the question to the assistant at once (`wait` returns, `status` says what was
asked), and the assistant explains that entry in the chat with an example, asks again, and writes the answer the
lead gives in the chat (`answer`). Use it for every entry that a reader outside the field could not decide cold. Its words
are read by the lead, so the same plain-words check applies as to the plain parts.

What an option costs to run. An option that means running analyses again carries "rerun": {"what": which analyses,
"here": how long on this computer, "cluster": how long on the cluster (optional), "changes": what it changes, measured
where it can be (optional)}. The times come from timed runs (tools/time_report.py); where none has been timed, "here"
says so. The page shows it under the option. `open` notes an option that speaks of a rerun and has none.

A reply that belongs in the answer. Where an option's words end in a fact only the lead can give ("2020 US dollars,
price year {reply}"), put {reply} in the option and the question under the entry ("ask"): the page shows the place as
"(your answer to the question below)", the reply is written into the answer and the document's row, and it is part of
the answer, not a note to the assistant.

How the assistant learns the lead has finished. `python tools/form.py wait ID` returns when the lead presses Done,
signs, or sends the form back unsigned (and, when Gate 5 is signed, makes the release first). While a wait is running the page tells the lead "the assistant has been
told"; otherwise it says the assistant is not watching and gives a line to send in the chat. The tools the assistant
runs anyway (tools/log.py, tools/check.py) print a note for each form finished or signed that it has not yet read
with `status` (kit_common.form_news).

What the lead is shown of what is left. A bar at the foot of the page always says how many entries are left, with a
link to the next and a list of all of them, beside the buttons. Done and Approve and sign can always be pressed: pressed
too early they send nothing, say by the button what is missing, mark each unfinished entry in words, and put the
cursor in the first box to fill. The list of all forms says of each form how many entries still need the lead. A page
with answers that are not saved asks before it is left.

The form file (JSON):
  {"id": "gate1-question", "title": "The question", "gate": 1, "gate_name": "Question",
   "target": "decision-problem.md", "intro": "...", "placeholders": "none",
   "items": [{"key": "decision", "row": "Decision and decision-maker", "label": "Who decides what?",
              "help": "...", "type": "choice" | "multi" | "text" | "longtext",
              "options": ["...", {"value": "...", "detail": "..."}], "recommended": "..." (a list for multi),
              "other": true,
              "unsure": "why the assistant is unsure: its recommendation is labelled but not chosen, and the lead picks",
              "ask": {"question": "a question whose answer the assistant needs", "suggestion": "an optional suggested answer"},
              "fixed": "decided at set-up (shown, not asked again)", "optional": true}],
   (a "fixed" entry shows its value from "recommended" and writes it to its row; "fixed" is only the note beside it)
   "figures": [{"file": "reports/structure-current-practice.svg", "caption": "..."}]}
"optional" lets the form be signed with that answer empty. "show_if": {"key": "have", "value": ["Yes"]} shows an item only
while another item's answer is one of those values; a hidden item needs no answer. A "files" item is a box the lead drops files on (or picks them):
each is copied into the project, in the item's "folder" (inputs/from-lead/ unless named; "shared/papers" for papers
under a publisher's copyright, which are then kept on this computer only: not saved with versions, not part of what
the full check fingerprints), and its answer is the list of
copies. A "folders" item lets the lead point to folders instead: "Choose a folder" opens the computer's own folder
chooser (on a Mac; several may be chosen at once), or a location can be pasted (a network address such as
smb://server/share/folder is kept as given). Nothing is copied: the answer is the list of folders, each shown with its
number of files and size, and the assistant then reads them (tools/legacy_files.py inventory) and copies only what is
needed. "figures" are pictures shown in the form's introduction; they must be in reports/ or inputs/.
"documents": [{"file": "reports/validation-report.pdf", "label": "The validation report"}] puts a link to each on the form:
whatever the lead is asked to sign or to read (a report printed with tools/print_pages.py, the dashboard, the workbook)
is opened from the form, not named as a path. In reports/, inputs/ or runs/; a .pdf, .html, .md, .txt, .csv or .xlsx, or
a picture (.svg, .png, .jpg, .gif, .webp) that is to be opened full size rather than shown in the form.
"row" is the label of the target table's row that the answer fills; leave it out for an answer that only goes to the log.
"key_decision": true marks a choice a reader of the model must know: when the form is finished or signed, the answer is
logged as a key decision (tools/log.py decision --key), which the methods text lists.
An option marked "not_done": true says the work is to be done before the signature ("Do one of them first"): signing
with it chosen asks once, with the same two choices as for unread notes, and the record keeps "signed_with_work_to_do".
An option of a choice can carry its own pictures, {"value": "...", "figures": [{"file": "...", "caption": "..."}]}, shown
under that option: put a picture with the choice it illustrates, not in the introduction, so pictures of different
options are never shown side by side unexplained.
"sources": "reports/structure-sources.csv" names the table of sources (n, citation, doi_or_url, kind, checked); the page
lists, with links, only those this form cites by number (S1, S2) in its text.
An item with "ask" and no "recommended" answer is a question only: no answer box, the lead's reply is the answer.
"builder": "reports/build_validation_report.py" names the script that builds the target page. Signing then writes the
signed rows, runs the builder twice and keeps the page's fingerprint after it; if the two builds differ, or the second
lost the signature, the record and the log say so (the builder prints something that changes, and every rebuild would
put the signature out of date).
"supersedes": ["id", ...] names the earlier forms this one replaces (a plan replaced by a method page, a gate signed again
on a new document). The home page folds them under "Earlier forms", each with the form that replaced it, and `list` prints
them last; nothing is moved or deleted, and an earlier form's answers and signature stay as they were.
"part_of": N marks a form that is a step within gate N without being signed itself (for example what the lead already
has, before the Gate 2 draft); it is shown under that gate. "next" is what the page tells the lead happens after Done.
While the assistant works between forms, `form.py working "Searching published models"` shows a spinner and that message
on every page the lead has open (they check every few seconds); `form.py working ""` clears it, and `form.py open`
replaces it with "Ready for you" and a link to the form.
The page of all forms opens with where the project stands: the gates signed and the gate it is at.
A form without "gate" is not signed: its page has "Save for later" and "Done: send to the assistant", which needs every
answer that is not optional and records the form as done (a later draft makes it a draft again). The signature is a typed name: it records who approved, it does not
prove it. Nothing is sent anywhere: the page is served by this computer to this computer only, needs the link the
assistant opened, and closes after three hours unused, but not while a form the assistant opened has not been saved by
the lead since (up to seven days): a form left open "for the morning" still works in the morning. The link stays the
same for the project (reports/forms/.address.json), so a tab the lead keeps open works again as soon as the page is
started again (any form.py open or home starts it).
Uses only the Python standard library.
"""
import argparse
import functools
import json
import os
import re
import secrets
import urllib.parse
import urllib.request
import subprocess
import sys
import threading
import time
import types
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORMS = ROOT / "reports" / "forms"
SERVER = FORMS / ".server.json"
WORK = FORMS / ".working.json"           # what the assistant is doing now, or the form it has just made ready
SESSIONS = FORMS / ".sessions.json"      # which chat's session opened each form (tools/log.py, --session)
WAITING = ("your answers are saved; waiting for the assistant to start on them. If this has not changed within a minute, "
           "tell the assistant in your chat window that you pressed Done.")
LISTENING = {}                           # in the page's server: {form: when a `wait` of the assistant's last said it is listening}
LISTEN_SECONDS = 15                      # a `wait` says so every 5 seconds; silent for longer than this, it is taken to have gone
IDLE_HOURS = 3
OPENED = FORMS / ".opened.json"          # forms the assistant opened for the lead, with when: the page stays up while one waits
WAIT_DAYS = 7
ID = re.compile(r"^[A-Za-z0-9_-]+$")
GATES = {1: "Question", 2: "Structure", 3: "Evidence", 4: "Validation", 5: "Release"}
TYPES = ("choice", "multi", "text", "longtext", "files", "folders")
UPLOAD_MB = 200
SHOWN = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
         ".webp": "image/webp", ".pdf": "application/pdf"}
# what a form's "documents" may be: the page the lead is asked to sign or to read, opened from the form in a new tab
DOCS = {".pdf": "application/pdf", ".html": "text/html; charset=utf-8", ".htm": "text/html; charset=utf-8", ".md": "text/html; charset=utf-8",      # .md is shown as a page (md_page)
        ".txt": "text/plain; charset=utf-8", ".csv": "text/csv; charset=utf-8",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}


def inside(rel, *tops):
    """The path in the project if `rel` lies in one of the folders `tops`, else None."""
    try:
        t = (ROOT / rel).resolve()
    except (OSError, ValueError):
        return None
    return t if any(t.is_relative_to((ROOT / top).resolve()) for top in tops) else None


def safe_name(name):
    n = re.sub(r"[^A-Za-z0-9 ._()-]", "_", Path(str(name).replace("\\", "/")).name).strip(" .") or "file"
    if len(n) > 120:                                   # a long name is cut in its middle part, never in its ending (".pdf")
        stem, dot, ext = n.rpartition(".")
        n = (stem[:120 - len(ext) - 1] + "." + ext) if dot and 0 < len(ext) <= 8 else n[:120]
    return n


def kc():
    sys.path.insert(0, str(ROOT / "tools"))
    import kit_common
    return kit_common


def spec_path(form_id):
    p = Path(form_id)
    if p.suffix == ".json":
        return p if p.is_absolute() else ROOT / p
    if not ID.match(form_id):
        raise ValueError(f"not a form id: {form_id}")
    return FORMS / f"{form_id}.json"


def all_specs():
    out = []
    for p in sorted(FORMS.glob("*.json")) if FORMS.exists() else []:
        if p.name.endswith(".answers.json") or p.name.startswith("."):
            continue
        try:
            out.append(load_spec(p))
        except (ValueError, json.JSONDecodeError):
            continue
    return sorted(out, key=lambda s: (s.get("gate") or s.get("part_of") or 99, 1 if s.get("gate") else 0, s["title"]))


def gate_of(spec):
    return spec.get("gate") or spec.get("part_of")


def replaced_by(specs):
    """{id of an earlier form: the form that replaces it}, from a form's "supersedes": [ids]. Nothing is moved or deleted: the
    earlier form, its answers and any signature stay as they are; the pages only fold it away under 'Earlier forms'."""
    ids = {sp["id"] for sp in specs}
    out = {}
    for sp in specs:
        for old in sp.get("supersedes") or []:
            if old in ids and old != sp["id"]:
                out.setdefault(old, sp)
    return {old: new for old, new in out.items() if (out.get(new["id"]) or {}).get("id") != old}      # two forms naming each other: neither is folded away


def where(specs):
    """Where the project stands: the gates signed and the gate it is at, and what waits for the lead there."""
    recs = {sp["id"]: read_answers(sp) for sp in specs}
    lock = kc().release_lock()
    signed = sorted({sp["gate"] for sp in specs if sp.get("gate") and (recs[sp["id"]] or {}).get("signed")
                     and not pending(sp, recs[sp["id"]], lock)[0]})
    now = next((g for g in range(1, 6) if g not in signed), None)
    parts = []
    if signed:
        parts.append("Signed: " + ", ".join(f"Gate {g} ({GATES.get(g, '')})" for g in signed) + ".")
    if now is None:
        return " ".join(parts + ["Every gate is signed."]), []
    parts.append(f"You are at <b>Gate {now}, {GATES.get(now, '')}</b>.")
    waiting, done, again = [], [], []
    folded = replaced_by(specs)
    for sp in specs:
        if gate_of(sp) != now or sp["id"] in folded:
            continue
        r = recs[sp["id"]] or {}
        if r.get("signed") and pending(sp, r, lock)[0]:
            again.append(sp["title"])
        else:
            (done if r.get("done") or r.get("signed") else waiting).append(sp["title"])
    if again:
        parts.append("Waiting for you to sign again: " + ", ".join(again) + ".")
    if waiting:
        parts.append("Waiting for you: " + ", ".join(waiting) + ".")
    elif done and not again:
        parts.append("You have finished " + ", ".join(done) + ". The assistant is preparing the next form for this gate; nothing is needed from you until it opens.")
    elif not again:
        parts.append("The assistant is preparing the form for this gate; nothing is needed from you until it opens.")
    return " ".join(parts), signed


ITEM_FIELDS = {"key", "row", "label", "type", "help", "options", "other", "recommended", "unsure", "ask", "fixed", "optional", "show_if",
               "folder", "ask_only", "plain", "explain", "key_decision"}
EXPLAIN_FIRST = "Explain this one to me first"      # the option every entry with "explain" ends with; it decides nothing
PLAIN = (("happens", "What happens"), ("asked", "What you are asked"), ("unchanged", "What does not change"))
RERUN = ("what", "here", "cluster", "changes")
REPLY_MARK = "{reply}"                   # in an answer: where the lead's reply to the question below is written in
MEANT = {"question": "ask", "default": "recommended", "value": "recommended", "choices": "options", "note": "help", "detail": "help", "required": "optional"}


def load_spec(path):
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    for f in ("id", "title", "items"):
        if f not in spec:
            raise ValueError(f"the form has no '{f}'")
    if not ID.match(spec["id"]):
        raise ValueError("the form's id may hold only letters, digits, - and _")
    keys = [i.get("key") for i in spec["items"]]
    if None in keys or len(set(keys)) != len(keys):
        raise ValueError("every item needs its own 'key'")
    if "supersedes" in spec and not (isinstance(spec["supersedes"], list) and all(isinstance(x, str) and ID.match(x) for x in spec["supersedes"])):
        raise ValueError("'supersedes' is a list of the ids of the earlier forms this one replaces")
    for i in spec["items"]:
        for f in sorted(set(i) - ITEM_FIELDS):           # a misspelt field would be passed over: the lead would not be asked
            import difflib
            near = MEANT.get(f) or (difflib.get_close_matches(f, sorted(ITEM_FIELDS), 1) or [""])[0]
            raise ValueError(f"item {i.get('key')}: unknown field '{f}'" + (f" (did you mean '{near}'?)" if near else "")
                             + "; the fields of an item are " + ", ".join(sorted(ITEM_FIELDS - {"ask_only"})))
        i.setdefault("type", "text")
        if i["type"] not in TYPES:
            raise ValueError(f"item {i['key']}: type must be one of " + ", ".join(TYPES))
        if i["type"] == "files":
            i.setdefault("folder", "inputs/from-lead")
            if not inside(i["folder"], "inputs", "reports", "shared"):      # shared/: on this computer only (papers under copyright)
                raise ValueError(f"item {i['key']}: the folder must be in inputs/, reports/ or shared/")
        i["options"] = [o if isinstance(o, dict) else {"value": o} for o in i.get("options", [])]
        if "plain" in i:                               # the three plain parts of an entry that asks for a decision about the model
            pl = i["plain"]
            if not (isinstance(pl, dict) and set(pl) == {n for n, _ in PLAIN} and all(isinstance(v, str) and v.strip() for v in pl.values())):
                raise ValueError(f"item {i['key']}: 'plain' needs three parts in plain words, each filled in: \"happens\" (what happens to "
                                 "patients or to results, with a number from a run), \"asked\" (the one thing the lead is asked) and "
                                 "\"unchanged\" (what stays as it is whichever is chosen). The technical detail goes in 'help'")
        if "explain" in i:                             # more information and an example, for an entry the lead may not feel sure about
            ex = i["explain"]
            if not (isinstance(ex, dict) and set(ex) <= {"more", "example", "ask"} and all(isinstance(ex.get(n), str) and ex[n].strip() for n in ("more", "example"))):
                raise ValueError(f"item {i['key']}: 'explain' needs \"more\" (what the question means and why it matters) and \"example\" "
                                 "(one worked example, with numbers from the project), both in plain words; it may have \"ask\": false to leave out the "
                                 f"last option '{EXPLAIN_FIRST}'")
            if i["type"] == "choice" and ex.get("ask", True) and not any(o["value"] == EXPLAIN_FIRST for o in i["options"]):
                i["options"].append({"value": EXPLAIN_FIRST, "detail": "Nothing is decided yet. The assistant explains this one in the chat, with an example, and asks you again."})
        for o in i["options"]:
            if "rerun" in o:                           # what choosing this option costs in computing, said beside the option
                r = o["rerun"]
                if not (isinstance(r, dict) and set(r) <= set(RERUN) and all(isinstance(v, str) for v in r.values())
                        and r.get("what", "").strip() and r.get("here", "").strip()):
                    raise ValueError(f"item {i['key']}, option {o.get('value')}: 'rerun' needs \"what\" (which analyses are run again) and "
                                     "\"here\" (how long on this computer, from a timed run: tools/time_report.py; or that it has not been "
                                     "timed), and may have \"cluster\" (how long there) and \"changes\" (what it changes, measured where it can be)")
            for f in o.setdefault("figures", []):
                if not (isinstance(f, dict) and f.get("file") and inside(f["file"], "reports", "inputs")):
                    raise ValueError(f"item {i['key']}, option {o['value']}: each figure needs a 'file' in reports/ or inputs/")
        i.setdefault("other", True)
        i["ask_only"] = ask_only(i)
        if "ask" in i and not (isinstance(i["ask"], dict) and i["ask"].get("question")):
            raise ValueError(f"item {i['key']}: 'ask' needs a 'question'")
        if i.get("fixed") and i.get("recommended") in (None, "", []):   # signing would write an empty row over the target
            raise ValueError(f"item {i['key']}: a 'fixed' entry needs its value in 'recommended'; 'fixed' is only the note "
                             "on when it was decided (for example \"decided at set-up\")")
        if i["type"] == "multi" and not isinstance(i.get("recommended", []), list):
            i["recommended"] = [i["recommended"]]
    for i in spec["items"]:
        c = i.get("show_if")
        if c is not None:
            if not (isinstance(c, dict) and c.get("key") in keys and c.get("key") != i["key"]):
                raise ValueError(f"item {i['key']}: 'show_if' needs the 'key' of another item")
            c["value"] = c["value"] if isinstance(c.get("value"), list) else [c.get("value")]
    if spec.get("sources"):
        src = inside(spec["sources"], "reports", "inputs")
        if not (src and src.is_file()):
            raise ValueError("'sources' must name a table in reports/ or inputs/")
        import csv
        with src.open(newline="", encoding="utf-8-sig") as f:
            rows = [{k: r.get(k, "") for k in ("n", "citation", "doi_or_url", "kind", "checked")} for r in csv.DictReader(f)]
        text = json.dumps({k: v for k, v in spec.items() if k != "sources"}, ensure_ascii=False)
        spec["source_rows"] = [r for r in rows if r["n"] and re.search(r"\b" + re.escape(r["n"]) + r"\b", text)]   # only what this form cites
        for r in spec["source_rows"]:                  # a source not looked up supports nothing (playbooks/2-structure.md)
            r["unchecked"] = not r["checked"].strip() or r["checked"].strip().lower().startswith("not checked")
        prefixes = {re.match(r"[A-Za-z]+", r["n"]).group(0) for r in rows if re.match(r"[A-Za-z]+\d+$", r["n"])}
        have = {r["n"] for r in rows}
        spec["source_missing"] = sorted({m for pre in prefixes for m in re.findall(r"\b" + re.escape(pre) + r"\d+\b", text)} - have,
                                        key=lambda n: (len(n), n))
    for f in spec.setdefault("figures", []):
        if not (isinstance(f, dict) and f.get("file") and inside(f["file"], "reports", "inputs")):
            raise ValueError("each figure needs a 'file' in reports/ or inputs/")
    for d in spec.setdefault("documents", []):          # what the lead is asked to sign or read: a link on the form, never only a path in its words
        f = inside(d.get("file", ""), "reports", "inputs", "runs") if isinstance(d, dict) else None      # runs/: a run's summary the lead is asked to read
        if not f or f.suffix.lower() not in set(DOCS) | set(SHOWN):      # a picture (.svg, .png) is a document too: a drawing the lead is asked to read
            raise ValueError("each document needs a 'file' in reports/, inputs/ or runs/ that is one of " + ", ".join(sorted(set(DOCS) | set(SHOWN))) + " (and may have a 'label')")
        if not f.is_file():
            raise ValueError(f"the form names the document {d['file']}, which does not exist yet: make it first")
    shown = [f["file"] for f in spec["figures"]] + [f["file"] for i in spec["items"] for o in i["options"] for f in o["figures"]]
    twice = sorted({f for f in shown if shown.count(f) > 1})
    if twice:                                          # one picture shown twice reads as two different things
        raise ValueError("a picture is shown more than once: " + ", ".join(twice) + ". Show it once and refer to it in words")
    return spec


def md_page(f):
    """A Markdown document opened from a form, shown as a page with its tables laid out (tools/print_pages.py), never as
    raw text: the lead could not read a results table sent as Markdown (Global Childhood Cancer, 17 December 2026)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import print_pages
    except ImportError:                                # a project without the printing tool: the text, readable, as it is
        body = f.read_text(encoding="utf-8", errors="replace").replace("&", "&amp;").replace("<", "&lt;")
        return f"<!DOCTYPE html><meta charset=utf-8><pre style='white-space:pre-wrap;font:14px/1.5 monospace;margin:24px'>{body}</pre>".encode("utf-8")
    css = "body{max-width:980px;margin:24px auto;padding:0 20px}table{display:block;overflow-x:auto;max-width:100%}"
    title = f.stem.replace("&", "&amp;").replace("<", "&lt;")
    return print_pages.page(f.read_text(encoding="utf-8", errors="replace"), title, bases=(f.parent, ROOT), extra_css=css).encode("utf-8")


def describe_folder(path):
    """A folder the lead pointed to, with its number of files and size (counted up to 20,000 files), or why it cannot be used."""
    p = path.strip().strip('"').strip("'")
    if not p:
        return {"ok": False, "message": "No location given."}
    if p.startswith("smb://") or p.startswith("\\\\"):    # a network address: kept as given; it may not be connected now
        return {"ok": True, "folder": {"path": p, "note": "network location, kept as given"}}
    d = Path(os.path.expanduser(p))
    if not d.is_dir():
        return {"ok": False, "message": f"No folder at {p}. Check the location, or use Choose a folder."}
    n = size = 0
    for root, dirs, files in os.walk(d):
        dirs[:] = [x for x in dirs if not x.startswith(".")]
        for name in files:
            n += 1
            try:
                size += (Path(root) / name).stat().st_size
            except OSError:
                pass
            if n >= 20000:
                break
        if n >= 20000:
            break
    note = f"{'20,000 or more' if n >= 20000 else f'{n:,}'} files, {size / 2**20:,.1f} MB"
    return {"ok": True, "folder": {"path": str(d.resolve()), "note": note}}


def choose_or_check_folder(op, body):
    """op "choose": open the computer's folder chooser (macOS) and describe each folder chosen; op "check": describe a pasted location."""
    if op == "check":
        return describe_folder(body)
    if op != "choose":
        return {"ok": False, "message": "Not allowed."}
    if sys.platform != "darwin":
        return {"ok": False, "message": "The folder chooser works on a Mac only here: paste the folder's location instead."}
    script = ('tell application "System Events"\nactivate\nset fs to choose folder with prompt "Choose the folder or folders '
              'to point the assistant to" with multiple selections allowed\nend tell\nset out to ""\nrepeat with f in fs\n'
              'set out to out & POSIX path of f & linefeed\nend repeat\nreturn out')
    r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    if r.returncode != 0:
        return {"ok": False, "message": "No folder chosen." if "-128" in r.stderr else f"The folder chooser could not open: {r.stderr.strip()[:200]}"}
    found = [describe_folder(x) for x in r.stdout.splitlines() if x.strip()]
    return {"ok": True, "folders": [x["folder"] for x in found if x["ok"]]}


def answers_path(spec):
    return FORMS / f"{spec['id']}.answers.json"


def read_answers(spec):
    p = answers_path(spec)
    if not p.exists():
        return None
    rec = json.loads(p.read_text(encoding="utf-8"))
    if rec.get("status") == "signed" and "signed_by" in rec and "signed" not in rec:     # a record from the first design
        rec["signed"] = {"version": 1, "by": rec.pop("signed_by"), "at": rec.pop("signed_at"), "answers": rec["answers"]}
    rec.pop("status", None)
    return rec


def write_answers(spec, rec):
    FORMS.mkdir(parents=True, exist_ok=True)
    answers_path(spec).write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def as_text(v):
    if isinstance(v, list):                            # a folders answer holds {"path", "note"} for each folder
        return "; ".join(x.get("path", "") if isinstance(x, dict) else str(x) for x in v)
    return str(v or "")


def entry_text(a):
    a = a or {}
    value, reply = as_text(a.get("value")), (a.get("reply") or "").strip()
    if reply and reply.lower() == value.strip().lower():   # the reply repeats the answer: say it once
        reply = ""
    if not value.strip():                                  # a question only: the lead's reply is the whole answer
        return reply
    if REPLY_MARK in value:                                # the answer has a place for the reply: it is written there, and is part of the answer
        return value.replace(REPLY_MARK, reply or "(not answered yet)")
    return value + (f" — {reply}" if reply else "")


def row_text(a):
    """What a signed answer puts in its row of the document. An answer that asks for its reason in the comment ("Not
    reviewed (say why in a comment)") takes the comment with it: the document then holds the reason the lead signed,
    not only the choice."""
    a = a or {}
    text, why = entry_text(a), (a.get("comment") or "").strip()
    text = re.sub(r"^Other:\s*", "", NEEDS_COMMENT.sub("", text)).strip()      # the form's own words (the hint, "Other:") are not the lead's answer
    return text + (f": {why}" if why and needs_comment(a.get("value")) else "")


def lead_saved(rec):
    """Has the lead saved this form in the page? (A record can also exist because the assistant proposed an answer or
    wrote answers in from the chat; an entry missing from such a record is not new to the lead.)"""
    return bool(rec) and any(isinstance(a, dict) and not (a.get("proposed") or a.get("said_in_chat") or a.get("fixed"))
                             for a in (rec.get("answers") or {}).values())


def with_new(spec, ans, mark=False):
    """The saved answers, and for each entry they do not hold, the answer its page shows: the assistant's
    recommendation, or nothing where the assistant has not chosen. mark: the lead saved the form before the entry was
    added, so it is marked "new" to tell it apart from an answer the lead gave."""
    out = dict(ans or {})
    for i in spec["items"]:
        if i["key"] not in out and not i.get("fixed"):
            out[i["key"]] = {"value": ("" if i["type"] != "multi" else []) if i.get("unsure") else i.get("recommended", "")}
            if mark:
                out[i["key"]]["new"] = True
    return out


def unsigned_changes(spec, rec):
    if not rec or not rec.get("signed"):
        return False
    return any(entry_text(rec["answers"].get(i["key"])) != entry_text(rec["signed"]["answers"].get(i["key"]))
               for i in spec["items"] if not i.get("fixed"))


def document_changed(spec, rec):
    """The form's target document no longer matches the fingerprint kept when it was signed (edited after signing)."""
    s = (rec or {}).get("signed") or {}
    if not s.get("target_sha") or not spec.get("target"):
        return False
    doc = ROOT / spec["target"]
    return not doc.is_file() or kc().text_sha(doc) != s["target_sha"]


def pending(spec, rec, lock="ask"):
    """(why this signed form must be signed again now, what signing Gate 5 will confirm). Before the release only a
    fundamental change (form.py fundamental) needs a gate signed again at once; every other change waits for Gate 5.
    After it only Gate 5, and only when the engine or inputs changed (kit_common.release_lock)."""
    if not rec or not rec.get("signed"):
        return [], []
    lock = kc().release_lock() if lock == "ask" else lock
    if lock is not None:
        if spec.get("gate") == 5 and lock["changed"]:
            return [f"the engine or inputs changed since the release ({', '.join(lock['changed'][:3])}"
                    f"{' and more' if len(lock['changed']) > 3 else ''})"], []
        return [], []
    review = rec.get("needs_review") or []
    now = [r["because"] for r in review if r.get("fundamental")]
    later = [f"{r['because']} changed" for r in review if not r.get("fundamental")]
    if document_changed(spec, rec):
        later.append(f"{spec['target']} was edited")
    if spec.get("gate") == 5:                          # nothing later confirms Gate 5
        return now + later, []
    return now, later


def to_confirm():
    """What signing Gate 5 confirms: the changes made since the other forms were signed, and since the release."""
    lock = kc().release_lock()
    if lock is not None:
        return [f"{f} changed since the release" for f in lock["changed"]]
    out = []
    for spec in all_specs():
        if spec.get("gate") == 5:
            continue
        rec = read_answers(spec)
        now, later = pending(spec, rec, None)
        name = f"Gate {spec['gate']} ({spec.get('gate_name', spec['title'])})" if spec.get("gate") else spec["title"]
        out += [f"{name}: {x}" for x in later] + [f"{name}: {x} (a fundamental change, not yet signed again)" for x in now]
    return out


def state(spec, rec, lock="ask"):
    """One line for the home page and `list`."""
    if not rec:
        return "not started"
    if rec.get("done") and not rec.get("signed"):
        return f"done, sent to the assistant {rec['done'][:16].replace('T', ' ')}"
    if not rec.get("signed"):
        return f"draft, saved {rec['saved'][:16].replace('T', ' ')}"
    g = rec["signed"]
    s = f"signed, version {g['version']}, {g['at'][:10]} by {g['by']}"
    if unsigned_changes(spec, rec):
        s += "; changes since then not signed"
    now, later = pending(spec, rec, lock)
    if now:
        s += "; SIGN AGAIN (" + "; ".join(now) + ")"
    if later:
        s += "; confirmed at Gate 5 (" + "; ".join(later) + ")"
    return s


def ask_only(i):
    """A question with no answer of its own to fill in: the lead's reply is the answer."""
    return bool(i.get("ask")) and "recommended" not in i and i["type"] in ("text", "longtext")


def shown(i, ans):
    c = i.get("show_if")
    if not c:
        return True
    v = (ans.get(c["key"]) or {}).get("value")
    return any(x in c["value"] for x in (v if isinstance(v, list) else [v]))


def problems_for_signing(spec, ans):
    out = []
    for i in spec["items"]:
        if i.get("fixed") or not shown(i, ans):
            continue
        a = ans.get(i["key"], {})
        name = i.get("label", i["key"])
        if not as_text(a.get("value")).strip() and not i.get("optional") and not ask_only(i):
            out.append(f"{name}: " + ("your choice is needed" if i.get("unsure") else "no answer"))
        if i.get("ask") and not (a.get("reply") or "").strip():
            out.append(f"{name}: the question is not answered")
        if needs_comment(a.get("value")) and not (a.get("comment") or "").strip():
            out.append(f"{name}: the answer asks you to say why or what in the comment")
        if asked_to_explain(a):
            out.append(f"{name}: you asked for an explanation first; the assistant explains it and asks again")
    return out


def asked_to_explain(a):
    return EXPLAIN_FIRST in [x for x in (a.get("value") if isinstance(a.get("value"), list) else [a.get("value")])]


def entries_left(spec, rec):
    """How many entries of a form still need the lead, counted as its page counts them. Before anything is saved each
    entry stands at the assistant's recommendation, and an entry the assistant has not chosen for stands empty."""
    ans = (rec or {}).get("answers")
    if ans is None:
        ans = {i["key"]: {"value": "" if i.get("unsure") else i.get("recommended", "")} for i in spec["items"]}
    n = 0
    ans = with_new(spec, ans)
    for i in spec["items"]:
        if i.get("fixed") or not shown(i, ans):
            continue
        a = ans.get(i["key"], {})
        n += bool((not as_text(a.get("value")).strip() and not i.get("optional") and not ask_only(i))
                  or (i.get("ask") and not (a.get("reply") or "").strip())
                  or (needs_comment(a.get("value")) and not (a.get("comment") or "").strip())
                  or asked_to_explain(a))
    return n


NEEDS_COMMENT = re.compile(r"\((?:say|tell|write)[^)]*comment\)", re.I)


def needs_comment(value):
    """An answer such as "Something is wrong (say what in the comment)" is only complete with a comment."""
    return any(NEEDS_COMMENT.search(str(v)) for v in ([value] if not isinstance(value, list) else value) if v)


def said_to_assistant(a):
    """What the lead wrote to the assistant under an entry: the comment, and the answer to a question the assistant asked.
    Neither changes the entry's own answer until the assistant has worked it in (`propose`)."""
    a = a or {}
    return "\n".join(x for x in ((a.get("comment") or "").strip(), (a.get("reply") or "").strip()) if x)


def note_to_assistant(i, a):
    """What the lead wrote under an entry that is a note to the assistant and no part of the entry's own answer: a
    comment, unless the answer chosen asks for it (it is then the answer's own words and goes into the document with
    it); and the reply to a question, unless the entry is only that question (the reply is then the whole answer) or
    the answer has a place for it ("{reply}": the reply is then written into the answer)."""
    a = a or {}
    comment = "" if needs_comment(a.get("value")) else (a.get("comment") or "").strip()
    reply = "" if ask_only(i) or REPLY_MARK in as_text(a.get("value")) else (a.get("reply") or "").strip()
    return "\n".join(x for x in (comment, reply) if x)


def not_done_answers(spec, ans):
    """The entries whose chosen answer says the work is to be done before the signature (an option marked "not_done":
    "Have it reviewed again before I sign", "Do one of them first"). Signing over one is allowed, after the page has
    said so plainly: one project's lead signed Gate 4 with "Fix it before signing" chosen."""
    out = []
    for i in spec["items"]:
        v = (ans.get(i["key"]) or {}).get("value")
        chosen = v if isinstance(v, list) else [v]
        if shown(i, ans) and any(o.get("not_done") and o["value"] in chosen for o in i.get("options", [])):
            out.append(i.get("label") or i.get("row") or i["key"])
    return out


def unread_comments(spec, rec, ans):
    """Notes to the assistant (note_to_assistant) that are new to it: not what it last read
    (`status`), and not already in the signed version (one carried over from a signed version was there when that
    version was signed, and was dealt with then). An answer to a question counts because the entry above it still holds
    the assistant's wording until the assistant has worked the answer in: signed unread, the two can disagree."""
    rec = rec or {}
    read = rec.get("comments_read", {})
    signed = (rec.get("signed") or {}).get("answers", {})
    out = []
    for i in spec["items"]:
        a = ans.get(i["key"])
        c, was = note_to_assistant(i, a), read.get(i["key"], "")
        # read: as the note stands, or (a record written before notes and answers were told apart) with the answer's own words
        if c and was not in (c, said_to_assistant(a)) and c != note_to_assistant(i, signed.get(i["key"])):
            out.append(i.get("label") or i.get("row") or i["key"])
    return out


def changes_between(spec, old, new):
    out = []
    for i in spec["items"]:
        if i.get("fixed"):
            continue
        a, b = entry_text(old.get(i["key"])), entry_text(new.get(i["key"]))
        if a != b:
            out.append(f'{i.get("row") or i.get("label") or i["key"]}: "{a}" became "{b}"')
    return out


def summary(spec, ans, changed_only=False):
    lines = []
    for i in spec["items"]:
        a = ans.get(i["key"], {})
        if not shown(i, ans):                          # hidden by another answer: not part of what the lead said
            continue
        accepted = a.get("value") == i.get("recommended")
        if i.get("fixed"):
            lines.append(f"{i.get('row') or i.get('label') or i['key']}: {as_text(a.get('value') or i.get('recommended'))} ({i['fixed']})")
            continue
        if changed_only and accepted and not a.get("comment"):
            continue
        s = f"{i.get('row') or i.get('label') or i['key']}: {as_text(a.get('value'))}"
        if ask_only(i):                                # a question only: the reply is the answer
            lines.append(f"{i.get('row') or i.get('label') or i['key']}: " + ((a.get("reply") or "").strip() or "(not answered)"))
            continue
        if "recommended" not in i:
            s += " (left empty)" if not as_text(a.get("value")).strip() else " (the lead's answer)"
        elif not as_text(a.get("value")).strip():       # nothing chosen yet (an entry marked unsure), or emptied
            s += "(not chosen yet)" if i.get("unsure") else "(left empty)"
        else:
            s += (" (recommendation accepted)" if accepted else
                  " (the assistant's proposal, accepted)" if a.get("accepted_proposal") else " (changed by the lead)")
        if a.get("new"):
            s += " (an entry added after the lead last saved: the lead has not seen it)"
        if a.get("said_in_chat"):
            s += " (from the lead's words in the chat)"
        if a.get("reply") and i.get("ask"):
            s += f' — asked "{i["ask"]["question"]}", answered "{a["reply"]}"'
        if a.get("comment"):
            s += f' — comment: "{a["comment"]}"'
        lines.append(s)
    return lines


def target_problems(spec):
    """What would stop signing from filling the target: checked before anything is written, so a signature is never half done."""
    if not spec.get("target"):
        return []
    target = ROOT / spec["target"]
    if not target.is_file():
        return [f"the target {spec['target']} does not exist"]
    t = target.read_text(encoding="utf-8")
    return [f"{spec['target']} has no row '{i['row']}' (a table row: | {i['row']} | ... |)" for i in spec["items"]
            if i.get("row") and not re.search(r"^\|[ \t]*" + re.escape(i["row"]) + r"[ \t]*\|.*\|[ \t]*$", t, re.M)]


def fill_target(spec, ans, name, when):
    target = ROOT / spec["target"]
    t = target.read_text(encoding="utf-8")
    for i in spec["items"]:
        if not i.get("row"):
            continue
        val = "; ".join(x.strip() for x in row_text(ans.get(i["key"])).replace("|", "/").splitlines() if x.strip())      # lines stay apart in a table's one-line cell
        pat = re.compile(r"^\|[ \t]*" + re.escape(i["row"]) + r"[ \t]*\|.*\|[ \t]*$", re.M)   # one line: never the blank line after it
        if not pat.search(t):
            raise ValueError(f"{spec['target']} has no row '{i['row']}'")
        t = pat.sub(lambda m: f"| {i['row']} | {val} |", t, count=1)
    t, n = re.subn(r"^Approved by:.*$", f"Approved by: {name}  Date: {when}", t, count=1, flags=re.M)   # the whole line, whatever placeholder it held
    if not n:
        t = t.rstrip("\n") + f"\n\nApproved by: {name}  Date: {when}\n"
    target.write_text(t, encoding="utf-8")


def build_twice(spec):
    """For a form whose target page a script builds ("builder": "reports/build_validation_report.py"): run the builder
    after the signed rows are written, then again, and compare. The builder must write the signed rows and the signature
    from the signed record and print nothing that changes from one build to the next (no date, no version of the form:
    AGENTS.md, "Numbers in text come from files"); otherwise every rebuild puts the signature out of date and the lead
    is asked to sign again with nothing to decide (this happened twice in one project). Returns "" when the two builds
    agree, else what went wrong, for the log and the assistant."""
    b = spec.get("builder")
    if not b:
        return ""
    target, script = ROOT / spec["target"], inside(b, "reports", "dashboard", "engine", "checks")
    if not script or not script.is_file():
        return f"the form names a builder, {b}, that is not a script in the project: the page was signed as it stood, not built"
    outs = []
    for _ in (1, 2):
        r = subprocess.run([sys.executable, str(script)], cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            return f"its builder {b} failed after signing ({(r.stdout + r.stderr).strip().splitlines()[-1:] or ['no output']}): the page holds the signed rows unbuilt"
        outs.append(target.read_bytes() if target.is_file() else b"")
    if outs[0] != outs[1]:
        return (f"its builder {b} writes a different {spec['target']} each time it runs (a date, a time or a version of the form in the page): every "
                "rebuild will put the signature out of date. Make the builder print only what the signed record and the result files hold, then have the lead sign again")
    if not is_signed_text(outs[1]):
        return f"its builder {b} did not keep the signature line in {spec['target']}: it must write the signature from the signed record (ID.answers.json, \"signed\")"
    return ""


def is_signed_text(data):
    return kc().is_signed(data.decode("utf-8", "replace"))


def fill_signoff(spec, name, when, version):
    p = ROOT / "sign-off.md"
    lines = p.read_text(encoding="utf-8").splitlines()
    k = kc()
    label = f"{spec['gate']} {spec.get('gate_name', '')}".strip()
    row = (f"| {label} | {spec.get('target', spec['id'])} ({spec['id']}, version {version}) | {k.current_version()} | "
           f"{spec.get('placeholders', 'none stated')} | {name} | {when} |")
    idx = [n for n, line in enumerate(lines) if re.match(r"^\|\s*" + str(spec["gate"]) + r"\b", line)]
    if not idx:
        lines.append(row)
    elif re.match(r"^\|[^|]*\|\s*\|", lines[idx[0]]):     # the gate's row is still empty
        lines[idx[0]] = row
    else:
        lines.insert(idx[-1] + 1, row)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")


def add_decisions(rows):
    p = ROOT / "decisions.md"
    if not p.exists() or not rows:
        return
    kc().decision_table_problems(p, say=True)          # a row broken by a bar in its words would shift every column: say so
    t = p.read_text(encoding="utf-8").rstrip("\n").splitlines()
    t = [x for x in t if x.strip() != "| | | | | |"]
    p.write_text("\n".join(t + rows) + "\n", encoding="utf-8")


def html_attr(t):
    return str(t).replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")


def signers():
    """Names that have signed a form of this project, most recent first: the page offers the last one, and a name that
    differs from one of them only in capital letters or spaces is taken as that name."""
    seen = []
    for sp in sorted(all_specs(), key=lambda x: ((read_answers(x) or {}).get("signed") or {}).get("at", ""), reverse=True):
        by = ((read_answers(sp) or {}).get("signed") or {}).get("by")
        if by and by not in seen:
            seen.append(by)
    return seen


def form_sessions():
    try:
        return json.loads(SESSIONS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def log_key_decisions(k, spec, ans, ref):
    """Each entry marked key_decision is logged as a key decision; the methods text keeps the latest answer to each question."""
    session = form_sessions().get(spec["id"])
    for i in spec["items"]:
        a = ans.get(i["key"], {})
        chosen = as_text(a.get("value")).strip()
        if not (i.get("key_decision") and chosen and shown(i, ans)):
            continue
        options = "; ".join(str(o.get("value") if isinstance(o, dict) else o) for o in i.get("options") or [])
        k.log_event("decision", chosen, session=session, by="lead", key=True, question=i.get("label") or i.get("row") or i["key"], options=options, ref=ref)


def save(spec, payload):
    """Write the answers; on signing also the target, sign-off.md, decisions.md, later gates and the log."""
    k = kc()
    session = form_sessions().get(spec["id"])
    if session:                                        # every entry below belongs to the chat that opened the form
        k = types.SimpleNamespace(**{n: getattr(k, n) for n in dir(k)})
        k.log_event = functools.partial(kc().log_event, session=session)
    known = {i["key"] for i in spec["items"]}
    ans = {key: v for key, v in (payload.get("answers") or {}).items() if key in known}
    for i in spec["items"]:                            # a decision taken before is shown, not asked again
        if i.get("fixed"):
            ans[i["key"]] = {"value": i.get("recommended"), "fixed": i["fixed"]}
    sign = bool(payload.get("sign"))
    rec = read_answers(spec) or {"form": spec["id"]}
    for key, a in ans.items():                         # an answer equal to the assistant's proposal is the proposal accepted, not the lead's own change
        p = (rec.get("answers", {}).get(key) or {})
        if p.get("proposed") and isinstance(a, dict) and a.get("value") == p.get("value"):
            a["accepted_proposal"] = p["proposed"]
        elif p.get("accepted_proposal") and isinstance(a, dict) and a.get("value") == p.get("value"):
            a["accepted_proposal"] = p["accepted_proposal"]      # accepted at an earlier signature and not changed since: still the proposal, not the lead's change
    when = k.now()
    unread, held = [], []
    if sign:
        if not spec.get("gate"):
            return {"ok": False, "message": "This form is not a gate and cannot be signed."}
        name = " ".join((payload.get("name") or "").split())
        for known in signers():                        # "Nickhill BHakta" for "Nickhill Bhakta": a slip, written as signed before
            if known != name and known.lower() == name.lower():
                name = known
        if not name or not payload.get("approve"):
            return {"ok": False, "message": "Type your name and tick the box to approve."}
        probs = problems_for_signing(spec, ans)
        if probs:
            return {"ok": False, "message": "Not signed yet:\n" + "\n".join(probs)}
        probs = target_problems(spec)
        if probs:
            return {"ok": False, "message": "Not signed: the form cannot fill its document. Nothing was saved; tell the assistant:\n" + "\n".join(probs)}
        unread = unread_comments(spec, rec, ans)
        held = not_done_answers(spec, ans)
        if (unread or held) and not payload.get("confirm_unread"):
            said = []
            if held:                                   # an answer that says the work is to be done before the signature
                said.append(("Your answer on " + held[0] if len(held) == 1 else "Your answers on " + "; ".join(held))
                            + " say" + ("s" if len(held) == 1 else "") + " that something is to be done first. Signing now signs the gate with that "
                            "work still to do. If it should be done first, send the form to the assistant: nothing is signed, the work is done, and "
                            "the form comes back to you to sign.")
            if unread:
                said.append(("You wrote a note to the assistant that it has not read yet, on: " if len(unread) == 1 else
                             "You wrote notes to the assistant that it has not read yet, on: ") + "; ".join(unread)
                            + ".\nA note does not change the entry above it. Signing now signs the entries as they stand, and the assistant reads "
                            "your notes afterwards. If a note is meant to change an entry, send the form to the assistant first: nothing is signed, the "
                            "assistant works your notes in and brings the form back for you to sign.")
            return {"ok": False, "confirm": "\n\n".join(said)}
    rec.update(form=spec["id"], saved=when, answers=ans)
    ref = str(answers_path(spec).relative_to(ROOT))
    asked = [i for i in spec["items"] if shown(i, ans) and asked_to_explain(ans.get(i["key"], {}))]
    if not sign and asked:                             # saved, finished or signed: a question reaches the assistant at once
        keys = [i["key"] for i in asked]
        labels = "; ".join(i.get("label") or i.get("row") or i["key"] for i in asked)
        rec.pop("done", None)
        if rec.get("explain_asked") != keys or not rec.get("for_assistant"):
            rec.update(for_assistant=when, explain_asked=keys)
            WORK.write_text(json.dumps({"working": WAITING, "since": when, "waiting": spec["id"]}), encoding="utf-8")
            if k.log_started():
                k.log_event("prompt", f"Form \"{spec['title']}\": the lead asked for an explanation before answering ({labels}):\n"
                            + "\n".join(summary(spec, ans)), ref=ref)
        write_answers(spec, rec)
        return {"ok": True, "message": f"Your question ({labels}) reached the assistant at {rec['for_assistant'][11:16]}. It explains in the chat "
                "and asks again; nothing is decided or signed. You can go on with the other entries."}
    rec.pop("explain_asked", None)
    if not sign and payload.get("done") and not spec.get("gate"):
        probs = problems_for_signing(spec, ans)
        if probs:
            return {"ok": False, "message": "Not done yet:\n" + "\n".join(probs)}
        rec["done"] = when
        write_answers(spec, rec)
        WORK.write_text(json.dumps({"working": WAITING, "since": k.now(), "waiting": spec["id"]}), encoding="utf-8")
        if k.log_started():
            k.log_event("prompt", f"Form \"{spec['title']}\" finished by the lead in the browser:\n" + "\n".join(summary(spec, ans)), ref=ref)
            log_key_decisions(k, spec, ans, ref)
        nxt = spec.get("next") or "The assistant takes it from here and opens the next form when it is ready."
        return {"ok": True, "done": True, "next": nxt, "message": f"Your answers reached the assistant at {when}. "
                + (spec.get("after_done") or "You can come back and change them at any time from All forms.")}
    rec.pop("for_assistant", None)                     # a later save takes the hand-over back, until it is made again
    if not sign and payload.get("for_assistant") and spec.get("gate"):
        # the lead chose, at signing, to have the notes worked in first: nothing is signed, and the assistant is told
        rec["for_assistant"] = when
        rec.pop("done", None)
        write_answers(spec, rec)
        WORK.write_text(json.dumps({"working": WAITING, "since": when, "waiting": spec["id"]}), encoding="utf-8")
        if k.log_started():
            k.log_event("prompt", f"Form \"{spec['title']}\" sent to the assistant by the lead in the browser, not signed, with notes to be worked in first:\n"
                        + "\n".join(summary(spec, ans)), ref=ref)
        return {"ok": True, "done": True, "unsigned": True, "next": "The assistant reads your notes, changes an entry where a note calls for it, "
                "and tells you when the form is ready to sign. Nothing is signed yet.",
                "message": f"Your answers and notes were saved at {when}. You can come back to this form at any time from All forms."}
    if not sign:
        rec.pop("done", None)                          # changed after it was finished: a draft again
        write_answers(spec, rec)
        if k.log_started():
            k.log_event("prompt", f"Form \"{spec['title']}\" saved as a draft by the lead in the browser:\n" + "\n".join(summary(spec, ans)), ref=ref)
        return {"ok": True, "message": f"Draft saved at {when}. You can keep editing, or go back to the assistant."}
    old = rec.get("signed")
    version = old["version"] + 1 if old else 1
    changes = changes_between(spec, old["answers"], ans) if old else []
    doc_changed = document_changed(spec, rec)
    last = spec.get("gate") == 5                        # Gate 5 confirms every change since the other forms were signed
    confirms = to_confirm() if last else []
    if old and not changes and not rec.get("needs_review") and not doc_changed and not confirms:     # a change to confirm may be signed unchanged
        before = read_answers(spec) or {}
        declined = [i.get("row") or i.get("label") or i["key"] for i in spec["items"]
                    if (before.get("answers", {}).get(i["key"]) or {}).get("proposed")]
        if declined:                                   # the lead kept the signed answer over the assistant's proposal: say so, and tell the assistant
            rec["declined"] = {"at": when, "entries": declined}
            write_answers(spec, rec)
            if k.log_started():
                k.log_event("prompt", f"Form \"{spec['title']}\": the lead kept the answers signed in version {old['version']} and "
                            "declined the assistant's proposal on: " + ", ".join(declined), ref=ref)
            return {"ok": False, "declined": True, "message": f"You kept your answers from version {old['version']} and declined the "
                    "assistant's proposal on: " + ", ".join(declined) + ". Version " + str(old["version"]) + " stays signed, so there is "
                    "nothing new to sign. Your choice has been passed to the assistant, who will come back to you."}
        return {"ok": False, "message": f"Nothing has changed since version {old['version']}, so there is nothing new to sign. "
                "To change an answer, choose or type the new one above (or ask the assistant to put its proposal in), then sign."}
    if old:
        (FORMS / f"{spec['id']}.v{old['version']}.answers.json").write_text(
            json.dumps({"form": spec["id"], "signed": old}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rec["signed"] = {"version": version, "by": name, "at": when, "answers": ans, "writing": True}     # `wait` holds until it is whole
    WORK.write_text(json.dumps({"working": WAITING.replace("pressed Done", "signed"), "since": when, "waiting": spec["id"]}), encoding="utf-8")
    rec.pop("needs_review", None)
    if unread:
        rec["signed"]["unread_comments_at_signing"] = unread
    if held:
        rec["signed"]["signed_with_work_to_do"] = held
    write_answers(spec, rec)
    if k.log_started():
        k.log_event("prompt", f"Form \"{spec['title']}\" signed by the lead in the browser:\n" + "\n".join(summary(spec, ans)), ref=ref)
    unsteady = ""
    if spec.get("target"):
        fill_target(spec, ans, name, when[:10])
        unsteady = build_twice(spec)                   # a page a script builds: built from the signed record, twice, before its fingerprint is kept
        rec["signed"]["target_sha"] = k.text_sha(ROOT / spec["target"])     # to tell later if the document is edited after signing
        if doc_changed:
            rec["signed"]["confirmed_document_change"] = True
        write_answers(spec, rec)
    if last and k.released():                          # the released model: while it is unchanged nothing is signed or checked again
        rec["signed"]["model_sha"] = k.model_hashes()
        rec["signed"]["checked"] = k.model_covered(rec["signed"]["model_sha"])
        if confirms:
            rec["signed"]["confirmed"] = confirms
        write_answers(spec, rec)
        for other in all_specs():
            orec = read_answers(other)
            if other["id"] == spec["id"] or not orec or not orec.get("signed"):
                continue
            edited = document_changed(other, orec)
            if not orec.get("needs_review") and not edited:
                continue
            orec.pop("needs_review", None)
            if edited and (ROOT / other["target"]).is_file():
                orec["signed"]["target_sha"] = k.text_sha(ROOT / other["target"])
            orec["signed"]["confirmed_at_gate5"] = when
            write_answers(other, orec)
    fill_signoff(spec, name, when[:10], version)
    gate = f"Gate {spec['gate']} ({spec.get('gate_name', spec['title'])})"
    if k.log_started():
        k.log_event("decision", f"{gate} signed in the form by {name}, version {version}"
                    + (": " + "; ".join(changes) if changes else ("" if not old else ": no answer changed"))
                    + (f"; {spec['target']} had changed since the last signature, and the lead confirmed it as it now is" if doc_changed else "")
                    + (f"; confirmed: {'; '.join(confirms)}" if confirms else ""),
                    by="lead", ref=ref)
        log_key_decisions(k, spec, ans, ref)
    add_decisions([f"| {when[:10]} | {gate}, version {version}: {c.replace('|', '/')} | the earlier answer | Signed again in the form | Lead |"
                   for c in changes])
    flagged = []
    if old and changes and not last and k.release_lock() is None:
        for other in all_specs():
            if other["id"] == spec["id"] or not other.get("gate") or other["gate"] <= spec["gate"]:
                continue
            orec = read_answers(other)
            if orec and orec.get("signed"):
                orec.setdefault("needs_review", []).append({"because": gate, "form": spec["id"], "version": version,
                                                            "at": when, "changes": changes})
                write_answers(other, orec)
                flagged.append(f"Gate {other['gate']} ({other.get('gate_name', other['title'])})")
        if flagged and k.log_started():
            k.log_event("note", f"{gate} changed after later gates were signed; Gate 5 will confirm: " + ", ".join(flagged), ref=ref)
    msg = f"Signed by {name} at {when} (version {version})."
    if changes:
        msg += f" {len(changes)} change{'s' if len(changes) > 1 else ''} recorded."
    if flagged:
        msg += " Nothing more to sign now: Gate 5 will confirm the later gates."
    if last and k.released():
        msg += " The release is being made; no gate or form is signed again unless the engine or inputs change."
    if unread:
        msg += " Your comments are kept for the assistant."
    if unsteady:
        rec["signed"]["builder_unsteady"] = unsteady
        if k.log_started():
            k.log_event("note", f"{gate}: {unsteady}", ref=ref)
    rec["signed"].pop("writing", None)
    write_answers(spec, rec)
    return {"ok": True, "version": version, "message": msg + " You can go back to the assistant."}


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title><style>
@font-face{font-family:'Open Sans';src:url(/font?t=__TOKEN__) format('woff2');font-weight:300 800}
__TOKENS__
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 var(--font)}
header{background:var(--navy);color:#fff;padding:18px 24px}header .k{opacity:.75;font-size:13px;letter-spacing:.04em;text-transform:uppercase}
header h1{margin:2px 0 0;font-size:22px;font-weight:700}header a.home{color:#fff;opacity:.85;font-size:13.5px;text-decoration:none;display:inline-block;margin-top:6px}
.banner{border-radius:6px;padding:10px 12px;margin:0 0 12px;font-size:14px}.banner.signed{background:var(--bg-tint)}.banner.review{background:var(--amber-tint);color:var(--warn-text)}
.rich p{margin:0 0 10px}.rich ul,.rich ol{margin:0 0 10px;padding-left:22px}.rich li{margin:4px 0}.rich>:last-child{margin-bottom:0}.rich a{overflow-wrap:anywhere}
.banner ul{margin:6px 0 0 18px;padding:0}main{max-width:860px;margin:0 auto;padding:20px 16px 190px}
:focus-visible{outline:3px solid var(--blue);outline-offset:2px}
.card.open.err{border-left:5px solid var(--error)}.emsg{color:var(--error);font-weight:600;font-size:13.5px;margin:4px 0 8px}
.badge.need{background:var(--bg);color:var(--text);border:1px solid var(--border)}
.cm>summary{list-style-position:inside}.cm .cl{display:block;font-weight:600;font-size:13.5px;margin:6px 0 4px}.cm .ch{color:var(--text-muted);font-size:13px;margin:0 0 6px}
.cm.req{background:var(--amber-tint);border-radius:6px;padding:8px 12px 12px;margin:4px 0 8px 32px}.cm.req>summary{display:none}.cm.req .cl{color:var(--warn-text)}
.cm.req.filled{background:var(--bg-tint)}.cm.req.filled .cl{color:var(--text)}
#left{width:100%;font-size:14px}#left.warn b{color:var(--warn-text)}#left.ok b{color:var(--green)}#left details{display:inline-block;vertical-align:baseline;margin:0 0 0 10px}
#left details[open]{display:block;margin:4px 0 0}#left ol{margin:4px 0 0 20px;padding:0 6px 0 0;max-height:30vh;overflow-y:auto}#left li .w{color:var(--text-muted)}
.lk{background:none;border:0;padding:0;color:var(--blue);text-decoration:underline;font-weight:600;cursor:pointer;text-align:left;border-radius:2px}
#esum{width:100%;background:#f9e3e9;border-left:5px solid var(--error);border-radius:6px;padding:6px 12px;font-size:13.5px}#esum[hidden]{display:none}
.b2.notyet{background:var(--white);color:var(--blue);border-style:dashed}
body.wide main,body.wide #live{max-width:1180px}body.wide .bar .in{max-width:1148px}body.wide .card>h2,body.wide .card>.help,body.wide .intro>div:first-child{max-width:860px}
.intro{background:var(--white);border-radius:var(--radius);box-shadow:var(--shadow);padding:16px 18px;margin-bottom:16px}
.status{font-weight:600;margin-top:8px}.status.warn{color:var(--warn-text)}.status.ok{color:var(--green)}
.card{background:var(--white);border:1px solid var(--border-soft);border-radius:var(--radius);box-shadow:var(--shadow);padding:16px 18px;margin:12px 0}
.card.open{border-left:5px solid var(--amber)}.card.fixed{background:var(--bg-soft)}
.card h2{margin:0 0 2px;font-size:16px;color:var(--title);display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.chip{font-size:11px;font-weight:700;border-radius:10px;padding:1px 9px}.chip.todo{background:var(--amber-tint);color:var(--warn-text)}
.chip.ok{background:#e3f5ea;color:#0d6b33}.chip.info{background:var(--bg);color:var(--text-muted)}
.why{color:var(--text-muted);font-size:13px;margin:6px 0 0}
.prop{background:var(--bg-tint);border-radius:6px;padding:8px 10px;margin:0 0 10px;font-size:13.5px}.prop .was{color:var(--text-muted);margin-top:4px}
.chip.prop-c{background:var(--bg-tint);color:var(--blue)}
.q{background:var(--amber-tint);border-radius:6px;padding:10px 12px;margin:12px 0 0}.q .ql{font-weight:600;color:var(--warn-text);margin-bottom:6px}
.q .sg{font-size:13px;color:var(--text-muted);margin-top:6px}.q .sg button{font-size:12px;padding:2px 10px;margin-left:6px}
.help{color:var(--text-muted);font-size:13.5px;margin:0 0 10px;white-space:pre-line}
.opt{display:flex;gap:10px;align-items:flex-start;padding:7px 10px;border-radius:6px;cursor:pointer}.opt:hover{background:var(--bg-tint)}
.opt input{margin-top:4px}.opt .d{color:var(--text-muted);font-size:13px}.opt .rr{margin-top:3px}.opt .rr b{font-weight:600}
.pl{margin:0 0 12px}.pl dt{font-weight:700;font-size:12.5px;color:var(--text-muted);margin-top:9px}.pl dd{margin:2px 0 0}
details.tech{margin:0 0 10px}details.more{margin:0 0 10px}details.more>.help{border-left:3px solid var(--border);padding-left:12px}.badge.new{background:var(--amber-tint);color:var(--warn-text)}
.badge{display:inline-block;font-size:11px;font-weight:700;background:var(--bg-tint);color:var(--blue);border-radius:10px;padding:1px 8px;margin-left:6px}
input[type=text],textarea{width:100%;font:inherit;padding:7px 9px;border:1px solid var(--border);border-radius:6px}textarea{min-height:64px;overflow:hidden;resize:vertical}
.drop{border:2px dashed var(--border);border-radius:var(--radius);padding:18px;text-align:center;background:var(--bg-soft)}
.drop.over{border-color:var(--blue);background:var(--bg-tint)}.drop .d{color:var(--text-muted);font-size:13px;margin-top:6px}
ul.files,ul.dirs{list-style:none;padding:0;margin:10px 0 0}ul.files li,ul.dirs li{display:flex;gap:10px;align-items:center;padding:6px 0;border-bottom:1px solid var(--border-soft)}
ul.files img{width:56px;height:56px;object-fit:cover;border-radius:4px;border:1px solid var(--border-soft)}ul.files .n,ul.dirs .n{flex:1;word-break:break-all}
ul.files button,ul.dirs button{font-size:12px;padding:2px 10px}
figure{margin:14px 0 0;background:var(--white);border:1px solid var(--border-soft);border-radius:6px;padding:8px}figure img{width:100%;height:auto;display:block}
figcaption{color:var(--text-muted);font-size:13px;margin-top:6px}
figure.ofig{margin:8px 0 4px}.opt>span{flex:1;min-width:0}
.srcs ol{padding-left:0;list-style:none;margin:0}.srcs li{padding:7px 0;border-bottom:1px solid var(--border-soft);font-size:13.5px}.srcs .d{color:var(--text-muted);font-size:12.5px}
details{margin-top:8px}summary{cursor:pointer;color:var(--blue);font-size:13.5px}
.bar{position:fixed;left:0;right:0;bottom:0;background:var(--white);border-top:1px solid var(--border);padding:12px 16px}
.bar .in{max-width:828px;margin:0 auto;display:flex;flex-wrap:wrap;gap:10px;align-items:center}
button{font:inherit;font-weight:600;border-radius:6px;padding:8px 16px;border:1px solid var(--blue);cursor:pointer}
.b1{background:var(--white);color:var(--blue)}.b2{background:var(--blue);color:#fff}
.sign{display:flex;gap:8px;align-items:center;flex:1;min-width:280px}.sign input[type=text]{max-width:220px}
#msg{white-space:pre-wrap;font-size:13.5px;width:100%}
#confirm{display:none;width:100%;background:var(--amber-tint);color:var(--warn-text);border-radius:6px;padding:10px 12px;font-size:14px;white-space:pre-line}
#live{display:none;max-width:860px;margin:16px auto 0;padding:0 16px}#live .box{display:flex;gap:12px;align-items:center;background:var(--bg-tint);border-radius:var(--radius);padding:12px 16px;font-size:15px}
#live .spin{flex:none;width:16px;height:16px;border:3px solid var(--white);border-top-color:var(--blue);border-radius:50%;animation:sp 1s linear infinite}@keyframes sp{to{transform:rotate(360deg)}}
#live .ready{background:#e3f5ea}#live .ready a{font-weight:700}#live .t{color:var(--text-muted);font-size:13px}#live .tell{background:var(--amber-tint);color:var(--warn-text)}#live .tell button{font-size:12px;padding:2px 10px;margin-left:6px}
#confirm .acts{margin-top:8px;display:flex;gap:8px;flex-wrap:wrap}#msg.err{color:var(--error)}#msg.ok{color:var(--green)}
.done{background:var(--white);border-radius:var(--radius);box-shadow:var(--shadow);padding:28px;text-align:center;margin-top:30px}
footer{color:var(--text-muted);font-size:12px;text-align:center;margin-top:24px}
@media (max-width:560px){#left .lg,#left li .w{display:none}#left li{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.bar{padding:8px 12px}.bar .in{gap:6px 8px}.sign{display:contents}.sign input[type=text]{order:1;flex:1 1 45%;max-width:none;min-width:0}
.sign label{order:2;flex:1 1 40%}#draft{order:3}#donebtn{order:4;flex:1}#signbtn{order:4;flex:1}#confirm,#msg{order:5}.bar button{padding:7px 12px}}
</style></head><body>
<header><div class="k">__MODEL__</div><h1>__HEAD__</h1><a class="home" href="/?t=__TOKEN__">&larr; All forms</a></header>
<div id="live"></div><main id="main"></main>
<div class="bar" id="bar"><div class="in">
<div id="left" role="status" aria-live="polite"></div><div id="esum" role="alert" tabindex="-1" hidden></div>
<button class="b1" id="draft">Save draft</button><button class="b2" id="donebtn" aria-describedby="left" hidden>Done: send to the assistant</button>
<span class="sign" id="signbox"><input type="text" id="name" placeholder="Your name" aria-label="Your name" autocomplete="name" value="__SIGNER__"><label><input type="checkbox" id="approve"> I approve this</label>
<button class="b2" id="signbtn" aria-describedby="left">Approve and sign</button></span>
<div id="confirm" role="alert"><div id="ctext"></div><div class="acts"><button class="b2" id="csign" type="button">Sign as it stands</button>
<button class="b1" id="cdraft" type="button">Send to the assistant first, unsigned</button></div></div>
<div id="msg"></div></div></div>
<script>
window.SPEC=__SPEC__;const SPEC=window.SPEC, PREV=__PREV__, T="__TOKEN__", HOME='/?t='+T;
const main=document.getElementById('main'), esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const prev=(PREV&&PREV.answers)||{};
// an option such as "Something is wrong (say what in the comment)" is complete only with a note: needOf gives "Say what", plain the option without the hint
const NEED=/[ ]*[(](say|tell|write)([^)]*)comment[)]/i;
const needOf=v=>{const m=NEED.exec(String(v??''));if(!m)return '';const s=(m[1]+m[2]).trim().replace(/[ ]+(in|as)[ ]+(a|the|your)$/i,'');return s.charAt(0).toUpperCase()+s.slice(1);};
const EXPLAIN_FIRST="Explain this one to me first";
const plain=v=>String(v??'').replace(NEED,'').replace('{reply}','(your answer to the question below)');
const PLAIN=[['happens','What happens'],['asked','What you are asked'],['unchanged','What does not change']];
const rerun=r=>r?'<div class="d rr"><b>Needs a rerun:</b> '+esc(r.what)+'. <b>On this computer:</b> '+esc(r.here)+'.'+(r.cluster?' <b>On the cluster:</b> '+esc(r.cluster)+'.':'')+
 (r.changes?' <b>What it changes:</b> '+esc(r.changes):'')+'</div>':'';
// words with paragraphs (a blank line between them), lists (lines beginning "- " or "1. "), **bold** and web addresses, which become links
const rich=s=>{const inl=t=>esc(t).replace(/(https?:[/][/][^ <>]*[^ <>.,;:)])/g,'<a href="$1" target="_blank" rel="noopener">$1</a>').replace(/[*][*]([^*]+)[*][*]/g,'<b>$1</b>');
 return String(s??'').split(/\\n[ ]*\\n/).map(b=>{const L=b.split('\\n').map(x=>x.trim()).filter(x=>x);if(!L.length)return'';
  if(L.every(x=>/^[-*] /.test(x)))return'<ul>'+L.map(x=>'<li>'+inl(x.slice(2))+'</li>').join('')+'</ul>';
  if(L.every(x=>/^[0-9]+[.] /.test(x)))return'<ol>'+L.map(x=>'<li>'+inl(x.replace(/^[0-9]+[.] /,''))+'</li>').join('')+'</ol>';
  return'<p>'+L.map(inl).join('<br>')+'</p>';}).join('');};
const DONE=!!(PREV&&PREV.signed&&!(PREV.sign_now||[]).length&&!(SPEC.to_confirm||[]).length&&!PREV.unsigned_changes);   // signed, and nothing waits to be signed
let ban='';
if(PREV&&PREV.signed){const g=PREV.signed;ban+='<div class="banner signed"><b>Signed</b> on '+esc(g.at.slice(0,10))+' by '+esc(g.by)+' (version '+g.version+'). '+
 (DONE?'This form needs nothing more from you. If you change an entry, signing makes version '+(g.version+1)+': version '+g.version+' is kept, and each change is recorded in the decisions and the log.':'')+
 (PREV.unsigned_changes?' <b>You have changes here that are not signed yet.</b>':'')+'</div>';}
if(SPEC.to_confirm&&SPEC.to_confirm.length){ban+='<div class="banner review"><b>Signing this as a release confirms these changes:</b><ul>'+SPEC.to_confirm.map(c=>'<li>'+esc(c)+'</li>').join('')+'</ul></div>';}
if(PREV&&PREV.sign_now&&PREV.sign_now.length&&!SPEC.to_confirm){ban+='<div class="banner review"><b>Please sign again:</b><ul>'+PREV.sign_now.map(c=>'<li>'+esc(c)+'</li>').join('')+'</ul>Check whether this form still holds, then sign it.</div>';}
if(PREV&&PREV.later&&PREV.later.length){ban+='<div class="banner signed">Since you signed: '+PREV.later.map(c=>esc(c)).join('; ')+'. <b>Nothing to do now:</b> signing Gate 5 confirms it.</div>';}
const src=f=>'/file?t='+T+'&p='+encodeURIComponent(f), isimg=f=>['png','jpg','jpeg','gif','webp','svg'].includes(String(f).toLowerCase().split('.').pop());
let h=ban+'<div class="intro">'+(SPEC.intro?'<div class="rich">'+rich(SPEC.intro)+'</div>':'')+
 (SPEC.documents||[]).map(d=>'<p class="doc"><a href="'+src(d.file)+'" target="_blank"><b>'+esc(d.label||d.file)+'</b></a> (opens in a new tab)</p>').join('')+
 (SPEC.figures||[]).map(f=>'<figure><a href="'+src(f.file)+'" target="_blank" title="Open full size"><img src="'+src(f.file)+'" alt="'+esc(f.caption||f.file)+'"></a>'+
   (f.caption?'<figcaption>'+esc(f.caption)+'</figcaption>':'')+'</figure>').join('')+
 (SPEC.items.some(i=>i.recommended!==undefined&&!i.fixed&&String(i.recommended)!=='')?'<div class="help" style="margin-top:8px">Most answers are already filled in with the assistant’s recommendation: change any you like.'+(SPEC.items.some(i=>i.unsure&&!i.fixed)?' Entries marked <b>Your choice</b> have nothing chosen yet; the recommended option is labelled.':'')+(SPEC.items.some(i=>i.ask&&!i.fixed)?' Entries marked <b>Question</b> need a short written answer.':'')+'</div>':'')+
 (SPEC.items.some(i=>(i.options||[]).some(o=>needOf(o.value)))?'<div class="help" style="margin-top:8px">An option marked <b>Asks for a note</b> opens a box under it when you choose it. The form can be '+(SPEC.gate?'signed':'sent')+' only once that box is filled in.</div>':'')+
 '<div class="help" style="margin-top:8px">The bar at the bottom of the page always says what is still left for you, with a link to each entry.</div><div id="status" class="status"></div></div>';
SPEC.items.forEach(it=>{
 const p=prev[it.key]||{}, has=('value' in p), val=has?p.value:(it.unsure?(it.type==='multi'?[]:''):it.recommended), nm='i_'+it.key;
 if(it.fixed){h+='<section class="card fixed" data-key="'+esc(it.key)+'"><h2>'+esc(it.label||it.row||it.key)+'<span class="chip info">'+esc(it.fixed)+'</span></h2><div>'+esc([].concat(it.recommended).join('; '))+'</div></section>';return;}
 h+='<section class="card" data-key="'+esc(it.key)+'"'+(p.proposed?' data-proposed="1"':'')+' aria-labelledby="h_'+esc(it.key)+'"><h2 id="h_'+esc(it.key)+'">'+esc(it.label||it.row||it.key)+
  (PREV&&PREV.lead_saved&&!(it.key in prev)?'<span class="badge new">New since you last saved</span>':'')+'<span class="chip"></span></h2>'+
  '<p class="emsg" hidden></p>'+
  (it.plain?'<dl class="pl">'+PLAIN.map(x=>'<dt>'+x[1]+'</dt><dd>'+esc(it.plain[x[0]])+'</dd>').join('')+'</dl>'+
    (it.help?'<details class="tech"><summary>The technical detail</summary><div class="help rich">'+rich(it.help)+'</div></details>':'')
   :(it.help?'<div class="help rich">'+rich(it.help)+'</div>':''))+
  (it.explain?'<details class="more"><summary>More information and an example</summary><div class="help"><p><b>What this means.</b> '+esc(it.explain.more)+'</p><p><b>An example.</b> '+esc(it.explain.example)+'</p>'+(it.options.some(o=>o.value===EXPLAIN_FIRST)?'<p><b>Still not sure?</b> Choose “'+EXPLAIN_FIRST+'” at the end of the options: nothing is decided, and the assistant explains it to you in the chat and asks again.</p>':'')+'</div></details>':'');
 if(p.proposed){const was=PREV&&PREV.signed&&PREV.signed.answers[it.key];h+='<div class="prop"><b>Proposed by the assistant:</b> '+esc(p.proposed)+'. It is already filled in below; change it if it is not right.'+
   (was?'<div class="was">Signed answer: '+esc([].concat(was.value).join('; '))+'</div>':'')+'</div>';}
 if(it.type==='choice'||it.type==='multi'){
  const vals=[].concat(val??[]).filter(v=>v!==''), known=it.options.map(o=>o.value), other=vals.filter(v=>!known.includes(v));
  h+='<div class="opts" role="'+(it.type==='choice'?'radiogroup':'group')+'" aria-labelledby="h_'+esc(it.key)+'">';
  it.options.forEach(o=>{const rec=!p.proposed&&[].concat(it.recommended??[]).includes(o.value);
   h+='<label class="opt"><input type="'+(it.type==='choice'?'radio':'checkbox')+'" name="'+nm+'" value="'+esc(o.value)+'"'+(vals.includes(o.value)?' checked':'')+
    '><span>'+esc(plain(o.value))+(rec?'<span class="badge">Recommended</span>':'')+(needOf(o.value)?'<span class="badge need">✎ Asks for a note</span>':'')+(o.detail?'<div class="d">'+esc(o.detail)+'</div>':'')+rerun(o.rerun)+
    (o.figures||[]).map(f=>'<figure class="ofig"><a href="'+src(f.file)+'" target="_blank" title="Open full size"><img src="'+src(f.file)+'" alt="'+esc(f.caption||f.file)+'"></a>'+
      (f.caption?'<figcaption>'+esc(f.caption)+' · click to open full size</figcaption>':'')+'</figure>').join('')+'</span></label>';});
  if(it.other) h+='<label class="opt"><input type="'+(it.type==='choice'?'radio':'checkbox')+'" name="'+nm+'" value="__other"'+(other.length?' checked':'')+
   '><span style="flex:1">Other: <input type="text" class="other" aria-label="Other answer" value="'+esc(other.join('; '))+'"></span></label>';
  h+='</div>';
 } else if(it.type==='folders'){h+='<div class="drop"><button type="button" class="b1 pickdir">Choose a folder…</button>'+
   '<div class="d" style="margin-top:8px">or paste its location: <input type="text" class="dirin" placeholder="/Users/… or smb://server/share/folder" style="width:60%"> <button type="button" class="b1 adddir">Add</button></div>'+
   '<div class="d">Nothing is copied now: the assistant reads these folders and copies only what is needed, unchanged.</div></div><ul class="dirs" data-dirs="'+esc(JSON.stringify([].concat(val??[]).filter(Boolean)))+'"></ul>';
 } else if(it.type==='files'){h+='<div class="drop"><b>Drop files here</b> or <button type="button" class="b1 pick">Choose files</button><input type="file" class="fin" multiple hidden>'+
   '<div class="d">They are copied into this project’s folder ('+esc(it.folder)+') and go nowhere else.</div></div><ul class="files" data-files="'+esc(JSON.stringify([].concat(val??[]).filter(Boolean)))+'"></ul>';}
 else if(it.ask_only){}
 else if(it.type==='longtext'){h+='<textarea class="val" aria-labelledby="h_'+esc(it.key)+'">'+esc(val)+'</textarea>';}
 else {h+='<input type="text" class="val" aria-labelledby="h_'+esc(it.key)+'" value="'+esc(val)+'">';}
 if(it.unsure&&!p.proposed) h+='<p class="why"><b>Why I have not chosen for you:</b> '+esc(it.unsure)+'</p>';
 if(it.ask) h+='<div class="q"><div class="ql">'+esc(it.ask.question)+'</div><textarea class="reply" placeholder="Your answer" aria-label="'+esc(it.ask.question)+'">'+esc(p.reply||'')+'</textarea>'+
   (it.ask.suggestion?'<div class="sg">Suggestion: '+esc(it.ask.suggestion)+'<button type="button" class="b1 use">Use this</button></div>':'')+'</div>';
 h+='<details class="cm"'+(p.comment?' open':'')+'><summary>Comment (optional)</summary><label class="cl" for="c_'+esc(it.key)+'">Comment for the assistant (optional)</label>'+
   '<p class="ch" hidden>The answer you chose asks for this. It goes into the document with your answer.</p>'+
   '<textarea class="comment" id="c_'+esc(it.key)+'" placeholder="Anything the assistant should know">'+esc(p.comment||'')+'</textarea></details></section>';
});
if(SPEC.source_rows&&SPEC.source_rows.length){const unc=SPEC.source_rows.filter(r=>r.unchecked).length;
 h+='<div class="card srcs"><h2>Sources</h2><p class="help">'+(unc?'The sources marked <b>Not checked</b> have not been looked up: they support no recommendation here. Each of the others was looked up before it was cited; the date and how are given.':'Each was looked up before it was cited; the date and how are given.')+' Links open the publisher or index page.</p><ol>'+
 SPEC.source_rows.map(r=>'<li id="'+esc(r.n)+'"><b>'+esc(r.n)+'</b> '+esc(r.citation)+(r.doi_or_url?' <a href="'+esc(r.doi_or_url)+'" target="_blank" rel="noopener">'+esc(r.doi_or_url.replace('https://',''))+'</a>':'')+
 (r.unchecked?'<div class="d"><span class="chip todo">Not checked</span> '+esc(r.kind)+' · supports no recommendation until it is looked up</div></li>':'<div class="d">'+esc(r.kind)+' · checked: '+esc(r.checked)+'</div></li>')).join('')+'</ol></div>';}
h+='<footer>SHEENA · this page is served by your own computer and sends nothing elsewhere</footer>';
main.innerHTML=h;
if((SPEC.figures||[]).length||SPEC.items.some(i=>(i.options||[]).some(o=>(o.figures||[]).length)))document.body.classList.add('wide');
document.addEventListener('dragover',e=>e.preventDefault());document.addEventListener('drop',e=>e.preventDefault());
main.querySelectorAll('section.card').forEach(s=>{const ul=s.querySelector('ul.files');if(!ul)return;const key=s.dataset.key,drop=s.querySelector('.drop'),fin=s.querySelector('.fin');
 const list=()=>JSON.parse(ul.dataset.files), set=l=>{ul.dataset.files=JSON.stringify(l);draw();refresh();};
 function draw(){ul.innerHTML=list().map((f,n)=>'<li>'+(isimg(f)?'<img src="'+src(f)+'" alt="">':'')+'<span class="n">'+esc(f.split('/').pop())+'</span><button type="button" class="b1" data-n="'+n+'">Remove</button></li>').join('');
  ul.querySelectorAll('button').forEach(b=>b.onclick=()=>{const l=list();l.splice(+b.dataset.n,1);set(l);});}
 async function up(file){const li=document.createElement('li');li.textContent='Copying '+file.name+'…';ul.appendChild(li);
  try{const r=await fetch('/upload?t='+T+'&id='+encodeURIComponent(SPEC.id)+'&key='+encodeURIComponent(key)+'&name='+encodeURIComponent(file.name),{method:'POST',body:file});
   const j=await r.json();if(!j.ok){li.textContent=j.message;return;}set(list().concat([j.file]));}
  catch(e){li.textContent='Could not copy '+file.name+': the form may have been closed.';}}
 drop.querySelector('.pick').onclick=()=>fin.click();fin.onchange=()=>{[...fin.files].forEach(up);fin.value='';};
 drop.addEventListener('dragover',e=>{e.preventDefault();drop.classList.add('over');});drop.addEventListener('dragleave',()=>drop.classList.remove('over'));
 drop.addEventListener('drop',e=>{e.preventDefault();e.stopPropagation();drop.classList.remove('over');[...e.dataTransfer.files].forEach(up);});draw();});
main.querySelectorAll('section.card').forEach(s=>{const ul=s.querySelector('ul.dirs');if(!ul)return;
 const list=()=>JSON.parse(ul.dataset.dirs),set=l=>{ul.dataset.dirs=JSON.stringify(l);draw();refresh();};
 function draw(){ul.innerHTML=list().map((f,n)=>'<li><span class="n">'+esc(f.path)+'</span> <span class="d">'+esc(f.note||'')+'</span><button type="button" class="b1" data-n="'+n+'">Remove</button></li>').join('');
  ul.querySelectorAll('button').forEach(b=>b.onclick=()=>{const l=list();l.splice(+b.dataset.n,1);set(l);});}
 const add=fs=>{const have=new Set(list().map(f=>f.path));set(list().concat(fs.filter(f=>!have.has(f.path))));};
 async function ask(op,body){const m=document.getElementById('msg');try{const r=await fetch('/folder?t='+T+'&id='+encodeURIComponent(SPEC.id)+'&op='+op,{method:'POST',body:body||''});
  const j=await r.json();if(!j.ok){m.className='err';m.textContent=j.message;return;}m.textContent='';add(j.folders||[j.folder]);}catch(e){m.className='err';m.textContent='Could not reach the form: it may have been closed.';}}
 s.querySelector('.pickdir').onclick=()=>ask('choose');
 s.querySelector('.adddir').onclick=()=>{const i=s.querySelector('.dirin');if(i.value.trim()){ask('check',i.value.trim());i.value='';}};draw();});
main.querySelectorAll('button.use').forEach(b=>b.onclick=()=>{const s=b.closest('section'),it=SPEC.items.find(i=>i.key===s.dataset.key);s.querySelector('.reply').value=it.ask.suggestion;refresh();});
if(!SPEC.gate){document.getElementById('signbox').style.display='none';document.getElementById('draft').textContent='Save for later';document.getElementById('donebtn').hidden=false;}
function collect(){const a={};document.querySelectorAll('section.card:not(.fixed)').forEach(s=>{const it=SPEC.items.find(i=>i.key===s.dataset.key);let v;
 if(it.type==='choice'||it.type==='multi'){const ch=[...s.querySelectorAll('input[name="i_'+it.key+'"]:checked')].map(x=>x.value==='__other'?(s.querySelector('.other').value.trim()):x.value).filter(x=>x);
  v=it.type==='choice'?(ch[0]||''):ch;} else if(it.type==='folders') v=JSON.parse(s.querySelector('ul.dirs').dataset.dirs); else if(it.type==='files') v=JSON.parse(s.querySelector('ul.files').dataset.files); else if(it.ask_only) v=''; else v=s.querySelector('.val').value;
 a[it.key]={value:v,comment:s.querySelector('.comment').value.trim()};const r=s.querySelector('.reply');if(r)a[it.key].reply=r.value.trim();});return a;}
function shown(it,a){const c=it.show_if;if(!c)return true;const v=(a[c.key]||{}).value;return [].concat(v??[]).some(x=>c.value.includes(x));}
let TODO=[],ASKED=false,attempted=false,dirty=false,leftWas='',allOpen=false;
const card=key=>[...document.querySelectorAll('section.card')].find(s=>s.dataset.key===key);
// to an entry: its box in the middle of what the bar leaves in view, with the cursor in it
function go(n){const d=TODO[n];if(!d)return;const s=card(d.key);if(!s)return;
 const f=d.kind==='comment'?s.querySelector('.comment'):d.kind==='question'?s.querySelector('.reply'):s.querySelector('.opts input,.val,.pick,.pickdir');
 const r=(f||s).getBoundingClientRect(), top=s.getBoundingClientRect().top, room=innerHeight-document.getElementById('bar').offsetHeight;
 const y=r.bottom-top<=room-24?top-12:r.top-Math.max(20,(room-r.height)/2);       // from the entry's title down to the box, where both fit above the bar
 scrollTo({top:Math.max(0,scrollY+y),behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});if(f)f.focus({preventScroll:true});}
const fit=()=>{main.style.paddingBottom=(document.getElementById('bar').offsetHeight+40)+'px';};
const short=s=>s.length>52?s.slice(0,50)+'…':s;
const links=()=>'<ol>'+TODO.map((d,n)=>'<li><button type="button" class="lk" data-go="'+n+'">'+esc(short(d.label))+'</button> <span class="w">· '+esc(d.what)+'</span></li>').join('')+'</ol>';
function refresh(){const a=collect();let choices=0,questions=0,empty=0,comments=0;TODO=[];ASKED=false;
 document.querySelectorAll('section.card').forEach(s=>{const it=SPEC.items.find(i=>i.key===s.dataset.key);s.hidden=!shown(it,a);});
 document.querySelectorAll('section.card:not(.fixed)').forEach(s=>{const it=SPEC.items.find(i=>i.key===s.dataset.key),x=a[it.key];if(s.hidden)return;
  const asks=[].concat(x.value??[]).includes(EXPLAIN_FIRST), noval=!it.ask_only&&!String([].concat(x.value)).trim(), noreply=it.ask&&!x.reply, chip=s.querySelector('.chip');
  const needs=[...new Set([].concat(x.value??[]).map(needOf).filter(Boolean))], req=needs.length>0, nocom=req&&!x.comment, cm=s.querySelector('.cm');
  // the note an answer asks for: a box under that answer, open, named for what it asks, and marked required
  if((cm.dataset.req==='1')!==req){cm.dataset.req=req?'1':'';cm.classList.toggle('req',req);cm.querySelector('.ch').hidden=!req;
   if(req){cm.open=true;const at=[...s.querySelectorAll('label.opt')].filter(l=>{const i=l.querySelector('input');return i&&i.checked&&needOf(i.value);}).pop();if(at)at.after(cm);}
   else s.appendChild(cm);}
  if(req)cm.open=true;
  cm.classList.toggle('filled',req&&!nocom);cm.querySelector('.cl').textContent=req?needs.join('; ')+' (required)':'Comment for the assistant (optional)';
  cm.querySelector('.comment').placeholder=req?'Write it here':'Anything the assistant should know';cm.querySelector('.comment').setAttribute('aria-required',req?'true':'false');
  const kinds=[];
  if(asks){ASKED=true;choices++;kinds.push(['choice','send your question, then choose after the explanation']);}
  else if(noval&&it.unsure){choices++;kinds.push(['choice','choose an option']);}
  else if(noval&&!it.optional){empty++;kinds.push(['empty',it.options?'choose an option':(it.type==='files'||it.type==='folders'?'add what is asked for':'type an answer')]);}
  if(noreply){questions++;kinds.push(['question','answer the question in this entry']);}
  if(nocom){comments++;kinds.push(['comment','write the note your answer asks for ('+needs.join('; ').toLowerCase()+')']);}
  kinds.forEach(k=>TODO.push({key:it.key,label:it.label||it.row||it.key,kind:k[0],what:k[1]}));
  const why=s.querySelector('.why');if(why)why.hidden=!noval;
  const todo=kinds.length>0, em=s.querySelector('.emsg');s.classList.toggle('open',todo);s.classList.toggle('err',attempted&&todo);
  em.hidden=!(attempted&&todo);em.textContent=attempted&&todo?'Still needed here: '+kinds.map(k=>k[1]).join('; ')+'.':'';
  s.querySelectorAll('.comment,.reply,.val').forEach(f=>f.removeAttribute('aria-invalid'));
  if(attempted)kinds.forEach(k=>{const f=k[0]==='comment'?s.querySelector('.comment'):k[0]==='question'?s.querySelector('.reply'):s.querySelector('.val');if(f)f.setAttribute('aria-invalid','true');});
  if(todo){chip.className='chip todo';chip.textContent=asks?'Explanation asked':(noval&&it.unsure?'Your choice':(noreply?'Question':(nocom?'Note needed':'Empty')));}
  else if(s.dataset.proposed){chip.className='chip prop-c';chip.textContent='Proposed';}
  else if(it.unsure||it.ask){chip.className='chip ok';chip.textContent='Done';} else {chip.className='chip';chip.textContent='';}});
 const left=[choices&&(choices+' to choose'),questions&&(questions+(questions>1?' questions':' question')+' to answer'),empty&&(empty+' empty'),comments&&(comments+(comments>1?' notes':' note')+' to write')].filter(Boolean),st=document.getElementById('status');
 st.className='status '+(left.length?'warn':'ok');st.textContent=left.length?(SPEC.gate?'Left before you can sign: ':'Still to answer: ')+left.join(', '):(SPEC.gate?(DONE?'Signed. Nothing more to do.':'Everything is answered. You can sign when you are content.'):'Everything needed is answered. Press Done when you are finished.');
 // the bar: what is left, beside the buttons it holds back, with a link to each entry
 const n=new Set(TODO.map(d=>d.key)).size, nm=document.getElementById('name').value.trim(), ap=document.getElementById('approve').checked, L=document.getElementById('left');
 const now=n?'<b>'+n+(n>1?' entries':' entry')+' left</b><span class="lg"> before you can '+(SPEC.gate?'sign':'send this')+'</span>. <button type="button" class="lk" data-go="0">'+(n>1?'Go to the next':'Go to it')+'<span class="lg">: '+esc(short(TODO[0].label))+'</span></button>'+
   (TODO.length>1?'<details'+(allOpen?' open':'')+'><summary>Show all</summary>'+links()+'</details>':'')
  :'<b>Everything is answered.</b> '+(SPEC.gate?(DONE?'Already signed: change an entry only if you need to.':nm&&ap?'Press Approve and sign when you are content.':'To sign: '+[!nm&&'type your name',!ap&&'tick “I approve this”'].filter(Boolean).join(' and ')+'.'):'Press Done to send it to the assistant.');
 if(now!==leftWas){L.innerHTML=now;leftWas=now;L.className=n?'warn':'ok';const d=L.querySelector('details');if(d)d.addEventListener('toggle',()=>{allOpen=d.open;fit();});fit();}
 document.getElementById('donebtn').classList.toggle('notyet',!!n);
 document.getElementById('draft').textContent=ASKED?'Send my question to the assistant':(SPEC.gate?'Save draft':'Save for later');
 document.getElementById('signbtn').classList.toggle('notyet',!(SPEC.gate&&!n&&nm&&ap));
 if(!document.getElementById('esum').hidden)summarise(document.getElementById('esum').dataset.sign==='1');}
// pressed before everything is there: say what is missing, by the button, with a link to each entry, and go to the first
function summarise(sign){const E=document.getElementById('esum'),nm=document.getElementById('name').value.trim(),ap=document.getElementById('approve').checked;
 const n=new Set(TODO.map(d=>d.key)).size, more=sign?[!nm&&'type your name',!ap&&'tick “I approve this”'].filter(Boolean).join(' and '):'';
 if(!n&&!more){E.hidden=true;fit();return false;}
 E.dataset.sign=sign?'1':'';E.innerHTML='<b>Not '+(sign?'signed':'sent')+' yet.</b> '+(n?'Finish what is left first: each entry says in red what it still needs.'+(more?' Then '+more+'.':''):more.charAt(0).toUpperCase()+more.slice(1)+'.');E.hidden=false;fit();return true;}
function press(sign){attempted=true;refresh();if(!summarise(sign))return true;
 if(TODO.length)go(0);else document.getElementById(document.getElementById('name').value.trim()?'approve':'name').focus();return false;}
document.getElementById('bar').addEventListener('click',e=>{const b=e.target.closest('[data-go]');if(b)go(+b.dataset.go);});
// a box that holds text shows all of it: a text already filled in must be read whole before it is signed
const grow=t=>{t.style.height='auto';t.style.height=(t.scrollHeight+2)+'px';};
const growAll=()=>document.querySelectorAll('#main textarea').forEach(grow);
document.addEventListener('input',e=>{if(e.target.closest('#main,#signbox'))dirty=true;if(e.target.tagName==='TEXTAREA')grow(e.target);refresh();});document.addEventListener('change',refresh);refresh();
growAll();window.addEventListener('resize',growAll);document.querySelectorAll('#main details.cm').forEach(d=>d.addEventListener('toggle',growAll));
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue='';}});window.addEventListener('resize',fit);fit();
async function send(sign,confirmed,done,first){const m=document.getElementById('msg');m.className='';m.textContent='Saving…';
 try{const r=await fetch('/save?t='+T+'&id='+encodeURIComponent(SPEC.id),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({answers:collect(),sign,done:!!done,for_assistant:!!first,confirm_unread:!!confirmed,name:document.getElementById('name').value,approve:document.getElementById('approve').checked})});
  const j=await r.json();if(j.ok)dirty=false;
  const cf=document.getElementById('confirm');cf.style.display='none';
  if(j.confirm){m.textContent='';document.getElementById('ctext').textContent=j.confirm;cf.style.display='block';fit();document.getElementById('csign').focus();return;}
  if(j.declined){main.innerHTML='<div class="done"><h2>Your choice was sent to the assistant</h2><p>'+esc(j.message)+'</p><p><a href="'+HOME+'">Back to all forms</a></p></div>';document.getElementById('bar').style.display='none';m.textContent='';return;}
  m.className=j.ok?'ok':'err';m.textContent=j.message;
  if(!j.ok){const b=document.createElement('a');b.href=HOME;b.textContent='Back to all forms (your answers stay as they are)';b.className='back';m.appendChild(document.createElement('br'));m.appendChild(b);}
  if(j.ok&&j.done){main.innerHTML='<div class="done"><h2>'+(j.unsigned?'Not signed':'Sent to the assistant')+'</h2>'+(j.unsigned?'<p><b>Nothing was signed.</b> The form was sent to the assistant with your notes.</p>':'')+'<p><b>What happens next:</b> '+esc(j.next)+'</p><p class="help">'+esc(j.message)+'</p><p><a href="'+HOME+'">Back to all forms</a></p></div>';document.getElementById('bar').style.display='none';if(window.livePoll)livePoll();}
  if(j.ok&&sign){main.innerHTML='<div class="done"><h2>Signed'+(j.version?': version '+j.version:'')+'</h2><p>'+esc(j.message)+'</p><p><a href="'+HOME+'">Back to all forms</a></p></div>';document.getElementById('bar').style.display='none';}}
 catch(e){m.className='err';m.textContent='Could not save: the form may have been closed. Ask the assistant to open it again. Your answers are still on this page.';}}
document.getElementById('draft').onclick=()=>send(false);document.getElementById('donebtn').onclick=()=>{if(ASKED)send(false);else if(press(false))send(false,false,true);};
document.getElementById('cdraft').onclick=()=>send(false,false,false,true);document.getElementById('csign').onclick=()=>send(true,true);document.getElementById('signbtn').onclick=()=>{if(ASKED)send(false);else if(press(true))send(true);};
</script><script>(function(){const T0='__TOKEN__',L=document.getElementById('live'),e=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function poll(){try{const r=await fetch('/state?t='+T0,{cache:'no-store'});const j=await r.json();
 if(j.waiting){const told=(j.listening||[]).includes(j.waiting);     // finished or signed, and the assistant has not started on it: is it listening?
  L.innerHTML=told?'<div class="box"><span class="spin"></span><span><b>The assistant has been told</b> and is picking this up. You need do nothing. <span class="t">· since '+e(j.since.slice(11,16))+'. You can leave this page open; it will tell you when the next form is ready.</span></span></div>'
   :'<div class="box tell"><span><b>Your answers are saved, and the assistant is not watching this form.</b> It will see them the next time it does anything. To have it carry on now, go back to the chat and send it a line, for example: <i id="say">I have finished the form.</i> <button type="button" id="copysay">Copy</button></span></div>';
  L.style.display='block';const c=document.getElementById('copysay');if(c)c.onclick=()=>{navigator.clipboard&&navigator.clipboard.writeText(document.getElementById('say').textContent);c.textContent='Copied';};}
 else if(j.working){L.innerHTML='<div class="box"><span class="spin"></span><span><b>The assistant is working:</b> '+e(j.working)+' <span class="t">· since '+e(j.since.slice(11,16))+'. You can leave this page open; it will tell you when the next form is ready.</span></span></div>';L.style.display='block';}
 else if(j.ready&&j.ready!==(window.SPEC&&SPEC.id)){L.innerHTML='<div class="box ready"><span><b>Ready for you:</b> <a href="/f/'+e(j.ready)+'?t='+T0+'">'+e(j.title)+'</a></span></div>';L.style.display='block';}
 else L.style.display='none';}catch(x){}}
window.livePoll=poll;poll();setInterval(poll,4000);})();</script></body></html>"""


HOME = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Forms</title><style>
@font-face{font-family:'Open Sans';src:url(/font?t=__TOKEN__) format('woff2');font-weight:300 800}
__TOKENS__
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 var(--font)}
header{background:var(--navy);color:#fff;padding:18px 24px}header .k{opacity:.75;font-size:13px;letter-spacing:.04em;text-transform:uppercase}
header h1{margin:2px 0 0;font-size:22px;font-weight:700}main{max-width:860px;margin:0 auto;padding:20px 16px 60px}
.help{color:var(--text-muted);font-size:13.5px}
details.earlier{margin:18px 0 6px}details.earlier>summary{cursor:pointer;color:var(--text-muted);font-size:14px}a.row{display:flex;gap:14px;align-items:center;background:var(--white);border:1px solid var(--border-soft);border-radius:var(--radius);box-shadow:var(--shadow);padding:14px 18px;margin:10px 0;text-decoration:none;color:inherit}
a.row:hover{border-color:var(--blue)}.g{font-weight:700;color:var(--title);min-width:62px}.t{flex:1}.t b{color:var(--text-strong)}.t div{color:var(--text-muted);font-size:13px}
.chip{font-size:12px;font-weight:700;border-radius:10px;padding:2px 10px;white-space:nowrap}.c-none{background:var(--bg-soft);color:var(--text-muted)}
.c-draft{background:var(--bg-tint);color:var(--blue)}.c-signed{background:#e3f5ea;color:#0d6b33}.c-review{background:var(--amber-tint);color:var(--warn-text)}
footer{color:var(--text-muted);font-size:12px;text-align:center;margin-top:24px}
.where{background:var(--white);border-left:4px solid var(--blue);border-radius:var(--radius);box-shadow:var(--shadow);padding:14px 18px;margin:4px 0 16px;font-size:15.5px}
#live{display:none;max-width:860px;margin:16px auto 0;padding:0 16px}#live .box{display:flex;gap:12px;align-items:center;background:var(--bg-tint);border-radius:var(--radius);padding:12px 16px;font-size:15px}
#live .spin{flex:none;width:16px;height:16px;border:3px solid var(--white);border-top-color:var(--blue);border-radius:50%;animation:sp 1s linear infinite}@keyframes sp{to{transform:rotate(360deg)}}
#live .ready{background:#e3f5ea}#live .ready a{font-weight:700}#live .t{color:var(--text-muted);font-size:13px}#live .tell{background:var(--amber-tint);color:var(--warn-text)}#live .tell button{font-size:12px;padding:2px 10px;margin-left:6px}
</style></head><body><header><div class="k">__MODEL__</div><h1>Forms</h1></header><div id="live"></div><main>
<div class="where">__WHERE__</div>
<p class="help">Every form of this project. Open one to read it or sign it. A signed form is signed again only when it says "Sign again": for a fundamental
change before the release, or, after it, when the model or its inputs change. Other changes are confirmed when Gate 5 is signed.</p>
__ROWS__
<footer>SHEENA · this page is served by your own computer and sends nothing elsewhere</footer></main><script>(function(){const T0='__TOKEN__',L=document.getElementById('live'),e=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function poll(){try{const r=await fetch('/state?t='+T0,{cache:'no-store'});const j=await r.json();
 if(j.waiting){const told=(j.listening||[]).includes(j.waiting);     // finished or signed, and the assistant has not started on it: is it listening?
  L.innerHTML=told?'<div class="box"><span class="spin"></span><span><b>The assistant has been told</b> and is picking this up. You need do nothing. <span class="t">· since '+e(j.since.slice(11,16))+'. You can leave this page open; it will tell you when the next form is ready.</span></span></div>'
   :'<div class="box tell"><span><b>Your answers are saved, and the assistant is not watching this form.</b> It will see them the next time it does anything. To have it carry on now, go back to the chat and send it a line, for example: <i id="say">I have finished the form.</i> <button type="button" id="copysay">Copy</button></span></div>';
  L.style.display='block';const c=document.getElementById('copysay');if(c)c.onclick=()=>{navigator.clipboard&&navigator.clipboard.writeText(document.getElementById('say').textContent);c.textContent='Copied';};}
 else if(j.working){L.innerHTML='<div class="box"><span class="spin"></span><span><b>The assistant is working:</b> '+e(j.working)+' <span class="t">· since '+e(j.since.slice(11,16))+'. You can leave this page open; it will tell you when the next form is ready.</span></span></div>';L.style.display='block';}
 else if(j.ready&&j.ready!==(window.SPEC&&SPEC.id)){L.innerHTML='<div class="box ready"><span><b>Ready for you:</b> <a href="/f/'+e(j.ready)+'?t='+T0+'">'+e(j.title)+'</a></span></div>';L.style.display='block';}
 else L.style.display='none';}catch(x){}}
window.livePoll=poll;poll();setInterval(poll,4000);})();</script></body></html>"""


def render_home(token):
    rows, earlier = [], []
    model = ""
    specs = all_specs()
    folded = replaced_by(specs)
    lock = kc().release_lock()
    for spec in specs:
        rec = read_answers(spec)
        model = model or spec.get("model", "")
        if rec and pending(spec, rec, lock)[0]:
            chip = ("c-review", "Sign again")
        elif rec and rec.get("signed"):
            chip = ("c-signed", f"Signed · version {rec['signed']['version']}" + (" · changes not signed" if unsigned_changes(spec, rec) else ""))
        elif rec and rec.get("done"):
            chip = ("c-signed", "Done")
        else:                                          # not yet sent or signed: say how much of it still needs the lead
            n = entries_left(spec, rec)
            last = "ready to sign" if spec.get("gate") else "ready to send"
            if rec:
                chip = ("c-draft", "Draft · " + (f"{n} left for you" if n else last))
            else:
                chip = ("c-none", "Not started" + (f" · {n} for you" if n else ""))
        esc = lambda x: str(x).replace("&", "&amp;").replace("<", "&lt;")
        new = folded.get(spec["id"])
        row = (f'<a class="row" href="/f/{spec["id"]}?t={token}"><span class="g">{"Gate " + str(gate_of(spec)) if gate_of(spec) else ""}</span>'
               f'<span class="t"><b>{esc(spec["title"])}</b><div>{esc(state(spec, rec, lock))}'
               + (f'<br>Replaced by: {esc(new["title"])}' if new else "") + '</div></span>'
               f'<span class="chip {chip[0]}">{esc(chip[1])}</span></a>')
        (earlier if new else rows).append(row)
    tokens = (ROOT / "design" / "tokens.css").read_text(encoding="utf-8") if (ROOT / "design" / "tokens.css").exists() else ""
    body = board_row(token) + "\n".join(rows)
    if earlier:                                        # forms a later form replaced: folded away, nothing moved or deleted
        body += (f'\n<details class="earlier"><summary>Earlier forms ({len(earlier)}): replaced by a later form, kept as they were</summary>'
                 + "\n".join(earlier) + "</details>")
    return (HOME.replace("__TOKENS__", tokens).replace("__TOKEN__", token).replace("__MODEL__", model.replace("<", "&lt;"))
            .replace("__WHERE__", where(specs)[0] if specs else "")
            .replace("__ROWS__", body or '<p class="help">No forms yet.</p>'))


def board_row(token):
    """A first row on the home page for the parameter dashboard, once the model has a structure and parameters."""
    def has_rows(name):                                # a new project has both tables with a header and nothing else
        try:
            with (ROOT / "inputs" / name).open(encoding="utf-8-sig") as f:
                return sum(1 for line in f if line.strip()) > 1
        except OSError:
            return False
    if not (has_rows("structure.csv") and has_rows("parameters.csv") and (ROOT / "tools" / "parameter_board.py").exists()):
        return ""
    return (f'<a class="row" href="/parameters?t={token}"><span class="g">Dashboard</span><span class="t"><b>Parameters</b>'
            '<div>Every value by type, on the structure picture, with where it stands and what comes next</div></span>'
            '<span class="chip c-none">Open</span></a>\n')


def render(spec, token):
    tokens = (ROOT / "design" / "tokens.css").read_text(encoding="utf-8") if (ROOT / "design" / "tokens.css").exists() else ""
    head = (f"Gate {gate_of(spec)} · " if gate_of(spec) else "") + spec["title"]
    rec = read_answers(spec)
    if rec:
        rec["unsigned_changes"] = unsigned_changes(spec, rec)
        rec["lead_saved"] = lead_saved(rec)
        rec["sign_now"], rec["later"] = pending(spec, rec)
    if spec.get("gate") == 5 and to_confirm():
        spec = dict(spec, to_confirm=to_confirm())

    def js(o):
        return json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
    page = PAGE
    if spec.get("back") == "parameters":  # forms opened from the parameter dashboard lead back to it
        page = page.replace('href="/?t=__TOKEN__">&larr; All forms', 'href="/parameters?t=__TOKEN__">&larr; Parameters')
    return (page.replace("__TOKENS__", tokens).replace("__TITLE__", head).replace("__HEAD__", head)
            .replace("__MODEL__", spec.get("model", "").replace("<", "&lt;")).replace("__SPEC__", js(spec)).replace("__PREV__", js(rec)).replace("__SIGNER__", html_attr((signers() or [""])[0]))
            .replace("__TOKEN__", token))


def serve(port_file, port=0):
    # the same address every time for this project, so a tab the lead keeps open still works after a restart
    address = Path(port_file).parent / ".address.json"
    try:
        kept = json.loads(address.read_text())
    except (OSError, ValueError):
        kept = {}
    token = kept.get("token") or secrets.token_urlsafe(16)
    port = port or kept.get("port", 0)
    state_ = {"last": time.time()}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def query(self):
            """The values after the question mark, decoded: a type named "late mortality" arrives as late%20mortality, and
            undecoded it matched no parameter, so the form it opened was empty."""
            return dict(urllib.parse.parse_qsl((self.path.split("?", 1) + [""])[1], keep_blank_values=True))

        def send(self, code, body, ctype):
            b = body if isinstance(body, bytes) else body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            state_["last"] = time.time()
            if self.path.startswith("/favicon.ico"):
                return self.send(204, b"", "image/x-icon")
            if self.query().get("t") != token:
                return self.send(403, "This page needs the link the assistant opened.", "text/plain")
            path = self.path.split("?")[0]
            if path == "/favicon.ico":
                return self.send(204, b"", "image/x-icon")
            if path == "/font":
                f = ROOT / "design" / "fonts" / "OpenSans-latin-wght.woff2"
                return self.send(200, f.read_bytes(), "font/woff2") if f.exists() else self.send(404, "", "text/plain")
            if path == "/":
                return self.send(200, render_home(token), "text/html; charset=utf-8")
            if path == "/parameters/open":              # a type clicked on the dashboard: its form, written fresh, then opened
                try:
                    import parameter_board
                    q = self.query()
                    fid = parameter_board.open_new(ROOT) if q.get("new") else parameter_board.open_group(ROOT, q.get("group", ""))
                except Exception as e:                  # noqa: BLE001
                    return self.send(200, f"That form cannot be made yet: {e}", "text/plain; charset=utf-8")
                go = f"/f/{fid}?t={token}"
                return self.send(200, f'<!doctype html><meta http-equiv="refresh" content="0;url={go}"><a href="{go}">Open the form</a>',
                                 "text/html; charset=utf-8")
            if path == "/parameters":                   # the parameter dashboard (tools/parameter_board.py), always current
                try:
                    import parameter_board
                    return self.send(200, parameter_board.render(ROOT, token), "text/html; charset=utf-8")
                except Exception as e:                  # noqa: BLE001  (a page, not a crash, while the tables are being made)
                    return self.send(200, f"The parameter dashboard cannot be shown yet: {e}", "text/plain; charset=utf-8")
            if path == "/listen":                       # a `wait` of the assistant's, saying it is there for this form
                LISTENING[self.query().get("id", "")] = time.time()
                return self.send(200, "{}", "application/json")
            if path == "/state":
                try:
                    w = json.loads(WORK.read_text())
                except (OSError, ValueError):
                    w = {}
                if w.get("waiting"):                     # the lead has finished: say whether the assistant is listening for it
                    w["listening"] = [f for f, at in LISTENING.items() if time.time() - at < LISTEN_SECONDS]
                return self.send(200, json.dumps(w), "application/json")
            if path == "/file":                         # a figure, or a picture the lead shared: never anything else
                f = inside(self.query().get("p", ""), "reports", "inputs", "runs")
                if f and f.is_file() and f.suffix.lower() in SHOWN:
                    return self.send(200, f.read_bytes(), SHOWN[f.suffix.lower()])
                if f and f.is_file() and f.suffix.lower() == ".md":
                    return self.send(200, md_page(f), DOCS[".md"])
                if f and f.is_file() and f.suffix.lower() in DOCS:
                    return self.send(200, f.read_bytes(), DOCS[f.suffix.lower()])
                return self.send(404, "No such picture.", "text/plain")
            m = re.match(r"^/f/([A-Za-z0-9_-]+)$", path)
            if m and spec_path(m.group(1)).exists():
                try:                                    # the lead has opened the form that was ready: the note has done its job
                    if json.loads(WORK.read_text()).get("ready") == m.group(1):
                        WORK.unlink()
                except (OSError, ValueError):
                    pass
                return self.send(200, render(load_spec(spec_path(m.group(1))), token), "text/html; charset=utf-8")
            self.send(404, "No such form.", "text/plain")

        def do_POST(self):
            state_["last"] = time.time()
            q = self.query()
            if q.get("t") == token and self.path.startswith("/upload") and ID.match(q.get("id", "")):
                return self.send(200, json.dumps(self.upload(q)), "application/json")
            if q.get("t") == token and self.path.startswith("/folder") and ID.match(q.get("id", "")):
                body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8", "replace")
                return self.send(200, json.dumps(choose_or_check_folder(q.get("op", ""), body)), "application/json")
            if q.get("t") != token or not self.path.startswith("/save") or not ID.match(q.get("id", "")):
                return self.send(403, json.dumps({"ok": False, "message": "Not allowed."}), "application/json")
            try:
                payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                res = save(load_spec(spec_path(q["id"])), payload)
            except Exception as err:                    # noqa: BLE001  the lead sees the reason
                res = {"ok": False, "message": f"Could not save: {err}"}
            self.send(200, json.dumps(res), "application/json")

        def upload(self, q):
            """Copy a file the lead dropped on a "files" item into the item's folder, never over an existing file."""
            try:
                spec = load_spec(spec_path(q["id"]))
                item = next(i for i in spec["items"] if i["key"] == urllib.parse.unquote(q.get("key", "")) and i["type"] == "files")
            except (StopIteration, ValueError, OSError):
                return {"ok": False, "message": "This form has no place for files."}
            size = int(self.headers.get("Content-Length", 0))
            if size > UPLOAD_MB * 2**20:
                return {"ok": False, "message": f"That file is larger than {UPLOAD_MB} MB. Put it in the project's {item['folder']} folder yourself and tell the assistant."}
            data = self.rfile.read(size)
            folder = ROOT / item["folder"]
            folder.mkdir(parents=True, exist_ok=True)
            name = safe_name(urllib.parse.unquote(q.get("name", "")))
            target, n = folder / name, 2
            while target.exists():
                target, n = folder / f"{Path(name).stem}-{n}{Path(name).suffix}", n + 1
            target.write_bytes(data)
            return {"ok": True, "file": target.relative_to(ROOT).as_posix()}

    try:
        srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    except OSError:                                    # the kept port is taken by something else: take another
        srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    Path(port_file).parent.mkdir(parents=True, exist_ok=True)
    address.write_text(json.dumps({"port": srv.server_address[1], "token": token}), encoding="utf-8")
    Path(port_file).write_text(json.dumps({"base": base, "token": token, "pid": os.getpid()}), encoding="utf-8")

    def idle():
        while True:
            time.sleep(30)
            if time.time() - state_["last"] > IDLE_HOURS * 3600 and not waiting_for_lead():
                srv.shutdown()
                return
    threading.Thread(target=idle, daemon=True).start()
    try:
        srv.serve_forever()
    finally:
        try:
            Path(port_file).unlink()
        except OSError:
            pass


def server():
    """The running server's address and token, starting it if needed."""
    if SERVER.exists():
        info = json.loads(SERVER.read_text())
        try:
            os.kill(info["pid"], 0)
            return info
        except OSError:
            SERVER.unlink()
    subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "serve", str(SERVER)], cwd=ROOT,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(100):
        if SERVER.exists():
            return json.loads(SERVER.read_text())
        time.sleep(0.05)
    raise RuntimeError("the forms' page could not be started")


def cmd_working(message):
    """Tell the lead's open pages what the assistant is doing (a spinner and the message); an empty message clears it."""
    FORMS.mkdir(parents=True, exist_ok=True)
    if not (message or "").strip():
        WORK.unlink(missing_ok=True)
        print("The pages no longer show the assistant as working.")
        return 0
    WORK.write_text(json.dumps({"working": message.strip(), "since": kc().now()}), encoding="utf-8")
    print(f"The lead's open pages now show: The assistant is working: {message.strip()}")
    return 0


def cmd_wait(form, timeout=0):
    """Block until the lead presses Done (or signs) on FORM, then print what they answered. Meant to run in the
    background right after `open`, so the assistant is told without the lead having to say so in the chat."""
    spec = load_spec(spec_path(form))
    def mark():
        rec = read_answers(spec) or {}
        return max(rec.get("done") or "", (rec.get("signed") or {}).get("at") or "", rec.get("for_assistant") or "")
    def waiting_on_me():                               # finished, and the assistant has not started on it yet
        try:
            return json.loads(WORK.read_text()).get("waiting") == spec["id"]
        except (OSError, ValueError):
            return False
    def listening():                                   # tell the page's server, so the page can tell the lead that the assistant will hear
        try:
            info = json.loads(SERVER.read_text())
            urllib.request.urlopen(f"{info['base']}/listen?t={info['token']}&id={spec['id']}", timeout=2).read()
        except Exception:                              # noqa: BLE001  no page open, or it has closed: the wait goes on reading the answers
            pass
    start, t0, said = mark(), time.time(), 0.0
    while True:
        if time.time() - said >= 5:
            listening(); said = time.time()
        now = mark()
        half = ((read_answers(spec) or {}).get("signed") or {}).get("writing") and time.time() - answers_path(spec).stat().st_mtime < 600
        if ((now and now != start) or (now and waiting_on_me())) and not half:
            asked = (read_answers(spec) or {}).get("explain_asked")
            print(f"The lead {'asked for an explanation on' if asked else 'has finished'} the form \"{spec['title']}\".")
            code = cmd_status(form)
            if spec.get("gate") == 5 and mark() == ((read_answers(spec) or {}).get("signed") or {}).get("at") and kc().released():
                print("\nGate 5 is signed: making the release (tools/release.py).", flush=True)
                return subprocess.run([sys.executable, str(ROOT / "tools" / "release.py")], cwd=ROOT).returncode or code
            return code
        if timeout and time.time() - t0 > timeout:
            print(f"No answer on \"{spec['title']}\" after {timeout} seconds.")
            return 3
        time.sleep(2)


def unfilled(spec):
    """The marks of a starter form that were not filled in: any text in square brackets in what the lead would read
    ("[the decision]", "[write: ...]", "[each proposal, one option each]"), but not a citation of sources by number
    ("[S1]", "[S1, S2]") or an interval ("[0.5, 0.9]"). Words meant for the lead go in round brackets."""
    found = set()

    def walk(x):
        if isinstance(x, str):
            for m in re.findall(r"\[[^\]\[]{3,}\]", x):
                # a mark begins "the " or "write:", or is a phrase of three words or more with no number in it; an interval
                # ("[0.5, 0.9]"), a citation ("[S1, S2]") or a quoted range ("[95% interval 0.2 to 0.4]") is not one
                if re.match(r"\[(?:the |write:)", m) or (re.match(r"\[[A-Za-z]", m) and len(m.split()) >= 3 and not re.search(r"\d", m)):
                    found.add(m)
        elif isinstance(x, dict):
            for key, v in x.items():
                if key not in ("id", "key", "target", "sources", "file", "folder", "source_rows", "source_missing"):
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(spec)
    return sorted(found)


def waiting_for_lead(now=None):
    """A form the assistant opened in the last WAIT_DAYS days that the lead has not saved since it was opened."""
    now = now or time.time()
    try:
        opened = json.loads(OPENED.read_text())
    except (OSError, ValueError):
        return False
    for fid, when in opened.items():
        if now - when > WAIT_DAYS * 86400:
            continue
        ans = FORMS / f"{fid}.answers.json"
        if not ans.exists() or ans.stat().st_mtime < when:
            return True
    return False


def note_opened(fid):
    try:
        opened = json.loads(OPENED.read_text())
    except (OSError, ValueError):
        opened = {}
    opened = {k: v for k, v in opened.items() if time.time() - v <= WAIT_DAYS * 86400}
    opened[fid] = time.time()
    OPENED.write_text(json.dumps(opened), encoding="utf-8")


def cmd_open(form, browser=True):
    spec = load_spec(spec_path(form))
    left = unfilled(spec)
    if left:
        print("Not opened: the form still has marks to fill in: " + ", ".join(left)); return 2
    probs = target_problems(spec)
    if probs:
        print("Not opened: signing could not fill the target:\n  " + "\n  ".join(probs)); return 2
    if spec.get("source_missing"):
        print(f"Not opened: the form cites {', '.join(spec['source_missing'])}, which {spec['sources']} does not hold. "
              "Add each source to the table, looked up, or take the citation out."); return 2
    coded, no_time = for_the_lead(spec)
    hard = [c for c in coded if c[2]]
    if hard:
        print("Not opened: the plain parts of an entry hold words from the code, which the lead cannot read: "
              + "; ".join(f"{key}: {', '.join(words)}" for key, words, _ in hard)
              + ". Say what they do in plain words; the names go in the entry's 'help' (shown as the technical detail)."); return 2
    FORMS.mkdir(parents=True, exist_ok=True)
    WORK.write_text(json.dumps({"ready": spec["id"], "title": spec["title"], "since": kc().now()}), encoding="utf-8")
    note_opened(spec["id"])
    if os.environ.get("SHEENA_SESSION"):               # the lead's answers belong to the chat that opened the form
        opened = form_sessions()
        opened[spec["id"]] = os.environ["SHEENA_SESSION"]
        SESSIONS.write_text(json.dumps(opened), encoding="utf-8")
    info = server()
    url = f"{info['base']}/f/{spec['id']}?t={info['token']}"
    k = kc()
    if k.log_started():
        k.log_event("note", f"Form \"{spec['title']}\" opened for the lead in the browser", ref=f"reports/forms/{spec['id']}.json")
    print(f"The form \"{spec['title']}\" is " + ("open in the browser" if browser else "ready at this address (no browser was opened)") + f":\n  {url}")
    print(f"All forms: {info['base']}/?t={info['token']}")
    print("Give the lead a link whole, with everything after the question mark: without it the page does not open.")
    typed = typed_numbers(spec)
    if typed:                                          # AGENTS.md, "Numbers in text come from files": a form's words are text the lead decides on
        print("NOTE  the form's own words hold numbers (" + ", ".join(typed[:12]) + ("..." if len(typed) > 12 else "") + "). Check each against the file it "
              "comes from before the lead reads it: a count typed from memory into a form has been wrong before.")
    if coded:                                          # AGENTS.md, "How to write to people"
        print("NOTE  words from the code stand where the lead reads them (" + "; ".join(f"{key}: {', '.join(words[:4])}" for key, words, _ in coded[:8])
              + ("..." if len(coded) > 8 else "") + "). Say what each does in plain words; a name the lead never uses belongs in the entry's help.")
    if no_time:
        print("NOTE  an option speaks of running something again and does not say what it costs (" + "; ".join(no_time[:8]) + "). Give the option a "
              "\"rerun\": which analyses, how long on this computer and on the cluster (python tools/time_report.py), and what it changes.")
    raw = [d.get("file", "") for d in spec.get("documents", []) if str(d.get("file", "")).lower().endswith((".csv", ".txt", ".xlsx"))]
    if raw:                                            # the lead asked that every link in a form open as a page: these open as raw text or download
        print("NOTE  the form links " + ", ".join(raw) + ", which a browser shows as raw text or downloads. Put what the lead needs into a "
              "Markdown page and link that, or its PDF (python tools/print_pages.py).")
    unchecked = [r["n"] for r in spec.get("source_rows", []) if r.get("unchecked")]
    if unchecked:
        print(f"Note: the form cites {', '.join(unchecked)}, marked not checked in {spec['sources']}: the page shows "
              f"{'it' if len(unchecked) == 1 else 'them'} as not checked, supporting no recommendation. Look "
              f"{'it' if len(unchecked) == 1 else 'them'} up, or make sure no recommendation rests on {'it' if len(unchecked) == 1 else 'them'}.")
    buttons = "Save draft or Approve and sign" if spec.get("gate") else "Save for later or Done"
    print(f"It saves itself when the lead presses {buttons}. Then: python tools/form.py status " + spec["id"])
    if browser:
        webbrowser.open(url)
    return 0


AGAIN = re.compile(r"\bre-?run|\brun(?:ning)?\b[^.;:]{0,40}\bagain\b|\brecalculat|\brebuil[dt]\b", re.I)


def for_the_lead(spec):
    """Two things about a form's words, found before the lead reads them. First, words from the code (kit_common.code_words:
    a name with an underscore, a file name, a line number, text in backticks) in what the lead reads to decide: an
    entry's label, its three plain parts, its options, the question and the reason for not choosing. Each as
    (entry, words, in a plain part). The help is left out: it is where such names belong. Second, the options that
    speak of running something again and carry no "rerun" saying what that costs."""
    k = kc()
    coded, no_time = [], []
    for i in spec.get("items", []):
        if i.get("fixed"):
            continue
        in_plain = [w for v in list((i.get("plain") or {}).values()) + [(i.get("explain") or {}).get("more", ""), (i.get("explain") or {}).get("example", "")]
                    for w in k.code_words(v)]
        words = in_plain + [w for t in [i.get("label"), i.get("unsure"), (i.get("ask") or {}).get("question")]
                            + [x for o in i.get("options", []) for x in (o.get("value"), o.get("detail"))] for w in k.code_words(t or "")]
        if words:
            coded.append((i["key"], list(dict.fromkeys(words)), bool(in_plain)))
        for o in i.get("options", []):
            said = f"{o.get('value') or ''} {o.get('detail') or ''}"
            if not o.get("rerun") and AGAIN.search(said) and not re.search(r"\b(?:no|nothing|not|without)\b[^.;]{0,30}" + AGAIN.pattern, said, re.I):
                no_time.append(f"{i['key']}: \"{str(o.get('value'))[:50]}\"")
    return coded, no_time


def typed_numbers(spec):
    """Numbers above 12 (and any with a decimal point or a per cent sign) in the words the assistant wrote into a form:
    its introduction, and each entry's help, question and reason for not choosing. Years and the numbers of sources
    (S1, v12) are left out. For a note when the form is opened; the form tool cannot know where a number came from."""
    words = [spec.get("intro") or ""] + [str(i.get(key) or "") for i in spec.get("items", []) for key in ("help", "unsure")] \
        + [str(v) for i in spec.get("items", []) for v in list((i.get("plain") or {}).values()) + [(i.get("explain") or {}).get("more", ""), (i.get("explain") or {}).get("example", "")]] \
        + [str((i.get("ask") or {}).get("question") or "") for i in spec.get("items", [])]
    found = []
    for text in words:
        text = re.sub(r"https?://\S+|doi:\S+|\b10\.\d{4,}/\S+", " ", text)
        for m in re.finditer(r"(?<![A-Za-z0-9./-])\d[\d,]*(?:\.\d+)?%?(?![A-Za-z0-9-]|\.\d)", text):
            n = m.group(0)
            plain = n.rstrip("%").replace(",", "")
            if re.fullmatch(r"(19|20)\d\d", plain) or (plain.isdigit() and int(plain) <= 12 and not n.endswith("%")):
                continue
            if n not in found:
                found.append(n)
    return found


def cmd_home(browser=True):
    info = server()
    url = f"{info['base']}/?t={info['token']}"
    print(f"All forms of this project:\n  {url}")
    if browser:
        webbrowser.open(url)
    return 0


def cmd_list():
    specs = all_specs()
    if not specs:
        print("No forms yet (reports/forms/)."); return 0
    now, later = [], 0
    folded = replaced_by(specs)
    k = kc()
    lock = k.release_lock()
    for spec in sorted(specs, key=lambda sp: sp["id"] in folded):         # the forms a later form replaced come last
        rec = read_answers(spec)
        again, wait = pending(spec, rec, lock)
        now += [spec["id"]] if again else []
        later += bool(wait)
        g = f"Gate {spec['gate']}" if spec.get("gate") else "form"
        print(f"{g:7} {spec['id']}: {state(spec, rec, lock)}" + (f" [earlier form, replaced by {folded[spec['id']]['id']}]" if spec["id"] in folded else ""))
    if now:
        print(f"\nTo sign again now: {', '.join(now)}. Tell the lead what changed, then reopen.")
    if later:
        print(f"\n{later} signed form{'s have' if later > 1 else ' has'} changes that signing Gate 5 will confirm: nothing to do now. "
              "Do not reopen them (a fundamental change: python tools/form.py fundamental FORM --why \"...\").")
    if lock is not None and not lock["changed"]:
        print(f"\nReleased ({lock['version']}) and the engine and inputs are as released: no gate or form is signed again, and questions go to the lead in the chat.")
    rec5 = k.gate5_record()[1]
    if k.released() and rec5 and "model_sha" in rec5["signed"] and not rec5["signed"].get("made"):
        print("\nThe release is not made yet: python tools/release.py")
    return 0


def cmd_fundamental(form, why):
    """Mark a signed gate as needing the lead's signature again now, for a fundamental change."""
    spec = load_spec(spec_path(form))
    rec = read_answers(spec)
    if not rec or not rec.get("signed"):
        print(f"{spec['id']} is not signed: nothing to mark."); return 2
    if len(why.split()) < 3:
        print('Say what changed, in words the lead will read: --why "..."'); return 2
    if kc().release_lock() is not None:
        print("The model is released: only Gate 5 is signed again, and only when the engine or inputs change (the form says so by itself)."); return 2
    rec.setdefault("needs_review", []).append({"because": why, "fundamental": True, "at": kc().now()})
    write_answers(spec, rec)
    if kc().log_started():
        kc().log_event("note", f"{spec['title']}: a fundamental change, to be signed again now: {why}", ref=spec["id"])
    print(f"Marked: reopen it for the lead (python tools/form.py open {spec['id']}). Until it is signed, the dashboard is not published.")
    return 0


def cmd_status(form):
    spec = load_spec(spec_path(form))
    rec = read_answers(spec)
    print(f"Form \"{spec['title']}\" ({spec['id']}): {state(spec, rec)}.")
    if rec and rec.get("declined"):
        print(f"The lead declined the assistant's proposal on: {', '.join(rec['declined']['entries'])} ({rec['declined']['at'][:16]}).")
    if rec and rec.get("explain_asked"):
        print(f"The lead asked for an explanation on {', '.join(rec['explain_asked'])} ({rec['for_assistant'][:16].replace('T', ' ')}). Explain each "
              "in the chat, with an example from the project, ask again, and write the answer the lead gives into the form (python tools/form.py answer).")
    elif rec and rec.get("for_assistant"):
        print(f"The lead sent this form to you unsigned ({rec['for_assistant'][:16].replace('T', ' ')}), with notes to be worked in before signing. Read "
              "the notes below; where one changes an entry, put the change into the form (python tools/form.py propose); then tell the lead the form is ready to sign.")
    if not rec:
        return 0
    seen = with_new(spec, rec["answers"], mark=lead_saved(rec))               # an entry added since the lead saved stands at its recommendation, as on the page
    for line in summary(spec, seen):
        print("  " + line)
    if rec.get("chat"):
        print(f"Answered from the lead's words in the chat ({rec['chat']['at'][:16].replace('T', ' ')}): \"{rec['chat']['words']}\"")
    g = rec.get("signed")
    if g and g.get("unread_comments_at_signing"):
        first = not g.get("unread_read_on")           # said in full once; afterwards as a fact about the signature, not as something still to do
        print(("Signed with comments the assistant had not read: " if first else f"Signed with comments the assistant read only afterwards ({g['unread_read_on'][:10]}): ")
              + ", ".join(g["unread_comments_at_signing"]) + (". Read them now; where one changes the meaning, put the change to the lead." if first else "."))
        g.setdefault("unread_read_on", kc().now())
    again, wait = pending(spec, rec)
    for x in again:
        print(f"To sign again now: {x}")
    for x in wait:
        print(f"Confirmed when Gate 5 is signed: {x}")
    waits = [i.get("label", i["key"]) for i in spec["items"] if asked_to_explain(seen.get(i["key"], {}))]
    if waits:
        print("The lead asked you to explain, before choosing: " + "; ".join(waits) + ". Explain each in the chat in plain words, with a worked example "
              "from the project's numbers, ask again, and write the answer he gives in the chat (python tools/form.py answer).")
    if not g or unsigned_changes(spec, rec):
        probs = problems_for_signing(spec, seen)
        if probs:
            print("Before it can be signed:\n  " + "\n  ".join(probs))
    by_key = {i["key"]: i for i in spec["items"]}        # what the assistant has now read of the lead's notes to it
    rec["comments_read"] = {key: note_to_assistant(by_key[key], a) for key, a in rec["answers"].items() if key in by_key and note_to_assistant(by_key[key], a)}
    rec.pop("unsigned_changes", None)
    write_answers(spec, rec)
    kc().form_read(spec["id"])                         # no longer news for the other tools (kit_common.form_news)
    return 0


def cmd_propose(form, key, value, why):
    """Put the assistant's suggested answer into the form, marked as proposed, for the lead to check and sign."""
    spec = load_spec(spec_path(form))
    item = next((i for i in spec["items"] if i["key"] == key), None)
    if not item:
        print(f"No entry '{key}' in {spec['id']}. Entries: " + ", ".join(i["key"] for i in spec["items"])); return 2
    if item.get("fixed"):
        print(f"'{key}' was decided before and is not asked; change it in the form file."); return 2
    if not why.strip():
        print("Say why (--why): the lead sees it beside the proposal."); return 2
    rec = read_answers(spec) or {"form": spec["id"], "saved": kc().now(), "answers": {}}
    a = dict(rec["answers"].get(key, {}))
    before = entry_text(a)
    if item["type"] == "multi":
        a["value"] = [v.strip() for v in value.split(";") if v.strip()]
    else:
        a["value"] = value
    if not a.get("proposed"):                          # what the proposal replaced, so that `withdraw` can put it back
        a["before_proposal"] = {f: rec["answers"][key][f] for f in ("value", "comment", "reply") if f in rec["answers"].get(key, {})} if key in rec["answers"] else None
    a["proposed"] = why.strip()
    a["comment"] = ""
    rec["answers"][key] = a
    write_answers(spec, rec)
    k = kc()
    if k.log_started():
        k.log_event("plan", f"Proposed in the form \"{spec['title']}\", {item.get('row') or item.get('label') or key}: \"{before}\" to "
                    f"\"{entry_text(a)}\" ({why.strip()}). The lead checks and signs.", ref=f"reports/forms/{spec['id']}.answers.json")
    print(f"Proposed: {item.get('label') or key}: \"{entry_text(a)}\". The form shows it as proposed until the lead saves or signs.")
    return 0


def cmd_withdraw(form, key):
    """Take the assistant's proposal for one entry back: the entry stands again as it did before the proposal (the
    lead's saved answer; failing that the signed answer; failing that the form's own recommendation)."""
    spec = load_spec(spec_path(form))
    item = next((i for i in spec["items"] if i["key"] == key), None)
    rec = read_answers(spec)
    a = ((rec or {}).get("answers") or {}).get(key) or {}
    if not item or not a.get("proposed"):
        print(f"Nothing to withdraw: '{key}' in {spec['id']} holds no proposal of the assistant's."
              + ("" if item else " Entries: " + ", ".join(i["key"] for i in spec["items"]))); return 2
    was = entry_text(a)
    before = a.get("before_proposal") if "before_proposal" in a else ((rec.get("signed") or {}).get("answers") or {}).get(key)
    if before:
        rec["answers"][key] = {f: before[f] for f in ("value", "comment", "reply") if f in before}
    else:
        rec["answers"].pop(key)
    write_answers(spec, rec)
    k = kc()
    name = item.get("row") or item.get("label") or key
    if k.log_started():
        k.log_event("plan", f"Proposal withdrawn in the form \"{spec['title']}\", {name}: \"{was}\" is no longer proposed; the entry stands as before"
                    + (f" (\"{entry_text(rec['answers'][key])}\")" if before else " (the form's recommendation)") + ".", ref=f"reports/forms/{spec['id']}.answers.json")
    print(f"Withdrawn: {name} stands as it did before the proposal" + (f": \"{entry_text(rec['answers'][key])}\"." if before else " (the form's own recommendation)."))
    return 0


def cmd_answer(form, words, recommended, sets, notes, replies):
    """Fill a form's answers from what the lead said in the chat (AGENTS.md: "A lead who would rather answer in the chat
    may"). The words must be the lead's own. It never signs: a gate is then ready for the lead to sign in the page."""
    spec = load_spec(spec_path(form))
    words = " ".join((words or "").split())
    if not words:
        print("Give the lead's own words (--words \"...\"), as they wrote them in the chat. A reply the software made because the "
              "lead was not there is not the lead's answer: leave the form unanswered and say so."); return 2
    if not (recommended or sets or notes or replies):
        print("Say which answers the words give: --recommended (every recommendation as it stands), or --set KEY=VALUE, "
              "--note KEY=TEXT, --reply KEY=TEXT for single entries."); return 2
    by_key = {i["key"]: i for i in spec["items"]}
    pairs = {}
    for kind, given in (("value", sets), ("comment", notes), ("reply", replies)):
        for g in given or []:
            key, sep, val = g.partition("=")
            if not sep or key not in by_key or by_key[key].get("fixed"):
                print(f"'{g}': write KEY=TEXT, with the key of an entry that is asked. Entries: " + ", ".join(i["key"] for i in spec["items"] if not i.get("fixed"))); return 2
            pairs.setdefault(key, {})[kind] = val.strip()
    k = kc()
    when = k.now()
    rec = read_answers(spec) or {"form": spec["id"], "answers": {}}
    ans = dict(rec.get("answers") or {})
    if recommended:                                    # each entry not yet answered takes the assistant's recommendation; one it did not choose for stays empty
        for key, a in with_new(spec, ans).items():
            if key not in ans and as_text(a.get("value")).strip():
                ans[key] = dict(a, said_in_chat=True)
    for key, p in pairs.items():
        i, a = by_key[key], dict(ans.get(key) or {"value": [] if by_key[key]["type"] == "multi" else ""})
        if "value" in p:
            v = [x.strip() for x in p["value"].split(";") if x.strip()] if i["type"] == "multi" else p["value"]
            known = [o["value"] for o in i["options"]]
            bad = [x for x in ([v] if not isinstance(v, list) else v) if known and x not in known and not i.get("other")]
            if bad:
                print(f"{key}: \"{bad[0]}\" is not one of its options, and the entry takes no other answer. Options: " + " | ".join(known)); return 2
            a["value"] = v
        a.update({f: p[f] for f in ("comment", "reply") if f in p})
        a.pop("proposed", None), a.pop("before_proposal", None)
        ans[key] = dict(a, said_in_chat=True)
    left = problems_for_signing(spec, ans)
    rec.update(form=spec["id"], saved=when, answers=ans, chat={"words": words, "at": when})
    rec.pop("for_assistant", None)
    rec.pop("explain_asked", None)
    ready = not left
    if ready and not spec.get("gate"):
        rec["done"] = when
    else:
        rec.pop("done", None)
    write_answers(spec, rec)
    ref = f"reports/forms/{spec['id']}.answers.json"
    if k.log_started():
        k.log_event("decision", f"Form \"{spec['title']}\" answered from the lead's words in the chat (\"{words}\"), written in by the assistant"
                    + ("" if ready else "; not complete") + ":\n" + "\n".join(summary(spec, ans)), by="lead", ref=ref)
    if ready and not spec.get("gate"):
        k.form_read(spec["id"])
    print(f"Written into \"{spec['title']}\" from the lead's words in the chat:")
    for line in summary(spec, ans):
        print("  " + line)
    if left:
        print("Still needed before it is " + ("signed" if spec.get("gate") else "done") + ":\n  " + "\n  ".join(left))
    elif spec.get("gate"):
        print("A gate is signed only in the form: the answers are filled in; open it for the lead to sign (python tools/form.py open " + spec["id"] + ").")
    else:
        print("The form is recorded as done, with the lead's words. The lead can still open it and change any answer.")
    return 0


def cmd_stop():
    if not SERVER.exists():
        print("The forms' page is not open."); return 0
    info = json.loads(SERVER.read_text())
    try:
        os.kill(info["pid"], 15)
    except OSError:
        pass
    try:
        SERVER.unlink()
    except OSError:
        pass
    print("Closed."); return 0


def self_test():
    """In a scratch project, through the page as the browser uses it."""
    import shutil
    import tempfile
    import urllib.request
    fails = []

    def ok(cond, what):
        print(("ok    " if cond else "FAIL  ") + what)
        if not cond:
            fails.append(what)

    back = render({"id": "x", "title": "T", "items": [], "back": "parameters"}, "TOK")
    ok('href="/parameters?t=TOK">&larr; Parameters' in back and "All forms" not in back
       and "&larr; All forms" in render({"id": "y", "title": "T", "items": []}, "TOK"),
       "a form opened from the parameter dashboard leads back to it; others to all forms")
    sq = {"items": [{"key": "d", "type": "choice", "label": "Decision", "options": ["Keep", "Replace it (say with what in the comment)"]},
                    {"key": "q", "type": "text", "label": "Where", "ask": {"question": "Which countries?"}},
                    {"key": "s", "type": "text", "label": "Setting", "recommended": "Example countries", "ask": {"question": "Which countries?"}}]}
    for i in sq["items"]:
        i["ask_only"] = ask_only(i)
    told = {"d": {"value": "Replace it (say with what in the comment)", "comment": "0.3"}, "q": {"value": "", "reply": "India"}, "s": {"value": "Example countries", "reply": "India"}}
    ok(unread_comments(sq, {}, told) == ["Setting"]
       and unread_comments(sq, {}, dict(told, d={"value": "Keep", "comment": "but check the source"})) == ["Decision", "Setting"]
       and unread_comments(sq, {"comments_read": {"s": "India"}}, told) == [],
       "at signing, a note the answer itself asks for and the reply to an entry that is only a question are the lead's answer, not notes the assistant must read first; "
       "a comment on any other answer, and a reply under an entry that has its own answer, are")
    ok(typed_numbers({"intro": "Seven of the 10 open findings wait on the authors; 3 are new since 2021 (S12, v59, doi:10.1016/j.jval.2025.06.018). The cost is 1,250.5 and 40% lower.",
                      "items": [{"help": "Of 295 values, 12 are placeholders.", "ask": {"question": "Is 0.03 right?"}}]}) == ["1,250.5", "40%", "295", "0.03"]
       and safe_name("a" * 200 + ".pdf").endswith(".pdf") and len(safe_name("a" * 200 + ".pdf")) == 120 and safe_name("short name.pdf") == "short name.pdf",
       "the numbers a form's words hold are listed when it is opened (small counts, years and the numbers of sources are not); a long file name keeps its ending")
    sp = {"items": [{"key": "d", "type": "choice", "label": "Decision", "options": ["Keep", "Replace it (say with what in the comment)"]}]}
    ok(problems_for_signing(sp, {"d": {"value": "Replace it (say with what in the comment)", "comment": ""}}) ==
       ["Decision: the answer asks you to say why or what in the comment"]
       and not problems_for_signing(sp, {"d": {"value": "Replace it (say with what in the comment)", "comment": "0.3"}})
       and not problems_for_signing(sp, {"d": {"value": "Keep", "comment": ""}}),
       "an answer that asks for a comment is not done without one")

    with tempfile.TemporaryDirectory() as t:
        proj = Path(t) / "P"
        (proj / "tools").mkdir(parents=True)
        for f in ("form.py", "kit_common.py", "log.py", "print_pages.py", "plain.py"):
            shutil.copy2(ROOT / "tools" / f, proj / "tools" / f)
        shutil.copytree(ROOT / "design", proj / "design")
        for f in ("decision-problem.md", "sign-off.md", "decisions.md"):
            shutil.copy2(ROOT / "templates" / f, proj / f)
        (proj / "KIT-STATUS.md").write_text("Draft 9.9\n")
        (proj / "STATUS.md").write_text("# Status\n")
        subprocess.run([sys.executable, "tools/log.py", "start", "--assistant", "test", "--model", "test"], cwd=proj, capture_output=True)
        g1 = {"id": "g1", "title": "The question", "gate": 1, "gate_name": "Question", "target": "decision-problem.md",
              "model": "Toy", "items": [
                  {"key": "pop", "row": "Population", "label": "Who enters?", "type": "text", "recommended": "Children with r/r B-ALL"},
                  {"key": "strat", "row": "Strategies compared (include current practice)", "type": "multi",
                   "options": ["Chemotherapy", "CAR-T"], "recommended": ["Chemotherapy", "CAR-T"], "unsure": "which products"},
                  {"key": "setting", "row": "Setting, currency and price year", "type": "text", "recommended": "Example countries",
                   "ask": {"question": "Which countries?", "suggestion": "India and Brazil"}},
                  {"key": "route", "row": "Route", "type": "choice", "options": ["new", "update"], "recommended": "new", "fixed": "decided at set-up"},
                  {"key": "type", "row": "Type of analysis", "type": "choice", "options": ["Cost-effectiveness", "Budget impact"],
                   "recommended": "Cost-effectiveness", "key_decision": True}]}
        g2 = {"id": "g2", "title": "Structure", "gate": 2, "gate_name": "Structure", "model": "Toy", "target": "reports/structure.md",
              "items": [{"key": "type", "row": "Type of model", "label": "Type of model", "type": "text", "recommended": "Microsimulation"}]}
        g0 = {"id": "g0", "title": "What you have", "model": "Toy", "part_of": 2, "sources": "reports/src.csv", "intro": "As S1 says.", "next": "I will draft the structure.", "figures": [{"file": "reports/pic.svg", "caption": "A picture"}],
              "items": [{"key": "have", "label": "Anything to share?", "type": "choice", "unsure": "only you know",
                         "options": [{"value": "Yes", "figures": [{"file": "reports/pic2.svg", "caption": "Yes, pictured"}]}, "No"]},
                        {"key": "files", "label": "Anything you have", "type": "files", "optional": True, "show_if": {"key": "have", "value": "Yes"}},
                        {"key": "note", "label": "Notes", "type": "longtext", "optional": True},
                        {"key": "where", "label": "Where?", "type": "text", "ask": {"question": "Which countries?"}}]}
        (proj / "reports" / "forms").mkdir(parents=True)
        (proj / "reports" / "pic.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>')
        (proj / "reports" / "pic2.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>')
        (proj / "secret.txt").write_text("private")
        (proj / "reports" / "structure.md").write_text("# S\n\n| Item | Decision |\n|---|---|\n| Type of model | |\n\nApproved by: (not yet)  Date: (not yet)\n")
        (proj / "reports" / "src.csv").write_text("n,citation,doi_or_url,kind,checked\nS1,Siebert U. State-transition modeling. 2012,https://doi.org/10.1016/j.jval.2012.06.014,methods guidance,PubMed 2026-12-12\nS2,Uncited paper. 2020,,other,PubMed 2026-12-12\n")
        g3 = {"id": "g3", "title": "The picture", "model": "Toy", "intro": "Two things to read first.\n\n- The paper: https://doi.org/10.1000/xyz.\n- The **second** note\n\nThen answer.", "items": [
            {"key": "look", "label": "Does the picture look right?", "type": "choice", "unsure": "only you can say",
             "options": ["Looks right", "Something is wrong (say what in the comment)"]},
            {"key": "who", "label": "Reviewer", "type": "text", "recommended": "Dr A"}]}
        for s in (g1, g2, g0, g3):
            (proj / "reports" / "forms" / f"{s['id']}.json").write_text(json.dumps(s))
        rf = proj / "reports" / "forms" / ".server.json"
        proc = subprocess.Popen([sys.executable, "tools/form.py", "serve", str(rf)], cwd=proj)

        def tool(*args):
            return subprocess.run([sys.executable, "tools/form.py", *args], cwd=proj, capture_output=True, text=True).stdout

        def rec(i):
            return json.loads((proj / f"reports/forms/{i}.answers.json").read_text())
        try:
            for _ in range(100):
                if rf.exists():
                    break
                time.sleep(0.05)
            info = json.loads(rf.read_text())
            base, tok = info["base"], info["token"]

            def get(path):
                return urllib.request.urlopen(f"{base}{path}?t={tok}").read().decode()

            def post(i, payload, token=True):
                req = urllib.request.Request(f"{base}/save?id={i}" + (f"&t={tok}" if token else ""), data=json.dumps(payload).encode(),
                                             headers={"Content-Type": "application/json"})
                try:
                    return json.loads(urllib.request.urlopen(req).read())
                except urllib.error.HTTPError as e:
                    return {"ok": False, "code": e.code}
            home = get("/")
            ok("The question" in home and "Structure" in home and home.count("Not started") == 4, "the home page lists every form, not started")
            tool("working", "Searching published models")
            st = json.loads(get("/state"))
            ok(st.get("working") == "Searching published models" and st.get("since"), "the assistant's working note is served to the pages")
            tool("working", "")
            ok(json.loads(get("/state")) == {}, "and cleared")
            ok("You are at <b>Gate 1, Question</b>" in home and "Waiting for you: The question" in home
               and '<span class="g">Gate 2</span><span class="t"><b>What you have' in home,
               "the home page says which gate the project is at, and a step within a gate is shown under that gate")

            def upload(name, data, key="files"):
                req = urllib.request.Request(f"{base}/upload?t={tok}&id=g0&key={key}&name={urllib.parse.quote(name)}", data=data)
                return json.loads(urllib.request.urlopen(req).read())
            u1, u2 = upload("my tree.trex", b"one"), upload("my tree.trex", b"two")
            ok(u1["ok"] and u1["file"] == "inputs/from-lead/my tree.trex" and (proj / u1["file"]).read_bytes() == b"one"
               and u2["file"] == "inputs/from-lead/my tree-2.trex", "a dropped file is copied into inputs/from-lead/, never over another")
            u3 = upload("../../escape.txt", b"x")
            ok(u3["ok"] and u3["file"] == "inputs/from-lead/escape.txt" and not (Path(t) / "escape.txt").exists(),
               "a file name cannot reach outside the folder")
            ok(not upload("a.txt", b"x", key="note")["ok"], "only a files item takes files")
            ok(urllib.request.urlopen(f"{base}/file?t={tok}&p=reports/pic.svg").headers["Content-Type"] == "image/svg+xml",
               "a figure in reports/ is shown")
            (proj / "reports" / "my pic.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>')
            ok(urllib.request.urlopen(f"{base}/file?t={tok}&p=" + urllib.parse.quote("reports/my pic.svg")).headers["Content-Type"] == "image/svg+xml",
               "a name with a space, sent encoded as the page sends it, is decoded (a type named \"late mortality\" once opened an empty form)")
            (proj / "reports" / "report.pdf").write_bytes(b"%PDF-1.4 a report")
            (proj / "reports/forms/dc.json").write_text(json.dumps({"id": "dc", "title": "A report to sign", "documents": [{"file": "reports/report.pdf", "label": "The report"}],
                                                                    "items": [{"key": "a", "type": "text"}]}))
            ok('"label": "The report"' in get("/f/dc") and "SPEC.documents" in get("/f/dc")
               and urllib.request.urlopen(f"{base}/file?t={tok}&p=reports/report.pdf").headers["Content-Type"] == "application/pdf",
               "a form links to the document the lead is asked to sign, and the document opens from the form")
            (proj / "reports" / "t.csv").write_text("a,b\n1,2\n")
            (proj / "reports/forms/dc.json").write_text(json.dumps({"id": "dc", "title": "x", "documents": [{"file": "reports/t.csv"}], "items": [{"key": "a", "type": "text"}]}))
            ok("links reports/t.csv" in tool("open", "dc", "--no-browser"), "a form that links a spreadsheet file is noted when opened")
            (proj / "reports" / "results.md").write_text("# Results\n\n| Measure | A | B |\n|---|---|---|\n| Cost | 1 | 2 |\n")
            r = urllib.request.urlopen(f"{base}/file?t={tok}&p=reports/results.md")
            body = r.read().decode()
            ok(r.headers["Content-Type"].startswith("text/html") and "<table" in body and "| Measure |" not in body,
               "a Markdown document opens as a page with its table laid out, not as raw text")
            (proj / "reports/forms/dc.json").write_text(json.dumps({"id": "dc", "title": "x", "documents": [{"file": "reports/none.pdf"}], "items": [{"key": "a", "type": "text"}]}))
            try:
                load_spec(proj / "reports/forms/dc.json"); ok(False, "a document that does not exist is refused")
            except ValueError as e:
                ok("does not exist yet" in str(e), "a form that names a document which does not exist is refused, not opened with a dead link")
            (proj / "reports/forms/dc.json").unlink()
            for bad_p in ("secret.txt", "../secret.txt", "reports/../secret.txt", "tools/form.py"):
                try:
                    urllib.request.urlopen(f"{base}/file?t={tok}&p={urllib.parse.quote(bad_p)}"); ok(False, f"{bad_p} refused")
                except urllib.error.HTTPError as e:
                    ok(e.code == 404, f"nothing outside reports/ and inputs/, nor any other kind of file, is served ({bad_p})")
            ok("A picture" in get("/f/g0") and "Drop files here" in get("/f/g0"), "the page shows the figure and the drop box")
            ok("Siebert U. State-transition modeling" in get("/f/g0") and "PubMed 2026-12-12" in get("/f/g0") and "Uncited paper" not in get("/f/g0"),
               "the page lists the sources the form cites, with how each was checked, and no others")
            ok(post("g0", {"answers": {"files": {"value": []}, "note": {"value": ""}}})["ok"], "optional answers may be left empty")
            r = subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, 'tools'); import form; "
                                "s = form.load_spec('reports/forms/g0.json'); "
                                "print(json.dumps([form.problems_for_signing(s, {'have': {'value': 'No'}, 'where': {'value': '', 'reply': 'India'}}), "
                                "form.problems_for_signing(s, {'have': {'value': 'No'}, 'where': {'value': ''}})]))"],
                               cwd=proj, capture_output=True, text=True)
            ok(r.stdout.strip() and json.loads(r.stdout) == [[], ["Where?: the question is not answered"]],
               "a question with no suggested answer needs only the reply, and is counted once")
            page = get("/f/g1")
            ok("Who enters?" in page and "--navy" in page and "All forms" in page, "a form's page is served, with the way back to all forms")
            ok("Which countries?" in page and "decided at set-up" in page, "the page holds the question and the fixed entry")
            ok(post("g1", {}, token=False).get("code") == 403, "a request without the token is refused")
            (proj / "reports/forms/bs.json").write_text(json.dumps({"id": "bs", "title": "x", "gate": 2, "target": "decision-problem.md",
                                                                   "items": [{"key": "a", "row": "No such row", "type": "text"}]}))
            r = post("bs", {"answers": {"a": {"value": "x"}}, "sign": True, "name": "A. Lead", "approve": True})
            ok(not r["ok"] and "has no row" in r["message"] and not (proj / "reports/forms/bs.answers.json").exists(),
               "signing a form whose target lacks a row is refused and nothing is saved")
            (proj / "reports/forms/bs.json").unlink()
            base_ans = {"pop": {"value": "Children with r/r B-ALL"}, "strat": {"value": []},
                        "type": {"value": "Cost-effectiveness"}, "setting": {"value": "Example countries", "reply": ""}}
            r = post("g1", {"answers": base_ans})
            ok(r["ok"] and "signed" not in rec("g1") and "Draft" in get("/"), "a draft is saved and shown as a draft")
            ok("Draft · 2 left for you" in get("/") and "Not started · 1 for you" in get("/") and get("/").count("Not started<") == 1,
               "the list of forms says how many entries of each still need the lead; a form whose every entry has a recommendation says only that it is not started")
            ok("saved as a draft by the lead" in (proj / "log/activity.jsonl").read_text(), "the draft is in the log as the lead's words")
            r = post("g1", {"answers": base_ans, "sign": True, "name": "Lead", "approve": True})
            ok(not r["ok"] and "your choice is needed" in r["message"], "signing refused while an unsure entry has no choice")
            ok(not r["ok"] and "question is not answered" in r["message"], "signing refused while a question is unanswered")
            done = dict(base_ans, strat={"value": ["Chemotherapy", "CAR-T"]}, setting={"value": "Example countries", "reply": "India, Brazil"})
            ok(not post("g1", {"answers": done, "sign": True, "name": "", "approve": True})["ok"], "signing refused without a name")
            r = post("g1", {"answers": dict(done, pop={"value": " "}), "sign": True, "name": "Lead", "approve": True})
            ok(not r["ok"] and "no answer" in r["message"], "signing refused with an empty answer")
            r0 = post("g1", {"answers": done, "sign": True, "name": "A. Lead", "approve": True})
            ok(not r0["ok"] and "has not read yet, on: Setting, currency and price year" in r0.get("confirm", "") and "signed" not in rec("g1"),
               "signing with an answer to a question that the assistant has not seen asks first: the entry above it still holds the assistant's wording")
            rs = post("g1", {"answers": done, "for_assistant": True})
            ok(rs["ok"] and rs.get("unsigned") and rec("g1").get("for_assistant") and "signed" not in rec("g1") and json.loads(get("/state")).get("waiting") == "g1"
               and "sent to the assistant by the lead in the browser, not signed" in (proj / "log/activity.jsonl").read_text(),
               "the panel's other choice sends the form to the assistant unsigned: saved, logged, and marked as waiting for the assistant")
            wo = subprocess.run([sys.executable, "tools/form.py", "wait", "g1", "--timeout", "5"], cwd=proj, capture_output=True, text=True)
            ok(wo.returncode == 0 and "sent this form to you unsigned" in wo.stdout and "India, Brazil" in wo.stdout,
               "the assistant's wait returns on it, and says what to do with the notes")
            post("g1", {"answers": done})
            ok("for_assistant" not in rec("g1"), "a later save by the lead takes the hand-over back")
            tool("status", "g1")                       # the assistant reads the draft, as playbooks/1-question.md has it do
            r = post("g1", {"answers": done, "sign": True, "name": "A. Lead", "approve": True})
            ok(r["ok"] and rec("g1")["signed"]["version"] == 1, "a completed form is signed as version 1")
            ok(any(e.get("key") and e.get("question") == "Type of analysis" and e.get("options") == "Cost-effectiveness; Budget impact"
                   and e.get("by") == "lead" for e in map(json.loads, (proj / "log/activity.jsonl").read_text().splitlines())),
               "an entry marked key_decision is logged as a key decision when signed")
            dp = (proj / "decision-problem.md").read_text()
            ok("| Population | Children with r/r B-ALL |" in dp and "| Setting, currency and price year | Example countries — India, Brazil |" in dp
               and "| Route | new |" in dp and "Approved by: A. Lead" in dp, "the target table and signature line are filled")
            so = (proj / "sign-off.md").read_text()
            ok(re.search(r"^\| 1 Question \| decision-problem.md \(g1, version 1\) \| none saved \| none stated \| A. Lead \| \d{4}-", so, re.M) is not None,
               "sign-off.md has the gate's row with its version")
            log = (proj / "log/activity.jsonl").read_text()
            ok("Gate 1 (Question) signed in the form by A. Lead, version 1" in log and '"by": "lead"' in log, "the signing is a decision by the lead in the log")
            time.sleep(0.3)
            ok(proc.poll() is None and "Signed · version 1" in get("/"), "the page stays open after signing, and the home page shows it signed")
            ok(post("g2", {"answers": {"type": {"value": "Microsimulation"}}, "sign": True, "name": "A. Lead", "approve": True})["ok"], "Gate 2 signed")
            st = (proj / "reports/structure.md").read_text()
            ok("| Type of model | Microsimulation |\n\nApproved by: A. Lead  Date: " in st and "yet)" not in st,
               "signing fills the row and the whole signature line, whatever the placeholder, and keeps the blank line after the table")
            # change Gate 1 after Gate 2 is signed
            ok('"signed": {"version": 1, "by": "A. Lead"' in get("/f/g1"), "a signed form opens again with its signature and signed answers")
            tool("status", "g1")
            changed = dict(done, pop={"value": "Children in second relapse", "comment": "narrower, as discussed"})
            r = post("g1", {"answers": changed, "sign": True, "name": "A. Lead", "approve": True})
            ok(not r["ok"] and "confirm" in r and "Who enters?" in r["confirm"], "signing with a comment the assistant has not read asks for confirmation")
            r = post("g1", {"answers": changed, "sign": True, "name": "a.  LEAD", "approve": True, "confirm_unread": True})
            g = rec("g1")["signed"]
            ok(g["by"] == "A. Lead", "a name typed with other capitals or spaces is written as the earlier signer's (" + g["by"] + ")")
            ok(r["ok"] and g["version"] == 2 and g.get("unread_comments_at_signing") == ["Who enters?"], "signed anyway as version 2, the unread comment recorded")
            old = json.loads((proj / "reports/forms/g1.v1.answers.json").read_text())
            ok(old["signed"]["version"] == 1 and old["signed"]["answers"]["pop"]["value"] == "Children with r/r B-ALL", "version 1 is kept")
            dec = (proj / "decisions.md").read_text()
            ok('Gate 1 (Question), version 2: Population: "Children with r/r B-ALL" became "Children in second relapse"' in dec, "the change is a row of decisions.md")
            ok('Population: \\"Children with r/r B-ALL\\" became' in (proj / "log/activity.jsonl").read_text(), "the change is in the log")
            ok("| Population | Children in second relapse |" in (proj / "decision-problem.md").read_text(), "the target holds the new answer")
            so = (proj / "sign-off.md").read_text()
            ok(len(re.findall(r"^\| 1 Question", so, re.M)) == 2 and "(g1, version 2)" in so, "sign-off.md has a row for version 2")
            ok(rec("g2").get("needs_review", [{}])[0].get("form") == "g1" and "Since you signed" in get("/f/g2") and "Nothing to do now" in get("/f/g2")
               and '"sign_now": []' in get("/f/g2"), "before the release, the later gate is not asked to sign again: Gate 5 will confirm the change")
            ok("confirmed at Gate 5" in tool("list") and "SIGN AGAIN" not in tool("list"), "the assistant's list says the same")
            ok("not read" in tool("status", "g1"), "the assistant's status names the comments unread at signing")
            post("g1", {"answers": dict(changed, type={"value": "Budget impact"})})
            ok("changes since then not signed" in tool("list"), "a draft after signing is shown as unsigned changes, the signature kept")
            r = post("g1", {"answers": dict(changed, type={"value": "Budget impact"}), "sign": True, "name": "A. Lead", "approve": True})
            ok(r["ok"] and rec("g1")["signed"]["version"] == 3, "a comment carried over from the signed version is not asked about again")
            r = post("g1", {"answers": dict(changed, type={"value": "Budget impact"}), "sign": True, "name": "A. Lead", "approve": True})
            ok(not r["ok"] and "Nothing has changed since version 3" in r["message"], "signing with no answer changed is refused, with the reason")
            out = tool("propose", "g1", "pop", "Children and adolescents in second relapse", "--why", "your comment folded in")
            r = post("g1", {"answers": dict(changed, type={"value": "Budget impact"}), "sign": True, "name": "A. Lead", "approve": True})
            ok(not r["ok"] and "declined the assistant's proposal on: Population" in r["message"] and rec("g1").get("declined"),
               "keeping the signed answer over a proposal is named as declining it, and recorded for the assistant")
            ok(r.get("declined") is True and "if(j.declined)" in get("/f/g1"), "the page closes a declined form with the way back to all forms")
            ok("Back to all forms (your answers stay as they are)" in get("/f/g1"), "every refusal on the page carries the way back to all forms")
            dd = proj / "olddir"; (dd / "sub").mkdir(parents=True); (dd / "a.R").write_text("x"); (dd / "sub/b.csv").write_text("yy")
            fr = describe_folder(str(dd)); fb = describe_folder(str(proj / "nope")); fs = describe_folder("smb://server/share/model")
            ok(fr["ok"] and fr["folder"]["note"].startswith("2 files") and not fb["ok"] and fs["ok"] and fs["folder"]["path"] == "smb://server/share/model",
               "a pointed-to folder is described (files, size); a missing one is refused; a network address is kept as given")
            ok(choose_or_check_folder("delete", "") == {"ok": False, "message": "Not allowed."}, "the folder route does only choose and check")
            ok(as_text([{"path": "/a", "note": "1 file"}, {"path": "/b"}]) == "/a; /b", "a folders answer reads as its paths")
            tool("propose", "g1", "type", "Burden of disease", "--why", "a test")
            post("g1", {"answers": dict(changed, type={"value": "Burden of disease"})})
            ok("Type of analysis: Burden of disease (the assistant's proposal, accepted)" in tool("status", "g1"),
               "an accepted proposal is labelled as the assistant's proposal, not as the lead's change")
            post("g1", {"answers": dict(changed, type={"value": "Burden of disease"})})
            ok("Type of analysis: Burden of disease (the assistant's proposal, accepted)" in tool("status", "g1"),
               "sent again unchanged (a later signature), it is still labelled as the assistant's proposal")
            out = tool("propose", "g1", "pop", "Children and adolescents in second relapse", "--why", "your comment folded in")
            ok("Proposed" in out and rec("g1")["answers"]["pop"].get("proposed") == "your comment folded in"
               and '"proposed": "your comment folded in"' in get("/f/g1"),
               "the assistant's proposal is put in the form, marked, with the reason")
            ok("Proposed in the form" in (proj / "log/activity.jsonl").read_text(), "the proposal is in the log")
            ok(post("g2", {"answers": {"type": {"value": "Microsimulation"}}, "sign": True, "name": "A. Lead", "approve": True})["ok"]
               and "needs_review" not in rec("g2"), "signing the later gate again clears its review")
            doc = proj / "reports" / "structure.md"
            ok(rec("g2")["signed"].get("target_sha") and "was edited" not in tool("list"), "signing keeps the signed document's fingerprint")
            doc.write_text(doc.read_text() + "\nA line added after signing.\n")
            ok("was edited" in tool("list") and "SIGN AGAIN" not in tool("list") and ">Sign again</span>" not in get("/"),
               "a signed document edited later is noted, to be confirmed at Gate 5, and not asked to be signed again")
            out = tool("fundamental", "g2", "--why", "the model type changed")
            ok("SIGN AGAIN (the model type changed)" in tool("list") and ">Sign again</span>" in get("/") and "Please sign again" in get("/f/g2")
               and "Waiting for you to sign again" in get("/") and "preparing the next form" not in get("/"),
               "a fundamental change asks for the gate's signature again at once")
            r2 = post("g2", {"answers": {"type": {"value": "Microsimulation"}}, "sign": True, "name": "A. Lead", "approve": True})
            ok(r2["ok"] and rec("g2")["signed"].get("confirmed_document_change") and "was edited" not in tool("list") and "SIGN AGAIN" not in tool("list"),
               "signing it again unchanged confirms the document as it now is and clears the mark")
            # Gate 5 confirms what changed since the other forms were signed, keeps the released model, and then nothing is signed again
            (proj / "engine").mkdir(exist_ok=True); (proj / "engine/model.py").write_text("x = 1\n")
            doc.write_text(doc.read_text() + "\nAnother line.\n")
            (proj / "reports/forms/g5.json").write_text(json.dumps({"id": "g5", "gate": 5, "gate_name": "Release", "title": "Release", "target": "reports/release.md",
                "items": [{"key": "release", "row": "Release", "type": "choice", "label": "Release?", "options": ["Yes: release as v3"], "recommended": "Yes: release as v3"}]}))
            (proj / "reports/release.md").write_text("| Item | Decision |\n|---|---|\n| Release | |\n\nApproved by: ______  Date: ______\n")
            ok("Signing this as a release confirms" in get("/f/g5") and "structure.md was edited" in get("/f/g5"), "the Gate 5 page lists what signing confirms")
            sys.path.insert(0, str(proj / "tools"))
            material = subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, 'tools'); import kit_common as k; print(json.dumps(k.model_hashes()))"],
                                      cwd=proj, capture_output=True, text=True).stdout
            (proj / "checks").mkdir(exist_ok=True)
            (proj / "checks/last-check.json").write_text(json.dumps({"baseline": {"material": json.loads(material)}}))
            r5 = post("g5", {"answers": {"release": {"value": "Yes: release as v3"}}, "sign": True, "name": "A. Lead", "approve": True})
            ok(r5["ok"] and "release is being made" in r5["message"] and rec("g5")["signed"].get("model_sha", {}).get("engine/model.py")
               and rec("g2")["signed"].get("confirmed_at_gate5") and "was edited" not in tool("list"), "Gate 5 keeps the released model and confirms the other forms")
            doc.write_text(doc.read_text() + "\nEdited after the release.\n")
            ok("SIGN AGAIN" not in tool("list") and "was edited" not in tool("list") and "Released (v3)" in tool("list"), "after the release nothing is signed again")
            (proj / "engine/model.py").write_text("x = 2\n")
            ok("SIGN AGAIN (the engine or inputs changed since the release (engine/model.py))" in tool("list") and "engine/model.py changed since the release" in get("/f/g5")
               and "SIGN AGAIN" not in "".join(l for l in tool("list").splitlines() if l.startswith(("Gate 1", "Gate 2"))),
               "an engine change after the release asks only for Gate 5, with the changed files listed")
            (proj / "reports/forms/g5.json").unlink(); (proj / "reports/forms/g5.answers.json").unlink(); (proj / "reports/release.md").unlink()
            # the pages as a browser runs them: the script must run and draw every entry
            try:
                from playwright.sync_api import sync_playwright
            except ImportError:
                print("skipped  the pages in a browser (playwright is not installed in this Python; the project's environment has it)")
            else:
                with sync_playwright() as pw:
                    try:
                        br = pw.chromium.launch()
                    except Exception:                  # noqa: BLE001  no downloaded browser: use the computer's Chrome
                        br = pw.chromium.launch(channel="chrome")
                    pg = br.new_page()
                    errs = []
                    pg.on("pageerror", lambda e: errs.append(str(e)))
                    for path, n in (("/f/g1", 4), ("/f/g2", 1)):
                        pg.goto(f"{base}{path}?t={tok}")
                        pg.wait_for_timeout(300)
                        ok(pg.locator("section.card").count() == n + (1 if path == "/f/g1" else 0) and not errs,
                           f"{path} runs in a browser and draws every entry" + (f" ({errs[0]})" if errs else ""))
                        if path == "/f/g2":
                            said = pg.inner_text("body")
                            ok("Signed. Nothing more to do." in said and "To sign:" not in said and "needs nothing more from you" in said,
                               "a signed form with nothing waiting says so, at the top and at the foot, and asks for no signature")
                    tool("working", "Reading your files")
                    pg.goto(f"{base}/?t={tok}")
                    pg.wait_for_timeout(600)
                    ok(pg.locator("#live .spin").is_visible() and "Reading your files" in pg.inner_text("#live"),
                       "a page the lead has open shows the spinner and what the assistant is doing")
                    subprocess.run([sys.executable, "tools/form.py", "open", "g0", "--no-browser"], cwd=proj, capture_output=True)
                    pg.wait_for_timeout(4500)
                    ok("Ready for you" in pg.inner_text("#live") and pg.locator("#live a").count() == 1,
                       "when the next form is opened, the open page says it is ready, with a link")
                    pg.goto(f"{base}/f/g0?t={tok}")
                    pg.wait_for_timeout(300)
                    ok(not (proj / "reports/forms/.working.json").exists(), "opening that form clears the note")
                    drop = pg.locator("section.card[data-key=files]")
                    hidden_first = not drop.is_visible()
                    pg.check("input[name=i_have][value=No]")
                    still_hidden = not drop.is_visible()
                    pg.check("input[name=i_have][value=Yes]")
                    ok(hidden_first and still_hidden and drop.is_visible(), "the drop box appears only once the lead answers Yes")
                    pg.set_input_files("input.fin", files=[{"name": "sketch.png", "mimeType": "image/png", "buffer": b"\x89PNG fake"}])
                    pg.wait_for_timeout(600)
                    ok(pg.locator("ul.files li").count() == 1 and pg.locator("ul.files img").count() == 1
                       and (proj / "inputs/from-lead/sketch.png").exists() and not errs,
                       "a file chosen on the page is copied and listed, a picture as a picture"
                       + (f" ({errs[0]})" if errs else ""))
                    ok(pg.locator("figure img").first.evaluate("i => i.naturalWidth") > 0, "the figure is drawn on the page")
                    note = pg.locator("section[data-key=note] textarea.val")
                    was = note.input_value()
                    note.fill(" ".join(["A text long enough to need many more lines than the box has when it is empty."] * 12))
                    ok(note.evaluate("t => t.clientHeight >= t.scrollHeight - 2 && t.scrollHeight > 100"),
                       "a box that holds a long text grows to show all of it: nothing is below the box's edge when the lead signs")
                    note.fill(was)
                    ok(pg.locator("section[data-key=where] .val").count() == 0 and "empty" not in pg.inner_text("#status"),
                       "a question-only entry has no answer box and is not counted as empty")
                    ok(pg.locator("label.opt figure.ofig").count() == 1 and "Yes, pictured" in pg.locator("label.opt").first.inner_text(),
                       "a picture that belongs to an option is shown under that option")
                    pg.click("#draft")
                    pg.wait_for_timeout(400)
                    ok(rec("g0")["answers"]["files"]["value"][-1] == "inputs/from-lead/sketch.png", "the list of files is saved as the answer")
                    ok("1 entry left before you can send this" in pg.inner_text("#left") and "Where?" in pg.inner_text("#left") and "notyet" in pg.get_attribute("#donebtn", "class"),
                       "the bar beside the buttons says how many entries still need the lead, and names the next one")
                    pg.click("#donebtn")
                    pg.wait_for_timeout(500)
                    where = pg.locator("section[data-key=where]")
                    ok(pg.locator("#esum").is_visible() and "Not sent yet" in pg.inner_text("#esum") and "Finish what is left first" in pg.inner_text("#esum") and "Where?" in pg.inner_text("#left")
                       and not rec("g0").get("done"),
                       "Done pressed too early sends nothing and says by the button what is missing")
                    ok("err" in where.get_attribute("class") and where.locator(".emsg").inner_text() == "Still needed here: answer the question in this entry."
                       and where.evaluate("s => getComputedStyle(s).borderLeftColor") == pg.evaluate("(() => { const d = document.createElement('i'); d.style.color = 'var(--error)'; document.body.appendChild(d); const c = getComputedStyle(d).color; d.remove(); return c; })()")
                       and pg.evaluate("document.activeElement.className") == "reply" and where.locator(".reply").get_attribute("aria-invalid") == "true",
                       "the entry is marked in words, and the page goes to the box that is empty")
                    pg.fill("section[data-key=where] .reply", "India")
                    ok(not pg.locator("#esum").is_visible() and "Everything is answered" in pg.inner_text("#left")
                       and "notyet" not in pg.get_attribute("#donebtn", "class") and not where.locator(".emsg").is_visible(),
                       "once it is answered the message goes and the bar says everything is answered")
                    ok(pg.inner_text("#draft") == "Save for later" and pg.locator("#donebtn").is_enabled() and not pg.locator("#signbtn").is_visible(),
                       "a form that is not a gate has Save for later and Done, and no signature")
                    waiter = subprocess.Popen([sys.executable, "tools/form.py", "wait", "g0", "--timeout", "30"], cwd=proj,
                                              stdout=subprocess.PIPE, text=True)
                    time.sleep(0.5)
                    pg.click("#donebtn")
                    pg.wait_for_timeout(400)
                    ok(pg.locator("#live .spin").is_visible() and "The assistant has been told" in pg.inner_text("#live"),
                       "after Done, with the assistant waiting on the form, the page shows at once that the assistant has been told")
                    try:
                        wout = waiter.communicate(timeout=10)[0]
                    except subprocess.TimeoutExpired:
                        waiter.kill(); wout = ""
                    ok(waiter.returncode == 0 and "has finished the form" in wout and "India" in wout,
                       "`wait` returns when the lead presses Done, with the answers")
                    ok("What happens next: I will draft the structure." in pg.inner_text("main") and rec("g0").get("done") and "Done" in get("/")
                       and "finished by the lead" in (proj / "log/activity.jsonl").read_text(),
                       "Done sends it: the page says so, the home page shows Done, the log has it")
                    pg.goto(f"{base}/f/g1?t={tok}")
                    pg.wait_for_timeout(300)
                    ok("version 3" in pg.locator(".banner").first.inner_text(), "the reopened signed form says which version it is")
                    pc = pg.locator("section.card[data-key=pop]")
                    ok("Proposed" in pc.locator(".chip").inner_text() and "Signed answer" in pc.inner_text()
                       and pc.locator("input.val").input_value() == "Children and adolescents in second relapse",
                       "in the browser the proposal is filled in, marked Proposed, with the signed answer beside it")
                    ok(pc.locator(".badge").count() == 0 and pc.locator(".why").count() == 0,
                       "a proposed entry shows no other recommendation and no 'why I have not chosen'")
                    dialogs = []
                    pg.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
                    card = pg.locator("section.card").nth(1)
                    card.locator("summary").click()
                    card.locator("textarea.comment").fill("a new note for the assistant")
                    pg.fill("#name", "A. Lead")
                    pg.check("#approve")
                    pg.click("#signbtn")
                    pg.wait_for_timeout(400)
                    ok(pg.locator("#confirm").is_visible() and "has not read yet" in pg.inner_text("#confirm") and not dialogs
                       and pg.inner_text("#csign") == "Sign as it stands" and pg.inner_text("#cdraft") == "Send to the assistant first, unsigned",
                       "a new note to the assistant at signing shows a panel by the sign button, not a pop-up, with the two choices named for what they do")
                    listener = subprocess.Popen([sys.executable, "tools/form.py", "wait", "g1", "--timeout", "30"], cwd=proj, stdout=subprocess.PIPE, text=True)
                    time.sleep(1.0)
                    signed_at = rec("g1")["signed"]["at"]
                    pg.click("#cdraft")
                    pg.wait_for_timeout(600)
                    ok(pg.inner_text("main h2") == "Not signed" and "Nothing was signed" in pg.inner_text("main") and "Nothing is signed yet" in pg.inner_text("main")
                       and rec("g1")["signed"]["at"] == signed_at and rec("g1").get("for_assistant"),
                       "its second choice sends the form to the assistant and signs nothing, and the page says so")
                    ok("The assistant has been told" in pg.inner_text("#live"), "with the assistant waiting on the form, the page says the assistant has been told")
                    try:
                        lout = listener.communicate(timeout=10)[0]
                    except subprocess.TimeoutExpired:
                        listener.kill(); lout = ""
                    ok(listener.returncode == 0 and "sent this form to you unsigned" in lout, "and the assistant's wait has returned with it")
                    pg.goto(f"{base}/f/g1?t={tok}")
                    pg.wait_for_timeout(300)
                    pg.fill("#name", "")
                    pg.uncheck("#approve")
                    ok("type your name and tick" in pg.inner_text("#left"), "with every entry answered the bar says what is left to sign: the name and the tick")
                    signed_before = rec("g1")["signed"]["at"]
                    pg.click("#signbtn")
                    pg.wait_for_timeout(300)
                    ok("Not signed yet" in pg.inner_text("#esum") and "Type your name and tick" in pg.inner_text("#esum") and pg.evaluate("document.activeElement.id") == "name"
                       and rec("g1")["signed"]["at"] == signed_before and not dialogs,
                       "Sign pressed without a name signs nothing, says so by the button, and puts the cursor in the name box")
                    pg.click("#draft")
                    pg.wait_for_timeout(300)
                    # an answer that asks for a note
                    pg.goto(f"{base}/f/g3?t={tok}")
                    pg.wait_for_timeout(300)
                    ok(pg.locator(".intro .rich p").count() == 2 and pg.locator(".intro .rich li").count() == 2 and pg.locator(".intro .rich b").inner_text() == "second"
                       and pg.locator(".intro .rich a").get_attribute("href") == "https://doi.org/10.1000/xyz" and pg.locator(".intro .rich a").get_attribute("target") == "_blank",
                       "a form's introduction is drawn in paragraphs and a list, with bold words and an address that can be clicked (the full stop after it is not part of the link)")
                    look = pg.locator("section[data-key=look]")
                    wrong = look.locator("label.opt").nth(1)
                    ok("Something is wrong" in wrong.inner_text() and "Asks for a note" in wrong.inner_text() and "in the comment" not in wrong.inner_text()
                       and "Asks for a note" in pg.inner_text(".intro") and look.locator(".cm.req").count() == 0,
                       "an option that asks for a note says so in a label of its own, and the top of the form explains the label")
                    wrong.locator("input").check()
                    box = look.locator(".cm")
                    ok(box.evaluate("d => d.open && d.classList.contains('req') && d.previousElementSibling.querySelector('input').value.startsWith('Something is wrong')")
                       and box.locator(".cl").inner_text() == "Say what (required)" and box.locator("textarea").is_visible() and not box.locator("summary").is_visible()
                       and look.locator(".chip").inner_text() == "Note needed" and "1 entry left" in pg.inner_text("#left"),
                       "choosing it opens the note's box directly under that option, named for what it asks and marked required")
                    pg.click("#donebtn")
                    pg.wait_for_timeout(500)
                    ok("Not sent yet" in pg.inner_text("#esum") and "write the note your answer asks for (say what)" in look.locator(".emsg").inner_text()
                       and pg.evaluate("document.activeElement.className") == "comment"
                       and not (proj / "reports/forms/g3.answers.json").exists(), "Done without the note sends nothing, names the note, and puts the cursor in its box")
                    pg.locator("#name").focus()
                    pg.click("#left .lk")
                    pg.wait_for_timeout(300)
                    ok(pg.evaluate("document.activeElement.className") == "comment"
                       and pg.evaluate("(() => { const s = document.querySelector('section[data-key=look]').getBoundingClientRect(), b = document.getElementById('bar').getBoundingClientRect(), "
                                       "c = document.activeElement.getBoundingClientRect(); return s.top >= 0 && c.bottom <= b.top; })()")
                       and not look.locator(".why").is_visible(),
                       "the link in the bar goes to the box too, with the entry's title and the box both clear of the bar; the reason nothing was chosen for the lead has gone now that he has chosen")
                    box.locator("textarea").fill("the arrow from Ill to Well is missing")
                    ok(not pg.locator("#esum").is_visible() and "Everything is answered" in pg.inner_text("#left") and "filled" in box.get_attribute("class"),
                       "with the note written nothing is left")
                    look.locator("label.opt").nth(0).locator("input").check()
                    ok(box.evaluate("d => !d.classList.contains('req') && d.parentElement.lastElementChild === d") and box.locator(".cl").inner_text().endswith("(optional)")
                       and box.locator("textarea").input_value() == "the arrow from Ill to Well is missing",
                       "another answer makes the comment optional again, at the foot of the entry, and keeps what was typed")
                    wrong.locator("input").check()
                    pg.click("#donebtn")
                    pg.wait_for_timeout(400)
                    sent = (rec("g3") or {}).get("answers", {}).get("look", {})
                    ok("the assistant is not watching this form" in pg.inner_text("#live") and pg.locator("#copysay").is_visible(),
                       "with no assistant waiting on the form, the page says so and gives the line to send in the chat")
                    ok(rec("g3").get("done") and sent.get("value") == "Something is wrong (say what in the comment)"
                       and row_text(sent) == "Something is wrong: the arrow from Ill to Well is missing",
                       "Done then sends it, and the document's row holds the answer with its note")
                    br.close()
        finally:
            proc.terminate()
            proc.wait()
        # started again: the same link, so the lead's open tab still works
        rf.unlink(missing_ok=True)                     # a stopped server cannot remove its own file
        proc = subprocess.Popen([sys.executable, "tools/form.py", "serve", str(rf)], cwd=proj)
        try:
            for _ in range(100):
                if rf.exists():
                    break
                time.sleep(0.05)
            again = json.loads(rf.read_text())
            ok(again["base"] == base and again["token"] == tok and "The question" in get("/"),
               "after a restart the page has the same link, and an old tab works again")
        finally:
            proc.terminate()
            proc.wait()
        r = subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, 'tools'); import form; "
                            "s = form.load_spec('reports/forms/g2.json'); s.pop('gate'); "
                            "print(form.save(s, {'answers': {'type': {'value': 'x'}}, 'sign': True, 'name': 'B', 'approve': True})['ok'])"],
                           cwd=proj, capture_output=True, text=True)
        ok(r.stdout.strip() == "False", "a form that is not a gate cannot be signed")
        (proj / "reports/forms/g3.json").write_text(json.dumps({"id": "g3", "title": "Old", "gate": 3, "items": [{"key": "a"}]}))
        (proj / "reports/forms/g3.answers.json").write_text(json.dumps({"form": "g3", "saved": "2026-01-01T00:00:00", "status": "signed",
                                                                       "signed_by": "X", "signed_at": "2026-01-01T00:00:00", "answers": {"a": {"value": "1"}}}))
        ok("signed, version 1, 2026-01-01 by X" in tool("list"), "a record from the first design is read as version 1")
        dup = proj / "reports/forms/dup.json"
        dup.write_text(json.dumps({"id": "dup", "title": "x", "figures": [{"file": "reports/pic.svg"}], "items": [{"key": "a", "type": "choice",
                                   "options": [{"value": "A", "figures": [{"file": "reports/pic.svg"}]}]}]}))
        try:
            load_spec(dup); ok(False, "a picture shown twice is refused")
        except ValueError as e:
            ok("shown more than once" in str(e), "a picture shown twice is refused")
        dup.unlink()
        bad = proj / "reports/forms/bad.json"
        bad.write_text(json.dumps({"id": "bad", "title": "x", "items": [{"key": "a"}, {"key": "a"}]}))
        try:
            load_spec(bad); ok(False, "two items with one key refused")
        except ValueError:
            ok(True, "two items with one key refused")
        (proj / "reports/forms/bt.json").write_text(json.dumps({"id": "bt", "title": "x", "gate": 2, "target": "decision-problem.md",
                                                               "items": [{"key": "a", "row": "No such row", "type": "text"}]}))
        ok("has no row 'No such row'" in tool("open", "bt", "--no-browser"), "a form whose target lacks a row is not opened")
        (proj / "reports/forms/bt.json").unlink()
        ok(unfilled({"intro": "models of [the decision]", "items": []}) == ["[the decision]"] and not unfilled({"intro": "see [S1] and [S2, S3]", "items": []})
           and unfilled({"items": [{"key": "a", "options": ["[each proposal, one option each]"], "help": "as (said) before"}]}) == ["[each proposal, one option each]"]
           and not unfilled({"intro": "a utility in [0.5, 0.9] [95% interval 0.2 to 0.4] [sic]", "items": []}),
           "a starter's unfilled [the ...] mark is found; a source number is not")
        bad.write_text(json.dumps({"id": "bad", "title": "x", "items": [{"key": "a", "row": "Route", "fixed": "New model (set-up)"}]}))
        typo = bad.with_name("typo.json")
        typo.write_text(json.dumps({"id": "typo", "title": "T", "items": [{"key": "a", "label": "A", "type": "text", "recommended": "x", "question": "Which year?"}]}))
        try:
            load_spec(typo); ok(False, "a misspelt field of an item is refused")
        except ValueError as e:
            ok("unknown field 'question'" in str(e) and "'ask'" in str(e), "a misspelt field of an item is refused, with the field that was meant (the lead would not have been asked)")
        ok(row_text({"value": "Not reviewed (say why in a comment)", "comment": "no second model here"}) == "Not reviewed: no second model here"
           and row_text({"value": "Other: Workbook; methods"}) == "Workbook; methods"
           and row_text({"value": "Reviewed", "comment": "a note to the assistant"}) == "Reviewed",
           "an answer that asks for its reason in the comment puts the reason in the document's row; any other comment stays a note to the assistant")
        ok(entry_text({"value": "", "reply": "None."}) == "None." and entry_text({"value": "2026 prices", "reply": "US$"}) == "2026 prices — US$"
           and entry_text({"value": "new", "reply": "New"}) == "new", "a question's reply is written on its own; an answer with a reply keeps both; a reply that repeats the answer is said once")
        try:
            load_spec(bad); ok(False, "a fixed entry with no value is refused")
        except ValueError as e:
            ok("needs its value in 'recommended'" in str(e), "a fixed entry with no value is refused (it would blank its row)")
        # ---- entries in three plain parts, what a rerun costs, answers given in the chat, a proposal withdrawn
        forms = proj / "reports" / "forms"
        dec = {"id": "dec", "title": "Two findings", "model": "Toy", "items": [
            {"key": "f1", "label": "Finding 1: gene therapy was given to patients who cannot have it", "type": "choice", "other": False,
             "plain": {"happens": "Of 20,000 simulated patients, 6,377 have antibodies; the old code treated all of them.",
                       "asked": "Whether to correct it.", "unchanged": "The base case, where nobody is tested."},
             "help": "Option test_antibodies, engine/model.py line 212.",
             "options": [{"value": "Correct it", "detail": "Built as a named option", "rerun": {"what": "the probabilistic analysis", "here": "about 16 hours",
                                                                                               "cluster": "about half an hour", "changes": "+103,448 in cost"}},
                         {"value": "Keep it", "detail": "Nothing is run again"}], "recommended": "Correct it"},
            {"key": "f2", "label": "Finding 2", "type": "choice", "other": False, "options": ["Fix", "Keep"], "unsure": "yours to decide"}]}
        (forms / "dec.json").write_text(json.dumps(dec))
        part = json.loads(json.dumps(dec)); part["id"] = "part"; part["items"][0]["plain"].pop("unchanged")
        (forms / "part.json").write_text(json.dumps(part))
        try:
            load_spec(forms / "part.json"); ok(False, "an entry with only two of its three plain parts is refused")
        except ValueError as e:
            ok("'plain' needs three parts" in str(e), "an entry with only two of its three plain parts is refused")
        coded = json.loads(json.dumps(dec)); coded["id"] = "coded"
        coded["items"][0]["plain"]["happens"] = "With test_antibodies on, the 2020 code (model.py line 212) treated them."
        coded["items"][1]["options"] = ["Fix it and rerun everything", "Keep: nothing to rerun"]
        coded["items"][1]["label"] = "Finding 2: the setting infusion_at_exact_age"
        (forms / "coded.json").write_text(json.dumps(coded))
        words, no_time = for_the_lead(load_spec(forms / "coded.json"))
        out = tool("open", "coded", "--no-browser")
        ok(words[0] == ("f1", ["test_antibodies", "model.py", "line 212"], True) and words[1][0] == "f2" and not words[1][2]
           and no_time == ['f2: "Fix it and rerun everything"'] and "Not opened: the plain parts of an entry hold words from the code" in out,
           "words from the code in a plain part stop the form opening; elsewhere they are noted, as is an option that speaks of a rerun and gives no time "
           "(one that says nothing is run again is not)")
        ok(for_the_lead(load_spec(forms / "dec.json")) == ([], []), "an entry in plain words, with its code names in the technical detail and its rerun timed, raises nothing")
        # ---- more information and an example, and the option that asks for an explanation first
        exp = json.loads(json.dumps(dec)); exp["id"] = "exp"
        exp["items"][1]["explain"] = {"more": "A finding is a difference between the rebuilt model and the original.", "example": "Of 20,000 patients, 6,377 had antibodies."}
        (forms / "exp.json").write_text(json.dumps(exp))
        es = load_spec(forms / "exp.json")
        ok([o["value"] for o in es["items"][1]["options"]][-1] == EXPLAIN_FIRST and [o["value"] for o in es["items"][0]["options"]][-1] != EXPLAIN_FIRST,
           "an entry with 'explain' ends with the option to be explained first; an entry without it does not")
        ok(problems_for_signing(es, {"f1": {"value": "Keep it"}, "f2": {"value": EXPLAIN_FIRST}}) == ["Finding 2: you asked for an explanation first; the assistant explains it and asks again"]
           and problems_for_signing(es, {"f1": {"value": "Keep it"}, "f2": {"value": "Fix"}}) == [],
           "a form cannot be signed while an entry's answer is to be explained first, and can once the lead has chosen")
        for bad_ex in ({"more": "Only the first part."}, {"more": "x", "example": "  "}, {"more": "x", "example": "y", "extra": "z"}):
            half = json.loads(json.dumps(exp)); half["id"] = "halfexp"; half["items"][1]["explain"] = bad_ex
            (forms / "halfexp.json").write_text(json.dumps(half))
            try:
                load_spec(forms / "halfexp.json"); ok(False, "an 'explain' without both its parts is refused")
            except ValueError as e:
                ok("'explain' needs" in str(e), "an 'explain' without both its parts, or with another field, is refused")
        quiet = json.loads(json.dumps(exp)); quiet["id"] = "quietexp"; quiet["items"][1]["explain"]["ask"] = False
        (forms / "quietexp.json").write_text(json.dumps(quiet))
        ok(EXPLAIN_FIRST not in [o["value"] for o in load_spec(forms / "quietexp.json")["items"][1]["options"]], "'ask': false keeps the entry's own options")
        coded_ex = json.loads(json.dumps(exp)); coded_ex["id"] = "codedexp"; coded_ex["items"][1]["explain"]["example"] = "Set test_antibodies on (model.py line 212)."
        (forms / "codedexp.json").write_text(json.dumps(coded_ex))
        ok(any(w[0] == "f2" for w in for_the_lead(load_spec(forms / "codedexp.json"))[0]), "words from the code in the more information and the example are found before the lead reads them")
        # ---- earlier forms: folded away, never moved or deleted
        newer = {"id": "newer", "title": "The method, again", "model": "Toy", "supersedes": ["exp", "ghost"], "items": [{"key": "a", "label": "Ok?", "type": "text", "recommended": "yes"}]}
        (forms / "newer.json").write_text(json.dumps(newer))
        listing = [l for l in tool("list").splitlines() if l.startswith(("Gate ", "form "))]
        marked = [l for l in listing if "earlier form" in l]
        ok(len(marked) == 1 and " exp:" in marked[0] and "replaced by newer" in marked[0] and listing[-1] == marked[0],
           "a form named in another's 'supersedes' is listed last as an earlier form; a name that matches no form is ignored")
        loop = {"id": "loopa", "title": "A", "model": "Toy", "supersedes": ["loopb"], "items": [{"key": "a", "type": "text", "recommended": "x"}]}
        loop2 = dict(loop, id="loopb", title="B", supersedes=["loopa"])
        (forms / "loopa.json").write_text(json.dumps(loop)); (forms / "loopb.json").write_text(json.dumps(loop2))
        ok(not ({"loopa", "loopb"} & set(replaced_by(all_specs()))), "two forms that name each other are both left in view")
        for f_ in ("loopa", "loopb"):
            (forms / f"{f_}.json").unlink()
        out = tool("answer", "dec", "--recommended")
        ok("Give the lead's own words" in out and not (forms / "dec.answers.json").exists(), "answers are written in from the chat only with the lead's own words")
        out = tool("answer", "dec", "--words", "go ahead with what you recommend", "--recommended")
        r = rec("dec")
        ok("Still needed" in out and r["answers"]["f1"] == {"value": "Correct it", "said_in_chat": True} and "f2" not in r["answers"] and not r.get("done")
           and r["chat"]["words"] == "go ahead with what you recommend",
           "--recommended gives each entry its recommendation, marked as given in the chat; an entry the assistant did not choose for stays open, and the form is not done")
        out = tool("answer", "dec", "--words", "keep the second one", "--set", "f2=Nonsense")
        ok("is not one of its options" in out and "f2" not in rec("dec")["answers"], "an answer that is not one of the entry's options is refused")
        out = tool("answer", "dec", "--words", "keep the second one", "--set", "f2=Keep")
        r = rec("dec")
        ok("recorded as done" in out and r.get("done") and r["answers"]["f2"]["value"] == "Keep" and r["answers"]["f2"]["said_in_chat"]
           and "answered from the lead's words in the chat (\\\"keep the second one\\\")" in (proj / "log/activity.jsonl").read_text()
           and "from the lead's words in the chat" in tool("status", "dec"),
           "with every entry answered the form is done, and the record, the log and `status` say the answers came from the lead's words in the chat")
        tool("propose", "dec", "f2", "Fix", "--why", "the paper says so")
        was = rec("dec")["answers"]["f2"]
        out = tool("withdraw", "dec", "f2")
        ok(was["value"] == "Fix" and was["proposed"] and "Withdrawn" in out and rec("dec")["answers"]["f2"] == {"value": "Keep"}
           and "Nothing to withdraw" in tool("withdraw", "dec", "f2") and "Proposal withdrawn" in (proj / "log/activity.jsonl").read_text(),
           "a proposal can be withdrawn: the entry stands as it did before, and the log says so")
        out = tool("answer", "g2", "--words", "yes, a microsimulation", "--recommended")
        ok("A gate is signed only in the form" in out, "answers from the chat never sign a gate: it is filled in and left for the lead to sign")
        nw = {"id": "nw", "title": "Later entry", "model": "Toy", "items": [{"key": "a", "label": "First", "type": "text", "recommended": "x"},
                                                                             {"key": "b", "label": "Added later", "type": "text", "recommended": "B"}]}
        (forms / "nw.json").write_text(json.dumps(nw))
        (forms / "nw.answers.json").write_text(json.dumps({"form": "nw", "saved": "2026-12-16T10:00:00", "answers": {"a": {"value": "the lead's own"}}}))
        st = tool("status", "nw")
        spec_nw = load_spec(forms / "nw.json")
        ok("Added later: B (recommendation accepted) (an entry added after the lead last saved" in st and "left empty" not in st and "no answer" not in st
           and entries_left(spec_nw, {"answers": {"a": {"value": "x"}}}) == 0 and lead_saved({"answers": {"a": {"value": "x"}}})
           and not lead_saved({"answers": {"a": {"value": "x", "proposed": "why"}}}),
           "an entry added after the lead saved a draft stands at its recommendation, as on the page, and is said to be new: not left empty")
        mark = {"key": "s", "type": "choice", "label": "Setting", "ask": {"question": "Which price year?"}, "options": ["US dollars, price year {reply}"]}
        mark["ask_only"] = ask_only(mark)
        told = {"value": "US dollars, price year {reply}", "reply": "2020"}
        ok(entry_text(told) == "US dollars, price year 2020" and row_text(told) == "US dollars, price year 2020" and note_to_assistant(mark, told) == ""
           and unread_comments({"items": [mark]}, {}, {"s": told}) == [] and "(not answered yet)" in entry_text({"value": "price year {reply}"}),
           "a reply that the answer has a place for is written into the answer and the document, and is not a note the assistant must read first")
        svg = {"id": "dsvg", "title": "A drawing", "model": "Toy", "documents": [{"file": "reports/pic.svg", "label": "The structure, full size"}],
               "items": [{"key": "a", "label": "Read it?", "type": "text", "recommended": "yes"}]}
        (forms / "dsvg.json").write_text(json.dumps(svg))
        ok("is ready at this address" in tool("open", "dsvg", "--no-browser"), "a picture (.svg) can be one of a form's documents")
        (forms / "dec.answers.json").write_text(json.dumps({"form": "dec", "saved": "2026-12-16T10:00:00", "answers": {"f2": {"value": "Keep"}}}))
        out = tool("open", "dec", "--no-browser")
        url = next((x.strip() for x in out.splitlines() if x.strip().startswith("http")), "")
        held = {"id": "held", "title": "A gate", "gate": 4, "gate_name": "Validation", "model": "Toy", "items": [
            {"key": "r", "label": "Independent review", "type": "choice", "other": False, "recommended": "Reviewed",
             "options": ["Reviewed", {"value": "Have it reviewed again before I sign", "not_done": True}]}]}
        (forms / "held.json").write_text(json.dumps(held))
        base, tok = url.split("/f/")[0], url.split("t=")[1]

        def send(payload):
            req = urllib.request.Request(f"{base}/save?id=held&t={tok}", data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
            return json.loads(urllib.request.urlopen(req).read())
        first = send({"answers": {"r": {"value": "Have it reviewed again before I sign"}}, "sign": True, "name": "A. Lead", "approve": True})
        nothing_yet = not (forms / "held.answers.json").exists()
        second = send({"answers": {"r": {"value": "Have it reviewed again before I sign"}}, "sign": True, "name": "A. Lead", "approve": True, "confirm_unread": True})
        kept = json.loads((forms / "held.answers.json").read_text())["signed"].get("signed_with_work_to_do")
        plain = send({"answers": {"r": {"value": "Reviewed"}}, "sign": True, "name": "A. Lead", "approve": True})
        ok(not first.get("ok") and "something is to be done first" in first.get("confirm", "") and nothing_yet
           and second.get("ok") and kept == ["Independent review"]
           and plain.get("ok") and "signed_with_work_to_do" not in json.loads((forms / "held.answers.json").read_text())["signed"],
           "signing a gate while an answer says the work is to be done first asks once, and the record keeps it if the lead signs anyway; "
           "a gate whose answers say nothing is left is signed at once")
        builder = ("import json, sys, time\nfrom pathlib import Path\n"
                   "s = json.loads(Path('reports/forms/vr.answers.json').read_text())['signed']\n"
                   "extra = ' built ' + str(time.time()) if 'unsteady' in sys.argv[0] else ''\n"
                   "Path('reports/vr.md').write_text('# Report' + extra + '\\n\\n| Item | Decision |\\n|---|---|\\n| Accepted | ' + s['answers']['a']['value'] + ' |\\n\\n'"
                   " + 'Approved by: ' + s['by'] + '  Date: ' + s['at'][:10] + '\\n')\n")
        (proj / "reports/build_vr.py").write_text(builder)
        (proj / "reports/build_vr_unsteady.py").write_text(builder)
        (proj / "reports/vr.md").write_text("# Report\n\n| Item | Decision |\n|---|---|\n| Accepted | |\n\nApproved by: ________  Date: ________\n")
        results = {}
        for b in ("reports/build_vr.py", "reports/build_vr_unsteady.py"):
            (forms / "vr.answers.json").unlink() if (forms / "vr.answers.json").exists() else None
            (forms / "vr.json").write_text(json.dumps({"id": "vr", "title": "The report", "gate": 4, "gate_name": "Validation", "target": "reports/vr.md", "builder": b,
                                                       "model": "Toy", "items": [{"key": "a", "row": "Accepted", "type": "text", "recommended": "Yes"}]}))
            req = urllib.request.Request(f"{base}/save?id=vr&t={tok}", data=json.dumps({"answers": {"a": {"value": "Yes"}}, "sign": True, "name": "A. Lead", "approve": True}).encode(),
                                         headers={"Content-Type": "application/json"})
            results[b] = (json.loads(urllib.request.urlopen(req).read()).get("ok"), json.loads((forms / "vr.answers.json").read_text())["signed"].get("builder_unsteady", ""),
                          "DOCUMENT CHANGED" in tool("list"))
        ok(results["reports/build_vr.py"] == (True, "", False) and results["reports/build_vr_unsteady.py"][0]
           and "writes a different reports/vr.md each time" in results["reports/build_vr_unsteady.py"][1],
           "a page a script builds is built twice at signing: a builder that writes the same page keeps the signature in date; one that prints a time each build is named")
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            print("skipped  the three plain parts in a browser (playwright is not installed in this Python)")
        else:
            with sync_playwright() as pw:
                try:
                    br = pw.chromium.launch()
                except Exception:                      # noqa: BLE001
                    br = pw.chromium.launch(channel="chrome")
                pg = br.new_page()
                errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(url)
                pg.wait_for_timeout(400)
                card = pg.locator('section.card[data-key="f1"]')
                ok(not errs and card.locator(".pl dt").all_inner_texts() == ["What happens", "What you are asked", "What does not change"]
                   and "6,377 have antibodies" in card.locator(".pl").inner_text() and card.locator("details.tech").count() == 1
                   and not card.locator("details.tech").get_attribute("open") and not card.locator("details.tech .help").is_visible(),
                   "the page shows the three plain parts under the entry's title, and the technical detail below them, closed" + (f" ({errs[0]})" if errs else ""))
                rr = card.locator(".rr").inner_text()
                ok("Needs a rerun: the probabilistic analysis." in rr and "On this computer: about 16 hours." in rr and "On the cluster: about half an hour." in rr
                   and "What it changes: +103,448 in cost" in rr and card.locator(".rr").count() == 1,
                   "an option that needs a rerun shows, under it, which analyses, how long here and on the cluster, and what it changes")
                ok("New since you last saved" in card.locator("h2").inner_text() and "New since" not in pg.locator('section.card[data-key="f2"] h2').inner_text(),
                   "an entry added after the lead saved is marked new on the page; one the lead answered is not")
                out = tool("open", "exp", "--no-browser")
                pg.goto(next((x.strip() for x in out.splitlines() if x.strip().startswith("http")), ""))
                pg.wait_for_timeout(400)
                ex = pg.locator('section.card[data-key="f2"]')
                ok(not errs and ex.locator("details.more summary").inner_text() == "More information and an example" and not ex.locator("details.more .help").is_visible()
                   and pg.locator('section.card[data-key="f1"] details.more').count() == 0,
                   "an entry with 'explain' shows a closed 'More information and an example'; one without it shows none" + (f" ({errs[0]})" if errs else ""))
                ex.locator("details.more summary").click()
                ok("A finding is a difference" in ex.locator("details.more .help").inner_text() and "6,377 had antibodies" in ex.locator("details.more .help").inner_text(),
                   "opened, it gives what the question means and a worked example")
                ok("Still not sure?" in ex.locator("details.more .help").inner_text(), "the more information ends by pointing to the option that asks for the chat, so the two read as one help")
                ex.locator('input[value="Explain this one to me first"]').check()
                pg.wait_for_timeout(200)
                ok(ex.locator(".chip").inner_text() == "Explanation asked", "choosing 'Explain this one to me first' marks the entry as waiting, not done")
                ok(pg.locator("#draft").inner_text() == "Send my question to the assistant", "the button that keeps the answers then says it sends the question")
                pg.click("#draft")
                pg.wait_for_timeout(600)
                got = json.loads((forms / "exp.answers.json").read_text())
                ok(got.get("for_assistant") and got.get("explain_asked") == ["f2"] and "done" not in got and pg.locator('section.card[data-key="f2"]').is_visible()
                   and "reached the assistant" in pg.inner_text("#msg") and "asked for an explanation" in tool("status", "exp"),
                   "sending it reaches the assistant at once, decides nothing and keeps the page open for the other entries")
                br.close()
        page = get("/")
        ok("Earlier forms (1)" in page and page.index('class="earlier"') > page.index("The method, again") and "Replaced by: The method, again" in page
           and (forms / "exp.json").exists(), "the home page folds the replaced form away under 'Earlier forms', with the form that replaced it, and deletes nothing")
        (forms / "newer.json").unlink()
        tool("stop")
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", choices=("open", "home", "list", "status", "propose", "withdraw", "answer", "stop", "serve", "working", "wait", "fundamental"))
    ap.add_argument("form", nargs="?")
    ap.add_argument("key", nargs="?")
    ap.add_argument("value", nargs="?")
    ap.add_argument("--why", default="")
    ap.add_argument("--words", default="", help="answer: the lead's own words in the chat")
    ap.add_argument("--recommended", action="store_true", help="answer: every entry not yet answered takes the recommendation")
    ap.add_argument("--set", action="append", metavar="KEY=VALUE", help="answer: one entry's answer (a multi: values separated by ;)")
    ap.add_argument("--note", action="append", metavar="KEY=TEXT", help="answer: the note an answer asks for")
    ap.add_argument("--reply", action="append", metavar="KEY=TEXT", help="answer: the reply to an entry's question")
    ap.add_argument("--timeout", type=int, default=0, help="wait: give up after this many seconds (0: never)")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.command == "serve":
        serve(Path(a.form)); return 0
    if a.command == "working":
        return cmd_working(" ".join(x for x in (a.form, a.key, a.value) if x))
    if a.command in ("home", "list", "stop"):
        return {"home": lambda: cmd_home(not a.no_browser), "list": cmd_list, "stop": cmd_stop}[a.command]()
    if not a.command or not a.form:
        ap.print_help(); return 2
    if a.command == "wait":
        return cmd_wait(a.form, a.timeout)
    if a.command == "fundamental":
        return cmd_fundamental(a.form, a.why)
    if a.command == "open":
        return cmd_open(a.form, browser=not a.no_browser)
    if a.command == "withdraw":
        if a.key is None:
            print("python tools/form.py withdraw FORM KEY"); return 2
        return cmd_withdraw(a.form, a.key)
    if a.command == "answer":
        return cmd_answer(a.form, a.words, a.recommended, a.set, a.note, a.reply)
    if a.command == "propose":
        if a.key is None or a.value is None:
            print('python tools/form.py propose FORM KEY "VALUE" --why "..."'); return 2
        return cmd_propose(a.form, a.key, a.value, a.why)
    return cmd_status(a.form)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, json.JSONDecodeError) as e:      # a form file that cannot be used: say why in one line
        print(f"The form file cannot be used: {e}")
        sys.exit(2)
    except FileNotFoundError as e:
        print(f"No such form file: {e.filename}. Write it in reports/forms/ first (starters for the usual forms: templates/forms/).")
        sys.exit(2)
