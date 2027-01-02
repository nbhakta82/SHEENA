#!/usr/bin/env python3
"""Walk the lead through further evidence on one parameter at a time: search wide, abstract each paper, weigh it
against the value in use, then decide.

    python tools/evidence_review.py start NAME          a folder for the review of parameter NAME, with empty tables
    python tools/evidence_review.py check NAME          what is missing before the lead sees it
    python tools/evidence_review.py form NAME           the lead's form: each paper, then the decision
    python tools/evidence_review.py apply NAME          the lead's decision written into the project
    python tools/evidence_review.py list                every parameter asked about, and where its review stands
    python tools/evidence_review.py withdraw NAME [NAME ...] --why "the lead's words"
                                                        the lead no longer wants a search on these: the request is taken
                                                        off (only one that has not been started), and recorded
    python tools/evidence_review.py --self-test

Only for a parameter someone asked about: its `evidence_review` column in inputs/parameters.csv says "requested by the
lead" (the source review form's "Yes, and look for more data on it", or the lead's words in the chat, recorded there
first). One parameter at a time: the next one starts after the lead has decided this one.

The assistant fills two tables in reports/evidence/NAME/:

search.csv, every record looked at, kept or not, so the search can be repeated and judged:
    query       the words searched, as typed
    database    where (PubMed, OpenAlex, Crossref, a registry, a guideline, the lead)
    date        when
    record      first author, year, title (short)
    doi         DOI, PMID or address
    kept        yes or no
    reason      why kept or not, in a few words ("adults only", "same quantity, same setting", "duplicate of S3")
  At least 3 different queries and 2 databases (or the lead's own sources), so one search alone never decides.

papers.csv, one row per paper kept, abstracted the same way for each:
    id          P1, P2 ...
    record      first author, year, journal
    doi         DOI or PMID (looked up, never typed from memory)
    design      trial, cohort, meta-analysis, registry, model ...
    population  who, and how many (n)
    setting     country or region, years
    measure     what the paper measured, in its own words ("RR of HBsAg at 9 months, vaccine vs placebo")
    value       the paper's value; low, high: its interval (95% CI unless said)
    model_value the same converted to the model's quantity, unit and time scale; model_low, model_high its interval
    conversion  how (blank if none was needed)
    read        "full text" or "abstract only"
    location    where in the paper (table 2, abstract)
    quote       the sentence that gives the value, short
    quality     high, moderate, low or very low, with the reason after a colon
    pros        why it is better than the value in use, or fits the model (population, setting, design, size, recency)
    cons        why it is worse or does not fit
    advice      use, caution or exclude: how the assistant suggests counting this paper
  and the assistant's proposal for the decision, in reports/evidence/NAME/proposal.txt, one line:
    keep | replace P2 | scenario P2 | something else: WORDS
  with the reason on the next lines.

form   writes reports/evidence/NAME/review.md (the search, each paper and the proposal, for the record) and
       reports/forms/evidence-NAME.json: first the value in use and how the search went; then each paper on its own,
       with its abstracted data, pros and cons, asking how it should count (use / with caution / not); then the decision,
       with the value in use always one of the options. The assistant's advice is chosen; the lead changes any of it.
       It refuses while check finds anything missing.
apply  reads the finished form and, for the decision:
         keep          the value in use stays; `evidence_review` says so
         replace Pn    the value, interval, source, location, quote and conversion from the paper; the distribution's
                       two numbers refitted from the interval (lognormal, gamma, beta, normal); status confirmed;
                       a row in decisions.md
         scenario Pn   the value in use stays; a row in inputs/scenarios.csv with the paper's value; a row in decisions.md
         other words   nothing changed: the lead's words printed for the assistant to settle and ask again
       The lead's answers on each paper are kept in review.md. It refuses while the form is not finished.

Uses only the Python standard library.
"""
import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
SEARCH_COLS = ["query", "database", "date", "record", "doi", "kept", "reason"]
PAPER_COLS = ["id", "record", "doi", "design", "population", "setting", "measure", "value", "low", "high",
              "model_value", "model_low", "model_high", "conversion", "read", "location", "quote", "quality",
              "pros", "cons", "advice"]
NEEDED = ["record", "doi", "design", "population", "setting", "measure", "value", "model_value", "read", "location",
          "quote", "quality", "pros", "cons", "advice"]
USE, CAUTION, EXCLUDE = "Use it", "Use it with caution", "Do not use it"
ADVICE = {"use": USE, "caution": CAUTION, "exclude": EXCLUDE}


def read(path):
    if not path.exists():
        return [], []
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        return [{k.strip(): (v or "").strip() for k, v in row.items() if k} for row in r], [c.strip() for c in r.fieldnames or []]


def write(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def folder(root, name):
    return root / "reports" / "evidence" / name


def param(root, name):
    rows, cols = read(root / "inputs" / "parameters.csv")
    for r in rows:
        if r.get("name") == name:
            return r, rows, cols
    return None, rows, cols


def requested(p):
    return "requested by the lead" in (p.get("evidence_review") or "")


def proposal(root, name):
    f = folder(root, name) / "proposal.txt"
    if not f.exists():
        return "", ""
    lines = f.read_text(encoding="utf-8").strip().splitlines()
    return (lines[0].strip() if lines else ""), "\n".join(lines[1:]).strip()


def rng(lo, hi):
    return f"{lo} to {hi}" if lo and hi else "no interval given"


def problems(root, name):
    p, _, _ = param(root, name)
    if not p:
        return [f"no parameter {name} in inputs/parameters.csv"]
    if not requested(p) and not (p.get("evidence_review") or "").startswith("done on"):
        return [f"nobody asked for more data on {name}: its evidence_review column does not say \"requested by the lead\""]
    out = []
    search, _ = read(folder(root, name) / "search.csv")
    papers, _ = read(folder(root, name) / "papers.csv")
    queries = {s.get("query", "").lower() for s in search if s.get("query")}
    bases = {s.get("database", "").lower() for s in search if s.get("database")}
    if len(queries) < 3:
        out.append(f"search.csv: {len(queries)} different queries; search at least 3 ways")
    if len(bases) < 2 and "the lead" not in bases:
        out.append(f"search.csv: {len(bases)} database; use at least 2 (or the lead's own sources)")
    for s in search:
        if s.get("kept", "").lower() not in ("yes", "no"):
            out.append(f"search.csv: kept is not yes or no for {s.get('record') or '(a row)'}")
        if not s.get("reason"):
            out.append(f"search.csv: no reason for {s.get('record') or '(a row)'}")
    kept = [s for s in search if s.get("kept", "").lower() == "yes"]
    if len(kept) != len(papers):
        out.append(f"{len(kept)} records kept in search.csv but {len(papers)} rows in papers.csv: one row per paper kept")
    ids = set()
    for x in papers:
        pid = x.get("id") or "(no id)"
        if not re.fullmatch(r"P\d+", pid) or pid in ids:
            out.append(f"papers.csv: id {pid} must be P1, P2 ... and used once")
        ids.add(pid)
        miss = [c for c in NEEDED if not x.get(c)]
        if miss:
            out.append(f"papers.csv {pid}: missing {', '.join(miss)}")
        if x.get("advice") and x["advice"].lower() not in ADVICE:
            out.append(f"papers.csv {pid}: advice must be use, caution or exclude")
        if x.get("read") and x["read"].lower() not in ("full text", "abstract only"):
            out.append(f"papers.csv {pid}: read must be \"full text\" or \"abstract only\"")
        if x.get("model_value") and x.get("value") and x["model_value"] != x["value"] and not x.get("conversion"):
            out.append(f"papers.csv {pid}: model_value differs from value; say how it was converted")
        try:
            float(x.get("model_value") or "x")
        except ValueError:
            out.append(f"papers.csv {pid}: model_value is not a number")
    first, _ = proposal(root, name)
    m = re.fullmatch(r"(keep|replace (P\d+)|scenario (P\d+)|something else: .+)", first)
    if not m:
        out.append("proposal.txt: first line must be keep, replace Pn, scenario Pn or something else: WORDS")
    elif (m.group(2) or m.group(3)) and (m.group(2) or m.group(3)) not in ids:
        out.append(f"proposal.txt: {m.group(2) or m.group(3)} is not in papers.csv")
    return out


def paper_text(x):
    conv = f" ({x['conversion']})" if x.get("conversion") else ""
    return (f"{x['record']} · {x['design']} · {x['population']} · {x['setting']}\n"
            f"Measured: {x['measure']}: {x['value']} ({rng(x.get('low'), x.get('high'))})\n"
            f"For the model: {x['model_value']} ({rng(x.get('model_low'), x.get('model_high'))}){conv}\n"
            f"Read: {x['read']}; {x['location']}: “{x['quote']}”\n"
            f"Quality: {x['quality']}\n"
            f"For it: {x['pros']}\nAgainst it: {x['cons']}")


def decision_options(p, papers):
    unit = p.get("unit") or ""
    opts = [{"value": f"Keep the value in use, {p.get('value')}", "detail": f"{p.get('source') or 'no source yet'}; {rng(p.get('low'), p.get('high'))}"}]
    for x in papers:
        if x.get("advice", "").lower() == "exclude":
            continue
        r = rng(x.get("model_low"), x.get("model_high"))
        note = "" if x.get("model_low") and x.get("model_high") else "; it gives no range, so I keep the present spread around the new value and you confirm it"
        opts.append({"value": f"Replace with {x['id']}: {x['model_value']} ({r})", "detail": f"{x['record']}; {unit}{note}"})
        opts.append({"value": f"Keep {p.get('value')} and add a scenario with {x['id']}: {x['model_value']}", "detail": x["record"]})
    return opts


def proposal_option(first, opts, p):
    if first == "keep":
        return opts[0]["value"]
    m = re.fullmatch(r"(replace|scenario) (P\d+)", first)
    if m:
        for o in opts[1:]:
            v = o["value"]
            if (m.group(1) == "replace" and v.startswith(f"Replace with {m.group(2)}:")) or \
               (m.group(1) == "scenario" and f"scenario with {m.group(2)}:" in v):
                return v
    return None


def make_form(root, name):
    p, _, _ = param(root, name)
    search, _ = read(folder(root, name) / "search.csv")
    papers, _ = read(folder(root, name) / "papers.csv")
    first, why = proposal(root, name)
    queries = sorted({s["query"] for s in search})
    bases = sorted({s["database"] for s in search})
    items = []
    for x in papers:
        # The lead says why only where they depart from the advice: the assistant's own reason is on the page already
        # ("For it", "Against it"), so accepting its advice must not need a comment from the lead.
        mine = ADVICE[x["advice"].lower()]
        label = lambda o: o if o in (USE, mine) else o + " (say why in the comment)"      # noqa: E731
        items.append({"key": f"paper__{x['id']}", "type": "choice", "other": False,
                      "label": f"{x['id']}. {x['record']}", "help": paper_text(x) + "\nHow should this paper count?",
                      "options": [label(USE), label(CAUTION), label(EXCLUDE)], "recommended": label(mine)})
    opts = decision_options(p, papers)
    item = {"key": "decision", "type": "choice", "label": f"Your decision on {p.get('label') or name}",
            "help": (f"My proposal: {first}. {why}" if why else f"My proposal: {first}.")
                    + "\nThe value in use is always an option. Or write what you want instead.",
            "options": opts, "other": True}
    rec = proposal_option(first, opts, p)
    if rec:
        item["recommended"] = rec
    else:
        item["unsure"] = f"My proposal is not one of these: {first}. Write what you decide."
    items.append(item)
    excluded = sum(1 for s in search if s.get("kept", "").lower() == "no")
    intro = (f"{p.get('label') or name} ({name}). In use: {p.get('value')} {p.get('unit') or ''}, "
             f"{rng(p.get('low'), p.get('high'))}, from {p.get('source') or 'no source yet'}.\n"
             f"I searched {len(queries)} ways in {', '.join(bases)} and looked at {len(search)} records: {len(papers)} kept, "
             f"{excluded} set aside (each with its reason in reports/evidence/{name}/search.csv). "
             "Each kept paper follows, abstracted the same way, with what speaks for and against it compared with the value in use. "
             "Tell me how each should count, then decide. Nothing changes until you press Done.")
    return {"id": f"evidence-{name}", "title": f"Further evidence: {p.get('label') or name}", "intro": intro, "back": "parameters",
            "next": "I write your decision into the parameter table (and the scenarios or decisions where it applies), and keep "
                    "your view of each paper in the review. Then the next parameter, if there is one.",
            "items": items}


def review_md(root, name, rec=None):
    p, _, _ = param(root, name)
    search, _ = read(folder(root, name) / "search.csv")
    papers, _ = read(folder(root, name) / "papers.csv")
    first, why = proposal(root, name)
    ans = (rec or {}).get("answers", {})
    L = [f"# Further evidence: {p.get('label') or name} ({name})", "",
         f"In use: {p.get('value')} {p.get('unit') or ''}, {rng(p.get('low'), p.get('high'))}, from {p.get('source') or 'no source yet'}.", "",
         "## Search", "", "| Query | Database | Date | Record | Kept | Reason |", "|---|---|---|---|---|---|"]
    L += [f"| {s['query']} | {s['database']} | {s['date']} | {s['record']} ({s['doi']}) | {s['kept']} | {s['reason']} |" for s in search]
    L += ["", "## Papers kept", ""]
    for x in papers:
        L += [f"### {x['id']}. {x['record']} ({x['doi']})", "", paper_text(x).replace("\n", "  \n"), "",
              f"Assistant's advice: {ADVICE[x['advice'].lower()]}."]
        a = ans.get(f"paper__{x['id']}")
        if a:
            said = str(a.get("value") or "").replace(" (say why in the comment)", "")     # the form's instruction is not part of the answer
            L.append(f"Lead: {said}" + (f" ({a['comment']})" if a.get("comment") else "") + ".")
        L.append("")
    L += ["## Proposal", "", f"{first}. {why}".strip()]
    d = ans.get("decision")
    if d:
        L += ["", "## Decision", "", f"Lead ({rec.get('done', '')[:10]}): {d.get('value')}" + (f" ({d['comment']})" if d.get("comment") else "")]
    (folder(root, name) / "review.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def refit(dist, v, lo, hi):
    """The distribution's two numbers from a value and its 95% interval; None when it cannot be done."""
    try:
        v, lo, hi = float(v), float(lo), float(hi)
    except (TypeError, ValueError):
        return None
    sd = (hi - lo) / 3.92
    d = (dist or "").lower()
    if d == "lognormal" and v > 0 and lo > 0:
        return f"{math.log(v):.4f}", f"{(math.log(hi) - math.log(lo)) / 3.92:.4f}"
    if d == "gamma" and v > 0 and sd > 0:
        k = (v / sd) ** 2
        return f"{k:.4g}", f"{v / k:.4g}"
    if d == "beta" and 0 < v < 1 and sd > 0 and v * (1 - v) > sd ** 2:
        c = v * (1 - v) / sd ** 2 - 1
        return f"{v * c:.4g}", f"{(1 - v) * c:.4g}"
    if d == "normal" and sd > 0:
        return f"{v:g}", f"{sd:.4g}"
    return None


def rescale(p, new):
    """(p1, p2, low, high) for the same distribution with its relative spread kept, centred on NEW; None if not possible."""
    try:
        v, n, a, b = float(p.get("value")), float(new), float(p.get("dist_p1")), float(p.get("dist_p2"))
    except (TypeError, ValueError):
        return None
    if v <= 0 or n <= 0:
        return None
    f = n / v
    lo = f"{float(p['low']) * f:.4g}" if p.get("low") else ""
    hi = f"{float(p['high']) * f:.4g}" if p.get("high") else ""
    d = (p.get("distribution") or "").lower()
    if d == "gamma":
        return f"{a:.4g}", f"{n / a:.4g}", lo, hi                  # same shape, so the same relative spread
    if d == "lognormal":
        return f"{math.log(n):.4f}", f"{b:.4g}", lo, hi
    if d == "normal":
        return f"{n:g}", f"{b * f:.4g}", lo, hi
    if d == "beta" and n < 1:
        return f"{n * (a + b):.4g}", f"{(1 - n) * (a + b):.4g}", lo, hi
    return None


def apply_decision(root, name, rec, today, by="Lead"):
    p, rows, cols = param(root, name)
    papers = {x["id"]: x for x in read(folder(root, name) / "papers.csv")[0]}
    d = (rec.get("answers", {}).get("decision") or {})
    v, c = (d.get("value") or "").strip(), (d.get("comment") or "").strip()
    done, for_assistant, decision_row = "", "", None
    where = f"reports/evidence/{name}/review.md"
    m = re.match(r"(Replace with|Keep \S+ and add a scenario with) (P\d+):", v)
    if v.startswith("Keep the value in use"):
        p["evidence_review"] = f"done on {today}: {where}; kept by the lead"
        done = f"{name}: kept at {p.get('value')}"
    elif m and m.group(2) in papers:
        x = papers[m.group(2)]
        if m.group(1) == "Replace with":
            old = p.get("value")
            lo, hi = x.get("model_low", ""), x.get("model_high", "")
            fit = refit(p.get("distribution"), x["model_value"], lo, hi)
            moved = None
            if not (lo and hi):                        # no interval from the paper: keep the old relative spread, moved to the new value
                moved = rescale(p, x["model_value"])
            p.update(value=x["model_value"], source=f"{x['record']}, {x['doi']}", location=x["location"], quote=x["quote"],
                     conversion=x.get("conversion", ""), status="confirmed", set_by=f"{by} (evidence review)", set_on=today,
                     evidence_review=f"done on {today}: {where}; {old} replaced with {x['model_value']} ({x['id']}) by the lead")
            if fit:
                p["dist_p1"], p["dist_p2"], p["low"], p["high"] = fit[0], fit[1], lo, hi
            elif moved:
                p["dist_p1"], p["dist_p2"], p["low"], p["high"] = moved
                p["status"] = "proposed"
                old_n = (p.get("notes") or "").strip()
                p["notes"] = old_n + (" " if old_n else "") + (f"Uncertainty proposed on {today}: {x['record']} gives no interval, so the earlier "
                                                               f"relative spread was moved to the new value ({moved[2]} to {moved[3]}); the lead confirms it.")
                for_assistant = (f"{name}: {x['record']} gives no interval; the earlier spread was moved to {x['model_value']} "
                                 f"({moved[2]} to {moved[3]}) and the row is proposed until the lead confirms that range")
            else:
                p["status"] = "proposed"
                for_assistant = (f"{name}: the {p.get('distribution') or 'distribution'}'s numbers could not be set for {x['model_value']} "
                                 f"({rng(lo, hi)}); propose them and ask the lead (the row is proposed until then)")
            done = f"{name}: {old} replaced with {x['model_value']} from {x['record']}"
            decision_row = (f"{name} replaced: {old} became {x['model_value']} ({rng(x.get('model_low'), x.get('model_high'))}), from {x['record']}",
                            f"Keep {old}; the other papers in {where}")
        else:
            sc = root / "inputs" / "scenarios.csv"
            srows, scols = read(sc)
            scols = scols or ["scenario", "setting", "value", "reason", "source"]
            srows.append({"scenario": f"{p.get('label') or name} from {x['record']}", "setting": name, "value": x["model_value"],
                          "reason": x["pros"], "source": f"{x['record']}, {x['doi']}"})
            write(sc, srows, scols)
            p["evidence_review"] = f"done on {today}: {where}; kept, scenario with {x['id']} by the lead"
            done = f"{name}: kept at {p.get('value')}; scenario at {x['model_value']} added to inputs/scenarios.csv"
            decision_row = (f"{name} kept at {p.get('value')}; a scenario at {x['model_value']} from {x['record']}", f"Replace with {x['model_value']}; no scenario")
    else:
        for_assistant = f"{name}: the lead wrote \"{v}\"" + (f" ({c})" if c else "") + ": nothing changed; settle it and ask again"
        done = f"{name}: not changed (the lead's own words, for the assistant)"
    write(root / "inputs" / "parameters.csv", rows, cols)
    if decision_row:
        dec = root / "decisions.md"
        line = f"| {today} | {decision_row[0]} | {decision_row[1]} | Form evidence-{name}; {where}" + (f"; the lead: {c}" if c else "") + f" | {by} |\n"
        with open(dec, "a", encoding="utf-8") as f:
            f.write(line)
    review_md(root, name, rec)
    return done, for_assistant


def status_of(root, p):
    name = p["name"]
    ev = p.get("evidence_review") or ""
    if ev.startswith("done on"):
        return "decided: " + ev
    f = folder(root, name)
    if (root / "reports" / "forms" / f"evidence-{name}.answers.json").exists():
        return "answered, not applied"
    if (root / "reports" / "forms" / f"evidence-{name}.json").exists():
        return "with the lead"
    if f.exists():
        return "being searched and abstracted"
    return "asked for, not started"


def start(root, name):
    p, _, _ = param(root, name)
    if not p:
        return f"Not done: no parameter {name} in inputs/parameters.csv.", 2
    if not requested(p):
        return (f"Not done: nobody asked for more data on {name}. Only the lead starts a search: record their request in its "
                "evidence_review column (\"requested by the lead on DATE\") first."), 2
    f = folder(root, name)
    f.mkdir(parents=True, exist_ok=True)
    for fn, cols in (("search.csv", SEARCH_COLS), ("papers.csv", PAPER_COLS)):
        if not (f / fn).exists():
            write(f / fn, [], cols)
    if not (f / "proposal.txt").exists():
        (f / "proposal.txt").write_text("", encoding="utf-8")
    return f"Started reports/evidence/{name}/: fill search.csv, papers.csv and proposal.txt, then python tools/evidence_review.py check {name}", 0


def withdraw(root, names, why, today):
    """Take off the lead's request for a search on parameters whose review has not been started. Nothing else changes."""
    if not names or not why.strip():
        return 'Not done: python tools/evidence_review.py withdraw NAME [NAME ...] --why "the lead\'s words, or where they decided it"', 2
    rows, cols = read(root / "inputs" / "parameters.csv")
    by = {p["name"]: p for p in rows}
    bad = [n for n in names if n not in by] or [n for n in names if not requested(by[n])]
    if bad:
        return f"Not done: {', '.join(bad)}: " + ("not in inputs/parameters.csv" if bad[0] not in by else "no search is asked for"), 2
    begun = [n for n in names if folder(root, n).exists()]
    if begun:
        return (f"Not done: the review of {', '.join(begun)} has been started (reports/evidence/). Finish it with the lead: "
                "keeping the value in use is one of its answers."), 2
    for n in names:
        p = by[n]
        p["evidence_review"] = ""
        p["notes"] = ((p.get("notes") or "").strip() + f" Search asked for, then withdrawn by the lead ({today}): {why.strip()}").strip()
    write(root / "inputs" / "parameters.csv", rows, cols)
    return f"Search withdrawn by the lead for {', '.join(names)}: {why.strip()}", 0


def self_test():
    import tempfile
    fails = 0

    def ok(c, what):
        nonlocal fails
        print(("ok    " if c else "FAIL  ") + what)
        fails += 0 if c else 1
    with tempfile.TemporaryDirectory() as t:
        r = Path(t)
        (r / "inputs").mkdir()
        (r / "reports" / "forms").mkdir(parents=True)
        pc = ["name", "label", "value", "unit", "distribution", "dist_p1", "dist_p2", "low", "high", "source", "location",
              "quote", "conversion", "status", "set_by", "set_on", "notes", "evidence_review"]
        write(r / "inputs" / "parameters.csv", [
            {"name": "rr", "label": "Effect", "value": "0.25", "unit": "ratio", "distribution": "lognormal", "dist_p1": "-1.39",
             "dist_p2": "0.2", "low": "0.15", "high": "0.4", "source": "DUMMY", "status": "confirmed",
             "evidence_review": "requested by the lead on 2026-12-13"},
            {"name": "q", "label": "Other", "value": "0.5", "unit": "probability", "status": "confirmed"}], pc)
        (r / "decisions.md").write_text("| Date | Decision | Options considered | Reason | Decided by |\n|---|---|---|---|---|\n")
        msg, code = start(r, "q")
        ok(code == 2 and "nobody asked" in msg, "a parameter nobody asked about is refused")
        msg, code = start(r, "rr")
        ok(code == 0 and (r / "reports/evidence/rr/papers.csv").exists(), "start makes the folder and tables")
        pr = problems(r, "rr")
        ok(any("3 ways" in x for x in pr) and any("proposal.txt" in x for x in pr), "an empty review is not ready")
        S = lambda q, db, rec, kept, why: {"query": q, "database": db, "date": "2026-12-13", "record": rec, "doi": "x", "kept": kept, "reason": why}  # noqa: E731
        write(r / "reports/evidence/rr/search.csv", [S("a", "PubMed", "Lee 2006", "yes", "same quantity"),
              S("b", "PubMed", "Old 1990", "no", "duplicate"), S("c", "OpenAlex", "Kim 2020", "yes", "same setting")], SEARCH_COLS)
        P = dict(record="Lee 2006, BMJ", doi="10.1/x", design="meta-analysis", population="newborns, n=500", setting="Asia",
                 measure="RR vs placebo", value="0.28", low="0.20", high="0.40", model_value="0.28", model_low="0.20",
                 model_high="0.40", read="abstract only", location="abstract", quote="RR 0.28", quality="high: trials",
                 pros="trials", cons="old", advice="use")
        write(r / "reports/evidence/rr/papers.csv", [dict(P, id="P1"), dict(P, id="P2", record="Kim 2020", model_value="0.3", advice="caution")], PAPER_COLS)
        (r / "reports/evidence/rr/proposal.txt").write_text("replace P1\nThe trials measure this directly.\n")
        pr = problems(r, "rr")
        ok(any("P2: model_value differs" in x for x in pr), "a converted value needs its conversion")
        write(r / "reports/evidence/rr/papers.csv", [dict(P, id="P1"), dict(P, id="P2", record="Kim 2020", model_value="0.3",
              conversion="rounded", advice="caution")], PAPER_COLS)
        ok(problems(r, "rr") == [], "a complete review passes check")
        f = make_form(r, "rr")
        dec = f["items"][-1]
        ok(len(f["items"]) == 3 and f["items"][1]["recommended"].startswith(CAUTION), "one item per paper, the advice chosen")
        ok(f["items"][1]["recommended"] == CAUTION and "comment" in f["items"][1]["options"][2]["value" if isinstance(f["items"][1]["options"][2], dict) else slice(None)],
           "accepting the assistant's advice needs no comment; departing from it does")
        ok(dec["options"][0]["value"].startswith("Keep the value in use") and dec["recommended"].startswith("Replace with P1"),
           "the value in use is an option; the proposal is chosen")
        ok("searched 3 ways" in f["intro"] and "1 set aside" in f["intro"], "the intro says how wide the search was")
        rec = {"done": "2026-12-13T10:00", "answers": {"paper__P1": {"value": USE}, "decision": {"value": dec["recommended"]}}}
        done, fa = apply_decision(r, "rr", rec, "2026-12-13")
        row = param(r, "rr")[0]
        ok(row["value"] == "0.28" and row["dist_p1"] == f"{math.log(0.28):.4f}" and row["status"] == "confirmed",
           "replace writes the value and refits the distribution")
        ok("replaced" in (r / "decisions.md").read_text() and "Lead: Use it" in (r / "reports/evidence/rr/review.md").read_text(),
           "the decision and the lead's view of each paper are recorded")
        ok(status_of(r, row).startswith("decided"), "list shows it decided")
        rows, cols = read(r / "inputs/parameters.csv")
        rows[0]["evidence_review"] = "requested by the lead on 2026-12-14"
        write(r / "inputs/parameters.csv", rows, cols)
        sc = next(o["value"] for o in make_form(r, "rr")["items"][-1]["options"] if "scenario with P2" in o["value"])
        apply_decision(r, "rr", {"done": "x", "answers": {"decision": {"value": sc}}}, "2026-12-14")
        ok("0.3" in (r / "inputs/scenarios.csv").read_text() and param(r, "rr")[0]["value"] == "0.28", "a scenario leaves the value and adds a row")
        done, fa = apply_decision(r, "rr", {"done": "x", "answers": {"decision": {"value": "Pool P1 and P2"}}}, "2026-12-14")
        ok("nothing changed" in fa, "the lead's own words change nothing and go to the assistant")
        rows, cols = read(r / "inputs/parameters.csv")
        rows[0].update(value="2", distribution="gamma", dist_p1="9", dist_p2="0.2222", low="1", high="3")
        write(r / "inputs/parameters.csv", rows, cols)
        P3 = dict(P, id="P3", model_value="1", model_low="", model_high="", value="1")
        write(r / "reports/evidence/rr/papers.csv", [dict(P, id="P1"), P3], PAPER_COLS)
        apply_decision(r, "rr", {"done": "x", "answers": {"decision": {"value": "Replace with P3: 1 (no interval given)"}}}, "2026-12-15")
        row = param(r, "rr")[0]
        ok(row["value"] == "1" and row["dist_p1"] == "9" and abs(float(row["dist_p2"]) - 1 / 9) < 1e-3 and row["low"] == "0.5"
           and row["high"] == "1.5" and row["status"] == "proposed", "no interval: the spread is moved to the new value, proposed for the lead")
        ok(refit("beta", 0.3, 0.2, 0.4) and refit("gamma", 0.0006, 0.0003, 0.0012) and refit("lognormal", 0.2, 0, 1) is None,
           "distributions refit from an interval, and refuse a bad one")
    print("all passed" if not fails else f"{fails} failed")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", choices=("start", "check", "form", "apply", "list", "withdraw"))
    ap.add_argument("name", nargs="?")
    ap.add_argument("more", nargs="*", help="for withdraw: further parameter names")
    ap.add_argument("--why", default="", help="for withdraw: the lead's words, or the form and entry where they decided it")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.command == "withdraw":
        import kit_common as k
        msg, code = withdraw(ROOT, [a.name] + a.more if a.name else [], a.why, k.now()[:10])
        print(msg)
        if code == 0 and k.log_started():
            k.log_event("decision", msg, by="lead", ref=a.why, files="inputs/parameters.csv")
        return code
    if a.command == "list":
        rows, _ = read(ROOT / "inputs" / "parameters.csv")
        asked = [p for p in rows if (p.get("evidence_review") or "")]
        for p in asked:
            print(f"{p['name']}: {status_of(ROOT, p)}")
        if not asked:
            print("No parameter has further evidence asked for.")
        return 0
    if not a.command or not a.name:
        ap.print_help()
        return 2
    if a.command == "start":
        msg, code = start(ROOT, a.name)
        print(msg)
        return code
    bad = problems(ROOT, a.name)
    if a.command in ("check", "form") and bad:
        print(f"Not ready for the lead ({a.name}):")
        for b in bad:
            print("  " + b)
        return 2
    if a.command == "check":
        print(f"{a.name}: ready. Next: python tools/evidence_review.py form {a.name}")
        return 0
    if a.command == "form":
        spec = make_form(ROOT, a.name)
        review_md(ROOT, a.name)
        path = ROOT / "reports" / "forms" / f"evidence-{a.name}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {path.relative_to(ROOT)} and reports/evidence/{a.name}/review.md. Open it: python tools/form.py open evidence-{a.name}")
        return 0
    rec_path = ROOT / "reports" / "forms" / f"evidence-{a.name}.answers.json"
    rec = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else {}
    if not rec.get("done"):
        print(f"Not applied: the lead has not finished the form evidence-{a.name} (Done not pressed).")
        return 2
    import kit_common as k
    done, fa = apply_decision(ROOT, a.name, rec, k.now()[:10])
    if k.log_started():
        k.log_event("did", f"Evidence review applied: {done}" + (f"\nFor the assistant: {fa}" if fa else ""),
                    files=f"inputs/parameters.csv, reports/evidence/{a.name}/review.md")
    print(done)
    if fa:
        print("For the assistant to act on: " + fa)
    return 0


if __name__ == "__main__":
    sys.exit(main())
