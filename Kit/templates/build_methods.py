#!/usr/bin/env python3
"""Fill the methods text from the project's files (playbooks/7-report.md, "The methods section"). A starter from the kit.

    python reports/methods/build_methods.py

Reads reports/methods/methods-template.md, fills each {{field}} from the inputs, the run log, the time report and the
activity log, and writes reports/methods/methods.md. Once Gate 5 is signed as a release it also builds the report on
how AI was used (reports/ai-use-report.md, tools/ai_use_report.py): {{ai_models}} is the sentence that report carries
too, from the same records, and {{ai_report}} points to it. It stops, writing nothing, if a [write: ...] is left in the template,
a {{field}} has no value, a heading that the CHEERS table names is missing, or a claim in CLAIMS no longer holds for the
inputs. Add the project's own fields to fields() and its claims to CLAIMS.

{{analyses}} lists the runs in use that a methods section reports (base case, scenarios, one-way, probabilistic) and
counts the others (replays, comparisons, diagnostics). {{decision_register}} is the table of
reports/methods/decision-register.csv: one row for each decision that sets a number (id, decision, source, decided_by,
file, name, effect). {{key_decisions}} lists the decisions logged with --key; reports/methods/confirmed.csv (item,
confirmed_by, date, note) says under each section heading or key question it names whether the lead has confirmed it.

The table "Where each CHEERS 2022 item is reported" (the field {{cheers}}) is built from CHEERS below: the 28 items of
the checklist (Husereau D, et al. Value in Health 2022;25(1):3-9, doi:10.1016/j.jval.2021.11.1351; topics as in its
Table 1), each with the heading of this text where it is reported, or the other product that reports it. Change the
second column when the project reports an item somewhere else; an item is never deleted."""
import csv, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import kit_common as k


# (item, topic, where). A name that is a heading of the methods text must exist there; the build checks it.
CHEERS = [
    (1, "Title", "the title of the paper or report (not part of this text)"),
    (2, "Abstract", "the abstract of the paper or report (not part of this text)"),
    (3, "Background and objectives", "Background and question"),
    (4, "Health economic analysis plan", "Background and question"),
    (5, "Study population", "Decision problem and setting"),
    (6, "Setting and location", "Decision problem and setting"),
    (7, "Comparators", "Decision problem and setting"),
    (8, "Perspective", "Decision problem and setting"),
    (9, "Time horizon", "Decision problem and setting"),
    (10, "Discount rate", "Decision problem and setting"),
    (11, "Selection of outcomes", "Outcomes and costs"),
    (12, "Measurement of outcomes", "Outcomes and costs"),
    (13, "Valuation of outcomes", "Outcomes and costs"),
    (14, "Measurement and valuation of resources and costs", "Outcomes and costs"),
    (15, "Currency, price date, and conversion", "Outcomes and costs"),
    (16, "Rationale and description of model", "The model"),
    (17, "Analytics and assumptions", "Inputs; Validation"),
    (18, "Characterising heterogeneity", "Analyses"),
    (19, "Characterising distributional effects", "Analyses"),
    (20, "Characterising uncertainty", "Analyses"),
    (21, "Approach to engagement with patients and others affected by the study", "Engagement with patients and others affected"),
    (22, "Study parameters", "Inputs; the Parameters sheet of the results workbook"),
    (23, "Summary of main results", "the results workbook (base case and incremental sheets) and the dashboard's overview"),
    (24, "Effect of uncertainty", "the results workbook (one-way, scenarios and probabilistic sheets) and the dashboard"),
    (25, "Effect of engagement with patients and others affected by the study", "Engagement with patients and others affected"),
    (26, "Study findings, limitations, generalisability, and current knowledge",
     "the discussion of the paper or report; the limits are in the validation report and, for a legacy model, the findings register"),
    (27, "Source of funding", "Funding and conflicts of interest"),
    (28, "Conflicts of interest", "Funding and conflicts of interest"),
]


def cheers_table(template):
    """The table as Markdown, and the headings it names that the template does not have."""
    heads = set(re.findall(r"^#{2,3}\s+(.+?)\s*$", template, flags=re.M))      # the sections of "How the model works" are third-level headings
    lines, missing = ["| Item | Topic | Where it is reported |", "|---|---|---|"], []
    for n, topic, where in CHEERS:
        for part in [x.strip() for x in where.split(";")]:
            if part[:1].isupper() and part not in heads:       # a heading of this text is written with a capital; other places are not
                missing.append(f"CHEERS item {n} ({topic}) is said to be under the heading \"{part}\", which the template does not have")
        lines.append(f"| {n} | {topic} | {where} |")
    return "\n".join(lines), missing


def null_tests():
    """One line for each null test in reports/null-tests.csv: what it is, whether it applies and by whose decision, its result."""
    out = []
    for r in rows("reports/null-tests.csv"):
        g = lambda key: (r.get(key) or "").strip()        # noqa: E731
        applies = g("applies").lower()
        if applies == "yes":
            how = f"applies ({g('decided_by') or 'nobody named'}); result: {g('result') or 'not run yet'}"
        elif applies == "no":
            how = f"does not apply ({g('decided_by') or 'nobody named'}): {g('recommendation_reason') or g('note') or 'no reason written'}"
        else:
            how = "proposed; the lead has not decided"
        out.append(f"- {g('id')}, {g('kind')}: {g('null').rstrip('.')}. Compared with {g('compared_with')}; tolerance {g('tolerance') or 'not written'}. {how[0].upper() + how[1:]}.")
    return "\n".join(out) or "No null test has been proposed yet (reports/null-tests.csv)."


def findings():
    """One line for each finding about the earlier model (reports/findings-register.csv): what, its status and the decision."""
    out = []
    for r in rows("reports/findings-register.csv"):
        g = lambda key: (r.get(key) or "").strip()        # noqa: E731
        if not g("finding"):
            continue
        out.append(f"- Finding {g('n')} ({g('kind')}): {g('finding').rstrip('.')}. Status: {g('status') or 'not set'}"
                   + (f"; decision: {g('decision').rstrip('.')} ({g('decided_by') or 'nobody named'})" if g("decision") else "")
                   + (f". Effect: {g('effect').rstrip('.')}" if g("effect") else "") + ".")
    return "\n".join(out) or "None: this model was built new, so there is no earlier model whose audit could raise findings."


def placeholder_scenarios():
    """Scenarios whose value has no source (inputs/scenarios.csv, a source that starts with PLACEHOLDER)."""
    return sorted({f"the value of {r['setting']} in the scenario {r['scenario']}" for r in rows("inputs/scenarios.csv")
                   if (r.get("source") or "").strip().lower().startswith("placeholder")})


def rows(path):
    p = ROOT / path
    return list(csv.DictReader(p.open(encoding="utf-8"))) if p.exists() and p.stat().st_size else []


REPORTED = ("base case", "scenarios", "one-way", "probabilistic")      # the analyses a methods section reports; replays, comparisons and diagnostics are counted


def decision_register():
    """The table of decisions that set a number (reports/methods/decision-register.csv; playbooks/7-report.md, "Three
    layers"): ID, the decision, its source, who decided, the file and name where it is changed, and what it moves when
    changed on its own."""
    reg = rows("reports/methods/decision-register.csv")
    if not reg:
        return ("No decision has been entered in the register yet (`reports/methods/decision-register.csv`). The decisions made so far "
                "are in `decisions.md`.")
    g = lambda r, key: (r.get(key) or "").strip().replace("|", "/")        # noqa: E731
    out = ["| ID | Decision | Source | Decided by | Where it is changed | What it moves, changed on its own |", "|---|---|---|---|---|---|"]
    for r in reg:
        where = " ".join(x for x in (f"`{g(r, 'file')}`" if g(r, "file") else "", g(r, "name")) if x)
        out.append(f"| {g(r, 'id')} | {g(r, 'decision')} | {g(r, 'source')} | {g(r, 'decided_by')} | {where} | {g(r, 'effect') or 'not measured'} |")
    return "\n".join(out)


def confirmations():
    """reports/methods/confirmed.csv: for each section heading or key-decision question, who confirmed it and when."""
    return {(r.get("item") or "").strip(): r for r in rows("reports/methods/confirmed.csv") if (r.get("item") or "").strip()}


def confirmed_words(r):
    by = (r or {}).get("confirmed_by", "").strip()
    return f"Confirmed by {by}" + (f" on {r['date']}" if r.get("date") else "") if by else "Not yet confirmed by the lead"


def key_decisions():
    """The decisions logged with --key (or a form entry marked key_decision), the latest answer to each question."""
    latest = {}
    for e in k.read_log():
        if e.get("kind") == "decision" and e.get("key"):
            latest[e["question"]] = e
    if not latest:
        return "No decision has been marked as key yet (`tools/log.py decision ... --key`)."
    cell = lambda v: " ".join(str(v or "").replace("|", "/").split())      # noqa: E731
    done = confirmations()
    out = ["| Question | Options considered | Chosen | Decided by | Checked by the lead |", "|---|---|---|---|---|"]
    for q, e in latest.items():
        who = "The lead" if e.get("by") == "lead" else "The assistant, to be confirmed"
        out.append(f"| {cell(q)} | {cell(e.get('options')) or 'not recorded'} | {cell(e.get('text'))} | {who} | {confirmed_words(done.get(q))} |")
    return "\n".join(out)


def mark_sections(text):
    """Under each heading listed in reports/methods/confirmed.csv, say whether the lead has confirmed that section."""
    done = confirmations()
    def note(m):
        return f"{m.group(0)}\n\n*{confirmed_words(done[m.group(1)])}.*" if m.group(1) in done else m.group(0)
    return re.sub(r"^#{2,3}[ \t]+(.+?)[ \t]*$", note, text, flags=re.M)


def runs_in_use():
    return [r for r in rows("runs/run-log.csv") if (r.get("status") or "").strip().lower() not in k.RUN_STATUSES]


def time_sentence():
    p = ROOT / "reports/time-report.md"
    if not p.exists():
        return "No time report yet (python tools/time_report.py)."
    t = p.read_text(encoding="utf-8").split("## For the methods text", 1)
    return t[1].strip().split("\n\n")[0].strip() if len(t) == 2 else "The time report has no sentence for the methods text; build it again."


def result(file, where, column, digits=0):
    """One number of a result table, for a sentence: the row of `file` whose cells equal `where` ({"strategy": "Drug Z"}),
    its `column`, written with thousands separators at `digits` decimals. The build stops if there is no such row or
    more than one, so a sentence never keeps a number whose row has gone."""
    hit = [r for r in rows(file) if all((r.get(c) or "").strip() == str(v) for c, v in where.items())]
    if len(hit) != 1:
        raise SystemExit(f"Not written: {file} has {len(hit)} rows where {where}; a result field needs exactly one")
    return f"{float(hit[0][column]):,.{digits}f}"


def fields():
    if (ROOT / "tools/time_report.py").exists():       # the computing sentence comes from the time report: make it from the run log as it stands now
        subprocess.run([sys.executable, str(ROOT / "tools/time_report.py"), "build", "--quiet"], capture_output=True, cwd=ROOT)
    later = "To be stated by the lead at release (Gate 5)."
    P = rows("inputs/parameters.csv")
    ph = [p["name"] for p in P if (p.get("status") or "").strip().lower() == "placeholder"]
    src = rows("reports/evidence-sources.csv")
    sourced = [p for p in P if (p.get("status") or "").strip().lower() != "placeholder"]      # a placeholder has no source, whatever its source cell says
    n_src = len(src) if src else len({p.get("source", "").strip() for p in sourced if p.get("source", "").strip()})
    sources_said = (f"from {n_src} source{'s' if n_src != 1 else ''}" if n_src else "none of them from a source yet") + (
        f" ({len(ph)} of the parameters {'is a placeholder' if len(ph) == 1 else 'are placeholders'}, with no source)" if ph and n_src else "")
    legacy = (ROOT / "legacy").is_dir() and any((ROOT / "legacy").iterdir())
    runs = runs_in_use()
    label = lambda r: (r.get("analysis") or r.get("purpose") or "analysis") + (
        f": {r['purpose']}" if r.get("purpose") and r.get("purpose") != r.get("analysis") else "")
    reported = [r for r in runs if (r.get("analysis") or "").strip().lower() in REPORTED]
    others = len(runs) - len(reported)
    analyses = "\n".join(f"- {label(r)} (run {r['run']}, version {r.get('version')}"
                         + (f", {int(float(r['patients'])):,} simulated patients" if (r.get("patients") or "").strip() else "")
                         + (f", {int(float(r['draws'])):,} draws" if (r.get("draws") or "").strip() else "")
                         + (f", {r['simulations']} simulations" if r.get("simulations") else "") + ")" for r in reported) or "No analysis is recorded."
    if others:                             # replays, comparisons and diagnostics are part of the validation, not analyses to report one by one
        analyses += (f"\n\n{others} further run{'s' if others > 1 else ''} in use {'are' if others > 1 else 'is'} not listed: "
                     + ("replays of the legacy model, " if legacy else "") + "comparisons and diagnostics, each in `runs/run-log.csv` and, where it is part of the validation, in the validation report.")
    stats = subprocess.run([sys.executable, str(ROOT / "tools/log.py"), "stats"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    import ai_use_report                # {{ai_models}} and {{ai_report}}: the same words as the report on how AI was used, from the same records
    ai = ai_use_report.methods_fields(ROOT)
    v = ROOT / "versions.csv"           # the text is built before the save, so it names the version it will be saved as
    nxt = f"v{sum(1 for _ in csv.DictReader(v.open(encoding='utf-8'))) + 1 if v.exists() else 1}"
    return {"model": k.model_name(), "version": nxt, "n_parameters": str(len(P)), "n_sources": str(n_src), "sources_said": sources_said,
            "placeholders": ", ".join(ph + placeholder_scenarios()) or "none", "findings": findings(), "decision_register": decision_register(), "key_decisions": key_decisions(), "analyses": analyses, "computing": time_sentence(), "null_tests": null_tests(),
            "ai_use": "\n".join("- " + l for l in stats.splitlines()) or "(the activity log has no statistics)",
            **ai,
            # the lead's own words, from the signed release (the full check fails a methods text built before the signature)
            "funding": k.release_row("Funding") or later, "conflicts": k.release_row("Conflicts of interest") or later,
            **{name: result(*spec) for name, spec in RESULTS.items()}}


# Results the prose names, each as a field: {"cost_drug": ("runs/base-v3/results.csv", {"strategy": "Drug Z"}, "cost", 0)} makes
# {{cost_drug}} the cost in the row of that file whose strategy is Drug Z, with no decimals. A number of a result is never typed.
RESULTS = {}
# Claims the prose makes about the inputs, each as (what the text says, a test). The build stops if one fails.
# Example: ("the text says every cost is in 2024 prices", lambda: all(p["notes"].find("2024") >= 0 for p in rows("inputs/parameters.csv") if p["group"] == "cost"))
CLAIMS = []
# Numbers the prose may state without a field (each with its reason in a comment). A number typed into the prose is a number that can go out
# of date: the build lists them as a note; set STRICT_NUMBERS to True to make a typed number stop the build.
TYPED_OK = set()
STRICT_NUMBERS = False


def typed_numbers(text):
    """Numbers written into the prose outside tables, headings, pictures and code: figures that a {{field}} should hold. Years, single
    digits and the numbers of CHEERS items ("item 5") are left out."""
    prose = [x for x in text.splitlines() if x.strip() and not x.lstrip().startswith(("|", "#", "!", "```", "<"))]
    body = re.sub(r"https?://\S+|doi:\S+|\b10\.\d{4,}/\S+|\d+\(\d+\):[\d-]+|\b(?:items?|section|step|gate|draft|version|v)\s+\d[\d,. and-]*", " ", "\n".join(prose), flags=re.I)
    body = re.sub(r"\b\d+ items\b", " ", body)                        # "its 28 items": CHEERS
    found = re.findall(r"(?<![\w.{/])(\d[\d,]*\.?\d*)(?![\w}])", body)
    return sorted({n.rstrip(".,") for n in found if n not in TYPED_OK and not re.fullmatch(r"(19|20)\d\d|\d", n.rstrip(".,"))})


def build():
    t = (HERE / "methods-template.md").read_text(encoding="utf-8")
    t = re.sub(r"<!--.*?-->\n?", "", t, flags=re.S)
    problems = [f"still to write: [write: {m[:60]}...]" for m in re.findall(r"\[write:\s*(.*?)\]", t, flags=re.S)]
    f = fields()
    f["cheers"], missing = cheers_table(t)
    problems += missing
    t = re.sub(r"\{\{(\w+)\}\}", lambda m: f.get(m.group(1), m.group(0)), t)
    problems += [f"no value for {{{{{m}}}}}" for m in re.findall(r"\{\{(\w+)\}\}", t)]
    problems += [f"no longer true: {what}" for what, test in CLAIMS if not test()]
    problems += [f"a picture must be on a line of its own, written ![what it shows](../structure-NAME.svg), and this line is not: {line.strip()[:90]}"
                 for line in t.splitlines() if "![" in line and not re.match(r"^!\[[^\]]*\]\([^()\s]+\)\s*$", line.strip())]
    typed = typed_numbers(t)
    if typed and STRICT_NUMBERS:
        problems.append("numbers typed into the prose (use a {{field}}, or add to TYPED_OK with a reason): " + ", ".join(typed[:15]))
    elif typed:
        print("Note: numbers typed into the prose, which a {{field}} should hold: " + ", ".join(typed[:15]) + (" ..." if len(typed) > 15 else ""))
    if problems:
        print("Not written:\n  " + "\n  ".join(problems)); return 1
    if k.practice_project():                          # said before anything else a reader meets
        note = (f"**{k.PRACTICE}.** This model was built for teaching, as a test or as a first sketch. No search of the literature was "
                "made; an input is a placeholder unless a source is named for it; the results must not be quoted or used for a decision.")
        head, _, rest = t.partition("\n")
        t = f"{head}\n\n{note}\n{rest}" if head.startswith("#") else f"{note}\n\n{t}"
    t = mark_sections(t)
    (HERE / "methods.md").write_text(t, encoding="utf-8")
    print(f"Wrote reports/methods/methods.md, to be saved as {f['version']}.")
    if k.released():                    # Gate 5 is signed: the report on how AI was used, from the same records (tools/ai_use_report.py)
        r = subprocess.run([sys.executable, str(ROOT / "tools/ai_use_report.py"), "build"], cwd=ROOT, capture_output=True, text=True)
        print((r.stdout + r.stderr).strip())
        return r.returncode
    return 0


if __name__ == "__main__":
    sys.exit(build())
