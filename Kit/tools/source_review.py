#!/usr/bin/env python3
"""Put the model's sources to the lead one at a time: what each file is, what it holds, how the model uses it.

    python tools/source_review.py form [--id source-review]
    python tools/source_review.py apply [--id source-review]
    python tools/source_review.py form --only transmission,costs --id source-review-2    ask again about some sources
    python tools/source_review.py --self-test

The assistant first reads every file the lead pointed to and writes reports/source-review.csv, one row per source:

    id          short name for the row (letters, digits, -)
    file        the file, as found (a big code file can have one row per block, e.g. "0Pars.R, second cancer equation")
    what_it_is  what the file or block is, in plain words
    holds       the values in it, described for a person, not listed one by one ("14 coefficients of the yearly
                second-cancer rate: sex, race, age, each treatment dose")
    names       the names of those values in inputs/parameters.csv, separated by ";" (every parameter in exactly one row)
    how_used    how the model uses them, in plain words
    questions   what the assistant is not sure of, as questions to the lead, separated by "|" (may be empty). A question
                with set answers gives them after it in brackets, separated by "/": "Use the Asian trials in Africa?
                [Apply it as it is / A scenario only]" becomes a choice (with "Not known" and the lead's own words).
                A question offering a choice in words ("A, or B?") without them is refused: "yes" would not say which.

Values the lead gave themselves, with no source yet (a placeholder with a working value, marked "given by the lead" by
tools/parameter_board.py), need no row: the tool puts them together on one entry of the form, "Your own working
values", which shows each value and its range and asks once whether they are the values the lead gave. A gap found in
a named source stays with that source's row. With no source at all, the table may be missing: the form then holds
that one entry.

form   writes reports/forms/ID.json: one entry per source, asking whether the description is correct, with "look for more
       data" as one of the answers; and one entry for each of the assistant's questions. Nothing is chosen for the lead.
       A source holding values that are still placeholders says so, so the lead does not confirm a gap unawares.
       It refuses while a parameter is in no row or in two, or a row names a parameter the table does not have, so the
       lead never confirms a source while a value goes unchecked.
apply  reads the finished form and writes the answers into inputs/parameters.csv, for every parameter of each source:
         "Yes, this is correct"           status confirmed (a placeholder stays a placeholder), set_by, set_on
         "Yes, and look for more data"    the same, and the column `evidence_review` "requested by the lead on DATE"
                                          (added if missing): the assistant follows playbooks/3-evidence.md, "Further
                                          evidence, on request", and changes no value without the lead
         "Something is wrong or missing"  unchanged; the lead's words in the notes, for the assistant to settle and ask again
         answers to questions             added to the notes of that source's parameters, and printed for the assistant
       It refuses while the form is not finished, changes nothing else, and enters what it did in the activity log.

Uses only the Python standard library.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_common import open_objection, practice_project

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
TABLE = ROOT / "inputs" / "parameters.csv"
SOURCES = ROOT / "reports" / "source-review.csv"
RIGHT, SEARCH, WRONG = "Yes, this is correct", "Yes, and look for more data on it", "Something is wrong or missing (say what in the comment)"
OLD = {"Right": "Yes, this is correct", "Right, and search for more data": "Yes, and look for more data on it",
       "Not right (say what in the comment)": "Something is wrong or missing (say what in the comment)"}   # forms answered before 13 Dec 2026
COLUMNS = ["id", "file", "what_it_is", "holds", "names", "how_used", "questions"]
OWN = "lead-values"           # the id of the entry for the values the lead gave themselves


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        return [{k.strip(): (v or "").strip() for k, v in row.items() if k} for row in r], [c.strip() for c in r.fieldnames or []]


def write(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def names_of(src):
    return [n.strip() for n in src.get("names", "").split(";") if n.strip()]


def questions_of(src):
    return [q.strip() for q in src.get("questions", "").split("|") if q.strip()]


OPTIONS = re.compile(r"\s*\[([^\]]+/[^\]]+)\]\s*$")    # "Which cohort? [SJLIFE / CCSS]": the choices, after the question


def split_question(q):
    """The question's text and its choices, if it ends with them in brackets, separated by "/"."""
    m = OPTIONS.search(q)
    return (q[:m.start()].strip(), [o.strip() for o in m.group(1).split("/") if o.strip()]) if m else (q, [])


def either_or(q):
    """A question that offers two answers in words ("A, or B?") with no choices given: "yes" would not say which."""
    text, opts = split_question(q)
    return not opts and bool(re.search(r",?\s\bor\b\s(?!not\b)", text, re.I))


def with_own_values(sources, params):
    """The sources, with one more for the values the lead gave themselves and no source holds: placeholders that have a
    working value and are marked "given by the lead". One entry for all of them, each value shown."""
    named = {n for s in sources for n in names_of(s)}
    own = [p for p in params if p["name"] not in named and (p.get("status") or "") == "placeholder" and (p.get("value") or "").strip()
           and "given by the lead" in (p.get("notes") or "").lower()]
    if not own or any(s.get("id") == OWN for s in sources):
        return sources
    line = lambda p: (f"{p.get('label') or p['name']}: {p['value']}" + (f" {p['unit']}" if p.get("unit") else "")      # noqa: E731
                      + (f" ({p['low']} to {p['high']})" if p.get("low") and p.get("high") else ""))
    return sources + [{"id": OWN, "file": "Your own working values (no source yet)",
                       "what_it_is": "values you gave me yourself, for the model to run with until a source is found",
                       "holds": "\n  " + "\n  ".join(line(p) for p in own), "names": "; ".join(p["name"] for p in own),
                       "how_used": "as placeholders: every result that depends on one of them says so", "questions": ""}]


def problems(sources, cols, params):
    out = [f"source-review.csv has no column {c}" for c in COLUMNS if c not in cols]
    ids = [s.get("id", "") for s in sources]
    out += [f"row {n}: id is empty or not letters, digits and -" for n, i in enumerate(ids, 2) if not re.fullmatch(r"[A-Za-z0-9-]+", i)]
    out += [f"id {i} is used twice" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for s in sources:
        for c in ("file", "what_it_is", "holds", "how_used"):
            if not s.get(c):
                out.append(f"{s.get('id')}: {c} is empty")
    known = [p["name"] for p in params]
    where = {}
    for s in sources:
        for n in names_of(s):
            where.setdefault(n, []).append(s["id"])
    out += [f"{n} is named in source-review.csv but not in inputs/parameters.csv ({', '.join(where[n])})" for n in where if n not in known]
    out += [f"{n} is in more than one source ({', '.join(where[n])})" for n in where if len(where[n]) > 1]
    for s in sources:
        out += [f"{s['id']}: the question \"{q}\" offers a choice in words; give the choices after it in brackets, "
                f"for example [Apply it as it is / A scenario only], so the answer says which" for q in questions_of(s) if either_or(q)]
    missing = [n for n in known if n not in where]
    if missing:
        out.append(f"{len(missing)} parameter(s) in no source: {', '.join(missing)}")
    return out


def make_form(sources, params, form_id="source-review", again=False, practice=False):
    items = []
    by_name = {p["name"]: p for p in params}
    choices = [RIGHT, WRONG] if practice else [RIGHT, SEARCH, WRONG]      # a practice project makes no search, so none is offered
    for s in sources:
        n = len(names_of(s))
        if s["id"] == OWN:                             # the values the lead gave: each shown, asked about once
            items.append({"key": f"src__{OWN}", "type": "choice", "other": False, "options": choices, "label": s["file"],
                          "help": f"What they are: {s['what_it_is']}\nThe {n} value{'s' if n != 1 else ''}, each with its range:{s['holds']}\n"
                                  f"How the model uses them: {s['how_used']}\nThey stay placeholders whatever you answer. Are these the values "
                                  "you gave? If one is not, choose “something is wrong” and say which in the comment.",
                          "unsure": "Only you can say whether these are the values you gave."})
            continue
        held = [by_name[x] for x in names_of(s) if x in by_name and (by_name[x].get("status") or "") == "placeholder"]
        gap = ("\nNot found in it yet (placeholders, kept as placeholders whatever you answer): "
               + "; ".join(f"{x.get('label') or x['name']} ({x['name']})" for x in held)) if held else ""
        said = [by_name[x] for x in names_of(s) if x in by_name and open_objection(by_name[x].get("notes"))]
        if said:                                       # what the lead said is wrong is not confirmed by a "yes" to its source
            gap += ("\nYou said something is wrong with: " + "; ".join(f"{x.get('label') or x['name']} ({x['name']})" for x in said)
                    + ". I am still settling that; " + ("it stays" if len(said) == 1 else "they stay") + " unconfirmed whatever you answer here.")
        items.append({"key": f"src__{s['id']}", "type": "choice", "other": False, "options": choices,
                      "label": f"{s['file']}",
                      "help": f"What it is: {s['what_it_is']}\nWhat it holds ({n} value{'s' if n != 1 else ''}): {s['holds']}\n"
                              f"How the model uses it: {s['how_used']}{gap}\nIs this correct?",
                      "unsure": "Only you can say whether this is correct."})
        for k, q in enumerate(questions_of(s), 1):
            text, opts = split_question(q)
            if opts:
                items.append({"key": f"q__{s['id']}__{k}", "type": "choice", "label": f"Question about {s['file']}: {text}",
                              "options": opts + ["Not known"], "other": True, "unsure": "Only you can say."})
            else:
                items.append({"key": f"q__{s['id']}__{k}", "type": "text", "label": f"Question about {s['file']}: {q}",
                              "help": "Say what you know, or “not known”."})
    nq = sum(len(questions_of(s)) for s in sources)
    only_own = bool(sources) and all(s["id"] == OWN for s in sources)      # no file at all: only the values the lead gave
    first = (f"You gave me {len(names_of(sources[0]))} working values yourself, and no file holds any of the model's values. They are listed below."
             if only_own else
             f"I read the files you pointed to and found {len(params)} values in {len(sources)} sources. For each one I say "
             "what it is, what it holds and how the model uses it.") if not again else (
             f"I am asking again about {len(sources)} source{'s' if len(sources) != 1 else ''}, after your last answers; the others stay as you "
             "answered them.")
    return {"id": form_id, "title": ("Your own working values" if only_own else "What each file holds") + (": again" if again else ""),
            "intro": first + " Tell me whether each is correct" + ("." if practice else "; choose “look for more data” where newer or better evidence may exist.")
                     + (f" Where I was not sure, I ask ({nq} question{'s' if nq != 1 else ''})." if nq else "")
                     + ("" if only_own else " Each value with its exact source line is in inputs/parameters.csv if you want it."),
            "next": "I mark the values of every source you confirm as checked, fix what you say is wrong or missing and show it to you again"
                    + ("." if practice else ", and look for more data only where you asked."),
            "items": items}


def apply_answers(sources, params, cols, rec, today, by="Lead", practice=False):
    ans = rec.get("answers", {})
    val = lambda k: (ans.get(k) or {}).get("value")      # noqa: E731
    com = lambda k: ((ans.get(k) or {}).get("comment") or "").strip()  # noqa: E731
    if "evidence_review" not in cols:
        cols = cols + ["evidence_review"]
    by_name = {p["name"]: p for p in params}
    done, for_assistant = [], []
    for s in sources:
        v, c = val(f"src__{s['id']}"), com(f"src__{s['id']}")
        v = OLD.get(v, v)
        answers = [(q, (val(f"q__{s['id']}__{k}") or "").strip()) for k, q in enumerate(questions_of(s), 1)]
        answers = [(q, a) for q, a in answers if a]
        unsettled = []
        for n in names_of(s):
            p = by_name[n]

            def add(t, p=p):
                old = (p.get("notes") or "").strip()
                if t not in old:                       # asked again: the same note is not written twice
                    p["notes"] = old + (" " if old else "") + t
            if v in (RIGHT, SEARCH) and open_objection(p.get("notes")):
                unsettled.append(n)                    # the lead said this value is wrong: a "yes" to its source does not confirm it
            elif v in (RIGHT, SEARCH):
                if s["id"] == OWN:
                    add(f"Working value confirmed by the lead on {today}; still a placeholder, no source yet.")
                elif (p.get("status") or "") == "placeholder":
                    add(f"Placeholder accepted with its source on {today}.")
                else:
                    p["status"] = "confirmed"
                p["set_by"], p["set_on"] = f"{by} (source review: {s['file']})", today
                if v == SEARCH:
                    p["evidence_review"] = f"requested by the lead on {today}"
            elif v == WRONG:
                add(f"Lead says the description of {s['file']} is wrong or incomplete ({today}): {c or 'no comment given'}")
            if c and v != WRONG:
                add(f"Lead's comment on {s['file']} ({today}): {c}")
            for q, a in answers:
                add(f"Asked about {s['file']} as a whole ({today}): {split_question(q)[0]} Lead: {a}")
        n = len(names_of(s))
        held = [x for x in names_of(s) if (by_name[x].get("status") or "") == "placeholder"]
        done.append(f"{s['id']} ({n} values): " + {RIGHT: "confirmed", SEARCH: "confirmed, more data requested",
                                                    WRONG: "wrong or missing: " + (c or "no comment")}.get(v, "no answer")
                    + (f"; still placeholders{'' if practice else ', to find'}: {', '.join(held)}" if held and v in (RIGHT, SEARCH) else "")
                    + (f"; NOT confirmed, because the lead said something is wrong with {'it' if len(unsettled) == 1 else 'them'} and that is "
                       f"not settled (python tools/parameter_board.py settle NAME \"...\"): {', '.join(unsettled)}" if unsettled else ""))
        if v == WRONG or c or answers:
            for_assistant.append(f"{s['file']}: " + "; ".join(([f"wrong or missing: {c}"] if v == WRONG else ([f"comment: {c}"] if c else []))
                                                              + [f"{split_question(q)[0]} → {a}" for q, a in answers]))
    return params, cols, done, for_assistant


def self_test():
    import tempfile
    fails = 0

    def ok(c, what):
        nonlocal fails
        fails += not c
        print(f"{'ok  ' if c else 'FAIL'}  {what}")
    params = [{"name": "p_a", "label": "A", "value": "0.2", "status": "legacy", "notes": ""},
              {"name": "p_b", "label": "B", "value": "0.3", "status": "legacy", "notes": "old"},
              {"name": "c_c", "label": "C", "value": "10", "status": "placeholder", "notes": ""}]
    cols = ["name", "label", "value", "status", "notes", "set_by", "set_on"]
    src = [{"id": "eq", "file": "pars.R, risk equation", "what_it_is": "code", "holds": "two coefficients", "names": "p_a; p_b",
            "how_used": "yearly risk", "questions": "Which cohort? | Which year?"},
           {"id": "cost", "file": "costs.csv", "what_it_is": "a table", "holds": "one cost", "names": "c_c", "how_used": "cost per year",
            "questions": ""}]
    ok(problems(src, COLUMNS, params) == [], "a complete description passes")
    mine = [dict(p) for p in params] + [
        {"name": "u_a", "label": "Utility A", "value": "0.8", "unit": "utility", "low": "0.7", "high": "0.9", "status": "placeholder", "notes": "working value 0.8 (0.7 to 0.9) given by the lead, no source yet"},
        {"name": "u_b", "label": "Utility B", "value": "0.6", "unit": "utility", "low": "0.5", "high": "0.7", "status": "placeholder", "notes": "Given by the lead."},
        {"name": "p_gap", "label": "Gap", "value": "", "status": "placeholder", "notes": ""}]
    both = with_own_values(src, mine)
    ok(len(both) == 3 and both[2]["id"] == OWN and names_of(both[2]) == ["u_a", "u_b"] and any("p_gap" in x for x in problems(both, COLUMNS, mine)),
       "the values the lead gave themselves are put together as one source; a placeholder nobody gave a value is still a parameter in no source")
    fo = make_form(both, mine)
    own = next(i for i in fo["items"] if i["key"] == f"src__{OWN}")
    ok(sum(i["key"].startswith("src__") for i in fo["items"]) == 3 and "Utility A: 0.8 utility (0.7 to 0.9)" in own["help"] and "Utility B: 0.6" in own["help"],
       "they are one entry of the form, not one each, and each value is shown with its range")
    om, _, dm, _ = apply_answers(both, mine, cols + ["unit", "low", "high"], {"answers": {f"src__{OWN}": {"value": RIGHT}}}, "2026-12-14")
    ok(om[3]["status"] == "placeholder" and om[3]["set_on"] == "2026-12-14" and om[4]["set_on"] == "2026-12-14" and "still placeholders" in dm[2],
       "confirming them records who and when; they stay placeholders")
    ok(SEARCH not in make_form(both, mine, practice=True)["items"][0]["options"] and "look for more data" not in make_form(both, mine, practice=True)["intro"],
       "in a practice project no entry offers a search")
    ok(any("in no source: c_c" in x for x in problems(src[:1], COLUMNS, params)), "a parameter in no source is refused")
    two = [dict(src[0]), dict(src[1], names="c_c; p_a")]
    ok(any("more than one source" in x for x in problems(two, COLUMNS, params)), "a parameter in two sources is refused")
    ok(any("not in inputs/parameters.csv" in x for x in problems([dict(src[0], names="p_a; p_b; p_z"), src[1]], COLUMNS, params)),
       "a name the table does not have is refused")
    f = make_form(src, params)
    ok([i["key"] for i in f["items"]] == ["src__eq", "q__eq__1", "q__eq__2", "src__cost"], "one entry per source, then its questions")
    ok(all(not i.get("recommended") for i in f["items"]) and "2 questions" in f["intro"], "nothing is chosen; the questions are counted")
    rec = {"answers": {"src__eq": {"value": SEARCH, "comment": "fine"}, "q__eq__1": {"value": "CCSS"}, "q__eq__2": {"value": ""},
                       "src__cost": {"value": WRONG, "comment": "it is 2019 dollars"}}}
    out, c2, done, fa = apply_answers(src, [dict(p) for p in params], cols, rec, "2026-12-13")
    ok(out[0]["status"] == "confirmed" and out[1]["status"] == "confirmed" and out[0]["set_by"].startswith("Lead (source review"),
       "right: every value of the source confirmed, with who, which source and when")
    ok(out[0]["evidence_review"] == "requested by the lead on 2026-12-13" and not out[2].get("evidence_review"), "more data only where asked")
    ok("Which cohort? Lead: CCSS" in out[1]["notes"] and out[1]["notes"].startswith("old ") and "Which year" not in out[1]["notes"],
       "an answer goes into the notes of the source's values; an empty answer adds nothing")
    ok(out[2]["status"] == "placeholder" and "2019 dollars" in out[2]["notes"] and "set_by" not in out[2], "not right: unchanged, the words noted")
    ok(len(fa) == 2 and "wrong or missing: it is 2019 dollars" in fa[1], "what the assistant must act on is listed")
    ok("Not found in it yet" in f["items"][3]["help"] and "C (c_c)" in f["items"][3]["help"] and "Not found" not in f["items"][0]["help"],
       "a source whose value is still a placeholder says so on the form")
    rec2 = {"answers": {"src__eq": {"value": RIGHT}, "src__cost": {"value": RIGHT}}}
    _, _, done2, _ = apply_answers(src, [dict(p) for p in params], cols, rec2, "2026-12-13")
    ok("still placeholders, to find: c_c" in done2[1], "confirming it reports the placeholder still to find")
    again, _, _, _ = apply_answers(src, out, c2, rec, "2026-12-13")
    ok(again[1]["notes"].count("Which cohort? Lead: CCSS") == 1, "asked again, the same note is not written twice")
    eo = [dict(src[0], questions="Apply the Asian trials to Africa, or keep them for a scenario only?"), src[1]]
    ok(any("offers a choice in words" in x for x in problems(eo, COLUMNS, params)), "an either/or question without choices is refused")
    ch = [dict(src[0], questions="Use the Asian trials in Africa? [Apply it as it is / A scenario only] | Is it older or not?"), src[1]]
    fc = make_form(ch, params)
    ok(problems(ch, COLUMNS, params) == [] and fc["items"][1]["type"] == "choice"
       and fc["items"][1]["options"] == ["Apply it as it is", "A scenario only", "Not known"] and fc["items"][1]["label"].endswith("in Africa?")
       and fc["items"][2]["type"] == "text", "choices in brackets make a choice, with Not known; 'or not' is a plain question")
    flagged = [dict(params[0], notes="Lead says something is wrong (2026-12-12): too low"), dict(params[1]), dict(params[2])]
    ff = make_form(src, flagged)
    o3, _, d3, _ = apply_answers(src, [dict(p) for p in flagged], cols, rec2, "2026-12-13")
    ok("You said something is wrong with: A (p_a)" in ff["items"][0]["help"] and o3[0]["status"] == "legacy" and o3[1]["status"] == "confirmed"
       and "NOT confirmed" in d3[0] and "p_a" in d3[0],
       "a value the lead said is wrong is not confirmed by a yes to its source, and the form and the result say so")
    settled = [dict(params[0], notes="Lead says something is wrong (2026-12-12): too low Settled (2026-12-13): range widened"), dict(params[1]), dict(params[2])]
    o4, _, _, _ = apply_answers(src, settled, cols, rec2, "2026-12-13")
    ok(o4[0]["status"] == "confirmed", "once settled, a yes to the source confirms it")
    d = Path(tempfile.mkdtemp()) / "p.csv"
    write(d, out, c2)
    back, bc = read(d)
    ok("evidence_review" in bc and back[0]["status"] == "confirmed", "the table is written back with the new column")
    print("all passed" if not fails else f"{fails} failed")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", choices=("form", "apply"))
    ap.add_argument("--id", default="source-review")
    ap.add_argument("--only", help="ask again about these sources only (their ids, separated by commas), in a form of its own (--id)")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.command:
        ap.print_help()
        return 2
    params, pcols = read(TABLE)
    if not SOURCES.exists() and not with_own_values([], params):
        print(f"Not found: {SOURCES.relative_to(ROOT)}. Write it first: one row per source (see python tools/source_review.py -h).")
        return 2
    sources, scols = read(SOURCES) if SOURCES.exists() else ([], list(COLUMNS))
    sources = with_own_values(sources, params)        # the values the lead gave themselves: one entry, added here, never a row each
    bad = problems(sources, scols, params)
    if bad:
        print("Not done: reports/source-review.csv does not yet cover the parameter table:")
        for b in bad:
            print("  " + b)
        return 2
    path = ROOT / "reports" / "forms" / f"{a.id}.json"
    if a.only:
        want = [x.strip() for x in a.only.split(",") if x.strip()]
        unknown = [x for x in want if x not in {s["id"] for s in sources}]
        if unknown:
            print("Not done: no source with the id " + ", ".join(unknown)); return 2
        if a.id == "source-review":
            print("Not done: a form that asks again needs a name of its own, so the first answers are kept: --id source-review-2"); return 2
    if a.command == "form":
        if a.only:
            sources = [s for s in sources if s["id"] in want]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(make_form(sources, params, a.id, again=True, practice=practice_project(ROOT)), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"Wrote {path.relative_to(ROOT)}: {len(sources)} sources asked again. Open it: python tools/form.py open {a.id}")
            return 0
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(make_form(sources, params, a.id, practice=practice_project(ROOT)), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {path.relative_to(ROOT)}: {len(sources)} sources, {len(params)} values. Open it: python tools/form.py open {a.id}")
        return 0
    rec_path = ROOT / "reports" / "forms" / f"{a.id}.answers.json"
    rec = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else {}
    if not rec.get("done"):
        print(f"Not applied: the lead has not finished the form {a.id} (Done not pressed).")
        return 2
    import kit_common as k
    try:                                               # a form that asked again about some sources applies to those only
        asked = {i["key"][5:] for i in json.loads(path.read_text(encoding="utf-8"))["items"] if i["key"].startswith("src__")}
        sources = [s for s in sources if s["id"] in asked] or sources
    except (OSError, ValueError, KeyError):
        pass
    params, pcols, done, fa = apply_answers(sources, params, pcols, rec, k.now()[:10], practice=practice_project(ROOT))
    write(TABLE, params, pcols)
    if k.log_started():
        k.log_event("did", "Source review applied to inputs/parameters.csv:\n" + "\n".join(done + ["For the assistant: " + x for x in fa]),
                    files="inputs/parameters.csv")
    print("Written to inputs/parameters.csv:")
    for x in done:
        print("  " + x)
    if fa:
        print("For the assistant to act on:")
        for x in fa:
            print("  " + x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
