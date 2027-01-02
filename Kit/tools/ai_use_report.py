#!/usr/bin/env python3
"""The report on how AI was used: built from the project's own records once Gate 5 is signed as a release.

    python tools/ai_use_report.py build [--no-print]   writes reports/ai-use-report.md and its page to print
                                                       (reports/ai-use-report.html, and .pdf where a browser is found);
                                                       reports/methods/build_methods.py runs it once Gate 5 is signed
    python tools/ai_use_report.py preview              before Gate 5: the report as it would be today, for the lead to read
                                                       before signing (reports/ai-use-report-preview.md and .html; the
                                                       Gate 5 form links it; taken away when the report is built)
    python tools/ai_use_report.py check                the report is there, was built from the release as signed, and
                                                       no row of it is empty (the full check runs the same test)
    python tools/ai_use_report.py gaps                 before Gate 5: which rows would read "Not reported" or
                                                       "Ambiguous" today, and which record would change that
    python tools/ai_use_report.py form                 writes the four entries on the use of AI into the project's Gate 5
                                                       form (reports/forms/gate5-release.json) from the records: the models
                                                       on record, and a starting text for each of the lead's three statements
                                                       (why AI was used; what was given to the AI; what people checked),
                                                       which the lead edits or signs. Run it after the form is written from
                                                       its starter and before it is opened
    python tools/ai_use_report.py agreement "WORDS"    records, in the lead's words, the agreement under which the assistant
                                                       software is used, for a project set up before the set-up form asked
    python tools/ai_use_report.py models               the AI models on record (the line `form` puts into the form)
    python tools/ai_use_report.py --self-test

A reader of AI-assisted work asks what the AI did, what people did, which model did each step, who checked its work
and whether they were independent of it, what was run and what was only read, and what was not tested. This tool
answers from the records the project keeps as it goes, and from nothing else:

    log/activity.jsonl                 sessions (assistant, model, developer, settings), prompts, decisions, work, checks
    log/transcripts/models.csv         which model wrote each message, as the assistant software recorded it
    log/transcripts/manifest.csv       the kept conversations and where they are kept
    sign-off.md, reports/forms/        who signed each gate, and when
    decision-problem.md                the route, the kind of project, subgroups, equity, the data and its terms
    reports/validation-report.md       what the lead signed at Gate 4, with the independent review
    reports/null-tests.csv, reports/findings-register.csv, runs/run-log.csv, inputs/parameters.csv,
    reports/source-review.csv, checks/last-check.json, versions.csv, reports/time-report.md
    reports/release.md                 what the lead signed at Gate 5: the AI models, why AI was used, what went to
                                       the AI provider, and what people checked themselves. Each starts as a text
                                       this tool proposes from the records (`form`); the report says whether the lead
                                       signed it as proposed or in words of their own (reports/forms/)

Where a record does not hold an answer the row says "Not reported", and why. Nothing is filled in from what is likely.

The report follows two documents and names them with their dates: ELEVATE-GenAI (the ISPOR working group's reporting
guideline: ten domains, each with its questions) and NICE's draft "AI methods for evidence framework" (ECD20) with
its AI declaration (AID) checklist. It says what was done and where the record is. It never says that the work meets
either document: that is for a reader to judge. NICE's text is described in this tool's own words, not copied.

No report is made before Gate 5 is signed as a release: a project that stops earlier has none. A practice project's
report says "Practice model, not for use" at its head.
Uses only the Python standard library (the PDF needs the browser that tools/print_pages.py uses).
"""
import csv
import datetime
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_common as k  # noqa: E402

NEAR = 30                                              # minutes: a message of a kept conversation counts for the project if the activity log has an entry this near
REPORT = Path("reports") / "ai-use-report.md"
PREVIEW = Path("reports") / "ai-use-report-preview.md"
CR, AM, NR, NA = "Clearly reported", "Ambiguous", "Not reported", "Not applicable"
ELEVATE_REF = ("Fleurence RL, Dawoud D, Bian J, Higashi MK, Wang X, Xu H, Chhatwal J, Ayer T. ELEVATE-GenAI: reporting guidelines for the "
               "use of large language models in health economics and outcomes research: an ISPOR Working Group on Generative AI "
               "report. Value in Health 2025; doi:10.1016/j.jval.2025.06.018. Open copy: arXiv:2501.12394, version 2 of 6 June 2025")
NICE_REF = ("National Institute for Health and Care Excellence. AI methods for evidence framework (draft for public feedback). "
            "Corporate document ECD20, published 9 November 2026, https://www.nice.org.uk/corporate/ecd20, with its artificial "
            "intelligence declaration (AID) checklist")
LAB_REF = ("NICE HTA Innovation Laboratory. Generative artificial intelligence (AI) in health economic modelling. October 2025")
# what a row of decision-problem.md holds while nobody has filled it in (templates/decision-problem.md)
UNFILLED = ("audit / update / new", "no / yes", "none planned / who will be asked", "a real analysis / a practice project",
            "none / name (for example", "summaries only; no individual record in a page")


# ---------------------------------------------------------------- reading the records
def read_text(path):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def read_csv(path):
    try:
        with Path(path).open(newline="", encoding="utf-8", errors="replace") as f:
            return [{(c or "").strip(): (v or "").strip() for c, v in r.items() if c is not None} for r in csv.DictReader(f)]
    except OSError:
        return []


def md_row(text, label):
    """The second cell of the first table row whose first cell begins with the label; "" if there is none or it is unfilled."""
    m = re.search(r"^\|\s*" + re.escape(label) + r"[^|]*\|(.*?)\|\s*$", text, re.M | re.I)
    value = m.group(1).strip() if m else ""
    return "" if not value or value.startswith("____") or any(value.startswith(u) for u in UNFILLED) else value


def md_row_like(text, *words):
    """The second cell of the first two-cell table row whose first cell holds one of the words: for a row whose label
    differs a little from project to project ("Legacy model reproduced", "Reproduction of the legacy model")."""
    for m in re.finditer(r"^\|([^|\n]+)\|([^|\n]*)\|\s*$", text, re.M):
        label, value = m.group(1).strip().lower(), m.group(2).strip()
        if any(w in label for w in words) and value and not value.startswith("____") and not re.fullmatch(r"[-: ]+", value):
            return value
    return ""


def val_step(text, label):
    """A step of the validation report's first table (step, what was done, result, result file, not checked and why), in words;
    "" if the row is missing or nothing is entered in it. Cells are parted at " | ": a cell may hold a bar of its own (|z|)."""
    line = next((x for x in text.splitlines() if re.match(r"\|\s*" + re.escape(label), x, re.I)), "")
    cells = [c.strip() for c in re.split(r"(?<=\s)\|(?=\s)", line.strip().strip("|"))][1:]      # a bar between spaces parts two cells; "|z|" is text
    if len(cells) < 4 or not any(cells):
        return ""
    done, result, not_checked = cells[0], cells[1], cells[-1]
    return "; ".join(x for x in (f"what was done: {done}" if done else "", f"result: {result}" if result else "", f"not checked, and why: {not_checked}" if not_checked else "") if x)


def model_review_said(F, review):
    """What the report and the dashboard say of the independent review of the model: the lead's entry at Gate 4, or,
    where the signed Gate 4 has no such entry, the record of a review the project holds, said to be unsigned."""
    said = REVIEW_SAID[F["review"]][0].upper() + REVIEW_SAID[F["review"]][1:]
    if F["review"] == "file":
        return f"{said}: {', '.join(F['review_files'][:3])}"
    return f"{said}. The lead's entry at Gate 4: \"{review}\""


def review_state(entry):
    """What a signed entry about a review says, as far as its first words tell (the forms' starters begin each answer in a set
    way): "done" (Reviewed by ...), "planned" (a colleague will read it; have it reviewed before I sign), "none" (Not
    reviewed), "" where there is no entry, "unclear" for anything else. The words themselves are quoted beside it."""
    e = (entry or "").strip().lower()
    if not e:
        return ""
    if e.startswith("reviewed"):
        return "done"
    if e.startswith(("a colleague will", "have it reviewed", "review it again")):
        return "planned"
    if e.startswith(("not reviewed", "no review", "none")):
        return "none"
    return "unclear"


REVIEW_SAID = {"done": "a review is recorded as made", "planned": "none had been made when the lead signed; one is planned", "none": "no independent review was made",
               "unclear": "the entry does not begin in one of the forms' set ways, so the tool cannot say whether a review was made", "": "nothing is recorded",
               "file": "the lead's signature at Gate 4 says nothing of it, but the project holds a record of a review"}


AGREEMENT_REF = "agreement for the AI assistant"         # the reference of the log's decision that holds it (python tools/ai_use_report.py agreement "...")


def agreement_said(log, setup_answers):
    """The agreement under which the lead uses the assistant software, as a sentence in the lead's voice; "" if it is not on
    record. The lead's latest statement in the activity log wins; otherwise the answer given in the set-up form."""
    said = next((str(e.get("text") or "") for e in reversed(log) if e.get("kind") == "decision" and e.get("ref") == AGREEMENT_REF and e.get("by") == "lead"), "")
    if said:
        return said if said.endswith(".") else said + "."
    try:
        a = (json.loads(setup_answers or "{}").get("answers") or {}).get("ai_agreement") or {}
    except ValueError:
        a = {}
    value, comment = str(a.get("value") or "").strip(), str(a.get("comment") or "").strip()
    if not value or value.lower().startswith("not known"):
        return ""
    if "(say which" in value:
        return f"The assistant software is used under my institution's agreement with its provider{': ' + comment.rstrip('.') if comment else ''}."
    return f"The assistant software is used under {value[0].lower() + value[1:].rstrip('.')}." if value.lower().startswith(("a ", "an ", "my ", "our ", "the ")) else f"The assistant software is used under: {value.rstrip('.')}."


def when(iso):
    """A time as written in a record, as a moment (None if it cannot be read). A time with no zone is the computer's own."""
    s = str(iso or "").strip().replace("Z", "+00:00")
    if not s:
        return None
    try:
        t = datetime.datetime.fromisoformat(s if "T" in s else s + "T23:59:59")
    except ValueError:
        try:
            t = datetime.datetime.fromisoformat(re.sub(r"\.\d+", "", s))
        except ValueError:
            return None
    return t if t.tzinfo else t.astimezone()


def day(iso):
    t = when(iso)
    return f"{t.astimezone().day} {t.astimezone().strftime('%B %Y')}" if t else "date not recorded"


def span(first, last):
    a, b = day(first), day(last)
    return a if a == b else f"{a} to {b}"


def n_of(n, one, many=None):
    return f"{n:,} {one if n == 1 else (many or one + 's')}"


def cell(x):
    """Text for a table cell: one line, and no bar that would end the cell."""
    return " ".join(str(x).replace("\\|", "|").replace("|", "\\|").split()) or "Not reported: the tool found nothing to say here"


def gather(root=None):
    """Everything the report says, read from the project's files. Nothing here is typed or remembered."""
    root = Path(root or k.ROOT)
    F = {"root": root, "model": k.model_name(root), "practice": k.practice_project(root)}
    dp = read_text(root / "decision-problem.md")
    F["dp"] = lambda label: md_row(dp, label)
    F["route"] = re.sub(r"[^a-z]", "", (F["dp"]("Route") or "x").split()[0].lower())      # audit, update or new
    F["legacy"] = (root / "legacy").is_dir() and any((root / "legacy").iterdir())
    # the activity log
    entries = []
    for line in read_text(root / "log" / "activity.jsonl").splitlines():
        try:
            entries.append(json.loads(line))
        except ValueError:
            pass
    F["log"] = entries
    F["sessions"] = [e for e in entries if e.get("kind") == "session"]
    kinds = {}
    for e in entries:
        kinds[e.get("kind")] = kinds.get(e.get("kind"), 0) + 1
    F["kinds"] = kinds
    F["drafts"] = sorted({str(e.get("draft")) for e in entries if e.get("kind") in ("session", "setup") and e.get("draft")})
    # the kept conversation: what the assistant software itself recorded
    # which model wrote each message of the kept conversations. A conversation is kept whole and can hold other work, so a
    # message counts for this project only if the project's activity log has an entry within half an hour of it
    import bisect
    times = sorted(t for t in (when(e.get("time")) for e in entries) if t)
    def near(t):      # noqa: E306
        i = bisect.bisect_left(times, t)
        return any(abs((times[j] - t).total_seconds()) <= NEAR * 60 for j in (i - 1, i) if 0 <= j < len(times))
    msgs = [dict(r, t=when(r.get("time"))) for r in read_csv(root / "log" / "transcripts" / "models.csv") if "time" in r]
    msgs = [m for m in msgs if m["t"]]
    F["msgs"] = [m for m in msgs if near(m["t"])]
    F["msgs_other"] = len(msgs) - len(F["msgs"])
    F["conv"] = read_csv(root / "log" / "transcripts" / "manifest.csv")
    try:
        F["keep"] = json.loads(read_text(root / "log" / "transcripts" / "settings.json") or "{}")
    except ValueError:
        F["keep"] = {}
    # the gates
    gates = {}
    for m in re.finditer(r"^\|\s*([1-5])\s+([^|]*?)\s*\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|\s*$", read_text(root / "sign-off.md"), re.M):
        if m.group(6).strip():
            gates[int(m.group(1))] = {"name": m.group(2).strip(), "what": m.group(3).strip(), "version": m.group(4).strip(),
                                      "by": m.group(6).strip(), "date": m.group(7).strip(), "at": m.group(7).strip()}
    forms = root / "reports" / "forms"
    F["g5"] = {}
    F["unread"] = []                                   # comments of the lead's that the assistant had not read when the lead signed, by gate
    for a in sorted(forms.glob("*.answers.json")) if forms.exists() else []:
        if re.search(r"\.v\d+\.answers\.json$", a.name):
            continue
        try:
            rec, spec = json.loads(a.read_text(encoding="utf-8")), json.loads((forms / a.name.replace(".answers.json", ".json")).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        g, signed = spec.get("gate"), rec.get("signed") or {}
        if g == 5:                                       # the lead's statements at Gate 5: signed as the tool proposed them, or in the lead's own words
            for i in spec.get("items", []):
                a = (signed.get("answers") or {}).get(i.get("key")) or {}
                if i.get("row") and (str(a.get("value") or "").strip() or str(a.get("reply") or "").strip()):
                    proposed = i.get("recommended")
                    same = isinstance(proposed, str) and bool(proposed.strip()) and str(a.get("value") or "").strip() == proposed.strip()
                    F["g5"][i["row"]] = ("added" if str(a.get("reply") or "").strip() else "accepted") if same else "own"
        if isinstance(g, int) and signed.get("unread_comments_at_signing"):
            F["unread"].append((g, len(signed["unread_comments_at_signing"])))
        t = when(signed.get("at"))                       # the moment of the signature; sign-off.md holds only its day
        if isinstance(g, int) and g in gates and t and ("T" not in gates[g]["at"] or t > when(gates[g]["at"])):
            gates[g]["at"] = signed["at"]
    F["gates"] = gates
    F["signatures"] = len(re.findall(r"^\|\s*[1-5]\s+[^|]*\|[^|]*\|[^|]*\|[^|]*\|\s*[^|\s][^|]*\|[^|]*\|\s*$", read_text(root / "sign-off.md"), re.M))
    F["release"] = lambda label: k.release_row(label, root)
    F["released"] = k.released(root)
    val = read_text(root / "reports" / "validation-report.md")
    gate4 = val.split("## Gate 4 decisions")[-1] if "## Gate 4 decisions" in val else ""      # what the lead signed at Gate 4
    F["val"] = lambda label: md_row(gate4, label) or {"Legacy model reproduced": md_row_like(gate4, "reprod"), "Independent review": md_row_like(gate4, "independent review"),
                                                       "Findings of the review left to the lead": md_row_like(gate4, "left to the lead"),
                                                       "Steps not done": md_row_like(gate4, "not done")}.get(label, "")
    F["val_step"] = lambda label: val_step(val, label)
    F["review"] = review_state(F["val"]("Independent review"))
    F["review_files"] = sorted(p.relative_to(root).as_posix() for p in (root / "reports" / "review").glob("*.md")
                               if not re.match(r"dashboard-review", p.name) and not re.search(r"-(response|brief)\.md$", p.name)) \
        if (root / "reports" / "review").is_dir() else []      # any review of the work kept there, whatever its name; a dashboard's review is not one of the model
    if not F["review"] and F["review_files"]:          # a Gate 4 signed before the form had the entry, with a review on record (reports/review/)
        F["review"] = "file"
    F["dash_review"] = review_state(k.release_row("Dashboard review", root))
    F["literature"] = sum(1 for e in entries if re.search(r"literature", " ".join(str(e.get(x) or "") for x in ("text", "result", "not_done")), re.I))
    F["val_signed"] = k.is_signed(val)
    F["nulls"] = read_csv(root / "reports" / "null-tests.csv")
    F["findings"] = read_csv(root / "reports" / "findings-register.csv")
    F["findings_file"] = (root / "reports" / "findings-register.csv").exists()
    F["runs"] = [r for r in read_csv(root / "runs" / "run-log.csv") if r.get("status") not in k.RUN_STATUSES]
    F["params"] = read_csv(root / "inputs" / "parameters.csv")
    F["source_review"] = read_csv(root / "reports" / "source-review.csv")
    try:
        F["stamp"] = json.loads(read_text(root / "checks" / "last-check.json") or "{}")
    except ValueError:
        F["stamp"] = {}
    F["versions"] = read_csv(root / "versions.csv")
    F["has"] = lambda rel: (root / rel).exists()
    try:
        F["setup"] = {key: (v or {}).get("value") for key, v in (json.loads(read_text(forms / "setup.answers.json") or "{}").get("answers") or {}).items()}
    except (ValueError, AttributeError):
        F["setup"] = {}
    F["agreement"] = agreement_said(F["log"], read_text(forms / "setup.answers.json"))
    F["packages"] = [x.strip() for x in read_text(root / "requirements.txt").splitlines() if x.strip() and not x.strip().startswith("#")]
    methods = read_text(root / "reports" / "methods" / "methods.md")
    F["cheers"] = len(re.findall(r"^\|\s*\d+\s*\|", methods, re.M)) if "CHEERS" in methods else 0
    return F


# ---------------------------------------------------------------- the models
def recorded_models(F, msgs=None):
    """(the assistant's models, its helper agents' models) from the software's own record of the project's messages:
    name -> messages, first, last, software."""
    out = ({}, {})
    for m in F["msgs"] if msgs is None else msgs:
        d = out[1 if m.get("helper") == "yes" else 0].setdefault(m.get("model") or "not recorded by the software",
                                                                 {"messages": 0, "first": m["time"], "last": m["time"], "software": set()})
        d["messages"] += 1
        d["first"], d["last"] = min(d["first"], m["time"], key=when), max(d["last"], m["time"], key=when)
        if m.get("software"):
            d["software"].add(m["software"])
    return out


def told(model):
    """Whether a session's entry names a model ("not told" and an empty entry do not)."""
    return bool(str(model or "").strip()) and not str(model).strip().lower().startswith(("not told", "unknown", "not known", "none"))


def models_sentence(F, detail=False):
    """The AI models on record, in one sentence. The methods text and the report both carry this sentence, word for word,
    so it holds names only: with detail, the number of messages and the dates are added (the report's own table), which
    change with every message of a conversation still going on."""
    main, helpers = recorded_models(F)
    parts = []
    if main:
        soft = sorted({s for d in main.values() for s in d["software"]})
        parts.append("the assistant software's own record of the kept conversation names "
                     + "; ".join(m + (f" ({n_of(d['messages'], 'message')}, {span(d['first'], d['last'])})" if detail else "") for m, d in sorted(main.items()))
                     + (f", in {', '.join(soft)}" if soft else "")
                     + ("; in sessions it marks as helper agents it names " + "; ".join(m + (f" ({n_of(d['messages'], 'message')})" if detail else "") for m, d in sorted(helpers.items())) if helpers else ""))
    said = {}
    for s in F["sessions"]:
        key = (str(s.get("assistant") or "assistant not named"), str(s.get("model") or "not told"), str(s.get("developer") or ""))
        said.setdefault(key, []).append(s)
    if said:
        parts.append("at the start of its sessions the assistant recorded " + "; ".join(
            f"{a}, model \"{m}\"" + (f" (developer: {d})" if d else "") + (f" ({n_of(len(ss), 'session')}, {span(ss[0].get('time'), ss[-1].get('time'))})" if detail else "")
            for (a, m, d), ss in said.items()))
    if not parts:
        return "**AI models on record.** None: the project has no session in its activity log and no kept conversation."
    return "**AI models on record.** " + (parts[0][0].upper() + parts[0][1:]) + ("; " + "; ".join(parts[1:]) if len(parts) > 1 else "") + "."


def models_list(F):
    """The AI models on record as a short list, for the Gate 5 form: what the software recorded, then what the assistant wrote."""
    main, helpers = recorded_models(F)
    out = [f"- {m}: recorded by the assistant software ({n_of(d['messages'], 'message')} near this project's work, {span(d['first'], d['last'])})" for m, d in sorted(main.items())]
    out += [f"- {m}: recorded by the assistant software in a session it marks as a helper agent ({n_of(d['messages'], 'message')})" for m, d in sorted(helpers.items())]
    said = {}
    for x in F["sessions"]:
        said.setdefault((str(x.get("assistant") or "assistant not named"), str(x.get("model") or "not told")), []).append(x)
    out += [f"- \"{m}\", in {a}: written by the assistant at the start of {n_of(len(xs), 'session')} ({span(xs[0].get('time'), xs[-1].get('time'))})" for (a, m), xs in said.items()]
    return out or ["- none: the project has no session in its activity log and no kept conversation"]


def model_known(F):
    """"yes" if every session names its model or the software's record does; "part" if some do; "no" if none."""
    main, _ = recorded_models(F)
    recorded = [m for m in main if m != "not recorded by the software"]
    named = [told(s.get("model")) for s in F["sessions"]]
    if recorded and "not recorded by the software" not in main:
        return "yes"
    if named and all(named):
        return "yes"
    return "part" if recorded or any(named) else "no"


def steps(F):
    """The work in the order in which the gates were signed: for each stretch between two signatures, the models at work
    in it and what the log holds. A gate signed more than once counts at its last signature; on a legacy route the
    validation of the old model can be signed before the question of the update, so the order is that of the signatures."""
    g = F["gates"]
    signed = sorted((when(g[n]["at"]), n) for n in g if when(g[n]["at"]))
    what = {1: "the question", 2: "the structure", 3: "the evidence", 4: "the validation", 5: "the release"}
    bounds, last = [], None
    for t, n in signed:
        bounds.append(((f"From the start to the signature of Gate {n} ({what[n]})" if last is None else f"From there to the signature of Gate {n} ({what[n]})")
                       + f", signed by {g[n]['by']} on {day(g[n]['at'])}", last, t))
        last = t
    if last and any((when(e.get("time")) or last) > last for e in F["log"]):
        bounds.append(("After the last signature: building the reports from the signed release", last, None))
    by_session = {s.get("session"): s for s in F["sessions"]}
    out = []
    for name, a, b in bounds:
        inside = lambda t: t is not None and (a is None or t > a) and (b is None or t <= b)      # noqa: E731
        es = [e for e in F["log"] if inside(when(e.get("time")))]
        sess = sorted({e.get("session") for e in es if e.get("session") in by_session})
        said = sorted({f"{by_session[s].get('assistant') or 'assistant not named'}, model \"{by_session[s].get('model') or 'not told'}\"" for s in sess})
        main, helpers = recorded_models(F, [m for m in F["msgs"] if inside(m["t"])])
        count = lambda kind: sum(1 for e in es if e.get("kind") == kind)      # noqa: E731
        out.append({"name": name, "period": span(es[0].get("time"), es[-1].get("time")) if es else "no entry in the activity log",
                    "said": "; ".join(said) or "no session recorded in this period",
                    "main": "; ".join(f"{m} ({n_of(d['messages'], 'message')})" for m, d in sorted(main.items())),
                    "helpers": ", ".join(f"{m} ({n_of(d['messages'], 'message')})" for m, d in sorted(helpers.items())),
                    "work": f"{n_of(count('prompt'), 'entry', 'entries')} from the lead, {n_of(count('did'), 'piece')} of work, {n_of(count('check'), 'check run')}, "
                            f"{n_of(count('decision'), 'decision')}"})
    return out


# ---------------------------------------------------------------- counts taken from the records
def tally(F):
    es, kinds = F["log"], F["kinds"]
    did = [e for e in es if e.get("kind") == "did"]
    helper = [e for e in es if e.get("kind") == "helper"]
    reading = lambda e: "by reading" in " ".join(str(e.get(x) or "") for x in ("checked", "text", "result", "not_done")).lower()      # noqa: E731
    checks = [e for e in es if e.get("kind") == "check"]
    nulls = F["nulls"]
    applies = [r for r in nulls if r.get("applies", "").lower().startswith("y")]
    statuses = {}
    for r in F["findings"]:
        statuses[r.get("status") or "no status"] = statuses.get(r.get("status") or "no status", 0) + 1
    P = F["params"]
    placeholders = [p for p in P if p.get("status", "").lower() == "placeholder"]
    sourced = [p for p in P if p.get("status", "").lower() != "placeholder" and p.get("source")]
    return {"prompts": kinds.get("prompt", 0), "did": len(did), "did_run": sum(1 for e in did if e.get("run") or e.get("result")),
            "did_read": sum(1 for e in did if reading(e) and not (e.get("run") or e.get("result"))), "did_checked": sum(1 for e in did if e.get("checked")),
            "did_rest": sum(1 for e in did if not (e.get("run") or e.get("result")) and not reading(e)),
            "helper": len(helper), "helper_checked": sum(1 for e in helper if e.get("checked")), "helper_read": sum(1 for e in helper if reading(e)),
            "helper_models": sorted({str(e.get("model")) for e in helper if e.get("model")}),
            "checks": len(checks), "checks_full": sum(1 for c in checks if c.get("level") == "full"), "checks_failed": sum(1 for c in checks if not c.get("passed")),
            "decisions": kinds.get("decision", 0), "by_lead": sum(1 for e in es if e.get("kind") == "decision" and e.get("by") == "lead"),
            "by_assistant": sum(1 for e in es if e.get("kind") == "decision" and e.get("by") == "assistant"),
            "saves": kinds.get("save", 0), "corrections": kinds.get("correct", 0), "not_done": sum(1 for e in es if e.get("not_done")),
            "nulls": len(nulls), "nulls_apply": len(applies), "nulls_pass": sum(1 for r in applies if r.get("result", "").lower().startswith("pass")),
            "nulls_results": "; ".join(f"{r.get('id')}: {r.get('result') or 'no result written yet'}" for r in applies),
            "nulls_no": [r for r in nulls if not r.get("applies", "").lower().startswith("y")],
            "findings": len(F["findings"]), "statuses": statuses, "params": len(P), "placeholders": len(placeholders), "sourced": len(sourced),
            "unsourced": len(P) - len(placeholders) - len(sourced), "runs": len(F["runs"]),
            "analyses": sorted({r.get("analysis") or "other" for r in F["runs"]}), "computers": sorted({r.get("computer") for r in F["runs"] if r.get("computer")}),
            "seconds": sum(float(r.get("seconds") or 0) for r in F["runs"] if re.fullmatch(r"[\d.]+", r.get("seconds") or ""))}


SAID_HOW = {"own": "In the lead's words at Gate 5",
            "accepted": "As the lead signed it at Gate 5 (the wording was proposed by SHEENA's tool from the project's records, and the lead signed it without change)",
            "added": "As the lead signed it at Gate 5 (the first part was proposed by SHEENA's tool from the project's records and signed without change; what follows the dash is the lead's own)",
            "": "As the lead signed it at Gate 5"}


def said_how(F, row):
    """The words that introduce a statement of the lead's: whether it is the lead's own wording or a text the tool proposed and the lead signed."""
    return SAID_HOW[F["g5"].get(row, "")]


def due_gates(F):
    """The gates this route signs: an audit signs Gates 4 and 5 only (the old model's question, structure and inputs are
    described, not approved: playbooks/route-legacy.md); an update and a new model sign all five."""
    return (4, 5) if F["route"] == "audit" else (1, 2, 3, 4, 5)


def all_gates(F):
    return all(g in F["gates"] for g in due_gates(F))


def gates_said(F):
    """"5 of 5 gates", or for an audit "2 of the 2 gates an audit signs (...)"."""
    due = due_gates(F)
    n = sum(1 for g in due if g in F["gates"])
    return (f"{n} of 5 gates" if len(due) == 5 else
            f"{n} of the 2 gates an audit signs (Gate 4, the validation, and Gate 5, the release; an audit describes the old model's question, structure and inputs and does not sign them)")


def patient_data(F):
    """"no", "yes" or "" (not recorded), from the signed question (decision-problem.md, "Patient-level data used?")."""
    v = (F["dp"]("Patient-level data used?") or "").lower()
    return "no" if v.startswith("no") else "yes" if v.startswith("yes") else ""


def lead(F):
    names = []
    for g in sorted(F["gates"]):
        if F["gates"][g]["by"] not in names:
            names.append(F["gates"][g]["by"])
    return " and ".join(names) or "the lead (no signature on record)"


def kept_where(F):
    keep, n = (F["keep"].get("keep") or ("with" if F["conv"] else "")), len(F["conv"])
    if keep == "off":
        return f"The whole conversation is not kept: the lead switched the record off ({F['keep'].get('why', 'no reason recorded')})."
    if not n:
        return "No conversation of this project has been exported, so the only record of what was said is the activity log."
    where = ("saved with each version, in `log/transcripts/`" if keep == "with" else
             "kept on the lead's computer only (`log/transcripts-local/`), with the fingerprint of each file saved in every version (`log/transcripts/manifest.csv`), so that it can be asked for and shown to be the one that existed")
    return (f"The whole conversation is kept ({n_of(n, 'conversation')}), {where}. A conversation is kept whole, so it can hold other work than this project's.")


# ---------------------------------------------------------------- the rows
def elevate_rows(F, T):
    """ELEVATE-GenAI, one row per question of its checklist (Table 2 of the paper, quoted; CC BY 4.0): (domain, question,
    what this project did, where the record is, rating)."""
    R = []
    add = lambda dom, q, did, where, rating: R.append((dom, q, did, where, rating))      # noqa: E731
    known, (main, helpers) = model_known(F), recorded_models(F)
    devs = sorted({str(s.get("developer")) for s in F["sessions"] if s.get("developer")})
    lead_models = F["release"]("AI models")
    # 1 Model characteristics
    add("1. Model characteristics", "Is the model's name, version, developer, release date, license (e.g., open-source or commercial), and architecture described?",
        models_sentence(F, detail=True).replace("**AI models on record.** ", "") + (f" The lead's entry at Gate 5: \"{lead_models}\"." if lead_models else "")
        + (f" Developer as recorded: {', '.join(devs)}." if devs else " The developer was not recorded at the start of the sessions.")
        + (f" How it was reached: through the assistant software ({', '.join(sorted({str(x.get('assistant')) for x in F['sessions'] if x.get('assistant')}))}), between "
           f"{span(F['log'][0].get('time'), F['log'][-1].get('time'))}." if F["log"] and F["sessions"] else "")
        + " The release date, the licence and the architecture of the model are not held in the project's records.",
        "`log/activity.jsonl`, entries " + ", ".join(str(s.get("n")) for s in F["sessions"][:12]) + (" and later sessions" if len(F["sessions"]) > 12 else "")
        + ("; `log/transcripts/models.csv`" if main else "") + ("; `reports/release.md`, row \"AI models\"" if lead_models else ""),
        NR if known == "no" else AM)
    add("1. Model characteristics", "Are the training data sources (e.g., domain-specific datasets like PubMed) and fine-tuning details provided?",
        "No model was trained or fine-tuned for this project: a general-purpose model was used as its developer provides it. What the model was "
        "given instead is in the project: the written rules of SHEENA" + (f" (draft {', '.join(F['drafts'])})" if F["drafts"] else "")
        + f", the lead's messages and the project's files, which the assistant read with the software's tools (reading files, running commands; no other "
          "data source was connected by the project). What the model was trained on is known to its developer, not to this project.",
        "`AGENTS.md` and `playbooks/` (the rules the assistant read); `log/activity.jsonl` (every prompt)", AM)
    # 2 Accuracy
    stamp, rep = F["stamp"], F["val"]("Legacy model reproduced")
    checked = (f"The last check run before this report was built was a {stamp.get('level', '')} check on {day(stamp.get('when'))}: {sum(1 for r in stamp.get('results', []) if r.get('passed'))} of "
               f"{len(stamp.get('results', []))} check scripts passed." if stamp.get("results") else "No check result is on record (`checks/last-check.json` is missing).")
    nulls = (f"Null tests: {T['nulls']} considered, {T['nulls_apply']} applied; their results as written by the full check: {T['nulls_results'] or 'none applied'}." if T["nulls"] else "No null test is on record.")
    add("2. Accuracy assessment", "Are task-specific accuracy metrics (e.g., Precision, Recall, F1 Score) reported, where applicable (accounting for the fact that different metrics will be relevant for different tasks)?",
        "Precision and recall do not fit this use: the AI wrote and ran a model, it did not classify records. What is on record are measures of the "
        "AI's output, the model: whether its code passes its checks and tests. " + checked + " " + nulls
        + (f" Reproduction of the legacy model, as the lead signed it at Gate 4: \"{rep}\"." if rep else "")
        + " These checks were written by the same assistant, so passing them does not show that the assistant was fit for the task. No measure of the AI's own "
          "accuracy was made (how often its work was wrong before it was checked), and the records hold nothing that can stand for one.",
        "`checks/last-check.json`; `reports/null-tests.csv`; `reports/validation-report.md`" + (", row \"Legacy model reproduced\"" if rep else ""),
        AM if stamp.get("results") or T["nulls"] else NR)
    ext, rep4 = F["val_step"]("6 External validation"), F["val_step"]("4 Reproduction")
    add("2. Accuracy assessment", "Are outputs validated against human benchmarks or gold-standard datasets?",
        (f"The benchmark is the legacy model and what was published from it. As signed at Gate 4: \"{rep}\"." + (" The result as the validation report gives it (step 4): \"" + (rep4.split("; not checked")[0].split("; result: ")[-1] if "; result: " in rep4 else rep4) + "\"." if rep4 else "") if rep else
         "There is no earlier model to reproduce (a new model), so no benchmark of that kind exists." if not F["legacy"] else
         "The project holds a legacy model, but the validation report has no signed entry on its reproduction.")
        + (f" External validation, from the validation report: {ext}." if ext else " The validation report has no entry on external validation.")
        + " Which version of the model each comparison belongs to is in the validation report and its result files.",
        "`reports/validation-report.md`, rows \"Legacy model reproduced\" and \"6 External validation\"; `reports/validation/`",
        AM if ext or rep else NR)
    # 3 Comprehensiveness
    add("3. Comprehensiveness assessment", "Are outputs compared to relevant benchmarks (e.g., published reviews, validated models) to ensure completeness?",
        (f"The methods text is laid out by CHEERS 2022 and ends with a table saying where each of its items is reported ({F['cheers']} rows found). " if F["cheers"] else
         "No methods text with a CHEERS 2022 table was found. ")
        + ("The structure was checked against its sources (`reports/structure-sources.csv`). " if F["has"]("reports/structure-sources.csv") else "")
        + ("The legacy model was described before it was rebuilt, and the description compared with its files. " if F["has"]("reports/legacy-description.md") else "")
        + "These show what was set against a list; they do not show that nothing that matters is missing from the model.",
        "`reports/methods/methods.md`, last section" + ("; `reports/structure-sources.csv`" if F["has"]("reports/structure-sources.csv") else ""),
        AM if F["cheers"] or F["has"]("reports/structure-sources.csv") else NR)
    experts, review = F["dp"]("Reviewers and content experts"), F["val"]("Independent review")
    add("3. Comprehensiveness assessment", "Is there expert evaluation confirming all critical elements of the task are addressed?",
        f"{lead(F)} signed {gates_said(F)}. "
        + (f"Reviewers and content experts named in the question: \"{experts}\". " if experts else "No reviewer or content expert is named in the signed question. ")
        + f"Independent review of the model: {REVIEW_SAID[F['review']]} (section 2 has what the lead signed). "
        + "A signature says that the lead approved a stage; it does not say how much of it the lead read, and being named as a reviewer is not having reviewed.",
        "`sign-off.md`; `decision-problem.md`, row \"Reviewers and content experts\"; `reports/validation-report.md`, row \"Independent review\"",
        AM if F["gates"] and F["review"] in ("done", "unclear", "file") else NR)
    # 4 Factuality
    add("4. Factuality verification", "Are methods for verifying the factual accuracy of outputs (e.g., cross-referencing with sources, expert review) described?",
        "SHEENA's rule is that no clinical or economic number comes from the assistant's memory: each value in the parameter table has a source "
        f"with its place in that source, or is marked a placeholder. Of {n_of(T['params'], 'parameter')}, {T['sourced']} {'names' if T['sourced'] == 1 else 'name'} a source, {T['placeholders']} "
        f"{'is a placeholder' if T['placeholders'] == 1 else 'are placeholders'} and {T['unsourced']} {'has' if T['unsourced'] == 1 else 'have'} neither. "
        + (f"The lead went through the sources one at a time ({n_of(len(F['source_review']), 'source')} in the source review). " if F["source_review"] else "")
        + (f"The lead signed the evidence at Gate 3 ({F['gates'][3]['by']}, {day(F['gates'][3]['at'])}). " if 3 in F["gates"] else "Gate 3 (the evidence) has no signature on record. ")
        + "A value that names a source is not thereby a value that a person compared with that source: ranges and working values the lead gave are sourced to the lead.",
        "`inputs/parameters.csv` (columns source, location, quote, status)" + ("; `reports/source-review.csv`" if F["source_review"] else "") + "; `sign-off.md`, Gate 3",
        CR if 3 in F["gates"] and T["params"] and not T["unsourced"] else AM if T["params"] else NR)
    fs = ", ".join(f"{n} {s}" for s, n in sorted(T["statuses"].items()))
    add("4. Factuality verification", "Are discrepancies and corrective actions documented?",
        (f"The findings register holds {n_of(T['findings'], 'finding')}" + (f" ({fs})" if fs else "") + ". " if F["findings_file"] else "The project has no findings register. ")
        + f"Of {n_of(T['checks'], 'check run')}, {T['checks_failed']} had a failing check (of any kind: a check of the model, of the dashboard or of a report); the save tool keeps no version "
          "while a check fails, so a version was saved only once every check passed. The log records each failing run and the passing runs after it; it does not tie a failure to the change that cured it. "
        + f"The activity log holds {n_of(T['corrections'], 'correction')} of its own earlier entries. "
        + (f"Findings of the review left to the lead at Gate 4: \"{F['val']('Findings of the review left to the lead')}\"." if F["val"]("Findings of the review left to the lead") else ""),
        "`reports/findings-register.csv`; `log/activity.jsonl` (entries of kind check and correct); `reports/validation-report.md`",
        CR if (F["findings_file"] or T["checks"]) and T["checks"] else AM if F["findings_file"] else NR)
    # 5 Reproducibility
    settings = sorted({str(s.get("settings")) for s in F["sessions"] if s.get("settings")})
    add("5. Reproducibility protocols and generalizability", "Are reproducibility protocols (e.g., training code, query phrasing, hyperparameters) shared?",
        f"The activity log holds {n_of(T['prompts'], 'entry', 'entries')} from the lead: the lead's messages, word for word, and the lead's answers in forms as the form tool summed them up. " + kept_where(F) + " "
        + (f"Settings recorded at the start of the sessions: {'; '.join(settings)}. " if settings else "No setting of the model (such as temperature) was recorded: the assistant software did not show one to the assistant, or it was not written down. ")
        + "An AI model can give a different reply to the same prompt each time, and no replay of the conversation was tried. What can be run again is "
          f"the result: the model's code, its inputs and its checks are saved in {n_of(len(F['versions']), 'version')}. "
          "Whether these files are shared outside the project is the lead's decision and is not recorded here.",
        "`log/activity.jsonl`; `log/transcripts/manifest.csv`; `versions.csv`; `engine/`, `inputs/`, `checks/`",
        AM if T["prompts"] and F["versions"] else NR)
    add("5. Reproducibility protocols and generalizability", "Are workflows provided to support independent verification?",
        "One command runs every check again (`python tools/check.py --full`), and each analysis is a row of the run log with its settings and its seed, the starting value "
        f"that makes its random draws repeat ({n_of(T['runs'], 'run')} in use). " + (f"The packages needed are listed ({n_of(len(F['packages']), 'package')}). " if F["packages"] else "No list of packages was found. ")
        + "SHEENA itself, with the rules the assistant followed, is public. That a second person or computer has run them and got the same numbers is not on record.",
        "`tools/check.py`; `runs/run-log.csv`; `requirements.txt`; `KIT-STATUS.md`",
        AM if T["runs"] or F["stamp"] else NR)
    add("5. Reproducibility protocols and generalizability", "Is the generalizability of the approach and methods to similar research questions addressed?",
        "Not applicable, because this project is one use of the approach, on one question, so it cannot show how the approach does on others. It was not built a second time "
        "by another AI model or another team to see whether the same model would result. SHEENA's own trials on other models are described in its status page.",
        "`KIT-STATUS.md` (what has and has not been tested in SHEENA)", NA)
    # 6 Robustness
    dash = F["release"]("Dashboard review")
    add("6. Robustness checks", "Are robustness tests (e.g., handling typographical errors, ambiguous queries) documented?",
        "No test was made of how the AI's work changes when a prompt is worded differently, misspelt or unclear, and the project was not run again from the "
        "start to compare. The lead's messages were used as written.",
        "No record: the test was not made. The prompts as written are in `log/activity.jsonl`", NR)
    add("6. Robustness checks", "Are changes in model performance under these conditions reported?",
        "No: there was no such test, so there is no change to report.",
        "No record: the test was not made", NR)
    # 7 Fairness
    sub, eq, pdata = F["dp"]("Subgroups"), F["dp"]("Engagement and equity"), patient_data(F)
    about = ("The AI was given no record of an individual person (the signed question says no patient-level data is used), and its output was code, tables and text "
             "about a modelled population. " if pdata == "no" else
             "The signed question says patient-level data is used; what the AI saw of it is in the lead's entry at Gate 5. " if pdata == "yes" else
             "The signed question does not say whether patient-level data is used. ")
    add("7. Fairness and bias monitoring", "Are outputs evaluated for biases or stereotypes related to gender, age, ethnicity, or other demographics?",
        about + "No assessment of bias in the AI's text or code was made. What the analysis itself does about groups was decided by the lead at Gate 1: "
        + (f"subgroups: \"{sub}\"; " if sub else "subgroups: nothing entered; ") + (f"engagement and equity: \"{eq}\"." if eq else "engagement and equity: nothing entered.")
        + " The AI also proposed sources and values: a slant in which sources it found would show only to a reader who knows the literature, which is why the lead signs the evidence at Gate 3.",
        "`decision-problem.md`, rows \"Subgroups\", \"Engagement and equity\" and \"Patient-level data used?\"", NR)
    add("7. Fairness and bias monitoring", "Are fairness metrics (e.g., demographic parity) used (if applicable), and corrective actions for identified biases documented?",
        ("Not applicable, because the AI did not sort, score or predict anything about individual people, so a fairness measure such as demographic parity has nothing to measure here."
         if pdata == "no" else "No fairness measure was computed."),
        "`decision-problem.md`, row \"Patient-level data used?\"", NA if pdata == "no" else NR)
    # 8 Deployment
    soft = sorted({s for d in main.values() for s in d["software"]}) or sorted({str(s.get("assistant")) for s in F["sessions"] if s.get("assistant")})
    add("8. Deployment context and efficiency metrics", "Are deployment setup details (e.g., hardware, software, runnable deployment code) clearly described?",
        (f"The assistant ran in {', '.join(soft)}, on the lead's computer, in the project's folder. " if soft else "The assistant software is not recorded. ")
        + "The project installed and hosted no AI model of its own; where the model ran, and what was sent to it, is in the lead's statement under domain 10. "
        + (f"The health-economic model's own analyses ran on: {'; '.join(T['computers'])}. " if T["computers"] else "The computer the analyses ran on is not in the run log. ")
        + (f"Python packages: {', '.join(F['packages'])}. " if F["packages"] else "No list of packages was found. ")
        + "How the assistant software was set up to reach the AI model (the account, the settings, what it may run without asking) is not recorded by the project.",
        ("`log/transcripts/models.csv`; " if main else "`log/activity.jsonl` (sessions); ") + "`runs/run-log.csv`, column computer; `requirements.txt`",
        AM if soft or T["computers"] else NR)
    first, last = (F["log"][0].get("time"), F["log"][-1].get("time")) if F["log"] else ("", "")
    add("8. Deployment context and efficiency metrics", "Are efficiency metrics (e.g., processing time, scalability, resource usage) reported?",
        f"The work ran from {span(first, last)}, in {n_of(len(F['sessions']), 'session')} with {n_of(T['prompts'], 'entry', 'entries')} from the lead. "
        + (f"The {n_of(T['runs'], 'run')} of the health-economic model that are not marked superseded (diagnostic runs among them) took {T['seconds']:,.1f} seconds in all on the clock; the time report gives each. "
           "That is the model's running time, not the AI's. " if T["runs"] else "")
        + "Not measured: the time the AI took, the hours the lead spent, the hours the same work would have taken without AI, and what the AI cost (the software does not report its use to the project).",
        "`log/activity.jsonl`; `runs/run-log.csv`; " + ("`reports/time-report.md`" if F["has"]("reports/time-report.md") else "no time report found"),
        AM if F["log"] else NR)
    # 9 Calibration
    add("9. Calibration and uncertainty", "Are calibration methods (e.g., Expected Calibration Error) described (if applicable)?",
        "Not applicable, because the AI gave no probability or confidence score that the work used, so there was nothing to calibrate. (The uncertainty of the model's own results is a "
        "different matter: it is in the analyses, not in this report.)", "No record is needed: nothing of this kind was produced", NA)
    add("9. Calibration and uncertainty", "Are thresholds for manual review of outputs (e.g., ambiguous cases flagged in systematic reviews) specified?",
        "There is no threshold that sends some of the AI's output to a person and lets the rest pass. The rule is by stage: the lead signs at every gate, the assistant must ask "
        f"rather than choose when a decision is the lead's, and no version is saved while a check fails. On record: {gates_said(F)} signed, {n_of(T['by_lead'], 'entry', 'entries')} recorded as "
        f"decisions of the lead, {n_of(T['by_assistant'], 'choice')} of the assistant's recorded for the lead to confirm. A signature approves a stage; it is not a record of how much of the "
        "stage's output a person read, and there is no rule for output that is uncertain or unexpected.",
        "`sign-off.md`; `decisions.md`; `log/activity.jsonl` (entries of kind decision)", AM if F["gates"] else NR)
    # 10 Security and privacy
    sent, terms = F["release"]("Data and the AI provider"), F["dp"]("Sources with terms of use")
    add("10. Security and privacy measures", "Are security protocols (e.g., encryption, anonymization, access controls) documented?",
        ("The lead's statement at Gate 5 on what went to the AI provider and under what terms is in section 1. " if sent else
         "The lead was not asked at Gate 5 what went to the AI provider and under what agreement, or did not answer. ")
        + ({"no": "The signed question says no patient-level data is used. ", "yes": f"The signed question says patient-level data is used: \"{F['dp']('If yes: what, approval reference')}\". ",
            "": "The signed question does not say whether patient-level data is used. "}[pdata])
        + "What the assistant software in fact sent to a provider is not recorded by the project beyond that statement; nor is what the provider keeps, for how long and who can see it. "
        + ("The conversation is kept on the lead's computer only. " if F["keep"].get("keep") == "beside" else "")
        + "SHEENA's tools replace what looks like a password or a key before a conversation is kept; that guards the kept record, not what was sent.",
        "`reports/release.md`, row \"Data and the AI provider\"; `decision-problem.md`, table \"Data\"; `log/transcripts/manifest.csv`, column masked",
        AM if sent or pdata else NR)
    add("10. Security and privacy measures", "Is compliance with regulations like GDPR or HIPAA reported, if applicable?",
        ("Not applicable, because no data about an identifiable person was used (the signed question), so those rules on personal data were not engaged. " if pdata == "no" else
         f"Patient-level data was used. The approval recorded at Gate 1: \"{F['dp']('If yes: what, approval reference') or 'nothing entered'}\". Whether its use with an AI provider met the rules that apply is for the lead and the institution to state. "
         if pdata == "yes" else "Whether personal data was used is not recorded, so this cannot be answered. ")
        + ("The lead's statement at Gate 5 is in section 1." if sent else ""),
        "`decision-problem.md`, table \"Data\"" + ("; `reports/release.md`, row \"Data and the AI provider\"" if sent else ""),
        NA if pdata == "no" else AM if pdata == "yes" and sent else NR)
    add("10. Security and privacy measures", "Is compliance with intellectual property and copyright law documented?",
        "SHEENA's rule: a value is taken from a licensed source with its place in the source; the source's text is not copied into the project, and a source behind a login "
        "is read only as the lead allows. " + (f"What the lead recorded at Gate 1 about sources with terms of use: \"{terms}\". " if terms else "The signed question has no entry on sources with terms of use. ")
        + "Whether a licensed paper may be read by an AI provider at all depends on that licence: the project has no record that each was checked.",
        "`decision-problem.md`, row \"Sources with terms of use\"; `playbooks/3-evidence.md`", AM if terms else NR)
    return R


def automation(F, T):
    """How much the AI did by itself, said plainly, and where that stands against NICE's draft position."""
    return ("The assistant did not only advise. Under SHEENA's rules it writes the model's code and runs it, writes the checks and runs them, runs the analyses and drafts the "
            f"reports, working in the project's folder between the lead's messages (on record here: {n_of(T['checks'], 'check run')}, {n_of(T['runs'], 'run')} of the model not marked superseded, "
            f"{n_of(T['did'], 'piece')} of work written down). The lead sets the question, makes the decisions and signs at each gate ({gates_said(F)} signed on record). "
            "NICE's draft framework has three levels: support (the AI only helps a person who does the task), semi-automation (the AI does parts of the task itself and a "
            "person checks or decides) and full automation. This is at least semi-automation. It is not \"support only\".")


def nice_position_rows(F, T):
    """Where the project stands against what NICE's draft says about the kinds of work a SHEENA project holds: health-economic
    evaluation, agents, taking values from sources, searching the literature and drafting reports. (What NICE's draft says, in
    this tool's words; this project; record.)"""
    experts = F["dp"]("Reviewers and content experts")
    people, why = F["release"]("Checks by people"), F["release"]("Why AI was used")
    notdone = F["release"]("Not done")
    return [
        ("**Health-economic evaluation (interim position).** AI may be used as a support tool only, with a person closely in the loop, and not for semi or full automation: for "
         "example code that a person then verifies and runs. The reporting is to show that the use was support only, that the framework's principles were followed and that the "
         "HTA Lab's early best-practice principles were considered",
         "As section 1 says, the assistant wrote and ran the model itself and the lead decided at the gates: at least semi-automation, not \"support only\". "
         "So this project goes beyond the use NICE's interim position describes, and this report does not show support-only use. The safeguards the project had "
         f"are of another kind than the person verifying and running the code that NICE describes: the signed gates, {n_of(T['checks'], 'check run')} of checks the assistant wrote "
         f"and {n_of(T['nulls_apply'], 'null test')}. Independent review of the model: {REVIEW_SAID[F['review']]}. "
         + ("What people checked themselves is in the lead's statement in section 2." if people else "Whether a person read the model's code or ran its checks themselves is not recorded: the lead was not asked at Gate 5, or did not answer."),
         "`sign-off.md`; `log/activity.jsonl`; `reports/validation-report.md`; `reports/release.md`, row \"Checks by people\""),
        ("**AI agents.** Guidance on agents (software in which an AI model plans and carries out steps with tools) is outside what the draft covers for now. An organisation "
         "planning a use the framework does not cover is asked to contact NICE's AI methods and safety team to discuss it",
         "This project used an AI agent. The draft's position on health-economic evaluation (the row above) still applies to what the agent did. Whether NICE was contacted before "
         "the work is not recorded in the project.",
         "The kept conversation (`log/transcripts/`) holds the commands the assistant ran"),
        ("**The HTA Lab's early best-practice principles** (18, in six groups: purpose, scope and responsibilities; transparency, reproducibility and explainability; technical "
         "standards and operability; ethics, bias and regulatory compliance; education, training and stakeholder awareness; general principles)",
         "This report does not go through the 18 one by one, so it does not show that each was considered. Reported here under other headings: accountability and oversight "
         "(sections 1 and 2), documentation, reproducibility, validation, privacy and bias (Appendices A and B). "
         + ("On value against a person-led approach: only the lead's reason (section 1). " if why else "On value against a person-led approach: nothing on record. ")
         + "Nothing is on record on compatibility with existing systems, continuing monitoring of the AI tool, engagement of stakeholders, or training of the people involved.",
         "This report"),
        ("**Taking values from sources (data extraction).** Written for evidence reviews, and set against this project by likeness: here the sources were the papers and files the "
         "lead gave. Extraction by AI alone is not recommended for now. Where AI extracts beside a person, the person extracts independently and differences are settled; each "
         "item is checked against the primary source; and the reporting gives the rules or templates used, how often AI and person agreed, and how missing or unusual items were handled",
         f"The assistant read the sources the lead gave and entered values in the parameter table, each with its source, place and, where the source may be quoted, the words "
         f"({T['sourced']} of {T['params']} parameters name a source). "
         + (f"The lead went through {n_of(len(F['source_review']), 'source')} with the assistant, one at a time, and signed the evidence at Gate 3. " if F["source_review"] and 3 in F["gates"] else
            "The lead signed the evidence at Gate 3. " if 3 in F["gates"] else "Gate 3 (the evidence) has no signature on record. ")
         + "Independent extraction by a person is not recorded, nor whether a person compared each value with its source item by item; no measure of agreement was made.",
         "`inputs/parameters.csv`; `reports/source-review.csv`; `sign-off.md`, Gate 3"),
        ("**Searching the literature.** AI may help draft and test search terms before the search; a qualified person reviews the terms, the syntax and the databases and the "
         "search is theirs; AI is not the only search strategy, and what AI finds besides is added afterwards. Screening, critical appraisal, meta-analysis and narrative "
         "synthesis each have their own limits in the draft",
         ("A practice project: SHEENA makes no search of the literature in one. " if F["practice"] else "")
         + (f"{n_of(F['literature'], 'entry', 'entries')} of the activity log mention the literature (a search, or the decision to make none); what was searched and how, or why not, "
            "is in those entries and in the evidence page, not in this report. " if F["literature"] else "No entry of the activity log mentions the literature. ")
         + (f"What the lead signed as not done at release: \"{notdone}\". " if notdone else "")
         + "SHEENA has no step for screening by AI, meta-analysis or narrative synthesis, and this report does not look for them.",
         "`log/activity.jsonl`; `reports/parameters.md`; `reports/release.md`, row \"Not done\""),
        ("**Drafting and reviewing reports (technical documents).** An AI may help draft a document if everything it writes is reviewed by a person with the right expertise, "
         "with the sources shown, extra care over any reference the AI itself found and over content that interprets the science, and with the reviewers' responsibilities and "
         "the training and the ways of checking that let them catch invented claims set out. For the harder tasks of reviewing a document, such as specialist interpretation, AI is for ideas only",
         "The assistant drafted the methods text, the validation report and the dashboard's words; their tables and numbers are filled from the project's files by scripts, not typed. "
         "The lead signs the validation report at Gate 4 and the release at Gate 5. The reviewers' expertise is recorded only as far as the question names them"
         + (f" (\"{experts}\")" if experts else " (nobody is named)") + ". The assistant also read and interpreted the sources it was given. This report itself is put together by a "
         "program from the records, with no AI writing at the time; the program's fixed sentences were drafted with AI when SHEENA was made.",
         "`reports/methods/`; `reports/validation-report.md`; `sign-off.md`"),
    ]


def principle_rows(F, T, E):
    """NICE's ten principles: (principle; what the draft asks to be reported, in this tool's words; this project; record; rating).
    "Clearly reported" is not given here: each principle asks for more than a project's records hold."""
    rate = lambda *doms: (lambda rs: NR if all(r == NR for r in rs) else AM)([r[4] for r in E if any(r[0].startswith(d) for d in doms) and r[4] != NA])      # noqa: E731
    why, sent, people = F["release"]("Why AI was used"), F["release"]("Data and the AI provider"), F["release"]("Checks by people")
    drafts, (main, helpers) = F["drafts"], recorded_models(F)
    names = sorted(set(main) | {str(x.get("model")) for x in F["sessions"] if told(x.get("model"))})
    return [
        ("Data compliance", "Which duties apply (data protection, privacy, confidentiality, security, copyright, licensing, information governance) and who met them, from collecting data to deleting it",
         "See Appendix A, domain 10. " + ("The lead's statement is in section 1. " if sent else "The lead made no statement at Gate 5 on what went to the AI provider. ")
         + "What the AI provider does with what it is sent (how long it is kept, who can see it) is not on record.",
         "Appendix A, domain 10; `reports/release.md`, row \"Data and the AI provider\"", rate("10.")),
        ("Responsible use", "The approach, policies and governance under which AI was used, any public commitments, that the use was in proportion to the task, and harms to public trust, society or the environment",
         ("The lead's statement of why AI was used is in section 1. " if why else "The lead gave no reason for using AI at Gate 5. ")
         + "The work followed SHEENA's written rules, which are public. Whether the lead's institution has a policy on AI, and whether this work was under it, is not recorded; "
           "nor is any weighing of wider harms.",
         "`reports/release.md`, row \"Why AI was used\"; `AGENTS.md`", AM if why else NR),
        ("Accountability", "Who was responsible at each stage (choosing and setting up the AI, preparing what it was given, using it, reviewing its output, raising errors, approving); "
                           "a process that holds them to it; and a trail from the settings and first outputs through people's changes to the final result",
         f"{lead(F)} directed the work and signed each gate; the release at Gate 5 is theirs. {n_of(T['by_lead'], 'entry', 'entries')} of the activity log are recorded as decisions of the lead. "
         f"The trail: the log holds {n_of(len(F['log']), 'entry', 'entries')} (the lead's messages, the pieces of work and decisions the assistant wrote down, each check run and save), "
         f"each tied to the one before so that a later change shows; what the assistant did not write down is not in it; {n_of(len(F['versions']), 'version')} saved; the signed forms keep each answer the lead changed from what "
         "was proposed. Whether the whole conversation is kept is in Appendix A, row 5a. This is a record, not an audit by someone else: nobody outside the project has gone through it.",
         "`sign-off.md`; `decisions.md`; `log/activity.jsonl` (verify with `python tools/log.py verify`); `versions.csv`; `reports/forms/`", AM if F["gates"] and F["log"] else NR),
        ("Human oversight", "The level of oversight and why it fits the risk; where people reviewed and decided; their expertise; how the rules for deciding were made and used; how "
                            "disagreement, errors and unexpected output were handled; gaps; how the AI could be overruled or stopped",
         "A person decided at fixed points (the gates: " + gates_said(F) + " signed); between them the assistant worked by itself and recorded what it did. The rule for a decision that is the lead's is that the "
         "assistant asks and does not choose; the lead can stop the work, refuse a gate or sign \"not yet\" at any of them. "
         + ("What people checked themselves is in section 2. " if people else "Whether a person read the code or ran the checks themselves is not recorded. ")
         + "The gaps: nobody watched each step as it happened; a signature does not say how much was read; the reviewers' expertise is not recorded beyond what the question says; "
           "and there is no written rule for what happens when the AI's output is uncertain or unexpected.",
         "Section 2, \"Who checked the AI's work\"; `sign-off.md`", AM if F["gates"] else NR),
        ("Validation", "Objective evidence that the AI was fit for this use: the approach, the data and measures used with their assumptions, what was left out, null, negative and "
                       "inconclusive findings, how it did in subgroups, and whether the materials can be had or what restricts them",
         "The AI system itself was not validated for building models before it was used here, and no test compared it with a person doing the same work. What was checked is its "
         "output, the model: see Appendix A, domains 2 to 4, and the validation report with what it could not show.",
         "Appendix A, domains 2 to 4; `reports/validation-report.md`, \"Limits\"", AM if F["val_signed"] else NR),
        ("Fairness and equity", "Possible bias from the AI, from people and from how it was used; how it was looked for, reduced and watched; how well the data stand for the people "
                                "concerned, also under-represented groups; differences found between subgroups and what was done; and what the risks left mean for the results",
         "See Appendix A, domain 7: no assessment of bias from the AI was made.", "Appendix A, domain 7", rate("7.")),
        ("Reproducibility", "The model's version, settings, configuration and code, the supplier's documents, and what else affects repeatability; how reproducibility was tested; "
                            "how much repeated runs differ in output or conclusion; whether another party could repeat the work",
         "See Appendix A, domain 5. Repeated runs of the AI were not compared, because the work was done once. Given the project's files and a working set-up, another party "
         "can run every check and analysis again from a saved version; that this has been done is not on record. They cannot repeat the conversation that produced it.",
         "Appendix A, domain 5", NR if rate("5.") == NR else AM),
        ("AI lifecycle management", "Material changes to the model, the data, the settings or the way of working while the AI was in use; what was validated again; how and by whom "
                                    "it was watched; what would trigger a look into it, a correction, a new validation or a stop; how incidents were handled",
         (f"Models named in the record of this project: {', '.join(names)}; section 2 gives the messages of each by stretch of the work, which is not a record of which model did what. " if names else "No model is named in the record. ")
         + (f"SHEENA's rules were at draft {', '.join(drafts)}. " if drafts else "")
         + "After any change to the engine, the inputs or the checks, every check of the health-economic model is run again before a version is saved, whichever AI model made "
           f"the change ({T['checks_failed']} of {T['checks']} check runs had a failing check). That watches the output, not the AI: nobody was named to watch for changes the "
           "provider made to the AI model, and no trigger for stopping its use was set.",
         "`log/activity.jsonl` (sessions, check runs); `versions.csv`", AM if F["sessions"] else NR),
        ("Explainability", "Explanations a reader can use to understand and question the outputs; the factors and rules behind them; limits and uncertainties; how people reviewed "
                           "and guarded the reading of the outputs; training and support for the people using the AI",
         "The AI's output here is a health-economic model that can be read part by part: the structure with its sources, the parameter table with a source for each value, the "
         "decisions with who made them, and the methods text, which is written for a content expert. Why the AI wrote a given line of code as it did cannot be known; what the line "
         "does can be read and tested, by someone who reads code. The lead's training in using AI is not recorded.",
         "`reports/methods/methods.md`; `decisions.md`; `inputs/parameters.csv`", AM),
        ("Transparency", "A declaration of every use; exactly what the AI did, how much was automated, what went in and came out; why this AI rather than another AI or no AI, "
                         "with the benefit expected and the harm possible; which results it shaped; limits; the prompts; the model versions",
         "This report, with the AI declaration checklist (Appendix C). " + ("Why AI: the lead's statement, section 1. " if why else "Why AI was used is not recorded. ")
         + "Which results the AI shaped: all that the model produced, since under SHEENA's rules the assistant writes the code that produces them; values quoted from a legacy "
           "model or a publication are not the AI's. The lead's messages are in the activity log, word for word; the lead's answers in forms are there as the form tool summed them up.",
         "Sections 1, 2 and 4; `log/activity.jsonl`", AM if why else NR),
    ]


def aid_rows(F, T, E):
    """NICE's AI declaration (AID) checklist, its 20 items in this tool's words: (number, what it asks, what the records
    support, what they hold and where). NICE's form takes Yes or No (and Not applicable where it allows it): "In part"
    is this report's word for an item the person submitting could not answer Yes without giving a reason."""
    why, sent, people = F["release"]("Why AI was used"), F["release"]("Data and the AI provider"), F["release"]("Checks by people")
    known, settings = model_known(F), any(x.get("settings") for x in F["sessions"])
    confirm = "This is a confirmation that the person who submits the work makes; a tool cannot make it. "
    nah, part, no = "For the person submitting", "In part", "No"
    has_log = bool(F["log"])
    return [
        (1, "Every use of AI across the work is listed, the minor ones too, and where AI was not used if that avoids doubt", part if has_log else no,
         "Section 1 lists the uses in kinds (reading what the lead gave, proposing the structure and the evidence, writing and running code and checks, running analyses, drafting "
         "reports); it is not a list use by use, and it does not say where AI was not used. Each piece of work is an entry of `log/activity.jsonl`"),
        (2, "For each use listed, whether it is likely to carry material risk or influence", part if has_log else no,
         "Said for the whole and not use by use: under SHEENA's rules the assistant writes the code that produces every result, which is of material influence (section 1). "
         "Lesser uses (wording, layout) are not told apart"),
        (3, "The use was in proportion to the task, lawful and ethical, in a way that supports public trust and keeps harm low (a confirmation)", nah,
         confirm + ("What bears on it: the lead's reason for using AI (section 1)." if why else "The lead gave no reason for using AI at Gate 5.") + " `reports/release.md`, row \"Why AI was used\""),
        (4, "Why AI rather than a person-led, non-AI or other AI approach: why this system suited the task, its expected benefits and limits, the alternatives considered, and the risks or harms", part if why else no,
         ("The lead's reason is given; why this AI system, the alternatives considered and the harms are stated only so far as the lead's statement does. " if why else "The lead gave no reason at Gate 5. ")
         + "Section 1, \"Why AI was used\""),
        (5, "Exactly what task the AI was asked to do", part if T["prompts"] else no,
         f"The lead's messages are kept word for word, with the lead's answers in forms as the form tool summed them up (`log/activity.jsonl`, {n_of(T['prompts'], 'entry', 'entries')}), and the rules the assistant worked under are `AGENTS.md` and `playbooks/`. "
         "The task of each use, with its limits, is not set out as a list"),
        (6, "What was given to the AI (documents, data, prompts) and what kinds of output came out", part if has_log else no,
         "In kinds only. In: the lead's messages, SHEENA's rules and the project's files. Out: code, tables, checks, reports. The files of each piece of work are named in its entry of `log/activity.jsonl`; there is no list by use"),
        (7, "Which tables, figures and results came from AI or depend on it", part if has_log else no,
         "Every result the model produced: under SHEENA's rules the assistant writes the code that produces them. The assistant also drafted the prose of the reports, whose tables and numbers "
         "are filled in by scripts; which sentences of which report are its own is not marked, and the tables and figures of a submission are not listed one by one. Values quoted from a legacy model or a publication, and the lead's own words, are not the AI's (section 1)"),
        (8, "Explanations that let a reader understand, examine and challenge the AI's outputs", part,
         "The model can be read and tested (`reports/methods/methods.md`, `decisions.md`); why the AI wrote it as it did cannot be known (Appendix B, Explainability)"),
        (9, "For each task, how much was done by hand, partly automated or fully automated, with the reason and the safety checks", part if has_log else no,
         "Said for the whole work, not task by task: section 1, \"How much the AI did by itself\"; the checks are in section 2"),
        (10, "Where people reviewed in the work; their qualifications, role and responsibility; the criteria for accepting; who could decide and how concerns were raised (with a diagram where it helps)", part if F["gates"] else no,
         "The gates and who signed each: section 2, `sign-off.md`. " + ("" if people else "What people checked beyond the gates is not recorded. ")
         + "Not recorded: the reviewers' qualifications beyond what the question says, written criteria for accepting, a diagram"),
        (11, "How an output can be traced from what went in, through the AI and people, to the final result, with what people accepted, rejected, corrected or replaced, and whether the platform keeps logs", part if has_log and F["versions"] else no,
         "`log/activity.jsonl` (each entry tied to the one before); `decisions.md`; `versions.csv`; the forms the lead signed keep each answer changed from what was proposed (`reports/forms/`). "
         + "The project keeps its own copy of the conversation (Appendix A, row 5a); whether the assistant software or the AI provider keeps logs that can be had is not recorded. "
           "A trail of each of the AI's outputs through to the final result, with what was rejected, is not drawn up"),
        (12, "Objective evidence that the AI system was fit for purpose, reliable and safe enough for this task", no,
         "None for the AI system: it was not validated for building models before use, and its developer's evidence is not held here. What was checked is its output, the model "
         "(Appendix A, domains 2 to 4; `reports/validation-report.md`). SHEENA's own trials: `KIT-STATUS.md`"),
        (13, "Where a model was developed, trained, tuned or customised: that the data sets were kept apart and no data leaked between them", "Not applicable",
         "No model was trained or tuned for this project (Appendix A, domain 1). Giving the model files to read and tools to run is not training"),
        (14, "What was done to data or to the AI's outputs before and after, and who or what did it", part if has_log else no,
         "Each result comes from the project's own saved scripts (`runs/run-log.csv`, `checks/`). How sources were turned into values, and what people changed by hand, is in the "
         "activity log and the parameter table entry by entry, not set out task by task"),
        (15, "The system, the model's name, supplier and version; any adaptation or added tools and data sources; a link to the supplier's documentation of the model", part if known != "no" else no,
         "Section 2, \"Which AI models were at work, and when\"; Appendix A, domain 1. " + ("The name and version are on record; " if known == "yes" else "The model is not named for every session; ")
         + "the supplier's documentation is not linked. The model was not tuned; it worked through the assistant software's tools for reading files and running commands"),
        (16, "The settings and the ways the output was shaped (prompts, configuration), the computing set-up, what controls repeatability, and whether repeated runs agreed", part if T["prompts"] else no,
         "The lead's messages: `log/activity.jsonl`. " + ("Settings: recorded at the start of sessions. " if settings else "Settings: none recorded. ")
         + "Repeated runs of the AI: not made (Appendix A, domains 5 and 6). The health-economic model's own runs carry their seeds (`runs/run-log.csv`); that a second computer gives the same numbers is not on record"),
        (17, "How the AI system was watched and managed while in use: versions of prompts, code and models, changes, who watched, and what would trigger a correction or a stop", part if F["sessions"] else no,
         "The project's code and records are versioned, and every check is run again after a change; nobody was named to watch the AI model itself (Appendix B, AI lifecycle management)"),
        (18, "Known concerns about equity, fairness or bias from the use of AI, with the limits of how well the data stand for the people concerned", part if has_log else no,
         "No assessment was made. One risk is known in general and was not looked into here: the AI proposes sources and values, and a slant in what it found would not show in "
         "the records. How well the model's data stand for the people concerned is a question about the model, answered in its methods text (Appendix A, domain 7)"),
        (19, "The use of data met the legal, regulatory and ethical requirements that apply, which are to be named (a confirmation)", nah,
         confirm + ("What bears on it: the lead's statement (section 1)." if sent else "The lead made no statement at Gate 5 on what went to the AI provider.")
         + " `reports/release.md`, row \"Data and the AI provider\"; `decision-problem.md`, table \"Data\""),
        (20, "Enough is reported to cover everything that applies in the framework and in this checklist (a confirmation)", nah, confirm + "Section 4 lists what this report cannot show."),
    ]


def cannot_show(F, T):
    main, _ = recorded_models(F)
    out = ["**It is built from the project's own records, most of which the assistant wrote.** The lead's messages are the lead's words, and the check runs, saved versions and "
           "analyses are written by the tools, not by the assistant; but \"what was done\" is the assistant's own account, and a count of entries is a count of what was written "
           "down, not a check that it happened. " + kept_where(F),
           "**It does not say the model is right.** It reports how the work was done and checked. The validation report says what the checks showed and what they could not show.",
           "**It does not measure the AI.** No test compared the AI's work with a person's, ran the project twice to see how much the result varies, or tried other wordings of the prompts.",
           "**A signature is not a reading.** The report says who signed what and when. It cannot say how closely anything was read, and it quotes an entry about a review as it was "
           "signed, whether the review had taken place or was still to come. Where a statement of the lead's began as wording the tool proposed and the lead signed it without change, "
           "the report says so beside the statement.",
           "**It knows the AI model only by name, and ties it to this project only by time.** " + ("The name comes from the assistant software's own record of messages written near the times of this project's log entries; the messages are not matched to pieces of work. " if main else
                                                         "The name is what the assistant was told and wrote down; the software's own record was not available. ")
           + "How the model was trained, what its provider keeps of what it was sent, and whether the provider changed the model during the work are not known to the project.",
           "**The ratings are the tool's.** Each rating is given by a fixed rule from what is on record (`tools/ai_use_report.py`), not by an independent reader, and a rating says how fully something "
           "is reported, not how well it was done.",
           "**The two documents were not written for this way of working.** ELEVATE-GenAI's authors say that later versions may need more guidance on AI agents; guidance on agents is "
           "outside NICE's draft for now. NICE's framework is a draft for public feedback: when the final text is published, what this report sets against it (section 3, Appendices B and C) has to be made again."]
    if model_known(F) != "yes":
        out.insert(4, "**Not every session names its model.** Where the record says \"not told\", the assistant software did not tell the assistant which model it was, and no kept conversation supplies it.")
    return out


# ---------------------------------------------------------------- the report
def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]


def release_sha(root):
    try:
        return k.text_sha(Path(root) / "reports" / "release.md")
    except OSError:
        return ""


def declaration(F, T):
    """What the AI did and what people did, in plain words, from the counts on record. Used by the report and, in short, by the methods text."""
    st = steps(F)
    did = ("An AI assistant worked in this project's folder under SHEENA's written rules. Under those rules the assistant reads what the lead gives it, proposes the structure and the "
           "evidence for the lead to decide on, writes the model's code and its checks, runs them, runs the analyses and drafts the reports. The record of this project holds "
           f"{n_of(T['did'], 'piece')} of work written down by the assistant, {n_of(T['checks'], 'check run')}, {n_of(T['runs'], 'run')} of the model not marked superseded and "
           f"{n_of(T['saves'], 'saved version')}" + (f", and {n_of(T['helper'], 'use')} of a helper agent" if T["helper"] else "")
           + ". Every result the project reports comes from code written this way; section 2 says who checked it.")
    people = (f"The activity log holds {n_of(T['prompts'], 'entry', 'entries')} from {lead(F)} (messages, and answers given in forms) and {n_of(T['decisions'], 'entry', 'entries')} recorded "
              f"as decisions, {T['by_lead']} of them the lead's and {T['by_assistant']} the assistant's own {'choice' if T['by_assistant'] == 1 else 'choices'}, recorded for the lead to confirm. "
              "Choices the assistant made while writing code are in the log only where it wrote them down. "
              f"The lead signed {gates_said(F)}" + (f" ({F['signatures']} signatures in all, a gate signed again after a change having more than one)" if F["signatures"] > len(F["gates"]) else "") + ": "
              + "; ".join(f"Gate {g} ({F['gates'][g]['name'].lower()}) on {day(F['gates'][g]['at'])}" for g in sorted(F["gates"])) + ".")
    return did, people, st


def in_short(F, T, page=False):
    """Five lines a reader can stop after: each is from a record, and each says where the fuller account is (page: for the
    dashboard's view, which has no sections to point to)."""
    main, helpers = recorded_models(F)
    people = F["release"]("Checks by people")
    names = sorted(m for m in main if m != "not recorded by the software")
    said = sorted({str(x.get("model")) for x in F["sessions"] if told(x.get("model"))})
    lines = [
        "- **What the AI did:** an AI agent worked in the project's folder. Under SHEENA's rules it writes and runs the model's code, its checks and its analyses and drafts the "
        f"reports; the lead decides and signs at the gates ({gates_said(F)} signed). Section 1.",
        "- **Which AI:** " + (f"the assistant software recorded {', '.join(names)} writing near this project's logged work"
                              + (f", and {', '.join(sorted(helpers))} in sessions it marks as helper agents" if helpers else "") + "; the messages are not matched to pieces of work"
                              if names or helpers else f"as the assistant wrote it down: {', '.join(said)}" if said else "not named in the records") + ". Section 2.",
        "- **Who checked the AI's work:** the lead, at the gates; the checks, which the assistant itself wrote; independent review of the model: "
        + REVIEW_SAID[F["review"]] + "; what people checked themselves beyond the gates: " + ("the lead's statement is in section 2" if people else "not reported") + ".",
        "- **What was not done about the AI itself:** no test of how much its work varies from one run to the next, no comparison with a person doing the same work, "
        "no assessment of bias in its output. Sections 2 and 4.",
        "- **Against NICE's draft framework:** for health-economic evaluation NICE's draft asks that AI be used for support only. This project went beyond that: the AI did parts of "
        "the work itself. The report does not show that the work meets NICE's draft or ELEVATE-GenAI; it sets the records against both. Section 3.",
    ]
    if page:
        lines = [re.sub(r" Sections? \d( and \d)?\.$", "", x).replace("the lead's statement is in section 2", "the lead's statement is in the table below") for x in lines]
    return lines


def build_text(root=None, version=None, preview=False):
    F = gather(root)
    root = F["root"]
    T, E = tally(F), None
    E = elevate_rows(F, T)
    did, people, st = declaration(F, T)
    n_sign = F["signatures"]
    why, checks_by_people = F["release"]("Why AI was used"), F["release"]("Checks by people")
    g5 = F["gates"].get(5, {})
    L = [f"# How AI was used: {F['model']}", ""]
    if F["practice"]:
        L += [f"**{k.PRACTICE}.** This report is part of a practice project: it shows what such a report holds, and is not for use.", ""]
    if preview:
        L += ["**A preview, made before Gate 5 is signed.** Four entries come from what the lead signs in the Gate 5 form (the AI models, why AI was used, what went to the AI "
              "provider, and what people checked themselves): here they read \"Not reported\". The report itself is built from the records as soon as Gate 5 is signed.", ""]
    L += [(f"Built by `tools/ai_use_report.py` from this project's records as they stand ({day(k.now())})" if preview else
           f"Version {version or k.next_version(root)}. Built by `tools/ai_use_report.py` from this project's records after Gate 5 was signed"
           + (f" ({g5.get('by')}, {day(g5.get('at'))})" if g5 else "")) + ". It is not written or edited by hand: to change it, change the record and build it again.", "",
          "It follows the layout of two documents, question by question, and sets the project's records against each:", "",
          f"- {ELEVATE_REF}.",
          f"- {NICE_REF}. This is a draft, open for comment until 31 December 2026; it replaces NICE's 2024 position statement on AI in evidence generation. NICE may change it.", "",
          "The report says what was done and where the record is. It does not say that the work meets either document, and neither NICE nor ISPOR has seen it. "
          "CHEERS-AI, a reporting guideline for economic evaluations of AI technologies, does not apply: here AI was a tool for the work, not the thing evaluated. "
          "Where the project's records do not hold an answer, the row says \"Not reported\" and why.", "",
          f"Counts are as the records stood when it was built: the activity log then held {n_of(len(F['log']), 'entry', 'entries')} and {n_of(len(F['versions']), 'version')} "
          "had been saved; the save that follows the build adds to both.", "",
          "## In short", ""] + in_short(F, T) + ["",
          "Words used here. **The lead**: the person who directs the work and signs for it. **The assistant**: the AI, working through assistant software on the lead's computer. "
          "**AI provider**: the company that runs the AI model. **Gate**: a point where the lead is shown what was done and signs before the work goes on (the question, the structure, "
          "the evidence, the validation, the release). **Check**: a small program that tests the model and passes or fails; the **full check** runs them all. **Null test**: a check "
          "with a known answer. **Engine**: the model's code. **Placeholder**: a value with no source yet. **Helper agent**: a second AI session the assistant starts for part of the work.", "",
          "## 1. Declaration", "", "### What the AI did", "", did, "", models_sentence(F), "",
          (f"The lead's entry at Gate 5 on this list of models: \"{F['release']('AI models')}\"" if F["release"]("AI models") else
           "Not reported: the lead was not asked at Gate 5 whether this list of models is right and complete, or did not answer."), "",
          "### What people did", "", people, "",
          "### Why AI was used", "",
          (f"{said_how(F, 'Why AI was used')}: \"{why}\"" if why else "Not reported: the lead was not asked at Gate 5 why AI was used, or did not answer."), "",
          "### What went to the AI provider", "",
          (f"{said_how(F, 'Data and the AI provider')}: \"{F['release']('Data and the AI provider')}\"" if F["release"]("Data and the AI provider") else
           "Not reported: the lead was not asked at Gate 5 what left the computer for the AI provider and under what agreement, or did not answer."), "",
          "### How much the AI did by itself", "", automation(F, T) + " NICE's draft framework says that, for health-economic evaluation, AI should for now be used for support only, "
          "and guidance on AI agents is outside what the draft covers. This project used an AI agent to write and run the model, so it goes beyond that position (section 3).", "",
          "## 2. Four things to see first", "", "### Which AI models were at work, and when", ""]
    L += table(["Stretch of the work", "Messages near this project's log entries, by the model the assistant software recorded", "Assistant and model, as the assistant wrote them down", "In the activity log"],
               [(s["name"], ((s["main"] or "no message of the assistant's own") + ("; in sessions marked as helper agents: " + s["helpers"] if s["helpers"] else "; no helper agent on record"))
                 if s["main"] or s["helpers"] else "Not reported: no message of a kept conversation falls in this stretch", s["said"], f"{s['period']}: {s['work']}") for s in st]
               or [("Not reported: no gate has a signature on record", "-", "-", "-")])
    L += ["", "The rows are in the order in which the gates were signed, each at its last "
          "signature" + (f" ({n_sign} signatures in all: a gate signed again after a change has more than one)" if n_sign > len(F["gates"]) else "") + ". "
          "The second column is what the assistant software recorded with each message of the kept conversation; the third is what the assistant itself wrote at the start of each session. "
          "Where they differ, the software's record is the better one. It has a limit: a conversation is kept whole and may hold other work, so a message is counted for this project only "
          f"if the project's activity log has an entry within {NEAR} minutes of it"
          + (f"; {n_of(F['msgs_other'], 'further message')} of the kept conversations {'is' if F['msgs_other'] == 1 else 'are'} left out by that rule" if F["msgs_other"] else "")
          + ". A model named here wrote messages near the times of this project's log entries. The messages are not matched to pieces of work: some may be about other work done "
            "in the same conversation, and work done in a quiet stretch can be missed. A session the software marks as a helper agent may have done main work of the project."]
    review, dash, experts = F["val"]("Independent review"), F["release"]("Dashboard review"), F["dp"]("Reviewers and content experts")
    L += ["", "### Who checked the AI's work, and whether they were independent of it", ""]
    L += table(["What was checked", "By whom", "Independent of the AI that did the work? And where the record is"], [(a, b, f"{c}. Record: {d}.") for a, b, c, d in [
        ("Each stage, at its gate", f"{lead(F)} ({gates_said(F)} signed" + (f"; {n_sign} signatures in all" if n_sign > len(F["gates"]) else "") + ")"
         + (f". At the last signature of {n_of(len(F['unread']), 'gate')}, the lead signed with comments of their own that the assistant had not yet read ({sum(n for _, n in F['unread'])} in all; "
            "earlier signatures of a gate are not counted; the forms say which)" if F["unread"] else ""),
         "A person, not the AI. The same person directed the work and wrote the messages to the AI, so this is not an outside review; and a signature approves a stage without saying how much of it was read", "`sign-off.md`; the signed forms in `reports/forms/`"),
        ("The model's code, by tests", f"Check scripts run by the computer: {n_of(T['checks'], 'check run')}, {T['checks_full']} of them full", "No: the assistant wrote the checks. A null test is a check with a known answer (for example: if the drug has no effect and costs nothing, both strategies must give the same result); the lead decided which apply", "`checks/`; `checks/last-check.json`; `reports/null-tests.csv`"),
        ("The model, by an independent review", model_review_said(F, review) if review or F["review"] == "file" else "Not reported: the validation report has no signed entry on an independent review",
         "A review by another AI model is independent of the conversation, not of AI; a review that is planned is not a check that was made", "`reports/validation-report.md`, row \"Independent review\""),
        ("The model's results, by people", f"The lead's entry at Gate 4: \"{F['val']('Review of the results by people')}\"" if F["val"]("Review of the results by people") else
         "Not reported: Gate 4 has no entry on who reviewed the results", "The lead's own statement of who looked at the results, and for what", "`reports/validation-report.md`, row \"Review of the results by people\""),
        ("The dashboard", (REVIEW_SAID[F["dash_review"]][0].upper() + REVIEW_SAID[F["dash_review"]][1:] + f". The lead's entry at Gate 5: \"{dash}\"") if dash else "Not reported: the release has no entry on a review of the dashboard",
         "A look by the lead is not an independent review", "`reports/release.md`, row \"Dashboard review\""),
        ("The content", experts or "Not reported: no reviewer or content expert is named in the signed question", "People named by the lead in the question. Being named is not having reviewed: what each of them read, if anything yet, is in the validation report where it was recorded", "`decision-problem.md`, row \"Reviewers and content experts\""),
        ("Anything people checked themselves beyond the gates (reading the code, running the checks)", (f"{said_how(F, 'Checks by people')}: \"{checks_by_people}\"" if checks_by_people else "Not reported: the lead was not asked at Gate 5, or did not answer"), "The lead's own statement, not a record of what was done", "`reports/release.md`, row \"Checks by people\""),
        ("Reports of helper agents", f"{n_of(T['helper'], 'use')} of a helper agent; {T['helper_checked']} with a note of how the report was checked" if T["helper"] else "None: no helper agent is recorded in the activity log",
         "A helper is another AI session started by the assistant. Its report is checked by the assistant before it is used", "`log/activity.jsonl`, entries of kind helper"),
    ]])
    L += ["", "### What was run, and what was only read", ""]
    L += table(["Record", "Count", "Written by"], [
        ("Check runs", f"{T['checks']} ({T['checks_full']} full; {T['checks_failed']} with a failing check of any kind: of the model, of the dashboard or of a report)", "The check tool, after running the scripts"),
        ("Runs in the run log that are not marked superseded", f"{T['runs']}" + (f" ({', '.join(T['analyses'])})" if T["analyses"] else ""), "The script that ran each analysis"),
        ("Null tests", f"{T['nulls']} considered; {len(T['nulls_no'])} decided not to apply; {T['nulls_apply']} applied, with these results: {T['nulls_results'] or 'none'}" if T["nulls"] else "None on record", "The result is written by the full check from what each test printed"),
        ("Versions saved, each only after its checks passed", str(len(F["versions"])), "The save tool"),
        ("Pieces of work the assistant wrote down", f"{T['did']}: {T['did_run']} {'gives' if T['did_run'] == 1 else 'give'} a command or a result copied from its output; {T['did_read']} {'says' if T['did_read'] == 1 else 'say'} \"by reading\"; {T['did_rest']} {'says' if T['did_rest'] == 1 else 'say'} neither", "The assistant: its own account"),
        ("Reports of helper agents", f"{T['helper']}: {T['helper_checked']} with how the report was checked; {T['helper_read']} marked \"by reading, not run\"" if T["helper"] else "None", "The assistant"),
        ("Gates signed by the lead", gates_said(F) + (f"; {n_sign} signatures in all" if n_sign > len(F["gates"]) else ""), "The form tool, at the lead's signature. How much the lead read is not recorded"),
    ])
    notdone, steps_no = F["release"]("Not done"), F["val"]("Steps not done")
    L += ["", "A result that a tool wrote after running something is stronger than a statement that something was read. The counts are from the records.",
          "", "### What was not tested or not done", "",
          "- **Not done at release, as the lead signed it:** " + (notdone or "Not reported: the release has no entry under \"Not done\".") + " (`reports/release.md`)",
          "- **Validation steps not done, as signed at Gate 4:** " + (steps_no or "Not reported: the validation report has no signed entry.") + " (`reports/validation-report.md`)",
          "- **Null tests decided not to apply:** " + ("; ".join(f"{r.get('id')} {r.get('null')} ({r.get('note') or r.get('recommendation_reason') or 'no reason recorded'})" for r in T["nulls_no"]) or "none") + ". (`reports/null-tests.csv`)",
          f"- **Parameters that are placeholders:** {T['placeholders']} of {T['params']}. (`inputs/parameters.csv`)",
          "- **Findings not closed:** " + (", ".join(f"{n} {s}" for s, n in sorted(T["statuses"].items()) if s in ("open", "decided", "built")) or "none") + ". (`reports/findings-register.csv`)" if F["findings_file"] else "- **Findings:** the project has no findings register.",
          f"- **Entries of the activity log that say what was not done or not checked:** {T['not_done']}. (`log/activity-log.md`, \"Not done or not checked\")",
          "- **Of the AI itself:** no repeat of the work to see how much the result varies, no test of other wordings of the prompts, no comparison with a person doing the same work, "
          "no assessment of bias in its output (section 4).", "",
          "## 3. Where this project stands against NICE's draft framework", "",
          "NICE's wording is described here in other words, not quoted: the framework is NICE's copyright. Read the framework itself for what it asks. "
          "The first row is the framework's interim position on health-economic evaluation; the others are what it says about the other kinds of work a project like this holds. "
          f"The principles of NICE's HTA Lab that it names are in: {LAB_REF}. The framework's ten principles and its declaration checklist are gone through in Appendices B and C.", ""]
    L += table(["What NICE's draft says", "This project, and where the record is"], [(says, f"{did} Record: {where}.") for says, did, where in nice_position_rows(F, T)])
    L += ["", "## 4. What this report cannot show", ""] + [f"- {x}" for x in cannot_show(F, T)]
    L += ["", "The main part of the report ends here. The three appendices that follow are for reference: they go through ELEVATE-GenAI and NICE's draft framework row by row."]
    L += ["", "<!-- new page -->", "", "## Appendix A. ELEVATE-GenAI checklist", "",
          "The questions are those of the guideline's checklist (its Table 2), quoted; the paper is published under a CC BY 4.0 licence. The guideline's ratings are used: clearly reported, ambiguous, "
          "not reported, or not applicable with the reason. The guideline rates each of its ten domains; here each question is rated, which is this report's own way of using it. "
          "Each rating is given by a fixed rule from what is on record, and the rule is strict: \"clearly reported\" is given only where the records themselves answer the whole question, "
          "and \"ambiguous\" wherever part of the answer rests on something the tool cannot see (whether files are shared, what the AI provider does, how much a person read). "
          "A rating says how fully a matter is reported, not how well the work was done. The guideline's optional total score is not shown."]
    rows, n = [], {}
    for dom, q, did, where, rating in E:                # one table: the domain is named at its first question, the rating is beside the question
        n[dom] = n.get(dom, 0) + 1
        rows.append(((f"**{dom}.** " if n[dom] == 1 else "") + f"{dom.split('.')[0]}{'abc'[n[dom] - 1]}. {q}", rating, f"{did} Record: {where}."))
    L += [""] + table(["Domain and question", "Rating", "What this project did, and where the record is"], rows)
    L += ["", "## Appendix B. The ten principles of NICE's draft framework", "",
          "What each principle asks to be reported is given in short and in other words than NICE's; the framework has the full list. None is rated \"clearly reported\": each asks "
          "for more than a project's records hold.", ""]
    L += table(["Principle, and what the draft asks to be reported", "Rating", "What this project did, and where the record is"],
               [(f"**{p}.** {asks}", rating, f"{did} Record: {where}.") for p, asks, did, where, rating in principle_rows(F, T, E)])
    L += ["", "## Appendix C. NICE's AI declaration (AID) checklist", "",
          "NICE's checklist has 20 items: two for every submission and eighteen for uses of AI with material risk or influence. The use that produced this project's model is of "
          "that kind; lesser uses were not told apart. "
          "The checklist is answered by the person who submits evidence to NICE, with Yes or No (or, for some items, Not applicable), and NICE asks for the reason wherever an item that applies "
          "is not answered Yes. This table is not that answer. It says what the project's records support: \"Yes\" where they answer the item, \"In part\" where the person "
          "submitting would have to add to them or give a reason, \"No\" where they hold nothing.", ""]
    L += table(["Item", "What it asks", "What the records support", "What they hold, and where"], aid_rows(F, T, E))
    L += ["", f"<!-- ai-use-report: release={'preview' if preview else release_sha(root)} log={len(F['log'])} -->", ""]
    text = "\n".join(L)
    if 1 not in F["gates"]:                             # an audit, or a project with no signature at Gate 1: the question is described, not signed
        for old, new in (("the signed question", "the question as written (`decision-problem.md`, not signed)"), ("The signed question", "The question as written (`decision-problem.md`, not signed)"),
                         ("decided by the lead at Gate 1", "written in the question"), ("recorded at Gate 1", "written in the question")):
            text = text.replace(old, new)
    return text


def _print(root, out, title):
    """The page to print, beside the report (tools/print_pages.py). Returns what to say about it."""
    if not (root / "tools" / "print_pages.py").exists():
        return f"No page to print was made: the project has no tools/print_pages.py. The report is {out.relative_to(root).as_posix()}."
    import time
    started = time.time()
    r = subprocess.run([sys.executable, str(root / "tools" / "print_pages.py"), str(out), "--compact", "--title", title, "--footer", title], cwd=root, capture_output=True, text=True)
    rel = out.relative_to(root).as_posix()[:-3]
    import shutil                                      # the pictures of each page are for looking at a layout once; they are not kept with the version
    shutil.rmtree(out.parent / (out.stem + "-pages"), ignore_errors=True)
    pdf = out.with_suffix(".pdf")
    made = pdf.exists() and pdf.stat().st_mtime >= started - 1      # the PDF of this build: the tool may end with a note about its pages and still have printed it
    said = [x for x in (r.stdout + r.stderr).strip().splitlines() if x.startswith(("PROBLEM", "NOTE"))]
    return f"The page to print: {rel}.html" + (f" and {rel}.pdf." + (" The check of its pages by their words says: " + "; ".join(x.split(None, 1)[1] for x in said[:3]) + "."
                                                                     if said else "") if made else
                                                ". No PDF was made: " + ((r.stdout + r.stderr).strip().splitlines() or ["tools/print_pages.py gave no reason"])[-1])


def _export(root):
    """Bring the kept conversation up to date first (tools/transcript.py, as every save does): the models the software recorded are read from it."""
    if (root / "tools" / "transcript.py").exists():
        subprocess.run([sys.executable, str(root / "tools" / "transcript.py"), "export", "--quiet"], cwd=root, capture_output=True, text=True)


def _remove_preview(root):
    import shutil
    for f in (root / PREVIEW, (root / PREVIEW).with_suffix(".html"), (root / PREVIEW).with_suffix(".pdf")):
        if f.exists():
            f.unlink()
    shutil.rmtree(root / "reports" / "ai-use-report-preview-pages", ignore_errors=True)


def build(root=None, version=None, printed=True, export=True):
    """Write the report, and its page to print. Refused before Gate 5 is signed as a release. Returns the lines to say."""
    root = Path(root or k.ROOT)
    if not k.released(root):
        return ["Not built: the report on how AI was used is made once Gate 5 is signed as a release (reports/release.md). Before that: "
                "`python tools/ai_use_report.py gaps` says what it would not be able to report, and `python tools/ai_use_report.py preview` "
                "makes a preview for the lead to read before signing."], 2
    out = root / REPORT
    out.parent.mkdir(parents=True, exist_ok=True)
    if export:
        _export(root)
    out.write_text(build_text(root, version), encoding="utf-8")
    _remove_preview(root)                              # the preview the lead read before signing is now the report
    said = [f"Wrote {REPORT.as_posix()}."]
    if printed:
        said.append(_print(root, out, f"How AI was used: {k.model_name(root)}"))
    for p in problems(root):
        said.append("PROBLEM  " + p)
    return said, (1 if any(s.startswith("PROBLEM") for s in said) else 0)


def preview(root=None, printed=True):
    """Before Gate 5: the report as it would be today, for the lead to read before signing. Not the report: it is taken away when the report is built."""
    root = Path(root or k.ROOT)
    if k.released(root):
        return ["Gate 5 is signed as a release: build the report itself (python tools/ai_use_report.py build)."], 2
    out = root / PREVIEW
    out.parent.mkdir(parents=True, exist_ok=True)
    _export(root)
    out.write_text(build_text(root, preview=True), encoding="utf-8")
    said = [f"Wrote {PREVIEW.as_posix()}: a preview, for the lead to read before signing Gate 5 (put its page among the Gate 5 form's documents)."]
    if printed:
        said.append(_print(root, out, f"How AI was used: {k.model_name(root)} (preview)"))
    return said, 0


def problems(root=None):
    return k.ai_report_problems(root)


def methods_fields(root=None):
    """The two fields the methods text takes from here ({{ai_models}}, {{ai_report}}), so that it and the report say the same from the same records."""
    root = Path(root or k.ROOT)
    _export(root)                                      # the kept conversation brought up to date, as the report's own build does
    return {"ai_models": models_sentence(gather(root)),
            "ai_report": ("The full report on how AI was used is `reports/ai-use-report.md`. It is built from the same records and follows two documents: the "
                          "ELEVATE-GenAI reporting guideline of the ISPOR working group on generative AI, and NICE's draft AI methods for evidence framework "
                          "with its AI declaration checklist. It says what was done and where the record is; it does not say that the work meets either document."
                          if k.released(root) else
                          "A full report on how AI was used (`reports/ai-use-report.md`) is built from the same records once Gate 5 is signed, following the "
                          "ELEVATE-GenAI reporting guideline and NICE's draft AI methods for evidence framework.")}


# ---------------------------------------------------------------- the Gate 5 form's entries on the use of AI
FORM = Path("reports") / "forms" / "gate5-release.json"
FORM_ROWS = {"aimodels": "AI models", "aiwhy": "Why AI was used", "aidata": "Data and the AI provider", "aichecks": "Checks by people"}


def none_said(entry):
    """Whether an entry of the question says there is none ("none", "None known: the files are the lead's own", "no")."""
    return bool(re.match(r"\s*(none|no|nil|not any|n/a)\b", entry or "", re.I))


def form_entries(root=None):
    """The four entries on the use of AI for the Gate 5 form, from the project's records: {key: the fields of the entry}.
    The models on record, for the lead to confirm; and for each of the lead's three statements a starting text that the
    lead edits or signs. A starting text says only what a record supports. Where the records cannot support a
    statement (patient-level data or sources with terms of use were used, or the question does not say), the text
    names what the records hold and the entry asks the lead for the rest, so that it cannot be signed without it."""
    F = gather(root)
    legacy = F["route"] in ("audit", "update") or F["legacy"]
    rep_, pdata, terms = F["val"]("Legacy model reproduced"), patient_data(F), F["dp"]("Sources with terms of use")
    quoted = lambda x: x.rstrip(".").replace('"', "'")      # noqa: E731
    E = {"aimodels": {"label": "AI models: is the list below right and complete?"}}
    proposal = "**The text in the box is a proposal.** Change it until it is yours, or sign it as it stands. "
    # why AI was used: the reason, the alternative, what people can do about its output, and the risk seen
    E["aiwhy"] = {"label": "Why AI was used", "type": "longtext", "recommended": (
        "We used an AI assistant because it writes and tests model code, in Python in particular, more efficiently than our team can. "
        + ("The alternative was for our team to rebuild the model's code by hand, which would have taken longer. Our methods team can review what the assistant "
           "produces and compare the results with the existing model's code and results. The main risk we saw is an error in code that no person wrote; comparing "
           "the rebuilt model with the existing one, the checks, and the review at each gate are how we manage it." if legacy else
           "The alternative was for our team to write the model's code by hand, which would have taken longer. Our methods team can review what the assistant "
           "produces. There is no existing model to compare the results with, so the main risk we saw is an error in code that no person wrote; the checks, the "
           "null tests and the review at each gate are how we manage it.")),
        "help": "**The question:** why did you use an AI assistant for this work rather than doing it by hand or another way, what did you expect to gain, and what risk did "
                "you see?\n\n" + proposal + "It is written for " + ("a model rebuilt from an existing one" if legacy else "a new model")
                + ". The report on how AI was used quotes what you sign, and says whether you signed the proposal or words of your own."}
    # what was given to the AI: no patient-level or confidential material is confirmed only where the question says so; the
    # sources the assistant read (published papers among them) are named apart; the agreement, where it is on record
    srcs = list(dict.fromkeys(p.get("source") for p in F["params"] if p.get("source") and p.get("status", "").lower() != "placeholder"))
    listed = "; ".join(srcs) if len(srcs) <= 8 and sum(len(x) for x in srcs) <= 500 else ""
    read = ((f"The assistant read the sources that the model's values are taken from ({n_of(len(srcs), 'source')}, named in the parameter table"
             + (f": {listed.rstrip('.')}" if listed else "") + ").") if srcs else
            "The assistant read the existing model's files." if legacy else "")
    if terms and not none_said(terms):
        read += f" Sources with terms of use (a licence notice or a login), as the question records them: {terms.rstrip('.')}."
    under = f" {F['agreement']}" if F["agreement"] else ""
    basis = ("- patient-level data used, as the question says: " + (pdata or "not said") + "\n- sources of the model's values: " + (f"{len(srcs)} in the parameter table" if srcs else "none named yet")
             + "\n- sources with terms of use, as the question says: " + (f"\"{quoted(terms)}\"" if terms else "not said")
             + "\n- the agreement under which the assistant software is used: " + ("as you gave it" if F["agreement"] else "not on record; you may add it (for example your institution's contract with the provider)"))
    q = "**The question:** what left your computer for the AI provider, and was any of it patient-level or confidential?\n\n"
    if pdata == "no":
        E["aidata"] = {"label": "Data and the AI provider", "type": "longtext",
                       "recommended": " ".join(x for x in ("I confirm that no patient-level or confidential material was used in this project, so none was given to the AI assistant.", read, under.strip()) if x),
                       "help": q + "**The text in the box is a proposal: change it if it is not right.** It is filled in from the project's records:\n\n" + basis + "\n\n"
                               "A published paper is licensed material: the text names the sources the assistant read and does not say that none was licensed. The tool cannot see "
                               "what you gave the assistant outside the project's records."}
    else:
        held = " ".join(x for x in (
            ("Patient-level data was used in this project" + (f": {F['dp']('If yes: what, approval reference').rstrip('.')}." if F["dp"]("If yes: what, approval reference") else
                                                             "; the question does not say what or under which approval.")
             + (f" What may be shown or published: {F['dp']('If yes: what may be shown or published').rstrip('.')}." if F["dp"]("If yes: what may be shown or published") else ""))
            if pdata == "yes" else "", read, under.strip()) if x)
        E["aidata"] = {"label": "Data and the AI provider", "type": "longtext" if held else "text",
                       "ask": {"question": ("Did the AI assistant read any of the patient-level data, and under what approval? Was anything else that is patient-level or confidential given to it?"
                                            if pdata == "yes" else "Was any patient-level or confidential material used in this project or given to the AI assistant? If so, what, and under what approval?")},
                       "help": q + ("**The text in the box is a proposal: change it if it is not right.** It is filled in from the project's records:\n\n" + basis + "\n\n" if held else
                                    "The question as written does not say whether patient-level data is used, and no source is named yet, so nothing is filled in. ")
                               + "Only you know what the assistant was given: your answer to the question below goes into the report"
                               + (" with the text" if held else "") + ", and the form cannot be signed without it."}
        if held:
            E["aidata"]["recommended"] = held
    # what people checked: what the records support, by the kind of project; who reviewed the results is taken from Gate 4
    review = " An independent review of the model is recorded at Gate 4." if F["review"] == "done" else ""
    by_people, face = F["val"]("Review of the results by people"), F["val_step"]("1 Face validity")
    face_done = bool(face) and not re.match(r"what was done: (not done|none|no\b|not applicable)", face, re.I)
    people = (f" At Gate 4 I recorded who reviewed the results: {by_people.rstrip('.')}." if by_people else
              " The model's results were reviewed by the clinical team for face validity (validation report, step 1)." if face_done and not legacy else "")
    hint = ("" if by_people else
            " Gate 4 has no entry on who reviewed the results" + (", and the validation report records no review for face validity" if not face_done and not legacy else "")
            + ": if someone did, add it (for example \"" + ("the comparisons were reviewed by our statisticians" if legacy else "the model's results were reviewed by the clinical team for face validity") + "\").")
    E["aichecks"] = {"label": "Checks by people", "type": "longtext", "recommended": (
        ("The assistant rebuilt the model's code from the existing model. Nobody checked the new code line by line. However, the rebuilt model was compared with the known "
         "results of the existing model" + (f"; at Gate 4 I signed: \"{quoted(rep_)}\"." if rep_ else ".") if legacy else
         "The model's code is new: the assistant wrote all of it. Nobody checked the code line by line. There is no earlier model to compare its results with; the model "
         "was tested by the checks and null tests that the assistant wrote, and I signed each stage at its gate.") + people + review),
        "help": "**The question:** beyond what you signed at the gates, did you or anyone else read the model's code, or run its checks or analyses yourselves? Who, and "
                "what did they look at?\n\n**The text in the box is a proposal. Only you know who looked at what: add them, or change the text.** \"Nobody\" is an honest answer. "
                "The proposal is written for " + ("a model rebuilt from an existing one" if legacy else "a new model")
                + (", with what you signed at Gate 4." if (legacy and rep_) or by_people else ".") + hint}
    for key, e in E.items():
        e.update(key=key, row=FORM_ROWS[key])
    E["aimodels"].update(type="choice", options=["Yes: as recorded", "Add or correct one (say which in a comment)"], recommended="Yes: as recorded",
                         help="**As recorded:**\n\n" + "\n".join(models_list(F)) + "\n\n"
                              "Where one says \"not told\", or a model you used is missing (a chat window, for example), only you can see in the software which "
                              "model it was: say so here. The report on how AI was used names the models.")
    return E


def fill_form(root=None):
    """Write the four entries into the project's Gate 5 form. An entry the lead has already answered (in a draft or a
    signed record) is left as it is: its starting text must stay the one the lead saw. Returns the lines to say."""
    root = Path(root or k.ROOT)
    f = root / FORM
    if not f.exists():
        return [f"Not written: {FORM.as_posix()} is not there yet. Write the Gate 5 form from its starter first (templates/forms/gate5-release.json; playbooks/7-report.md, \"Gate 5\")."], 2
    _export(root)
    spec = json.loads(f.read_text(encoding="utf-8"))
    try:
        rec = json.loads(read_text(f.with_name("gate5-release.answers.json")) or "{}")
    except ValueError:
        rec = {}
    answered = {key for src in (rec.get("answers") or {}, (rec.get("signed") or {}).get("answers") or {}) for key, a in src.items()
                if str((a or {}).get("value") or "").strip() or str((a or {}).get("reply") or "").strip()}
    items, said = spec.setdefault("items", []), []
    for key, e in form_entries(root).items():
        at = next((n for n, i in enumerate(items) if i.get("key") == key), None)
        if at is not None and key in answered:
            said.append(f"  {FORM_ROWS[key]}: left as it is (the lead has answered it)")
            continue
        if at is None:                                   # a form written before these entries: put in above Funding, or before the last entry
            at = next((n for n, i in enumerate(items) if i.get("key") == "funding"), max(len(items) - 1, 0))
            items.insert(at, e)
        else:
            items[at] = e
        said.append(f"  {FORM_ROWS[key]}: " + ("the lead is asked, with nothing filled in" if "recommended" not in e else
                                               "a starting text from the records" + (", and a question the lead must answer" if e.get("ask") else "") if key != "aimodels" else "the models on record"))
    f.write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    rows = set(re.findall(r"^\|\s*([^|]+?)\s*\|", read_text(root / "reports" / "release.md"), re.M))
    lacking = [r for r in FORM_ROWS.values() if r not in rows]
    return ([f"Wrote the entries on the use of AI into {FORM.as_posix()}:"] + said
            + ([f"NOTE  reports/release.md has no row for: {', '.join(lacking)}. Add them to its table above Funding before the form is opened (playbooks/upgrade.md)."] if lacking else [])
            + ["Read each starting text against the project before the lead sees it: it is built from the records and says nothing they do not hold, but only the lead can say it is true."]), 0


def dashboard_text(root=None):
    """For the dashboard's view "How AI was used" (the starter dashboard/build.py): three short texts in Markdown, and the
    fingerprint of the release they were built from. They hold nothing that changes with each check run or log entry, so the
    page does not go out of date between a build and the save that follows it."""
    F = gather(root)
    T = tally(F)
    root = F["root"]
    review, dash, people = F["val"]("Independent review"), F["release"]("Dashboard review"), F["release"]("Checks by people")
    bar = lambda x: " ".join(str(x).replace("|", "/").split())      # noqa: E731
    sign = F["signatures"]
    rows = [
        ("Each stage, at its gate", f"{lead(F)} ({gates_said(F)} signed" + (f"; {sign} signatures in all" if sign > len(F["gates"]) else "") + ")",
         "A person, not the AI. The same person directed the work, so this is not an outside review; and a signature approves a stage without saying how much of it was read"),
        ("The model's code, by tests", "Check scripts run by the computer", "No: the assistant wrote the checks"),
        ("The model, by an independent review", model_review_said(F, review) if review or F["review"] == "file" else
         "Not reported: the validation report has no signed entry on an independent review", "A review that is planned is not a check that was made"),
        ("The model's results, by people", f"The lead's entry at Gate 4: \"{F['val']('Review of the results by people')}\"" if F["val"]("Review of the results by people") else
         "Not reported: Gate 4 has no entry on who reviewed the results", "The lead's own statement of who looked at the results, and for what"),
        ("This page", (REVIEW_SAID[F["dash_review"]][0].upper() + REVIEW_SAID[F["dash_review"]][1:] + f". The lead's entry at Gate 5: \"{dash}\"") if dash else
         "Not yet reported: said by the lead at Gate 5", "A look by the lead is not an independent review"),
        ("Anything people checked themselves beyond the gates", f"{said_how(F, 'Checks by people')}: \"{people}\"" if people else "Not yet reported: said by the lead at Gate 5",
         "The lead's own statement, not a record of what was done"),
    ]
    why, sent = F["release"]("Why AI was used"), F["release"]("Data and the AI provider")
    made = k.released(root) and (root / REPORT).exists()
    return {"short": "\n".join(in_short(F, T, page=True)),
            "checked": "\n".join(["| What was checked | By whom | Independent of the AI that did the work? |", "|---|---|---|"] + ["| " + " | ".join(bar(c) for c in r) + " |" for r in rows]),
            "report": "\n\n".join(x for x in (
                f"**Why AI was used.** {said_how(F, 'Why AI was used')}: \"{why}\"" if why else "",
                f"**What was given to the AI.** {said_how(F, 'Data and the AI provider')}: \"{sent}\"" if sent else "",
                ("The full report on how AI was used is in the project, as `reports/ai-use-report.md` with a page to print and a PDF beside it. " if made else
                 "The full report on how AI was used is built once Gate 5 is signed; until then this view shows the records as they stood when the page was built. ")
                + "It goes through ELEVATE-GenAI, the reporting guideline of the ISPOR working group on generative AI, and NICE's draft AI methods for evidence framework "
                  "(ECD20, 9 November 2026), row by row, and says what it cannot show. It does not say that the work meets either document.") if x),
            "release": release_sha(root) if k.released(root) else ""}


def gaps(root=None):
    """Before Gate 5: the rows that would not read "clearly reported" today, each with the record that would change it."""
    F = gather(root)
    T = tally(F)
    E = elevate_rows(F, T)
    said = []
    for dom, q, did, where, rating in E:
        if rating in (NR, AM):
            said.append(f"{rating.upper():14} {dom}: {q}\n               would be read from: {where}")
    main, _ = recorded_models(F)
    hints = []
    if not main:
        hints.append("no model is on record from the assistant software: save a version, so that the conversation is exported (python tools/transcript.py status)")
    if any(not told(s.get("model")) for s in F["sessions"]):
        hints.append("a session says \"not told\" for its model: ask the lead which model the software shows, and put it in the Gate 5 form's entry \"AI models\"")
    if not any(s.get("developer") for s in F["sessions"]):
        hints.append("no session names the model's developer: give --developer at the next start of a session")
    for row in ("AI models", "Why AI was used", "Data and the AI provider", "Checks by people"):
        if not F["release"](row):
            hints.append(f"the release has nothing under \"{row}\": the Gate 5 form asks the lead (python tools/ai_use_report.py form puts the entry in)")
    return said + ["", "What would change a row:"] + [f"  - {h}" for h in hints] if said or hints else ["Every row would be clearly reported or not applicable."]


# ---------------------------------------------------------------- self-test
def _toy(root, release=True, practice=False, lead_rows=True, models=True, route="new", review="Reviewed by model-z on 2026-01-03: 2 findings, both fixed"):
    """A made-up project with the records the report reads."""
    root = Path(root)
    for d in ("log/transcripts", "reports/forms", "reports/methods", "runs", "inputs", "checks", "tools"):
        (root / d).mkdir(parents=True, exist_ok=True)
    (root / "STATUS.md").write_text("# Status\n- **Model** (the name used in text): Toy model\n")
    (root / "decision-problem.md").write_text(
        "# Decision problem\n\n| Item | Entry |\n|---|---|\n| Name of the model in text that readers see | Toy model |\n| Route | " + route + " |\n"
        f"| Kind of project | {'a practice project' if practice else 'a real analysis'} |\n| Subgroups | by age group |\n| Reviewers and content experts | Dr A (oncology) |\n"
        "| Engagement and equity | none planned / who will be asked (patients, the public, clinicians, payers), about what and when; whether results are shown by group, and which groups |\n\n"
        "## Data\n\n| Item | Entry |\n|---|---|\n| Patient-level data used? | no |\n| Sources with terms of use (licence notices, logins) and what the lead allowed | none |\n")
    (root / "sign-off.md").write_text("# Sign-off\n\n| Gate | What was approved | Version | Placeholders remaining | Approved by | Date |\n|---|---|---|---|---|---|\n"
                                      + "".join(f"| {g} {n} | x | v{g} | none | Dr Lead | 2026-01-0{g} |\n" for g, n in enumerate(("Question", "Structure", "Evidence", "Validation", "Release"), 1)
                                                if route != "audit" or g >= 4))
    es, prev = [], k.FIRST
    def ev(kind, time, session, **f):      # noqa: E306
        nonlocal prev
        e = dict({"n": len(es) + 1, "time": time, "session": session, "kind": kind, "text": f.pop("text", "")}, **f)
        e["prev"] = prev
        es.append(e)
        prev = hashlib.sha256(json.dumps(e, ensure_ascii=False).encode()).hexdigest()
    ev("session", "2026-01-01T09:00:00+00:00", 1, assistant="Assistant software", model="model-x 1.0", developer="Developer X", draft="9.9")
    ev("prompt", "2026-01-01T09:01:00+00:00", 1, text="Build a toy model.")
    ev("decision", "2026-01-01T09:05:00+00:00", 1, text="A cohort model.", by="lead")
    ev("did", "2026-01-02T10:00:00+00:00", 1, text="Wrote the engine.", run="python engine/model.py", result="ran")
    ev("session", "2026-01-03T09:00:00+00:00", 2, assistant="Assistant software", model="not told" if not models else "model-y 2.0")
    ev("did", "2026-01-03T10:00:00+00:00", 2, text="Read the structure for gaps.", checked="by reading, not run")
    ev("helper", "2026-01-03T11:00:00+00:00", 2, text="Review the engine.", result="two findings", checked="one run again, one by reading, not run", model="model-z")
    ev("check", "2026-01-04T09:00:00+00:00", 2, level="full", passed=False, n_checks=3, n_passed=2)
    ev("check", "2026-01-04T10:00:00+00:00", 2, level="full", passed=True, n_checks=3, n_passed=3)
    ev("save", "2026-01-04T10:05:00+00:00", 2, version="v1")
    ev("decision", "2026-01-05T08:00:00+00:00", 2, text="Used a half-cycle correction.", by="assistant")
    (root / "log" / "activity.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in es))
    if models:
        (root / "log/transcripts/models.csv").write_text("file,software,model,helper,time\n" + "".join(      # one row for each message, as tools/transcript.py writes them
            f"a.jsonl,Assistant software 3.1,{m},{h},{t}\n" for m, h, t in (
                ("model-x 1.0", "no", "2026-01-01T09:02:00Z"), ("model-x 1.0", "no", "2026-01-01T09:04:00Z"), ("model-q", "no", "2026-01-01T20:00:00Z"),      # model-q: other work, hours from any entry
                ("model-x 1.0", "no", "2026-01-02T10:01:00Z"), ("model-y 2.0", "no", "2026-01-03T09:10:00Z"), ("model-y 2.0", "no", "2026-01-03T10:05:00Z"),
                ("model-z", "yes", "2026-01-03T11:05:00Z"), ("model-z", "yes", "2026-01-03T11:10:00Z"), ("model-y 2.0", "no", "2026-01-04T09:30:00Z"),
                ("model-y 2.0", "no", "2026-01-05T08:10:00Z"))))
        (root / "log/transcripts/manifest.csv").write_text("file,software,session,first,last,entries,lead_messages,commands,bytes,sha256,found_by,masked,kept,exported,version,note\n"
                                                           "a.jsonl,x,s,2026-01-01,2026-01-05,100,6,40,1000,abc,mark,0,with,2026-01-05,v1,\n")
    (root / "reports/validation-report.md").write_text("# Validation report\n\n| Step | What was done | Result | Result file | Not checked, and why |\n|---|---|---|---|---|\n"
                                                       "| 6 External validation | none | none | none | no outside data |\n\n## Gate 4 decisions\n\n| Item | Decision |\n|---|---|\n"
                                                       "| Independent review | " + review + " |\n| Steps not done, and the lead's view | External validation: accepted |\n\n"
                                                       "## Signature\n\nApproved by: Dr Lead  Date: 2026-01-04\n")
    for g, at in ((1, "2026-01-01T12:00:00+00:00"), (2, "2026-01-02T12:00:00+00:00"), (3, "2026-01-03T12:00:00+00:00"), (4, "2026-01-04T12:00:00+00:00")):      # gates with the moment of their signature; Gate 5 has its day only
        (root / f"reports/forms/gate{g}.json").write_text(json.dumps({"id": f"gate{g}", "gate": g, "items": []}))
        (root / f"reports/forms/gate{g}.answers.json").write_text(json.dumps({"signed": dict({"by": "Dr Lead", "at": at}, **({"unread_comments_at_signing": ["a", "b"]} if g == 3 else {}))}))
    (root / "reports/null-tests.csv").write_text("id,null,kind,applies,result,note\nN1,No effect,same engine,yes,passes,\nN2,Same people,identity,no,,a cohort model\n")
    (root / "reports/findings-register.csv").write_text("n,finding,kind,status\n1,a wrong sign,code,resolved\n")
    (root / "runs/run-log.csv").write_text("run,date,version,analysis,seconds,seed,status,computer\nbase,2026-01-04,v1,base case,12.5,1,,A laptop\nold,2026-01-03,v0,base case,9,1,superseded,A laptop\n")
    (root / "inputs/parameters.csv").write_text("name,value,source,status\np_die,0.1,Smith 2020,sourced\ncost,100,,placeholder\n")
    (root / "checks/last-check.json").write_text(json.dumps({"when": "2026-01-04T10:00:00", "level": "full", "passed": True, "results": [{"check": "c", "passed": True}] * 3}))
    (root / "versions.csv").write_text("version,saved,note,checks\nv1,2026-01-04T10:05,first,3 of 3\n")
    (root / "requirements.txt").write_text("numpy\n")
    rows = [("Analyses", "Base case"), ("Products", "Methods"), ("Not done", "Probabilistic analysis: no distributions yet"), ("Dashboard review", "Not reviewed: no dashboard"),
            ("AI models", "model-x 1.0 and model-y 2.0, as listed" if lead_rows else ""), ("Why AI was used", "To rebuild the model faster; the risk is code nobody has read" if lead_rows else ""),
            ("Data and the AI provider", "Only published numbers; under the institution's agreement with the provider" if lead_rows else ""),
            ("Checks by people", "I read the transition code myself; nobody else did" if lead_rows else ""),
            ("Funding", "None"), ("Conflicts of interest", "None"),
            ("Release", ("Yes: release as v2 as a practice model, not for use" if practice else "Yes: release as v2") if release else "No: not yet")]
    (root / "reports/release.md").write_text("# Release\n\n## Gate 5 decisions\n\n| Item | Decision |\n|---|---|\n" + "".join(f"| {a} | {b} |\n" for a, b in rows)
                                             + "\n## Signature\n\nApproved by: Dr Lead  Date: 2026-01-05\n")


def self_test():
    import shutil
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="sheena-ai-use-test-"))
    tests = []
    ok = lambda what, passed: tests.append((what, bool(passed)))      # noqa: E731
    try:
        a = tmp / "A"
        _toy(a)
        said, code = build(a, printed=False)
        text = read_text(a / REPORT)
        ok("a released project gets its report, and the report passes its own check", code == 0 and not problems(a) and text.startswith("# How AI was used: Toy model"))
        ok("it names both documents with their dates, and says it does not show that the work meets either",
           "doi:10.1016/j.jval.2025.06.018" in text and "ECD20, published 9 November 2026" in text and "does not say that the work meets either document" in text
           and not re.search(r"\b(complies|compliant|in compliance|conforms) with (the )?(NICE|ELEVATE|ISPOR)", text, re.I))
        ok("the ELEVATE-GenAI table has its 22 questions in 10 domains, the NICE section its 10 principles and the 20 items of the AID checklist",
           len(re.findall(r"^\| (?:\*\*[^*]+\*\* )?(?:10|[1-9])[abc]\. ", text, re.M)) == 22 and len(re.findall(r"^\| \*\*(?:10|[1-9])\. [^*]+\.\*\* ", text, re.M)) == 10
           and len(re.findall(r"^\| (?:[1-9]|1\d|20) \| ", text, re.M)) == 20
           and all(f"| **{p}.** " in text for p in ("Data compliance", "Responsible use", "Accountability", "Human oversight", "Validation", "Fairness and equity",
                                                    "Reproducibility", "AI lifecycle management", "Explainability", "Transparency")))
        ok("the models come from the software's own record, the helper agent's apart, and each step names the models at work in it",
           "model-x 1.0 (3 messages" in text and "in sessions it marks as helper agents it names model-z (2 messages)" in text
           and "names model-x 1.0; model-y 2.0, in Assistant software 3.1; in sessions it marks as helper agents it names model-z; at the start" in text
           and "| From the start to the signature of Gate 1 (the question), signed by Dr Lead on 1 January 2026 | model-x 1.0 (2 messages); no helper agent on record |" in text
           and re.search(r"\| From there to the signature of Gate 3 \(the evidence\)[^|]*\| model-y 2\.0 \(2 messages\); in sessions marked as helper agents: model-z \(2 messages\) \|", text)
           and re.search(r"\| From there to the signature of Gate 4 \(the validation\)[^|]*\| model-y 2\.0 \(1 message\); no helper agent on record \|", text))
        ok("a message of a kept conversation that is hours from any entry of the project's log is not counted for the project, and the report says how many were left out",
           "model-q" not in text and "1 further message of the kept conversations is left out by that rule" in text)
        ok("the lead's own words at Gate 5 are quoted, never rewritten",
           text.count("\"To rebuild the model faster; the risk is code nobody has read\"") == 1 and "\"Only published numbers; under the institution's agreement with the provider\"" in text
           and "\"I read the transition code myself; nobody else did\"" in text)
        ok("what was run is told from what was only read, and what was not done is listed",
           "1 gives a command or a result copied from its output; 1 says \"by reading\"" in text and "1 marked \"by reading, not run\"" in text
           and "Probabilistic analysis: no distributions yet" in text and "N2 Same people (a cohort model)" in text and "1 with a failing check of any kind" in text and "N1: passes" in text)
        ok("an unfilled row of the signed question is not read as an answer", "engagement and equity: nothing entered" in text and "who will be asked" not in text)
        ok("the report says plainly that the AI did more than support, and that NICE's draft does not yet cover AI agents",
           "It is not \"support only\"" in text and "\"model-x 1.0 and model-y 2.0, as listed\"" in text.split("### What people did")[0] and "## In short" in text.split("## 1. Declaration")[0] and "goes beyond the use NICE's interim position describes" in text and "outside what the draft covers" in text)
        ok("a rating that depends on a record the project has is given; one that depends on a test nobody made says so",
           re.search(r"Are robustness tests[^|]*\| Not reported \|", text) and re.search(r"Are thresholds for manual review[^|]*\| Ambiguous \|", text)
           and re.search(r"Are methods for verifying the factual accuracy[^|]*\| Clearly reported \|", text)
           and re.search(r"Are fairness metrics[^|]*\| Not applicable \| Not applicable, because the AI did not sort", text))
        ok("no total score is shown", not re.search(r"\b\d+\s*/\s*30\b|total score:", text, re.I))
        # the full check's rules
        (a / REPORT).unlink()
        ok("a signed release with no report fails", any("has no report" in p for p in problems(a)))
        build(a, printed=False)
        rel = a / "reports/release.md"
        rel.write_text(rel.read_text().replace("| Funding | None |", "| Funding | A foundation |"))
        ok("a report built before the release as it now stands fails", any("built before" in p for p in problems(a)))
        build(a, printed=False)
        ok("and built again, it passes", not problems(a))
        t = read_text(a / REPORT)
        (a / REPORT).write_text(re.sub(r"(\| Check runs \|)[^|]*\|", r"\1  |", t, count=1))
        ok("a row with an empty cell fails", any("empty" in p for p in problems(a)))
        (a / REPORT).write_text(t.replace("## 4. What this report cannot show", "This work complies with NICE's framework.\n\n## 4. What this report cannot show"))
        ok("a report that claims the work meets a document fails", any("claims" in p for p in problems(a)))
        (a / REPORT).write_text("\n".join(line for line in t.splitlines() if "Are robustness tests" not in line) + "\n")
        ok("a report with a question taken out fails", any("22" in p for p in problems(a)))
        (a / REPORT).write_text(t)
        (a / "reports/methods/methods.md").write_text("# Methods\n\n### Use of an AI assistant\n\n**AI models on record.** Another model altogether.\n\nSee `reports/ai-use-report.md`.\n")
        ok("a methods text that names other models than the report fails", any("methods text" in p for p in problems(a)))
        (a / "reports/methods/methods.md").write_text("# Methods\n\n" + models_sentence(gather(a)) + "\n\nThe full report is `reports/ai-use-report.md`.\n")
        ok("a methods text with the same sentence and a pointer to the report passes", not problems(a))
        # the cases
        b = tmp / "B"
        _toy(b, release=False)
        said, code = build(b, printed=False)
        ok("before Gate 5 is signed as a release no report is made, and none is asked for", code == 2 and not (b / REPORT).exists() and not problems(b))
        ok("before Gate 5, the gaps are listed with the record that would close each", any("Are robustness tests" in s for s in gaps(b)))
        said, code = preview(b, printed=False)
        ok("before Gate 5 a preview can be made for the lead to read: it says it is a preview, and is not taken for the report",
           code == 0 and "A preview, made before Gate 5 is signed" in read_text(b / PREVIEW) and not (b / REPORT).exists() and not problems(b))
        rel = b / "reports/release.md"
        rel.write_text(rel.read_text().replace("| Release | No: not yet |", "| Release | Yes: release as v2 |"))
        build(b, printed=False)
        ok("once Gate 5 is signed and the report is built, the preview is taken away", (b / REPORT).exists() and not (b / PREVIEW).exists() and preview(b, printed=False)[1] == 2)
        c = tmp / "C"
        _toy(c, practice=True)
        build(c, printed=False)
        ok("a practice project's report says so at its head", k.PRACTICE in read_text(c / REPORT).split("##")[0] and not problems(c))
        (c / REPORT).write_text(read_text(c / REPORT).replace(k.PRACTICE, "A model"))
        ok("and fails without it", any("practice" in p for p in problems(c)))
        d = tmp / "D"
        _toy(d, lead_rows=False, models=False)
        build(d, printed=False)
        td = read_text(d / REPORT)
        ok("a project released before the lead was asked gets its report: what was never recorded reads \"Not reported\", with why, and no cell is empty",
           not problems(d) and "Not reported: the lead was not asked at Gate 5 why AI was used, or did not answer." in td
           and "Not reported: no message of a kept conversation falls in this stretch" in td and "model \"not told\"" in td and "Not every session names its model" in td)
        ok("a model that was not told is not rated as reported", re.search(r"Is the model's name, version[^|]*\| Ambiguous \|", td) and "| 15 |" in td
           and re.search(r"\| 15 \|[^|]*\| In part \|[^\n]*not named for every session", td))
        f = tmp / "F"
        _toy(f, review="A colleague will read it (say who and by when in a comment): Anna, in January")
        build(f, printed=False)
        tf = read_text(f / REPORT)
        ok("a review that the signed words say is still to come is not reported as a review: the summary says none had been made, and the question on expert evaluation is \"Not reported\"",
           "independent review of the model: none had been made when the lead signed; one is planned" in tf
           and re.search(r"Is there expert evaluation[^|]*\| Not reported \|", tf) and "\"A colleague will read it (say who and by when in a comment): Anna, in January\"" in tf
           and re.search(r"Is there expert evaluation[^|]*\| Ambiguous \|", text))
        g = tmp / "G"
        _toy(g, route="audit")
        build(g, printed=False)
        tg = read_text(g / REPORT)
        ok("an audit signs Gates 4 and 5 only, and its report says so and calls the question written, not signed",
           not problems(g) and "2 of the 2 gates an audit signs" in tg and "(`decision-problem.md`, not signed)" in tg and "From the start to the signature of Gate 4 (the validation)" in tg)
        ok("a step of the validation report is read whole when a cell holds a bar of its own",
           val_step("| 4 Reproduction of the legacy model | compared, threshold |z| 3 | all agree (largest |z| 2.9) | f.csv | none |", "4 Reproduction")
           == "what was done: compared, threshold |z| 3; result: all agree (largest |z| 2.9); not checked, and why: none"
           and val_step("| 6 External validation | Not done | no data | | not possible |", "6 External") == "what was done: Not done; result: no data; not checked, and why: not possible")
        ok("comments of the lead's that the assistant had not read at a signature are counted", "At the last signature of 1 gate, the lead signed with comments of their own that the assistant had not yet read (2 in all" in text)
        # the Gate 5 form's entries, and how the report says each statement came about
        h = tmp / "H"
        _toy(h, release=False, lead_rows=False)
        ok("the form's entries are not written before the form is", fill_form(h)[1] == 2)
        starter = {"id": "gate5-release", "gate": 5, "target": "reports/release.md", "items": [{"key": "analyses", "row": "Analyses", "type": "text", "recommended": "Base case"},
                   {"key": "funding", "row": "Funding", "type": "text", "ask": {"question": "Who funded this?"}}, {"key": "release", "row": "Release", "type": "text", "recommended": "Yes"}]}
        (h / FORM).write_text(json.dumps(starter))
        said, code = fill_form(h)
        got = {i["key"]: i for i in json.loads((h / FORM).read_text())["items"]}
        ok("a project with no patient-level data and no source with terms of use gets the confirmation as a starting text, with no question to answer; the entries go in above Funding, in order",
           code == 0 and [i for i in got] == ["analyses", "aimodels", "aiwhy", "aidata", "aichecks", "funding", "release"]
           and got["aidata"]["recommended"].startswith("I confirm that no patient-level or confidential material was used") and "ask" not in got["aidata"]
           and "licensed" not in got["aidata"]["recommended"] and "(1 source, named in the parameter table: Smith 2020)" in got["aidata"]["recommended"]
           and "- model-x 1.0: recorded by the assistant software (3 messages" in got["aimodels"]["help"] and len(got["aimodels"]["label"]) < 60 and got["aimodels"]["recommended"] == "Yes: as recorded"
           and all("**The text in the box is a proposal" in got[x]["help"] and got[x]["help"].startswith("**The question:**") for x in ("aiwhy", "aidata", "aichecks")))
        ok("a new model's starting texts say the code is new and that there is no earlier model to compare with",
           "The model's code is new: the assistant wrote all of it. Nobody checked the code line by line." in got["aichecks"]["recommended"]
           and "There is no existing model to compare the results with" in got["aiwhy"]["recommended"] and "more efficiently than our team" in got["aiwhy"]["recommended"])
        dp = h / "decision-problem.md"
        dp.write_text(dp.read_text().replace("| Patient-level data used? | no |", "| Patient-level data used? | yes |\n| If yes: what, approval reference, where it is kept, which tools may read it | a registry extract, approval 123 |")
                      .replace("| Sources with terms of use (licence notices, logins) and what the lead allowed | none |", "| Sources with terms of use (licence notices, logins) and what the lead allowed | a price list behind a login |"))
        fill_form(h)
        got = {i["key"]: i for i in json.loads((h / FORM).read_text())["items"]}
        ok("where patient-level data or a source with terms of use was used, the text names what was used and the lead must say what the AI was given: nothing is confirmed for them",
           "Patient-level data was used in this project: a registry extract, approval 123." in got["aidata"]["recommended"] and "a price list behind a login" in got["aidata"]["recommended"]
           and "confirm" not in got["aidata"]["recommended"] and "Did the AI assistant read any of the patient-level data" in got["aidata"]["ask"]["question"])
        dp.write_text(re.sub(r"^\| (Patient-level data used\?|If yes: what|Sources with terms of use)[^\n]*\n", "", dp.read_text(), flags=re.M))
        fill_form(h)
        got = {i["key"]: i for i in json.loads((h / FORM).read_text())["items"]}
        ok("where the question does not say whether patient-level data is used, nothing is confirmed: the text names the sources and the lead is asked",
           "confirm" not in got["aidata"]["recommended"] and "Smith 2020" in got["aidata"]["recommended"] and got["aidata"]["ask"]["question"].startswith("Was any patient-level or confidential material"))
        (h / "inputs/parameters.csv").write_text("name,value,source,status\ncost,100,,placeholder\n")
        fill_form(h)
        got = {i["key"]: i for i in json.loads((h / FORM).read_text())["items"]}
        ok("and with no source named either, nothing is filled in", "recommended" not in got["aidata"] and "ask" in got["aidata"])
        vr = h / "reports/validation-report.md"
        vr.write_text(vr.read_text().replace("| 6 External validation |", "| 1 Face validity | The results were shown to two clinicians | plausible | | |\n| 6 External validation |"))
        fill_form(h)
        got = {i["key"]: i for i in json.loads((h / FORM).read_text())["items"]}
        ok("a new model's text on checks says the results were reviewed for face validity where the validation report records it",
           "The model's results were reviewed by the clinical team for face validity (validation report, step 1)." in got["aichecks"]["recommended"])
        vr.write_text(vr.read_text().replace("| Independent review |", "| Review of the results by people | The clinical team reviewed the model's results for face validity; Nobody read the code |\n| Independent review |"))
        (h / "reports/forms/setup.answers.json").write_text(json.dumps({"done": True, "answers": {"ai_agreement": {"value": "My institution's agreement with the provider of the assistant software (say which in a comment)", "comment": "the hospital's enterprise agreement"}}}))
        fill_form(h)
        got = {i["key"]: i for i in json.loads((h / FORM).read_text())["items"]}
        ok("what the lead recorded at Gate 4 on who reviewed the results takes its place; the agreement given at set-up is carried into the text on data",
           "At Gate 4 I recorded who reviewed the results: The clinical team reviewed the model's results for face validity; Nobody read the code." in got["aichecks"]["recommended"]
           and "for face validity (validation report" not in got["aichecks"]["recommended"]
           and gather(h)["agreement"] == "The assistant software is used under my institution's agreement with its provider: the hospital's enterprise agreement.")
        (h / "log/activity.jsonl").open("a").write(json.dumps({"n": 99, "time": "2026-01-06T09:00:00+00:00", "session": 2, "kind": "decision", "by": "lead", "ref": AGREEMENT_REF,
                                                              "text": "The assistant software is used under: a newer agreement."}) + "\n")
        ok("the lead's later statement of the agreement, recorded in the log, replaces the one given at set-up", gather(h)["agreement"] == "The assistant software is used under: a newer agreement.")
        (h / "reports/forms/gate5-release.answers.json").write_text(json.dumps({"answers": {"aiwhy": {"value": "My own reason."}}}))
        said, code = fill_form(h)
        ok("an entry the lead has already answered is left as it is", any("Why AI was used: left as it is" in x for x in said))
        j = tmp / "J"
        _toy(j, route="update")
        (j / FORM).write_text(json.dumps(starter))
        fill_form(j)
        spec = json.loads((j / FORM).read_text())
        got = {i["key"]: i for i in spec["items"]}
        ok("a rebuilt model's starting texts say the code was rebuilt, that nobody checked it line by line, and that it was compared with the existing model's known results",
           "The assistant rebuilt the model's code from the existing model. Nobody checked the new code line by line. However, the rebuilt model was compared with the known results" in got["aichecks"]["recommended"]
           and "compare the results with the existing model's code and results" in got["aiwhy"]["recommended"])
        signed = {"aiwhy": {"value": got["aiwhy"]["recommended"]}, "aidata": {"value": "Only published numbers, under our contract."},
                  "aichecks": {"value": got["aichecks"]["recommended"], "reply": "Our statisticians reviewed the comparisons."}}
        (j / "reports/forms/gate5-release.answers.json").write_text(json.dumps({"signed": {"by": "Dr Lead", "at": "2026-01-05T09:00:00+00:00", "answers": signed}}))
        rel = j / "reports/release.md"
        t = rel.read_text()
        for row, a in (("Why AI was used", signed["aiwhy"]["value"]), ("Data and the AI provider", signed["aidata"]["value"]),
                       ("Checks by people", signed["aichecks"]["value"] + " — " + signed["aichecks"]["reply"])):
            t = re.sub(r"^\| " + row + r" \|[^\n]*$", f"| {row} | {a} |", t, flags=re.M)
        rel.write_text(t)
        build(j, printed=False)
        tj = read_text(j / REPORT)
        ok("the report says how each statement came about: signed as the tool proposed it, the lead's own words, or proposed with the lead's own addition",
           "As the lead signed it at Gate 5 (the wording was proposed by SHEENA's tool from the project's records, and the lead signed it without change): \"We used an AI assistant" in tj
           and "In the lead's words at Gate 5: \"Only published numbers, under our contract.\"" in tj
           and "what follows the dash is the lead's own): \"The assistant rebuilt the model's code" in tj and not problems(j))
        d_ = dashboard_text(j)
        ok("the dashboard's view gets its three texts and the fingerprint of the release, with nothing that changes at each check run",
           d_["short"].count("\n- ") == 4 and "check runs" not in d_["short"] + d_["checked"] and "| What was checked |" in d_["checked"]
           and "does not say that the work meets either document" in d_["report"] and d_["release"] == release_sha(j) and "Section" not in d_["short"])
        e = tmp / "E"
        _toy(e)
        (e / "log/activity.jsonl").write_text("")
        (e / "log/transcripts/models.csv").unlink()
        build(e, printed=False)
        ok("with no log and no kept conversation the model is \"Not reported\", and the report still has no empty cell",
           re.search(r"Is the model's name, version[^|]*\| Not reported \|", read_text(e / REPORT)) and not problems(e))
        g = tmp / "G"
        _toy(g)
        vr = g / "reports/validation-report.md"
        vr.write_text(re.sub(r"^\| Independent review \|.*\n", "", vr.read_text(), flags=re.M))
        (g / "reports/review").mkdir(parents=True, exist_ok=True)
        (g / "reports/review/engine-review.md").write_text("# Review of the engine\n")
        before = dashboard_text(g)["checked"]
        (g / "reports/review/engine-review.md").unlink()
        after = dashboard_text(g)["checked"]
        ok("a Gate 4 signed before the form asked about a review, with a review on record, says so and names the record; without the record it says nothing is reported",
           "holds a record of a review: reports/review/engine-review.md" in before and "Not reported: the validation report has no signed entry" in after)
        (g / "reports/review/roi-refit-review-gpt.md").write_text("# Review of the refit\n")
        (g / "reports/review/dashboard-review-v3.md").write_text("# Review of the dashboard\n")
        named = dashboard_text(g)["checked"]
        ok("a review kept under another name counts (Global Childhood Cancer's had other names); a dashboard's review is not taken for the model's",
           "roi-refit-review-gpt.md" in named and "dashboard-review-v3.md" not in named)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, passed in tests:
        print(("ok       " if passed else "PROBLEM  ") + name)
    good = all(p for _, p in tests)
    print("self-test:", "the report is built from the records, says what they do not hold, and its check fails when it should" if good else "THE SELF-TEST FAILED")
    return 0 if good else 1


def main():
    args = sys.argv[1:]
    if "--self-test" in args:
        return self_test()
    c = args[0] if args else ""
    if c == "build":
        said, code = build(printed="--no-print" not in args, export="--no-export" not in args)
        print("\n".join(said))
        return code
    if c == "preview":
        said, code = preview(printed="--no-print" not in args)
        print("\n".join(said))
        return code
    if c == "check":
        ps = problems()
        print("\n".join("PROBLEM  " + p for p in ps) if ps else ("The report on how AI was used is in order." if k.released() else "Gate 5 is not signed as a release: no report on how AI was used is due yet."))
        return 1 if ps else 0
    if c == "gaps":
        print("\n".join(gaps()))
        return 0
    if c == "agreement":                               # for a project set up before the set-up form asked: the lead's words, recorded once
        words = " ".join(a for a in args[1:] if not a.startswith("--")).strip()
        if len(words.split()) < 3:
            print("Give the lead's own words: python tools/ai_use_report.py agreement \"my institution's enterprise agreement for the assistant software\""); return 2
        e = k.log_event("decision", f"The assistant software is used under: {words.rstrip('.')}.", by="lead", ref=AGREEMENT_REF)
        print(f"Recorded as entry {e['n']} of the activity log. The Gate 5 form's text on data and the AI provider will carry it (python tools/ai_use_report.py form).")
        return 0
    if c == "form":
        said, code = fill_form()
        print("\n".join(said))
        return code
    if c == "models":
        _export(k.ROOT)
        print(models_sentence(gather(), detail=True).replace("**AI models on record.** ", ""))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
