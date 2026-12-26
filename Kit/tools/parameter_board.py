#!/usr/bin/env python3
"""The parameter dashboard: every value of the model, grouped by type, placed on the approved structure picture, with
where it stands and what comes next.

    python tools/parameter_board.py build            reports/parameter-board.html (also shown live by form.py at /parameters)
    python tools/parameter_board.py check            parameters with no type, or not placed on the picture
    python tools/parameter_board.py form [--group TYPE] [--id ID]   the lead's form: what to do with each parameter (or one type's)
    python tools/parameter_board.py apply [--id ID]  every finished dashboard form not yet applied (or one)
    python tools/parameter_board.py new              the lead's form for the new parameters proposed in reports/new-parameters.csv
    python tools/parameter_board.py wait             in the background: returns when the lead finishes any of them
    python tools/parameter_board.py settle NAME "what was done about what the lead said was wrong"
    python tools/parameter_board.py --self-test

Use it once the model's structure is approved (Gate 2) and the parameter table has its first rows. It reads:
  inputs/parameters.csv   the column `group` gives each parameter's type (population, transmission, effect, progression,
                          mortality, utilities, costs ...); the column `applies_to` places it on the picture: a move
                          "From state → To state", a state, "every state" (or "all states": it then acts in each state
                          of the picture), or several separated by ";". A parameter of the whole cohort or of something
                          outside the picture says so in words ("mothers at birth"): it is listed, marked "not on the
                          picture". Add the column if the table does not have it.
  inputs/structure.csv    the approved structure, drawn as by tools/draw_structure.py.
  inputs/tables.json      only where a project keeps its values, or its structure, in more than one table (one per
                          stage, say). It lists them, each a file in inputs/, and says why:
                            {"parameters": ["parameters.csv", "parameters_stage2.csv"],
                             "structure": ["structure.csv", "structure_stage2.csv"],
                             "why": "stage 2 adds the moves after diagnosis, and its values"}
                          The tables listed are read as one (a later stage's moves start from an earlier stage's end
                          states); each value is written back to its own table, with that table's own columns; new
                          rows go to the first of the list. A list left out is the one table above. A table listed that
                          does not exist stops the tool, naming it. Without the file only inputs/parameters.csv and
                          inputs/structure.csv are read: a table beside them is never merged by the look of its name, as
                          it may be an alternative (inputs/structure_corrected.csv), not a later stage. Other tools read
                          the same tables through table_files() here. A table written back keeps its own line endings.
  reports/forms/, reports/evidence/   where each source review and evidence review stands.

Where each parameter stands (worked out, never typed):
  You said something is wrong   the lead said so in a form and the assistant has not settled it yet (`settle`). It is
                         not confirmed by any form, and not asked about again, until then
  Placeholder            still a placeholder: no source yet, whether or not the lead has given a working value
  To confirm             proposed, not yet confirmed by the lead
  As in the existing model   status `legacy`: the value as it stands in an existing model being audited
  Calibrated             status `calibrated`: fitted by a calibration
  More data asked for    the lead asked for a search; not started
  Being searched         reports/evidence/NAME/ exists, no form yet (tools/evidence_review.py)
  Your review is waiting the evidence form is open for the lead
  Confirmed              confirmed, from the lead's file or after a search
A value as in the existing model, or calibrated, is not counted as waiting for the lead: the lead may still confirm
it, change it or ask for more data on it in its type's form.

The page shows the picture beside the groups: pointing at a parameter lights up its move or state; clicking a move or
state shows only its parameters. Each row says the next step.

On the lead's forms page, clicking a type (or any of its values) opens that type's form, written fresh each time
(`--group TYPE` from the command line). While a type's form is open, or finished and not yet applied, clicking the
type opens that same form again, never a second one beside it; once it is applied, the type's next round is a new
form. A form with nothing to decide is not written: the tool says why (every value of the type is under way already,
or no value has that type). In the background,
`python tools/parameter_board.py wait` tells the assistant when the lead finishes any of them, and `apply` applies
every finished one not applied yet.

form   one entry per parameter, under its type, with what fits where it stands: leave or confirm it, look for (more)
       data, give a paper or data, keep a placeholder for now, or say something is wrong (including its place on the
       picture). A parameter whose evidence review is waiting is left out: that form is open already. One box takes the
       papers or data the lead gives. Recommendations are chosen; the lead changes any of them.
apply  confirm: status confirmed. Look for data: `evidence_review` "requested by the lead on DATE", then
       playbooks/3-evidence.md (tools/evidence_review.py), one parameter at a time. A paper or data, or something wrong:
       in the notes and printed for the assistant, nothing else changed. It refuses while the form is not finished.

Adding a parameter. When a review, a decision or the lead calls for a value the table does not have (a new branch of
care, a split of a cost), the assistant never adds it to inputs/parameters.csv itself. It writes the proposal to
reports/new-parameters.csv: the columns of the parameter table, plus `why` (what calls for it, in a sentence). Each row
needs a name not in the table, a type (group) and a place on the picture (applies_to); a value with its source and range,
or none (a placeholder). `new` checks the rows, then writes the form new-parameters (a later round new-parameters-2 ...):
one entry per proposal, with its type, place, value, source, range and why. The dashboard shows a banner while proposals
wait, and the banner opens the form.
new apply  Add it as proposed (status proposed), or as a placeholder for now (status placeholder, value kept as a
       starting point): the row joins inputs/parameters.csv (or the first table inputs/tables.json lists), set_by "Lead (new parameter)", with a row in decisions.md.
       Do not add it: a row in decisions.md with the lead's reason. Something is wrong: the row stays in
       reports/new-parameters.csv for the assistant to fix and ask again. Settled rows leave that file. A new row is in
       the table only: the assistant then makes the model use it (engine, and the null tests where they set every cost
       or effect), and runs the checks.

Uses only the Python standard library.
"""
import argparse
import csv
import json
import re
import shutil
import sys
import time
import urllib.parse
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
ORDER = ["population", "transmission", "transition", "transitions", "effect", "effects", "progression", "mortality",
         "survival", "utilities", "utility", "dalys", "costs", "cost"]
STATES = {"wrong": "You said something is wrong", "needs": "Placeholder", "confirm": "To confirm", "asked": "More data asked for", "search": "Being searched",
          "you": "Your review is waiting", "legacy": "As in the existing model", "calibrated": "Calibrated", "ok": "Confirmed"}
SETTLED_STATES = ("ok", "legacy", "calibrated")          # not waiting for the lead
NEXT = {"wrong": "I settle what you said and show it to you again",
        "needs": "Give a paper or data, ask me to look for it, or keep it as a placeholder",
        "confirm": "Confirm it, or say what is wrong",
        "asked": "I search, one parameter at a time",
        "search": "I am searching and abstracting the papers",
        "you": "Open its review form",
        "legacy": "Nothing for now: it is the existing model's value; confirm it, or say what is wrong, when you review it",
        "calibrated": "Nothing for now: the calibration fitted it; say if something is wrong",
        "ok": "Nothing, unless you want more data"}
# a practice project makes no search (AGENTS.md, "A practice project is marked as one"): nothing on its page offers one
PRACTICE_NEXT = dict(NEXT, needs="Give a paper or data, or keep it as a placeholder", ok="Nothing")
NEW = "reports/new-parameters.csv"
ADD, ADD_PH, NOT_ADD = ("Add it as proposed", "Add it as a placeholder for now", "Do not add it (say why in the comment)")
LEAVE, CONFIRM, LOOK, MORE, GIVE, KEEP, WRONG = ("Leave it as it is", "Confirm it", "Look for data on it",
                                                 "Look for more data on it", "I am giving a paper or data (in the box below, or say where)",
                                                 "Keep the placeholder for now", "Something is wrong (say what in the comment)")


def example(p):
    """An example of a reply the lead could give for this parameter: one its unit allows."""
    unit = (p.get("unit") or "").strip().lower()
    if unit in ("probability", "proportion", "share", "utility") or unit.startswith(("rate", "prob")) or "qaly" in unit:
        return "0.10, 0.05 to 0.20"
    return "5, 0 to 20"


def read(path):
    if not path.exists():
        return [], []
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        return [{k.strip(): (v or "").strip() for k, v in row.items() if k} for row in r], [c.strip() for c in r.fieldnames or []]


def write(path, rows, cols):
    """Write a table, keeping the line endings and the byte-order mark of the file it replaces (a table whose lines end
    in a line feed never gets Windows line endings). A new file ends its lines with a line feed."""
    end, enc = "\n", "utf-8"
    if path.exists():
        head = path.read_bytes()[:65536]
        cut = head.find(b"\n")
        end = "\r\n" if cut > 0 and head[cut - 1:cut] == b"\r" else "\n"
        enc = "utf-8-sig" if head.startswith(b"\xef\xbb\xbf") else "utf-8"
    with open(path, "w", newline="", encoding=enc) as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore", lineterminator=end)
        w.writeheader()
        w.writerows(rows)


# A project may keep its values in more than one table (one per stage, say), and its structure likewise (a later
# stage's moves starting from an earlier stage's end states). It says so in inputs/tables.json; nothing is merged by the
# look of a file's name, as a table beside another may be an alternative to it (Hodgkin's structure_corrected.csv). The
# board reads the tables listed as one; each value keeps the name of its table (`_table`) and is written back to it,
# with that table's own columns. (First made in the Global Childhood Cancer project.)
TABLES = "inputs/tables.json"


def table_files(root):
    """The project's parameter tables and structure tables: {"parameters": [Path, ...], "structure": [Path, ...]}.
    Without inputs/tables.json: inputs/parameters.csv and inputs/structure.csv, as always (whether or not they exist).
    With it, the tables it lists under "parameters" and under "structure", each a file in inputs/, in order: the first
    of each list is where new rows go. A list the file leaves out is the one table, as without it. Raises ValueError,
    naming the file, when a table listed does not exist or the file cannot be read. Other tools import this function,
    so that every one of them reads the same tables."""
    inp = Path(root) / "inputs"
    out = {"parameters": [inp / "parameters.csv"], "structure": [inp / "structure.csv"]}
    path = Path(root) / TABLES
    if not path.exists():
        return out
    try:
        spec = json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        raise ValueError(f"{TABLES} cannot be read ({e}): it should be like "
                         '{"parameters": ["parameters.csv", "parameters_stage2.csv"], "structure": ["structure.csv"], "why": "..."}')
    if not isinstance(spec, dict):
        raise ValueError(f"{TABLES} should hold lists of tables under \"parameters\" and \"structure\"")
    for kind in ("parameters", "structure"):
        names = spec.get(kind)
        if names is None or names == []:
            continue
        if not isinstance(names, list) or not all(isinstance(n, str) and n.strip() for n in names):
            raise ValueError(f"{TABLES}: \"{kind}\" should be a list of file names in inputs/")
        files = []
        for n in (n.strip() for n in names):
            if Path(n).name != n:
                raise ValueError(f"{TABLES} lists \"{n}\" under \"{kind}\": give the name of a file in inputs/, with no folder")
            if not (inp / n).is_file():
                raise ValueError(f"{TABLES} lists inputs/{n} under \"{kind}\", and there is no such file")
            if inp / n not in files:
                files.append(inp / n)
        out[kind] = files
    return out


def param_tables(root):
    return [x for x in table_files(root)["parameters"] if x.exists()]


def structure_tables(root):
    return [x for x in table_files(root)["structure"] if x.exists()]


def tables_text(root):
    """The parameter tables, named for a message: "inputs/parameters.csv", or each of them."""
    return ", ".join(f"inputs/{x.name}" for x in param_tables(root)) or "inputs/parameters.csv"


def read_params(root):
    rows, cols = [], []
    for path in param_tables(root):
        r, c = read(path)
        for x in r:
            x["_table"] = path.name
        rows += r
        cols += [k for k in c if k not in cols]
    return rows, cols


def write_params(root, rows, added=()):
    """Each value back to its own table (a value with no table: the first parameter table), with that table's own
    columns, and a column of `added` where a value of that table fills it. A table none of whose values changed is left
    as it is."""
    first = table_files(root)["parameters"][0]
    tables = {x.name: x for x in param_tables(root)}
    tables.setdefault(first.name, first)
    for name, path in tables.items():
        old, own = read(path)
        mine = [r for r in rows if r.get("_table", first.name) == name]
        cols = own + [c for c in added if c not in own and any(r.get(c) for r in mine)]
        if path.exists() and cols == own and [[r.get(c, "") for c in own] for r in mine] == [[r.get(c, "") for c in own] for r in old]:
            continue
        write(path, mine, cols or list(dict.fromkeys(k for r in mine for k in r if k != "_table")))


def table_cols(root):
    """{table name: its columns}: a check of a column is made table by table."""
    return {x.name: read(x)[1] for x in param_tables(root)}


def moves(root):
    rows, seen = [], set()
    for path in structure_tables(root):
        here = []
        for r in read(path)[0]:
            if r.get("from_state") and r.get("to_state") and (r["from_state"], r["to_state"]) not in seen:
                here.append(r)
        seen |= {(r["from_state"], r["to_state"]) for r in here}     # a move a later table repeats is drawn once
        rows += here
    states = []
    for r in rows:
        for s in (r["from_state"], r["to_state"]):
            if s not in states:
                states.append(s)
    return rows, states, {f"{r['from_state']} → {r['to_state']}" for r in rows}


EVERY = re.compile(r"(every|each|all|all the|all of the) (health |model |model's )?states?", re.I)


def parts_of(p):
    """The places applies_to gives, each written with the arrow "→"."""
    return [re.sub(r"\s*(->|→)\s*", " → ", x.strip()) for x in (p.get("applies_to") or "").split(";") if x.strip()]


def places(p, states, mvs):
    """(on the picture, in words): each part of applies_to that names a move or a state, and the rest. "every state"
    (or "all states", "each state") puts the value on each state of the picture."""
    on, words = [], []
    for t in parts_of(p):
        if EVERY.fullmatch(t):
            on += [s for s in states if s not in on]
        else:
            (on if t in mvs or t in states else words).append(t)
    return on, words


def stand(root, p):
    name, ev, st = p["name"], p.get("evidence_review") or "", (p.get("status") or "").lower()
    forms = root / "reports" / "forms"
    if (forms / f"evidence-{name}.json").exists() and not ev.startswith("done on"):
        rec = forms / f"evidence-{name}.answers.json"
        done = rec.exists() and json.loads(rec.read_text(encoding="utf-8")).get("done")
        if not done:
            return "you"
    if "requested by the lead" in ev:
        return "search" if (root / "reports" / "evidence" / name).exists() else "asked"
    import kit_common
    if kit_common.open_objection(p.get("notes")):       # the lead's objection comes before anything else is asked of them
        return "wrong"
    if st == "placeholder" or not p.get("value"):
        return "needs"
    if st in ("legacy", "calibrated"):                 # the existing model's value, or a fitted one: not waiting for the lead
        return st
    if st != "confirmed":
        return "confirm"
    return "ok"


def how_confirmed(p):
    ev = p.get("evidence_review") or ""
    if ev.startswith("done on"):
        return "after a search: " + re.sub(r"^done on [\d-]+: \S+;?\s*", "", ev)
    by = p.get("set_by") or ""
    return "from your file" if "source review" in by else (by or "")


NAMES = {"dalys": "DALYs", "qalys": "QALYs"}


def title(g):
    return NAMES.get(g, g[:1].upper() + g[1:])


def grouped(params):
    groups = {}
    for p in params:
        groups.setdefault((p.get("group") or "no type yet").strip().lower(), []).append(p)
    key = lambda g: (ORDER.index(g) if g in ORDER else len(ORDER), g)  # noqa: E731
    return [(g, groups[g]) for g in sorted(groups, key=key)]


def problems(root):
    params, _ = read_params(root)
    tcols = table_cols(root)
    rows, states, mvs = moves(root)
    out = []
    if not rows:
        out.append("inputs/structure.csv has no moves: the picture cannot be drawn")
    for t, c in tcols.items():
        if "applies_to" not in c:
            out.append(f"inputs/{t} has no applies_to column: add it, placing each parameter on a move or state")
    for p in params:
        if not p.get("group"):
            out.append(f"{p['name']}: no type (group)")
        on, words = places(p, states, mvs)
        if "applies_to" in tcols.get(p["_table"], []) and not on and not words:
            out.append(f"{p['name']}: not placed (applies_to is empty)")
        for w in words:
            if "→" in w:
                out.append(f"{p['name']}: \"{w}\" is not a move of the structure")
    return out


CSS = """
:root{--navy:#002856;--blue:#1f6dc9;--ink:#0f1b2e;--mute:#5d6b82;--line:#dfe5ee;--bg:#f4f6fa}
*{box-sizing:border-box}body{margin:0;font-family:"Open Sans",system-ui,sans-serif;color:var(--ink);background:var(--bg)}
header{background:var(--navy);color:#fff;padding:18px 28px}header h1{margin:0;font-size:22px}header p{margin:4px 0 0;opacity:.85;font-size:14px}
.counts{display:flex;gap:10px;flex-wrap:wrap;padding:14px 28px;background:#fff;border-bottom:1px solid var(--line)}
.count{border:1px solid var(--line);border-radius:10px;padding:8px 12px;font-size:13px;cursor:pointer;background:#fff}
.count b{font-size:18px;display:block}.count.on{outline:2px solid var(--blue)}
main{display:grid;grid-template-columns:minmax(560px,1.45fr) minmax(440px,1fr);gap:20px;padding:20px 28px}
.pic{position:sticky;top:12px;align-self:start;background:#fff;border:1px solid var(--line);border-radius:12px;padding:10px;max-height:calc(100vh - 24px);overflow:auto}
.pic svg{width:100%;height:auto}.pic .hint{font-size:12.5px;color:var(--mute);margin:6px 4px}
.pic [data-move],.pic [data-state]{cursor:pointer;transition:all .15s}.pic svg text{pointer-events:none}
.pic .lit{stroke:#d11947!important;stroke-width:4!important}.pic .dim{opacity:.25}
section{background:#fff;border:1px solid var(--line);border-radius:12px;margin-bottom:16px;overflow:hidden}
section h2{margin:0;padding:12px 16px;font-size:16px;background:#e8edf4;border-bottom:1px solid var(--line)}
section h2 span{font-weight:400;color:var(--mute);font-size:13px}section h2[data-go]{cursor:pointer;display:flex;align-items:baseline;gap:8px}
section h2 .go{margin-left:auto;font-size:13px;font-weight:600;text-decoration:none;background:var(--blue);color:#fff;border-radius:8px;padding:4px 10px}
.row[data-go]{cursor:pointer}
.row{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr) minmax(0,1fr);gap:10px;padding:10px 16px;border-bottom:1px solid #dfe5ee;font-size:13.5px}
.row>div{min-width:0;overflow-wrap:anywhere}
.row:last-child{border-bottom:0}.row:hover,.row.lit{background:#fff4d6}
.row .n{font-weight:600}.row .k{color:var(--mute);font-size:12px}.row .v{font-variant-numeric:tabular-nums}
.chip{display:inline-block;border-radius:10px;padding:2px 9px;font-size:12px;font-weight:600;margin-bottom:3px}
.c-needs{background:#f9e3e9;color:#c10f3a}.c-confirm{background:#fff4d6;color:#5b4300}.c-asked{background:#efe6f5;color:#712d91}
.c-wrong{background:#f9e3e9;color:#c10f3a}.c-search{background:#e7f2ff;color:#124da1}.c-you{background:#ffe3cc;color:#a24a00}.c-ok{background:#e3f5ea;color:#0d6b33}
.c-legacy{background:#e8edf4;color:#5d6b82}.c-calibrated{background:#e2f1f5;color:#145a6e}
.off{display:inline-block;border:1px dashed var(--mute);border-radius:8px;padding:0 6px;font-size:11.5px;color:var(--mute)}
.newp{margin:14px 28px 0;padding:10px 14px;border:1px solid #e0a100;background:#fff4d6;border-radius:10px;font-size:14px}
.newp .go{margin-left:8px;font-weight:600;text-decoration:none;background:var(--blue);color:#fff;border-radius:8px;padding:3px 10px}
.hide{display:none}footer{padding:4px 28px 28px;color:var(--mute);font-size:12.5px}
a{color:var(--blue)}
@media(max-width:1000px){main{grid-template-columns:1fr}.pic{position:static}}
"""

JS = """
const rows=[...document.querySelectorAll('.row')],marks=[...document.querySelectorAll('.pic [data-move],.pic [data-state]')];
function at(el){return el.dataset.move||el.dataset.state}
function light(list){marks.forEach(m=>{m.classList.toggle('lit',list.includes(at(m)));m.classList.toggle('dim',list.length&&!list.includes(at(m)))})}
rows.forEach(r=>{const on=JSON.parse(r.dataset.on);r.onmouseenter=()=>light(on);r.onmouseleave=()=>light([])});
document.querySelectorAll('[data-go]').forEach(el=>el.addEventListener('click',ev=>{if(ev.target.closest('a'))return;location.href=el.dataset.go}));
let pick=null,only=null;
function show(){rows.forEach(r=>{const on=JSON.parse(r.dataset.on);const a=!pick||on.includes(pick),b=!only||r.dataset.st===only;r.classList.toggle('hide',!(a&&b))});
 document.querySelectorAll('section').forEach(s=>s.classList.toggle('hide',![...s.querySelectorAll('.row')].some(r=>!r.classList.contains('hide'))));
 document.getElementById('picked').textContent=pick?('Showing the parameters of: '+pick+' (click it again to show all)'):'Point at a parameter to see its place; click a move or a state to show only its parameters.';
 light(pick?[pick]:[])}
marks.forEach(m=>m.onclick=()=>{pick=pick===at(m)?null:at(m);show()});
document.querySelectorAll('.count').forEach(c=>c.onclick=()=>{only=only===c.dataset.st?null:c.dataset.st;document.querySelectorAll('.count').forEach(x=>x.classList.toggle('on',x.dataset.st===only));show()});
show();
"""


def render(root, token=None):
    import draw_structure
    import kit_common
    practice = kit_common.practice_project(root)
    params, _ = read_params(root)
    rows, states, mvs = moves(root)
    heading, what = structure_words(root)
    pic = (draw_structure.svg(rows, heading) if rows
           else "<p>No structure yet (inputs/structure.csv).</p>")
    model = model_name(root)
    stands = {p["name"]: stand(root, p) for p in params}
    counts = {k: sum(1 for v in stands.values() if v == k) for k in STATES}
    link = (lambda f: f'<a href="/f/{f}?t={token}">open it</a>') if token else (lambda f: "in the project's forms")
    out = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
           f"<title>Parameters{' · ' + escape(model) if model else ''}</title><style>{font_face(root, token)}{CSS}</style></head><body>",
           f"<header><h1>Parameters{' · ' + escape(model) if model else ''}</h1>"
           f"<p>{len(params)} values in {len(grouped(params))} types, placed on {what}. Work through them one at a time: "
           + ("confirm what is right and give papers or data where you have them. This is a practice project: no search of the literature is made, and "
              "a value without a source stays a placeholder." if practice else
              "confirm what is right, give papers or data, ask for more data, and review what I find.")
           + (f" <a style='color:#fff' href='/?t={token}'>All forms</a>" if token else
              " This copy is for reading. To confirm or change a value, ask the assistant to open the parameters page of the project.") + "</p></header>",
           new_banner(root, token),
           "<div class='counts'>" + "".join(f"<div class='count' data-st='{k}'><b>{counts[k]}</b>{STATES[k]}</div>" for k in STATES if counts[k]) + "</div>",
           f"<main><div class='pic'>{pic}<p class='hint' id='picked'></p></div><div>"]
    for g, ps in grouped(params):
        n_open = sum(1 for p in ps if stands[p["name"]] not in SETTLED_STATES)
        all_ok = all(stands[p["name"]] == "ok" for p in ps)
        go = (f"/parameters/open?group={urllib.parse.quote(g)}&t={token}" if token else "")
        act = (f"<a class='go' href='{go}'>Review {escape(title(g).lower() if g not in NAMES else title(g))} →</a>" if token
               else "")                                # the page built to a file is read, not worked in: no command beside a heading
        out.append(f"<section><h2{' data-go=' + chr(39) + go + chr(39) if go else ''}>{escape(title(g))} <span>{len(ps)} value{'s' if len(ps) != 1 else ''}"
                   + (f", {n_open} to settle" if n_open else ", all confirmed" if all_ok else ", none waiting for you") + f"</span>{act}</h2>")
        for p in ps:
            k = stands[p["name"]]
            on, words = places(p, states, mvs)
            inside = [escape(t) for t in parts_of(p) if EVERY.fullmatch(t) or t in mvs or t in states]
            where = "; ".join(inside) + (" " if inside and words else "") + "".join(f"<span class='off'>not on the picture: {escape(w)}</span>" for w in words)
            rng = f" ({escape(p.get('low'))} to {escape(p.get('high'))})" if p.get("low") and p.get("high") else ""
            src = escape(p.get("source") or "no source yet")
            nxt = (PRACTICE_NEXT if practice else NEXT)[k] + (f": {link('evidence-' + p['name'])}" if k == "you" else "")
            note = escape(how_confirmed(p)) if k == "ok" else ""
            out.append(f"<div class='row' data-st='{k}' data-on='{escape(json.dumps(on), quote=True)}'" + (f" data-go='{go}' title='Open the form for {escape(title(g))}'" if go else "") + ">"
                       f"<div><div class='n'>{escape(p.get('label') or p['name'])}</div><div class='k'>{escape(p['name'])} · {where or 'not placed yet'}</div></div>"
                       f"<div class='v'>{escape(p.get('value') or '–')} {escape(p.get('unit') or '')}{rng}<div class='k'>{src}</div></div>"
                       f"<div><span class='chip c-{k}'>{STATES[k]}</span><div class='k'>{note or nxt}</div></div></div>")
        out.append("</section>")
    out.append("</div></main><footer>Built from the parameter and structure tables in inputs/ by tools/parameter_board.py. "
               "Click a type, or any of its values, to open its form: what to do with each value of that type.</footer>"
               f"<script>{JS}</script></body></html>")
    return "\n".join(out)


# Where a value stands, in a reader's words (the page of the project's dashboard): the lead's own steps are left out.
READER = {"ok": "Confirmed", "legacy": "As in the existing model", "calibrated": "Calibrated", "confirm": "Proposed, not yet confirmed",
          "needs": "Placeholder: no source yet", "asked": "More data being sought", "search": "More data being sought", "you": "Evidence under review",
          "wrong": "Being corrected"}
READER_COLUMNS = ["name", "label", "group", "value", "unit", "low", "high", "source", "applies_to"]
def options_note(options_on):
    """One plain sentence for beside the picture when the run shown has named options switched on that change moves."""
    names = [str(x).strip() for x in options_on or [] if str(x).strip()]
    if not names:
        return ""
    said = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    return (f"The results on this page come from a run with {'an option' if len(names) == 1 else 'options'} switched on that "
            f"change{'s' if len(names) == 1 else ''} some of these moves ({said}); this picture is drawn from the structure table "
            "and does not show those changes.")


def reader_block(root=ROOT, options_on=None):
    """The structure and every value of the model as one block of the project's dashboard (templates/dashboard-build.py,
    structure_view; drawn by templates/dashboard-template.html): the picture of the structure beside the values by type,
    each value as the parameter tables hold it (inputs/parameters.csv, or those inputs/tables.json lists), with its
    source, where it stands in a reader's words, and its place on the picture. Pointing at a value lights its move or
    state; choosing a move or a state shows only its values, and a value whose applies_to is "every state" (or "all
    states") is shown under each state. For reading: nothing on it opens a form. None where the project has no
    structure yet; a structure with no values yet is shown with its picture and says so. On a narrow screen (a phone)
    the template does not keep the picture in view above the values, so the list has room.

    options_on: the named options switched on in the run whose results the page shows, where they change moves (the
    corrections of an audited model, say), as a list of names, each with a few words on what it does if wanted. The
    builder passes them (structure_view(), reader_block(ROOT, options_on=[...])): this tool cannot tell which run the
    page shows. The picture is then given one plain sentence saying so (class spopt, styled by the template), so that
    a reader does not take the picture for the model behind the results; the names are in `options_on`.

    The block is a table to the dashboard's check (`columns`, `rows` and `from`: compared with the file, downloadable;
    no `from` where the values come from several tables), with, for each row in the same order, `extra`: where it
    stands and its places; `groups` gives the types in the board's order with the rows of each; `counts` how many
    values stand where."""
    import draw_structure
    root = Path(root)
    tables = param_tables(root)
    rows_s, states, mvs = moves(root)
    if not rows_s:
        return None
    raw = []
    for t in tables:
        with t.open(encoding="utf-8") as f:          # read as the dashboard reads a table, so the two can be compared cell by cell
            raw += [r for r in csv.DictReader(f)]

    def num(v):
        try:
            return int(v) if str(v).strip().lstrip("-").isdigit() else float(v)
        except (TypeError, ValueError):
            return v
    params = [{k.strip(): (v or "").strip() for k, v in r.items() if k} for r in raw]
    extra, by_group = [], {}
    for n, p_ in enumerate(params):
        key = stand(root, p_)
        on, words = places(p_, states, mvs)
        extra.append({"key": key, "status": READER[key], "on": on, "off": words})
        by_group.setdefault((p_.get("group") or "no type yet").strip().lower(), []).append(n)
    order = [g for g, _ in grouped(params)]
    pic = draw_structure.svg(rows_s, structure_words(root)[0])
    note = options_note(options_on)
    if note:
        pic = f"<p class='spopt'>{escape(note)}</p>" + pic       # styled by the dashboard's template (.sp .spopt)
    return {"type": "structure", "title": "The model's structure and every value in it",
            "how": "The picture shows the model's states and the moves between them; under it is every value the model uses, as the parameter table "
                   "holds it. Point at a value to light up where it acts. To see only the values of one state or move, click it in the picture or pick "
                   "it in the menu. A button with a count shows only the values at that stage of review.",
            "svg": pic,
            "columns": READER_COLUMNS, "rows": [[num(r.get(c, "")) for c in READER_COLUMNS] for r in raw], "digits": [None] * len(READER_COLUMNS),
            **({"from": {"file": f"inputs/{tables[0].name}", "columns": READER_COLUMNS, "where": {}}} if len(tables) == 1 else {}),
            **({"options_on": [str(x).strip() for x in options_on if str(x).strip()]} if note else {}),
            "extra": extra, "groups": [[title(g), by_group[g]] for g in order],
            "places": states + sorted(mvs),
            "counts": [[k_, READER[k_], sum(1 for e in extra if e["status"] == READER[k_])]
                       for k_ in ("ok", "legacy", "calibrated", "confirm", "needs", "asked", "you", "wrong") if any(e["status"] == READER[k_] for e in extra)]}


def font_face(root, token):
    """The one typeface of every SHEENA page (design/fonts/): from the forms' page when served by it, inside the file
    when written to reports/, so the page looks the same opened either way."""
    f = root / "design" / "fonts" / "OpenSans-latin-wght.woff2"
    if not f.exists():
        return ""
    if token:
        src = f"/font?t={token}"
    else:
        import base64
        src = "data:font/woff2;base64," + base64.b64encode(f.read_bytes()).decode()
    return f"@font-face{{font-family:'Open Sans';src:url({src}) format('woff2');font-weight:300 800}}"


def model_name(root):
    """The model's name as the lead uses it (STATUS.md), or nothing: the page then has no name in its title."""
    import kit_common
    name = kit_common.model_name(root)
    return "" if name == Path(root).name else name


def structure_words(root):
    """The picture's title and the words for the structure. A rebuilt model's structure is described from the earlier
    model, not a choice still waiting for approval, until Gate 2 is signed."""
    if structure_signed(root):
        return "Approved structure", "the approved structure"
    if (root / "legacy").is_dir() and any(p.name != ".DS_Store" for p in (root / "legacy").iterdir()):
        return "Structure of the model as built", "the structure of the model as built (described from the earlier model)"
    return "Structure, not yet approved", "the structure (not yet approved at Gate 2)"


def structure_signed(root):
    """Whether Gate 2 has a signature in sign-off.md (an audit has no Gate 2: its structure is described, not approved)."""
    so = root / "sign-off.md"
    if not so.exists():
        return False
    for line in so.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and cells[0].startswith("2 ") and cells[4]:
            return True
    return False


def new_banner(root, token):
    props, _ = read(root / NEW)
    if not props:
        return ""
    names = ", ".join(escape(p.get("label") or p.get("name", "")) for p in props)
    go = (f"<a class='go' href='/parameters/open?new=1&t={token}'>Review {'them' if len(props) > 1 else 'it'} →</a>" if token
          else "<span>python tools/parameter_board.py new</span>")
    return (f"<div class='newp'><b>{len(props)} new parameter{'s' if len(props) != 1 else ''} proposed, waiting for you:</b> "
            f"{names}. {go}</div>")


def slug(g):
    return re.sub(r"[^a-z0-9]+", "-", g.lower()).strip("-") or "other"


def done_at(root, fid):
    f = root / "reports" / "forms" / f"{fid}.answers.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("done") if f.exists() else None
    except ValueError:
        return None


def form_id(root, given=None, group=None, base=None):
    """The form to use: the given one; else the latest round for this group (or all, or the base given) while it is
    open, or finished and not yet applied, so that a second click never makes a second form beside it; else the next
    round's."""
    if given:
        return given
    base = base or (f"params-{slug(group)}" if group else "parameter-board")
    seen = applied(root)
    n, fid = 1, base
    while done_at(root, fid) and seen.get(fid) == done_at(root, fid):     # finished and applied: the next round is new
        n += 1
        fid = f"{base}-{n}"
    return fid


APPLIED = "reports/forms/.parameter-board-applied.json"


def applied(root):
    """{form: when it was finished} for each dashboard form applied."""
    try:
        return json.loads((Path(root) / APPLIED).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def unapplied(root):
    """Every finished dashboard form not yet applied (by when it was finished), oldest first."""
    forms = root / "reports" / "forms"
    seen = applied(root)
    out = []
    for f in list(forms.glob("parameter-board*.answers.json")) + list(forms.glob("params-*.answers.json")) + list(forms.glob("new-parameters*.answers.json")):
        fid = f.name[:-len(".answers.json")]
        if re.search(r"\.v\d+$", fid):
            continue
        d = done_at(root, fid)
        if d and seen.get(fid) != d:
            out.append((d, fid))
    return [fid for _, fid in sorted(out)]


def mark_applied(root, fid):
    path = root / APPLIED
    seen = applied(root)
    seen[fid] = done_at(root, fid)
    path.write_text(json.dumps(seen, indent=1) + "\n", encoding="utf-8")


def open_group(root, group):
    """Write (or refresh) the form for one type and return its id: what the dashboard opens when a type is clicked.
    Refuses (ValueError, saying why) a form with nothing to decide."""
    fid = form_id(root, group=group)
    spec = make_form(root, fid, group)
    path = root / "reports" / "forms" / f"{fid}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return fid


def make_form(root, fid, group=None):
    """The lead's form for every value, or one type's. Raises ValueError, saying why, when it would hold no value to
    decide on: no such type, no value yet, or every value under way already."""
    import kit_common
    practice_all = kit_common.practice_project(root)
    params, _ = read_params(root)
    want = " ".join((group or "").lower().split())
    items, waiting, found = [], [], False
    for g, ps in grouped(params):
        if group and g != want:
            continue
        found = True
        for p in ps:
            k = stand(root, p)
            if k in ("you", "search", "asked", "wrong"):
                waiting.append(f"{p.get('label') or p['name']} ({STATES[k].lower() if k != 'wrong' else 'you said something is wrong; I am settling it'})")
                continue
            import kit_common
            practice = kit_common.practice_project(root)       # no search is made in a practice project: keeping the placeholder is what is suggested
            opts, rec = {"needs": (([KEEP, GIVE], KEEP) if practice else ([LOOK, GIVE, KEEP], LOOK)),
                         "confirm": ([CONFIRM, GIVE, WRONG] if practice else [CONFIRM, MORE, GIVE, WRONG], CONFIRM),
                         "ok": ([LEAVE, GIVE, WRONG] if practice else [LEAVE, MORE, GIVE, WRONG], LEAVE),
                         "legacy": ([LEAVE, CONFIRM, GIVE, WRONG] if practice else [LEAVE, CONFIRM, MORE, GIVE, WRONG], LEAVE),
                         "calibrated": ([LEAVE, GIVE, WRONG] if practice else [LEAVE, MORE, GIVE, WRONG], LEAVE)}[k]
            rng = f" ({p.get('low')} to {p.get('high')})" if p.get("low") and p.get("high") else ""
            items.append({"key": f"p__{p['name']}", "type": "choice", "other": False, "options": opts, "recommended": rec,
                          "label": f"{title(g)} · {p.get('label') or p['name']} ({p['name']})",
                          "help": f"Now: {p.get('value') or 'no value'} {p.get('unit') or ''}{rng}; source: {p.get('source') or 'none yet'}.\n"
                                  f"On the picture: {'; '.join(parts_of(p)) or 'not placed yet'}.\n"
                                  f"Where it stands: {STATES[k]}" + (f", {how_confirmed(p)}" if k == "ok" else "") + "."})
    if not items:                                      # a form with no entry is never written: the lead would press Done on nothing
        if group and not found:
            have = ", ".join(f"“{g}”" for g, _ in grouped(params))
            raise ValueError(f"no value has the type “{group}”" + (f" (the types are {have})" if have else " (the parameter table has no values yet)"))
        if not params:
            raise ValueError("the parameter table has no values yet")
        raise ValueError(f"nothing to decide {'about ' + want + ' ' if group else ''}for now: every value {'of that type ' if group else ''}is under way "
                         "already (" + "; ".join(waiting) + ")")
    items.append({"key": "files", "type": "files", "label": "Papers or data you are giving", "optional": True,
                  "folder": "inputs/from-lead", "help": "Drop them here, and say in the comment which parameter each is for."})
    intro = ((f"The {title(want).lower() if want not in NAMES else title(want)} values, " if group else "Every parameter of the model, by type, ")
             + "with what fits where each stands. My suggestion is chosen; change any of it. "
             + ("This is a practice project, so no search is made: a value without a source stays a placeholder. " if practice_all else
                "Choose “look for data” only where you want a search: I then take them one at a time, and you review each paper. ")
             + "The dashboard (Parameters, on the forms page) shows each on the structure picture.")
    if waiting:
        intro += " Not asked here, as they are under way already: " + "; ".join(waiting) + "."
    return {"id": fid, "title": f"What to do with each value: {title(want)}" if group else "What to do with each parameter", "intro": intro, "back": "parameters",
            "next": ("I confirm what you confirmed and read what you gave." if practice_all else
                     "I confirm what you confirmed, record what you want searched, and read what you gave. Then the searches, one "
                     "parameter at a time, each with its own review form."), "items": items}


def new_problems(root):
    """What is wrong with the proposals in reports/new-parameters.csv, before the lead sees them."""
    props, _ = read(root / NEW)
    params, _ = read_params(root)
    have = {p["name"] for p in params}
    rows, states, mvs = moves(root)
    out, seen = [], set()
    for p in props:
        n = p.get("name", "").strip()
        if not n:
            out.append("a proposal with no name")
            continue
        if n in have:
            out.append(f"{n}: already in the parameter table" + ("s" if len(param_tables(root)) > 1 else ""))
        if n in seen:
            out.append(f"{n}: proposed twice")
        seen.add(n)
        if not p.get("group"):
            out.append(f"{n}: no type (group)")
        on, words = places(p, states, mvs)
        if not on and not words:
            out.append(f"{n}: not placed (applies_to is empty)")
        out += [f"{n}: \"{w}\" is not a move of the structure" for w in words if "→" in w or "->" in w]
        if not p.get("why"):
            out.append(f"{n}: no why (what calls for it)")
        if p.get("value") and not p.get("source"):
            out.append(f"{n}: a value with no source (give one, or leave the value empty for a placeholder)")
    return out


def new_form(root, fid):
    import kit_common
    practice_new = kit_common.practice_project(root)
    props, _ = read(root / NEW)
    items = []
    for p in props:
        has = bool(p.get("value") and p.get("source"))
        rng = f" ({p.get('low')} to {p.get('high')})" if p.get("low") and p.get("high") else ""
        g = p.get("group", "").lower()
        item = {"key": f"n__{p['name']}", "type": "choice", "other": False, "options": [ADD, ADD_PH, NOT_ADD, WRONG],
                "recommended": ADD if has else ADD_PH,
                "label": f"New · {title(g)} · {p.get('label') or p['name']} ({p['name']})",
                "help": f"Why: {p.get('why')}\n"
                        f"Value: {p.get('value') or 'none yet (a placeholder)'} {p.get('unit') or ''}{rng}; "
                        f"source: {p.get('source') or 'none yet'}" + (f"; {p.get('distribution')}" if p.get("distribution") else "") + ".\n"
                        f"On the picture: {'; '.join(parts_of(p)) or 'not placed'}."}
        if not p.get("value"):                         # the assistant supplies no number: the model runs on the lead's working value
            item["ask"] = {"question": f"No source gives this value yet, and I do not supply one. What should the model run with"
                                       + ("" if practice_new else " until a source is found") + f", and across what range should it be tested? Three numbers: the value, the "
                                       f"lowest and the highest ({p.get('unit') or 'in its unit'}), for example “{example(p)}”. If you "
                                       "would rather not add it, choose that above and write “none”."}
        items.append(item)
    intro = (f"{len(items)} new parameter{'s' if len(items) != 1 else ''} proposed, each with its type, its place on the "
             "structure picture, its value and source (or none yet) and why it is needed. My suggestion is chosen: add it as "
             "proposed where it has a source, as a placeholder where it does not. A placeholder needs a working value from you, "
             "because I do not supply numbers; every result that depends on it says so. Nothing joins the parameter table until you press Done.")
    return {"id": fid, "title": "New parameters", "intro": intro, "back": "parameters",
            "next": "I add what you approved to the parameter table (it then shows on the dashboard), record each decision, "
                    "make the model use the new values and run the checks.", "items": items}


def three_numbers(text):
    """The lead's working value and its range from a reply such as "5, 0 to 20" or "0.01 (0-0.03)": (value, low, high), or
    None unless there are exactly three numbers with low <= value <= high."""
    nums = re.findall(r"(?<![\w.])-?\d[\d,]*\.?\d*(?:[eE]-?\d+)?|(?<![\w.])-?\.\d+", re.sub(r"(?<=\d)\s*[-–]\s*(?=\d)", " to ", text or ""))
    try:
        vals = [float(n.replace(",", "")) for n in nums]
    except ValueError:
        return None
    if len(vals) != 3:
        return None
    v, lo, hi = vals
    return (v, lo, hi) if lo <= v <= hi else None


def open_new(root):
    """Write (or refresh) the form for the proposed new parameters and return its id."""
    bad = new_problems(root)
    if bad:
        raise ValueError("the proposals need fixing first: " + "; ".join(bad))
    if not read(root / NEW)[0]:
        raise ValueError("no new parameters are proposed (reports/new-parameters.csv is empty)")
    fid = form_id(root, base="new-parameters")
    path = root / "reports" / "forms" / f"{fid}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(new_form(root, fid), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return fid


def apply_new(root, rec, today, fid, by="Lead"):
    props, pcols = read(root / NEW)
    first = table_files(root)["parameters"][0]          # new rows join the first parameter table
    params, cols = read(first)
    for c in [c for c in pcols if c != "why"] + ["status", "set_by", "set_on", "notes"]:
        if c not in cols:
            cols.append(c)
    ans = rec.get("answers", {})
    done, for_assistant, left, dec = [], [], [], []
    for p in props:
        a = ans.get(f"n__{p['name']}")
        v, c = (a or {}).get("value") or "", ((a or {}).get("comment") or "").strip()
        why = p.get("why", "")
        working = None
        if v in (ADD, ADD_PH) and not p.get("value"):  # a placeholder runs on the lead's working value, never on one of the assistant's
            working = three_numbers((a or {}).get("reply") or "")
            if not working:
                left.append(p)
                for_assistant.append(f"{p['name']}: the lead approved it but gave no working value I can read "
                                     f"(\"{((a or {}).get('reply') or '').strip() or 'nothing written'}\"); it stays proposed: ask again")
                continue
        if v in (ADD, ADD_PH):
            row = {k: p.get(k, "") for k in cols if k != "why"}
            row.update(status="proposed" if v == ADD else "placeholder", set_by=f"{by} (new parameter)", set_on=today)
            if working:
                row.update(status="placeholder", value=f"{working[0]:g}", low=f"{working[1]:g}", high=f"{working[2]:g}")
                why += f"; working value {working[0]:g} ({working[1]:g} to {working[2]:g}) given by the lead, no source yet"
            row["notes"] = ((p.get("notes") or "") + f" Added {today}: {why}" + (f" Lead: {c}" if c else "")).strip()
            params.append(row)
            done.append(f"{p['name']}: added as {row['status']}")
            dec.append((f"New parameter {p['name']} ({p.get('label')}) added as {row['status']}", "Add it; add as a placeholder; do not add", why + (f"; the lead: {c}" if c else "")))
            for_assistant.append(f"{p['name']}: make the model use it, then run the checks")
        elif v == NOT_ADD:
            done.append(f"{p['name']}: not added")
            dec.append((f"New parameter {p['name']} ({p.get('label')}) not added", "Add it; add as a placeholder; do not add", c or "no reason given"))
        else:
            left.append(p)
            if v == WRONG:
                for_assistant.append(f"{p['name']}: something is wrong: {c or 'no comment given; ask the lead'}")
            else:
                for_assistant.append(f"{p['name']}: not answered; still proposed")
    write(first, params, cols)
    write(root / NEW, left, pcols)
    if dec and (root / "decisions.md").exists():
        with open(root / "decisions.md", "a", encoding="utf-8") as f:
            for d, opts, why in dec:
                f.write(f"| {today} | {d} | {opts} | Form {fid}; {why} | {by} |\n")
    return done, for_assistant


def apply_answers(root, rec, today, by="Lead"):
    params, _ = read_params(root)
    ans = rec.get("answers", {})
    done, for_assistant = [], []
    files = (ans.get("files") or {}).get("value") or []
    fcom = ((ans.get("files") or {}).get("comment") or "").strip()
    for p in params:
        a = ans.get(f"p__{p['name']}")
        if not a:
            continue
        v, c = a.get("value") or "", (a.get("comment") or "").strip()

        def add(t, p=p):
            old = (p.get("notes") or "").strip()
            p["notes"] = old + (" " if old else "") + t
        if v == CONFIRM:
            p.update(status="confirmed", set_by=f"{by} (parameter dashboard)", set_on=today)
            done.append(f"{p['name']}: confirmed")
        elif v in (LOOK, MORE):
            p["evidence_review"] = f"requested by the lead on {today}"
            done.append(f"{p['name']}: search requested")
        elif v == GIVE:
            add(f"The lead is giving a paper or data ({today}){': ' + c if c else ''}.")
            for_assistant.append(f"{p['name']}: the lead is giving a paper or data" + (f": {c}" if c else "") + (f"; files: {', '.join(map(str, files))}" if files else "; no file in the box yet"))
            done.append(f"{p['name']}: paper or data given, for the assistant to read")
        elif v == WRONG:
            add(f"Lead says something is wrong ({today}): {c or 'no comment given'}")
            for_assistant.append(f"{p['name']}: something is wrong: {c or 'no comment given; ask the lead'}")
            done.append(f"{p['name']}: wrong, for the assistant")
        elif v == KEEP:
            add(f"Placeholder kept for now by the lead ({today}).")
        if c and v not in (GIVE, WRONG):
            add(f"Lead's comment ({today}): {c}")
            for_assistant.append(f"{p['name']}: comment: {c}")
    if files and not any("files:" in x for x in for_assistant):
        for_assistant.append(f"files given: {', '.join(map(str, files))}" + (f" ({fcom})" if fcom else ""))
    write_params(root, params, added=["evidence_review"])
    return done, for_assistant


def settle(root, words, log=True):
    """Record what the assistant did about a value the lead said was wrong, so that it can be put to the lead again.
    The value is not confirmed by this: it goes back to "To confirm"."""
    import kit_common as k
    if len(words) < 2 or not " ".join(words[1:]).strip():
        print('Not done: python tools/parameter_board.py settle NAME "what was done"'); return 2
    name, what = words[0], " ".join(words[1:]).strip()
    params, _ = read_params(root)
    p = next((x for x in params if x["name"] == name), None)
    if not p:
        print(f"Not done: no parameter called {name} in {tables_text(root)}."); return 2
    said = k.open_objection(p.get("notes"))
    if not said:
        print(f"Not done: nothing the lead said about {name} is waiting to be settled."); return 2
    p["notes"] = (p.get("notes") or "").strip() + f" {k.SETTLED}{k.now()[:10]}): {what}"
    if (p.get("status") or "").lower() == "confirmed":  # a confirmation made while the objection stood does not stand
        p.update(status="proposed", set_by="", set_on="")
    write_params(root, params)
    if log and k.log_started():
        k.log_event("did", f"Settled what the lead said was wrong with {name} (\"{said}\"): {what}. The value is to confirm again.",
                    files=f"inputs/{p['_table']}")
    print(f"{name}: settled; it now stands as \"To confirm\", and its type's form will ask the lead again.")
    return 0


def browser_checks(ok, block):
    """The reader's view in a browser, drawn by the dashboard's own template, where this copy has the template and
    playwright: choosing a state shows the values that apply to every state; on a phone (390 by 844) the picture is not
    pinned and the list has at least 300 px; the sentence on options is beside the picture. Skipped, and said so,
    otherwise."""
    tpl = next((x for x in (ROOT / "templates" / "dashboard-template.html", ROOT / "dashboard" / "template.html") if x.exists()), None)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sync_playwright = None
    if not tpl or not sync_playwright:
        print("skip  the reader's view in a browser (" + ("no dashboard template here" if not tpl else "playwright is not installed") + ")")
        return
    tokens = ROOT / "design" / "tokens.css"
    data = {"title": "Test", "caution": "Draft for review, not for use in decisions", "state": "Draft", "version": "v1", "fingerprint": "0" * 40, "said": [],
            "views": [{"id": "structure", "title": "Structure and parameters", "source": "s", "depends": "d", "settings": "There are no settings on this tab.",
                       "blocks": [block], "run": None}]}
    page = (tpl.read_text(encoding="utf-8").replace("/*TOKENS*/", tokens.read_text(encoding="utf-8") if tokens.exists() else "")
            .replace("/*DATA*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
    with sync_playwright() as pw:
        br = None
        for channel in (None, "chrome", "msedge"):
            try:
                br = pw.chromium.launch(channel=channel) if channel else pw.chromium.launch()
                break
            except Exception:                          # noqa: BLE001
                continue
        if not br:
            print("skip  the reader's view in a browser (no browser could be started)")
            return
        try:
            p = br.new_page(viewport={"width": 1280, "height": 900})
            p.set_content(page)
            seen = p.evaluate("""() => { const c = document.querySelector('.sp'), s = c.querySelector('.spsel');
              c.querySelector('.sppic [data-state="Well"]').dispatchEvent(new MouseEvent('click', {bubbles: true}));
              return [c.querySelector('.spt').textContent, [...s.options].map(o => o.value), getComputedStyle(c.querySelector('.sptop')).position]; }""")
            ok("1 of 3" in seen[0] and "Well" in seen[1] and seen[2] == "sticky",
               "in the browser: choosing a state with no values of its own shows the value that applies to every state (not 0 of 3); on a wide screen the picture stays pinned")
            p = br.new_page(viewport={"width": 390, "height": 844})
            p.set_content(page)
            p.wait_for_selector(".sp .spr", state="attached")
            got = []
            for tall in (False, True):                  # also with "More room for the picture" pressed
                got.append(p.evaluate("""(tall) => { const c = document.querySelector('.sp'), big = c.querySelector('.spbig');
                  if (tall !== c.classList.contains('tall')) big.click();
                  const top = c.querySelector('.sptop'), row = c.querySelector('.spr'), f = document.querySelector('footer'), box = c.querySelector('.sppic'), o = c.querySelector('.spopt');
                  window.scrollTo(0, 0); const ob = o.getBoundingClientRect(), bb = box.getBoundingClientRect();
                  row.scrollIntoView({block: 'start'});
                  return [getComputedStyle(top).position, f.getBoundingClientRect().top - Math.max(0, top.getBoundingClientRect().bottom),
                          ob.top >= bb.top - 1 && ob.bottom <= bb.bottom + 1 && ob.width <= box.clientWidth + 1 && ob.height > 0]; }""", tall))
            ok(all(g[0] != "sticky" and g[1] >= 300 for g in got),
               f"in the browser, on a phone (390 by 844): the picture is not pinned and the list has at least 300 px ({min(g[1] for g in got):.0f} px)")
            ok(all(g[2] for g in got), "in the browser: the sentence on the options switched on is in the picture's box, whole, on a phone")
        except Exception as e:                         # noqa: BLE001
            ok(False, f"in the browser: the reader's view could not be tried ({str(e).splitlines()[0]})")
        finally:
            br.close()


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
        write(r / "inputs" / "structure.csv", [
            {"from_state": "Well", "to_state": "Sick", "driven_by": "x"}, {"from_state": "Sick", "to_state": "Dead", "driven_by": "y"}],
            ["from_state", "to_state", "driven_by", "strategies"])
        cols = ["name", "label", "group", "value", "unit", "low", "high", "source", "status", "set_by", "notes", "evidence_review"]
        P = lambda **k: dict({"value": "0.1", "status": "confirmed"}, **k)  # noqa: E731
        write(r / "inputs" / "parameters.csv", [
            P(name="c_sick", label="Cost", group="costs"), P(name="p_ill", label="Illness", group="progression"),
            P(name="u", label="Utility", group="", status="placeholder"), P(name="p0", label="Start", group="population", status="proposed")], cols)
        ok(any("no applies_to column" in x for x in problems(r)), "a table with no applies_to column is flagged")
        cols.append("applies_to")
        rows, _ = read(r / "inputs" / "parameters.csv")
        rows[0]["applies_to"], rows[1]["applies_to"], rows[2]["applies_to"], rows[3]["applies_to"] = "Sick", "Well -> Sick", "Sick → Well", "mothers at birth"
        rows[1]["evidence_review"] = "requested by the lead on 2026-12-13"
        rows[0]["set_by"] = "Lead (source review: x.csv)"
        write(r / "inputs" / "parameters.csv", rows, cols)
        pr = problems(r)
        ok(any("u: no type" in x for x in pr) and any("not a move" in x for x in pr) and not any("p0" in x for x in pr),
           "check finds a missing type and a move that is not in the structure; words are allowed")
        st = {p["name"]: stand(r, p) for p in read(r / "inputs" / "parameters.csv")[0]}
        ok(st == {"c_sick": "ok", "p_ill": "asked", "u": "needs", "p0": "confirm"}, "each parameter's state is worked out")
        import kit_common as kc_
        ok(stand(r, {"name": "x", "value": "1", "status": "confirmed", "notes": "Lead says something is wrong (2026-12-14): too high"}) == "wrong"
           and stand(r, {"name": "x", "value": "1", "status": "proposed", "notes": "Lead says something is wrong (2026-12-14): too high Settled (2026-12-14): range widened"}) == "confirm"
           and kc_.open_objection("Lead says something is wrong (2026-12-14): a Settled (2026-12-14): b Lead says something is wrong (2026-12-15): again") == "again",
           "a value the lead said is wrong stands as that, whatever its status, until it is settled; a later objection opens it again")
        (r / "reports" / "evidence" / "p_ill").mkdir(parents=True)
        ok(stand(r, read(r / "inputs" / "parameters.csv")[0][1]) == "search", "a started search shows as being searched")
        (r / "reports" / "forms" / "evidence-p_ill.json").write_text("{}")
        ok(stand(r, read(r / "inputs" / "parameters.csv")[0][1]) == "you", "an open review form shows as waiting for the lead")
        html = render(r, "TOK")
        ok('data-move="Well → Sick"' in html and '"Well → Sick"' in html and "/f/evidence-p_ill?t=TOK" in html,
           "the page tags the picture, places the parameter and links its review")
        ok(html.index(">Population") < html.index(">Progression") < html.index(">Costs"), "types in a fixed order, with capitals")
        ok("not on the picture: mothers at birth" in html and "from your file" in html, "words and how it was confirmed are shown")
        f = make_form(r, form_id(r))
        keys = [i["key"] for i in f["items"]]
        ok(f["id"] == "parameter-board" and "p__p_ill" not in keys and "files" in keys, "the form leaves out what is under way")
        ok(next(i for i in f["items"] if i["key"] == "p__u")["recommended"] == LOOK, "a placeholder: look for data is suggested")
        (r / "decision-problem.md").write_text("| Kind of project | A practice project (teaching) |\n", encoding="utf-8")
        pf = make_form(r, form_id(r))
        ok(next(i for i in pf["items"] if i["key"] == "p__u")["recommended"] == KEEP and not any(LOOK in i.get("options", []) or MORE in i.get("options", []) for i in pf["items"])
           and "look for data" not in pf["intro"].lower() and "search" not in pf["next"].lower() and "ask me to look" not in render(r),
           "in a practice project keeping the placeholder is suggested, and neither the form nor the page offers a search")
        (r / "decision-problem.md").unlink()
        rec = {"done": "x", "answers": {"p__p0": {"value": CONFIRM}, "p__u": {"value": GIVE, "comment": "Smith 2020 table 3"},
                                        "p__c_sick": {"value": WRONG, "comment": "should be per year"}}}
        done, fa = apply_answers(r, rec, "2026-12-14")
        rows = {p["name"]: p for p in read(r / "inputs" / "parameters.csv")[0]}
        ok(rows["p0"]["status"] == "confirmed" and "Smith 2020" in rows["u"]["notes"] and rows["u"]["status"] == "placeholder",
           "confirm writes the status; a paper given changes no value")
        ok(any("per year" in x for x in fa) and any("Smith" in x for x in fa), "what is wrong and what was given go to the assistant")
        (r / "reports" / "forms" / "parameter-board.answers.json").write_text(json.dumps({"done": "x"}))
        ok(form_id(r) == "parameter-board", "a finished form not yet applied is opened again, not a second form beside it")
        ok("/parameters/open?group=costs&amp;t=TOK" in render(r, "TOK") or "/parameters/open?group=costs&t=TOK" in render(r, "TOK"),
           "each type links to its own form")
        try:
            open_group(r, "costs")
            why = ""
        except ValueError as e:
            why = str(e)
        ok("you said something is wrong" in why and not (r / "reports" / "forms" / "params-costs.json").exists(),
           "a value the lead said is wrong is not asked about again until it is settled; a form with no entry is not written, and the tool says why")
        try:
            open_group(r, "nothing")
            why = ""
        except ValueError as e:
            why = str(e)
        ok("no value has the type" in why and "costs" in why and not (r / "reports" / "forms" / "params-nothing.json").exists(),
           "a type no value has gives no (empty) form, and the tool names the types there are")
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            code = settle(r, ["c_sick", "the unit is now per year"], log=False), settle(r, ["c_sick", "again"], log=False), settle(r, ["nobody", "x"], log=False)
        ok(code == (0, 2, 2) and stand(r, {p["name"]: p for p in read(r / "inputs" / "parameters.csv")[0]}["c_sick"]) == "confirm",
           "settle records what was done and the value is to confirm again; nothing to settle, or an unknown name, is refused")
        fid = open_group(r, "costs")
        spec = json.loads((r / "reports" / "forms" / f"{fid}.json").read_text())
        ok(fid == "params-costs" and [i["key"] for i in spec["items"]] == ["p__c_sick", "files"] and "Costs" in spec["title"],
           "a type's form holds only that type's values")
        ok(open_group(r, "costs") == "params-costs", "clicking again opens the same form while it is not finished")
        ok(unapplied(r) == ["parameter-board"], "a finished form not yet applied is found")
        mark_applied(r, "parameter-board")
        ok(form_id(r) == "parameter-board-2", "once applied, the next round gets a form of its own")
        (r / "reports" / "forms" / "params-costs.answers.json").write_text(json.dumps({"done": "y", "answers": {}}))
        ok(unapplied(r) == ["params-costs"] and open_group(r, "costs") == "params-costs" and not (r / "reports" / "forms" / "params-costs-2.json").exists(),
           "clicking a type again after its form is finished, before it is applied, opens that form, not a second one (params-cost-2 beside params-cost)")
        mark_applied(r, "params-costs")
        ok(unapplied(r) == [] and open_group(r, "costs") == "params-costs-2",
           "applied forms are not applied twice; a type's next round, once its form is applied, is a new form")
        # adding a parameter
        (r / "decisions.md").write_text("| Date | Decision | Options considered | Reason | Decided by |\n|---|---|---|---|---|\n")
        ncols = ["name", "label", "group", "value", "unit", "low", "high", "distribution", "source", "applies_to", "why"]
        write(r / NEW, [dict(name="c_sick", label="dup", group="costs", applies_to="Sick", why="w"),
                        dict(name="p_home", label="Home", group="population", applies_to="Sick → Nowhere", why="")], ncols)
        bad = new_problems(r)
        ok(any("c_sick: already" in x for x in bad) and any("not a move" in x for x in bad) and any("no why" in x for x in bad),
           "proposals are checked: a name already used, a move not in the structure, no why")
        try:
            open_new(r)
            ok(False, "a faulty proposal does not reach the lead")
        except ValueError:
            ok(True, "a faulty proposal does not reach the lead")
        write(r / NEW, [dict(name="c_home", label="Home cost", group="costs", value="7", unit="USD", low="5", high="12",
                             source="Seaman 2020", applies_to="Sick", why="births at home cost more"),
                        dict(name="p_home", label="Home births", group="population", applies_to="mothers at birth", why="splits the cost"),
                        dict(name="p_x", label="X", group="costs", applies_to="Sick", why="maybe"),
                        dict(name="p_y", label="Y", group="costs", applies_to="Sick", why="maybe"),
                        dict(name="p_z", label="Z", group="costs", applies_to="Sick", why="maybe")], ncols)
        fid = open_new(r)
        spec = json.loads((r / "reports" / "forms" / f"{fid}.json").read_text())
        recs = {i["key"]: i["recommended"] for i in spec["items"]}
        ok(fid == "new-parameters" and recs == {"n__c_home": ADD, "n__p_home": ADD_PH, "n__p_x": ADD_PH, "n__p_y": ADD_PH, "n__p_z": ADD_PH}
           and spec.get("back") == "parameters", "the form: added as proposed with a source, as a placeholder without; back to the dashboard")
        asks = {i["key"]: "ask" in i for i in spec["items"]}
        ok(asks == {"n__c_home": False, "n__p_home": True, "n__p_x": True, "n__p_y": True, "n__p_z": True},
           "a proposal with no value asks the lead for a working value and its range; one with a sourced value does not")
        ok(example({"unit": "probability"}) == "0.10, 0.05 to 0.20" and example({"unit": "QALY per year"}).startswith("0.10") and example({"unit": "US$"}) == "5, 0 to 20",
           "the example reply offered for a new value is one its unit allows (not 5 for a probability)")
        ok(three_numbers("5, 0 to 20") == (5, 0, 20) and three_numbers("0.01 (0-0.03)") == (0.01, 0, 0.03) and three_numbers("1,200 from 800 to 2,000") == (1200, 800, 2000)
           and three_numbers("about 5") is None and three_numbers("5, 10 to 20") is None and three_numbers("none") is None,
           "a working value is read only as three numbers with the value inside its range")
        ok("1 new parameter" not in render(r, "TOK") and "5 new parameters proposed" in render(r, "TOK")
           and "/parameters/open?new=1&t=TOK" in render(r, "TOK"), "the dashboard shows a banner that opens the form")
        rec = {"done": "z", "answers": {"n__c_home": {"value": ADD}, "n__p_home": {"value": ADD_PH, "reply": "0.2, 0.1 to 0.4"},
                                        "n__p_x": {"value": NOT_ADD, "comment": "not needed", "reply": "none"},
                                        "n__p_y": {"value": WRONG, "comment": "wrong state"}, "n__p_z": {"value": ADD_PH, "reply": "not sure"}}}
        (r / "reports" / "forms" / f"{fid}.answers.json").write_text(json.dumps(rec))
        ok("new-parameters" in unapplied(r), "a finished new-parameters form is found for apply")
        done, fa = apply_new(r, rec, "2026-12-15", fid)
        rows = {p["name"]: p for p in read(r / "inputs" / "parameters.csv")[0]}
        left = [p["name"] for p in read(r / NEW)[0]]
        dm = (r / "decisions.md").read_text()
        ok(rows["c_home"]["status"] == "proposed" and rows["p_home"]["status"] == "placeholder" and "p_x" not in rows
           and "p_y" not in rows and rows["c_home"]["set_by"] == "Lead (new parameter)" and rows["c_home"]["applies_to"] == "Sick",
           "approved rows join the table with their status; declined and wrong ones do not")
        ok(left == ["p_y", "p_z"] and "p_x (X) not added" in dm and "not needed" in dm and "c_home (Home cost) added as proposed" in dm,
           "the wrong one stays proposed for the assistant; each decision is recorded")
        ok((rows["p_home"]["value"], rows["p_home"]["low"], rows["p_home"]["high"]) == ("0.2", "0.1", "0.4") and "given by the lead" in rows["p_home"]["notes"]
           and "p_z" not in rows and any("p_z" in x and "no working value" in x for x in fa),
           "a placeholder joins the table with the lead's working value and range; without one it stays proposed and the assistant asks again")
        ok(any("make the model use it" in x for x in fa) and any("wrong state" in x for x in fa), "the assistant is told what to do next")
        mark_applied(r, fid)                            # as `apply` does
        ok(form_id(r, base="new-parameters") == "new-parameters-2", "the next proposals get a form of their own")
        ok(json.loads((r / "reports" / "forms" / "params-costs-2.json").read_text()).get("back") == "parameters",
           "dashboard forms lead back to the dashboard")
        b = reader_block(r)
        with (r / "inputs" / "parameters.csv").open(encoding="utf-8") as f:
            names = [x["name"] for x in csv.DictReader(f)]
        ok(b["type"] == "structure" and [x[0] for x in b["rows"]] == names and len(b["extra"]) == len(names) and "<svg" in b["svg"] and "data-state" in b["svg"]
           and sorted(i for _, idx in b["groups"] for i in idx) == list(range(len(names))) and sum(c[2] for c in b["counts"]) == len(names)
           and all(set(e["on"]) <= set(b["places"]) for e in b["extra"]) and all(e["status"] in READER.values() for e in b["extra"]),
           "the block for the project's dashboard holds every value once, in the table's order, with its type, its place and where it stands in a reader's words")
        ok("form" not in json.dumps({k_: v for k_, v in b.items() if k_ != "svg"}).lower().replace("from", "") and "/f/" not in b["svg"],
           "the block is for reading: nothing in it opens a form")
        (r / "empty").mkdir()
        (r / "empty" / "inputs").mkdir()
        ok(reader_block(r / "empty") is None, "a project with no structure has no such block")
        shutil.copy(r / "inputs" / "structure.csv", r / "empty" / "inputs" / "structure.csv")
        e = reader_block(r / "empty")
        ok(e and e["rows"] == [] and e["groups"] == [] and "<svg" in e["svg"], "a structure with no values yet is shown with its picture and no values")
        (r / "empty" / "legacy").mkdir()
        (r / "empty" / "legacy" / "old.R").write_text("x <- 1\n")
        ok(structure_words(r / "empty")[0] == "Structure of the model as built" and "not yet approved" not in reader_block(r / "empty")["svg"],
           "a rebuilt model's structure is not called unapproved")
        # a table written back keeps its own line endings
        nl = r / "endings"
        (nl / "inputs").mkdir(parents=True)
        (nl / "reports" / "forms").mkdir(parents=True)
        shutil.copy(r / "inputs" / "structure.csv", nl / "inputs" / "structure.csv")
        (nl / "inputs" / "parameters.csv").write_bytes(b"name,group,value,source,status,applies_to\nq,costs,1,S,proposed,Sick\n")
        apply_answers(nl, {"answers": {"p__q": {"value": CONFIRM}}}, "2026-01-01")
        lf = (nl / "inputs" / "parameters.csv").read_bytes()
        (nl / "inputs" / "parameters.csv").write_bytes(b"\xef\xbb\xbfname,group,value,source,status,applies_to\r\nq,costs,1,S,proposed,Sick\r\n")
        apply_answers(nl, {"answers": {"p__q": {"value": CONFIRM}}}, "2026-01-01")
        crlf = (nl / "inputs" / "parameters.csv").read_bytes()
        ok(b"\r\n" not in lf and b",confirmed," in lf and crlf.count(b"\r\n") == 2 and crlf.startswith(b"\xef\xbb\xbf") and b",confirmed," in crlf,
           "a table written back keeps its own line endings: one with line feeds gets no Windows line endings, one with Windows line endings keeps them")
        # values as in an existing model, and calibrated ones
        lg = r / "legacy"
        (lg / "inputs").mkdir(parents=True)
        (lg / "reports" / "forms").mkdir(parents=True)
        shutil.copy(r / "inputs" / "structure.csv", lg / "inputs" / "structure.csv")
        write(lg / "inputs" / "parameters.csv", [
            {"name": "a", "group": "mortality", "value": "0.1", "source": "the model", "status": "legacy", "applies_to": "Sick"},
            {"name": "b", "group": "mortality", "value": "0.2", "source": "fit", "status": "Calibrated", "applies_to": "Well → Sick"},
            {"name": "c", "group": "costs", "value": "3", "source": "S", "status": "proposed", "applies_to": "Sick"}],
            ["name", "group", "value", "source", "status", "applies_to"])
        st = {p["name"]: stand(lg, p) for p in read_params(lg)[0]}
        html = render(lg, "TOK")
        spec = make_form(lg, "x", "mortality")
        a_item = next(i for i in spec["items"] if i["key"] == "p__a")
        rb = reader_block(lg)
        ok(st == {"a": "legacy", "b": "calibrated", "c": "confirm"} and "c-legacy'>As in the existing model<" in html and "c-calibrated'>Calibrated<" in html
           and "2 values, none waiting for you" in html and "1 value, 1 to settle" in html and a_item["recommended"] == LEAVE and CONFIRM in a_item["options"]
           and [e["status"] for e in rb["extra"]] == ["As in the existing model", "Calibrated", "Proposed, not yet confirmed"],
           "a value as in the existing model (legacy) and a calibrated one each have a state of their own, not counted as waiting for the lead")
        # several parameter tables and several structure tables, read as one where inputs/tables.json lists them
        m = r / "multi"
        (m / "inputs").mkdir(parents=True)
        (m / "reports" / "forms").mkdir(parents=True)
        cols1 = ["name", "label", "group", "value", "unit", "source", "status", "applies_to", "notes"]
        cols2 = ["name", "label", "group", "value", "unit", "source", "status", "applies_to", "notes", "own_column"]
        scols = ["from_state", "to_state", "driven_by", "strategies"]
        write(m / "inputs" / "structure.csv", [{"from_state": "Well", "to_state": "Sick", "driven_by": "x", "strategies": ""}], scols)
        write(m / "inputs" / "structure_stage2.csv", [{"from_state": "Sick", "to_state": "Dead", "driven_by": "y", "strategies": ""}], scols)
        write(m / "inputs" / "structure_corrected.csv", [{"from_state": "Well", "to_state": "Cured", "driven_by": "z", "strategies": ""}], scols)
        write(m / "inputs" / "parameters.csv", [{"name": "p_sick", "group": "progression", "value": "0.1", "source": "S", "status": "proposed", "applies_to": "Well → Sick"}], cols1)
        write(m / "inputs" / "parameters_stage2.csv", [
            {"name": "p_dead", "group": "late mortality", "value": "0.2", "source": "S", "status": "proposed", "applies_to": "Sick → Dead", "own_column": "kept"},
            {"name": "c_all", "group": "costs", "value": "9", "source": "S", "status": "proposed", "applies_to": "every state", "own_column": ""}], cols2)
        ok([x["name"] for x in read_params(m)[0]] == ["p_sick"] and moves(m)[2] == {"Well → Sick"},
           "without inputs/tables.json only inputs/parameters.csv and inputs/structure.csv are read, as before: no table is merged by its name")
        tj = m / "inputs" / "tables.json"
        tj.write_text(json.dumps({"parameters": ["parameters.csv", "parameters_stage2.csv"], "structure": ["structure.csv", "structure_stage2.csv"],
                                  "why": "stage 2 adds the moves after illness"}))
        ok(problems(m) == [] and moves(m)[2] == {"Well → Sick", "Sick → Dead"} and [x["name"] for x in read_params(m)[0]] == ["p_sick", "p_dead", "c_all"],
           "with inputs/tables.json the stages it lists are read as one; an alternative structure it does not list (structure_corrected.csv, as in Hodgkin) is not merged")
        fid = open_group(m, "late mortality")
        ok(fid == "params-late-mortality" and [i["key"] for i in json.loads((m / "reports" / "forms" / f"{fid}.json").read_text())["items"]] == ["p__p_dead", "files"],
           "a type whose name has a space, kept in the second table, opens its own form with its values")
        before1 = (m / "inputs" / "parameters.csv").read_bytes()
        apply_answers(m, {"answers": {"p__p_dead": {"value": CONFIRM, "comment": ""}}}, "2026-01-01")
        r2, c2 = read(m / "inputs" / "parameters_stage2.csv")
        ok([x["name"] for x in r2] == ["p_dead", "c_all"] and r2[0]["status"] == "confirmed" and r2[0]["own_column"] == "kept" and c2 == cols2,
           "an answer about a value of the second table is written to that table, with its own columns")
        ok((m / "inputs" / "parameters.csv").read_bytes() == before1, "the first table, none of whose values changed, is left exactly as it was")
        b2 = reader_block(m)
        ok(b2 and len(b2["rows"]) == 3 and "from" not in b2, "the dashboard block holds the values of both tables, and names no single file to compare with")
        ok(b2["extra"][2]["on"] == ["Well", "Sick", "Dead"] and places({"applies_to": "All states"}, ["A", "B"], set())[0] == ["A", "B"]
           and "data-on='[&quot;Well&quot;, &quot;Sick&quot;, &quot;Dead&quot;]'" in render(m, "TOK"),
           "a value that applies to every state (or all states) is placed on each state, so choosing any state shows it")
        ok("spopt" not in b2["svg"], "with no option on, the reader's view says nothing of options")
        b3 = reader_block(m, options_on=["C1 (excess only)", "C2"])
        ok("options switched on that change some of these moves (C1 (excess only) and C2)" in b3["svg"] and b3["options_on"] == ["C1 (excess only)", "C2"]
           and b3["svg"].index("spopt") < b3["svg"].index("<svg"),
           "where the run shown has named options on, one sentence beside the picture says so")
        dc = ROOT / "templates" / "dashboard-check.py"
        if dc.exists():                                 # the dashboard's check reads the same tables and places as the board
            import importlib.util
            spec_ = importlib.util.spec_from_file_location("dashboard_check_test", dc)
            mod = importlib.util.module_from_spec(spec_)
            spec_.loader.exec_module(mod)
            mod.ROOT = m
            page_of = lambda blk: {"views": [{"id": "structure", "blocks": [blk]}]}  # noqa: E731
            stale = json.loads(json.dumps(b2))
            stale["extra"][2].update(on=[], off=["every state"])
            ok(mod.structure_check(page_of(b2)) == [] and any("place of a value" in x for x in mod.structure_check(page_of(stale))),
               "the dashboard's check agrees with the board on several tables and on every state, and still fails a value placed otherwise")
        else:
            print("skip  the dashboard's check (no templates/dashboard-check.py here)")
        rows_ = read_params(m)[0] + [{"name": "p_new", "group": "costs", "value": "1"}]
        write_params(m, rows_)
        ok([x["name"] for x in read(m / "inputs" / "parameters.csv")[0]] == ["p_sick", "p_new"] and len(read(m / "inputs" / "parameters_stage2.csv")[0]) == 2,
           "a new row goes to the first table listed")
        tj.write_text(json.dumps({"parameters": ["parameters.csv", "parameters_stage9.csv"]}))
        try:
            read_params(m)
            why = ""
        except ValueError as e:
            why = str(e)
        ok("inputs/parameters_stage9.csv" in why and "no such file" in why, "a table listed in inputs/tables.json that does not exist is refused, naming it")
        tj.write_text(json.dumps({"parameters": ["parameters.csv", "parameters_stage2.csv"], "structure": ["structure.csv", "structure_stage2.csv"]}))
        browser_checks(ok, b3)
    print("all passed" if not fails else f"{fails} failed")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", choices=("build", "check", "form", "new", "apply", "wait", "settle"))
    ap.add_argument("words", nargs="*", help="for settle: the parameter's name, then what was done")
    ap.add_argument("--id")
    ap.add_argument("--group", help="one type only (as in the group column)")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.command:
        ap.print_help()
        return 2
    try:
        table_files(ROOT)
    except ValueError as e:
        print(f"Not done: {e}.")
        return 2
    if a.command == "wait":                            # in the background: told when the lead finishes any dashboard form
        while not unapplied(ROOT):
            time.sleep(3)
        print("The lead has finished: " + ", ".join(unapplied(ROOT)) + ". Next: python tools/parameter_board.py apply")
        return 0
    if a.command == "settle":
        return settle(ROOT, a.words)
    if a.command == "new":
        try:
            fid = open_new(ROOT)
        except ValueError as e:
            print(f"Not done: {e}")
            return 2
        print(f"Wrote reports/forms/{fid}.json. Open it: python tools/form.py open {fid} (or the banner on the dashboard)")
        return 0
    bad = problems(ROOT)
    if a.command == "check":
        print("\n".join(bad) if bad else "Every parameter has a type and a place.")
        return 1 if bad else 0
    if a.command == "build":
        out = ROOT / "reports" / "parameter-board.html"
        out.write_text(render(ROOT), encoding="utf-8")
        print(f"Written: {out.relative_to(ROOT)}" + (f" ({len(bad)} to fix: python tools/parameter_board.py check)" if bad else ""))
        return 0
    if a.command == "form":
        if bad:
            print("Not done: fix these first, so the lead sees every parameter in its place:")
            print("\n".join("  " + b for b in bad))
            return 2
        try:
            fid = open_group(ROOT, a.group) if a.group and not a.id else form_id(ROOT, a.id)
            path = ROOT / "reports" / "forms" / f"{fid}.json"
            if not (a.group and not a.id):
                spec = make_form(ROOT, fid, a.group)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        except ValueError as e:
            print(f"Not written: {e}.")
            return 2
        n = len(json.loads(path.read_text(encoding="utf-8"))["items"]) - 1
        print(f"Wrote {path.relative_to(ROOT)}: {n} parameters. Open it: python tools/form.py open {fid}")
        return 0
    ids = [a.id] if a.id else unapplied(ROOT)
    if not ids:
        print("Nothing to apply: no dashboard form finished since the last apply.")
        return 2
    import kit_common as k
    for fid in ids:
        rec_path = ROOT / "reports" / "forms" / f"{fid}.answers.json"
        rec = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else {}
        if not rec.get("done"):
            print(f"Not applied: the lead has not finished the form {fid} (Done not pressed).")
            return 2
        done, fa = (apply_new(ROOT, rec, k.now()[:10], fid) if fid.startswith("new-parameters") else apply_answers(ROOT, rec, k.now()[:10]))
        mark_applied(ROOT, fid)
        if k.log_started():
            k.log_event("did", f"Parameter dashboard form {fid} applied:\n" + "\n".join(done + ["For the assistant: " + x for x in fa]),
                        files=tables_text(ROOT))
        print(f"{fid}: " + (f"written to {tables_text(ROOT)}:" if done else f"no change to {tables_text(ROOT)}."))
        for x in done:
            print("  " + x)
        if fa:
            print("  For the assistant to act on:")
            for x in fa:
                print("    " + x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
