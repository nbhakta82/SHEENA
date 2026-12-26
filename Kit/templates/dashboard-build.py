#!/usr/bin/env python3
"""Build the dashboard, one self-contained page (design/dashboard.md). A starter from the kit: write the project's views
in views() below; the page, its look and its check come with it.

    python dashboard/build.py          writes the page (reports/dashboard.html, or `page` in publish.json)

The page reads only what this script puts in its data block: every number comes from a result file, a register or the
methods text, and a table built with table() records the file and columns it came from, so
checks/full/30_dashboard.py can read the file again and compare. The data block carries the fingerprint of the files
it was built from (tools/publish.py publishes only a page whose fingerprint is that of the last full check) and the
version it will be saved as.

Blocks a view can hold (each with a title that says what it shows and one sentence on how to read it):
    table(title, how, file, columns, where=None, digits=None, labels=None, scale=None, run=None)
                                                                             rows read from a CSV file; scale={"share": 100} shows a share as a
                                                                             percentage (the check compares after scaling; the download holds
                                                                             what is shown); a value named in PLAIN is shown in plain words
    lines(title, how, x, series, xlabel, ylabel, digits=2, run=None)         lines over x; series = [(name, ys), ...]; a missing y is a gap
    hbars(title, how, rows, xlabel, base=None, digits=0, baselabel=None, run=None)
                                                                             a tornado; rows = [(input, answer at its low end, at its high end), ...]:
                                                                             only the inputs that move the answer are drawn, the low and high ends
                                                                             in two colours with a key, and it says how many others change nothing
    bars(title, how, rows, xlabel, base=None, baselabel=None, digits=0, run=None)
                                                                             one value for each row, from zero; rows = [(label, value), ...]; a
                                                                             base line's value is in its key, and no value label is crossed by it
    scatter(title, how, series, xlabel, ylabel, digits=0, run=None)          points; series = [(name, [(x, y), ...]), ...]
    cards(items, run=None)                                                   headline numbers; items = [(label, value, digits, unit), ...];
                                                                             a value in words ("dominates") is set in small type
    html(title, text_md, contents=False)                                     text written in Markdown (the methods, with a line of links to its sections)
    glossary_block(title, how)                                               the words of GLOSSARY with their meanings
Every number of a card or a chart is read with read(file, column, where) or value(row, column) for a row of
rows(file, where): the block records where each was read (read_from: file, row, column) and the check reads it there
again (the lead's decision 6). A number worked out in the build has no such place: write it into a file first, or name
the block in UNTRACED_ALLOWED in the check, with the reason. A missing value (None, or NaN as pandas gives it) is
written as null and drawn as "no value"; the build stops on an infinite number, naming its block: NaN or Infinity in
the data block is read by Python and not by a browser, and the page would be blank. run="name" (a run in
runs/run-log.csv) shows the size of the run beside the block ("From a run of 100,000 simulated patients"): give it to
every block of a view whose blocks come from runs of different sizes (DB-62; the check fails one left out).
A number inside a sentence (a title, a "how" line, the hero, the band) is written with said(value): the check fails on
a count or a rate that was typed.
A result table that is not a run's (a validation table, a fit) is read from the place the record of results names,
k.of_record(quantity) (reports/results-of-record.csv), never from a path typed here: an older file beside the newer
one passes every other test. A table a script wrote for the page says what it was made from, made_from(file, source).
    hero(plain, bold, text, buttons)                                         the first view's question in large type; buttons = [(label, view id), ...]
    heading(title, how="")                                                   a line between sections ("The base case (fixed)", "Selected scenario")
    selected(key, {option value: block, ...})                                the block that the setting `key` chooses (nest one in another for two settings)
A long text read one section at a time (the methods, say) is opt-in. Its sections are the options of a setting
setting(key, label, options, kind="menu"), each option (value, label, [], group): the panel draws it as a list of contents,
under one "All ..." button on a phone. Each place a section fills is one selected(key, {section: block or None, ...}); put in
the places contents(key, title, groups), pager(key, order, here) and related([(words, "view?setting=value"), ...]). A setting
placed on the page, setting(..., place="page") with picker(key, label) at the top of the view, is not drawn in the panel.

A view is view(id, title, source=, depends=depends_on(id), blocks=[...], settings=, run=).
    source    where its numbers come from, said once (the side panel)
    depends   depends_on(id): the open findings and placeholders this view's numbers depend on (SHORT and VIEW_FINDINGS below)
    run       run_pill(run name), or (kind, words) with kind full, psa, audit or live: the kind of run, as a pill
    settings  a sentence when the view has none, or a list of setting(key, label, options, note=): selects in the side
              panel under "Reset all". Each option is (value, label, [(name, value), ...]): the pairs are the values that
              define the option, shown read-only under the select. A setting must change something on its view (the
              check tests it), and its note says what every option holds fixed that the model cannot see
              (design/dashboard.md, "The settings panel"). Results that do not follow the setting go under a heading
              that says they are fixed. A view whose settings are a sentence has no settings column: one line above
              it says where its numbers come from, and opens.

The footer's state of the work, its DRAFT tag and, once the lead signs one, its caution are read from the signed Gate 5
record (reports/release.md, release_state()), never typed: "Released: v12, 16 Dec 2026" names the version released, and
a later version keeps the DRAFT tag. The tabs are in groups (GROUPS: the results, then the evidence and methods), a View
menu on a phone; each strategy has one colour on every chart (COLOURS); PLAIN gives plain words for the names files
carry; GLOSSARY gives the words a reader may not know, opened by a tap or the keyboard.
"""
import base64, csv, datetime, json, math, re, sys
from pathlib import Path

# the project folder: found from this file's place, so a trial copy of the builder in a deeper folder (work/) still builds
ROOT = next((p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").exists() and (p / "tools").is_dir()), Path(__file__).resolve().parents[1])
KIT_DESIGN = ROOT / "design"
sys.path.insert(0, str(ROOT / "tools"))
import kit_common as k

SAID = []                                          # the numbers written into sentences with said(), so the check can tell them from typed ones
MADE_FROM = {}                                     # for a table a script wrote for the page: the result files it was made from (made_from())


def said(value, digits=0):
    """A number for a sentence (a title, a "how" line, the hero, the band): said(n_patients) gives "500,000" and records
    the value in the page's data, so the check knows it was read and not typed. A count or a rate typed straight into a
    sentence fails the check (checks/full/30_dashboard.py, "numbers in sentences"). Read `value` from its file first."""
    SAID.append(float(value))
    return f"{float(value):,.{digits}f}"


# ---------------------------------------------------------------- settings for the project
TITLE = k.model_name()                                                              # the name the lead uses, not the folder's
SUBTITLE = ""                                                                       # one line under the title: the strategies, the population, the kind of model
CAUTION = "Estimates for discussion, not for clinical decisions or quotation"      # the lead's wording; shown once, in the footer. A Caution row in the signed release (reports/release.md) replaces it
STATE = None                                                                        # the state of the work, in the footer. None: read from the signed Gate 5 (release_state()); your own few words only to override it
DRAFT = None                                                                        # the word DRAFT at the start of the footer. None: shown unless this is the version Gate 5 released (release_state())
PILL = ""                                                                           # what the page is, beside the title ("Audit of the 2020 model"); empty: the state
BAND = ""                                                                           # under the header: which model, how many simulated people, which setting
AUDIT_VIEW = "audit"                                                                # the view the footer's count of open findings links to, if the page has it
NO_SETTINGS = "There are no settings on this tab; it shows logged runs exactly as they were run."
# The tabs in groups, a thin line between them: [(title, [view id, ...]), ...], every view in one group. Empty: the
# results first, then the evidence and methods (the views named in EVIDENCE_VIEWS). On a phone the groups are the View menu's.
GROUPS = []
EVIDENCE_VIEWS = ("model", "methods", "structure", "audit", "ai", "evidence")
# Plain words on screen for the names the files carry: {"p_ill": "Chance of falling ill"}. Tables keep the file's values
# (the check compares them with the file) and show these words; chart labels and series names are written with them.
PLAIN = {}
# One colour for each strategy on every chart, by its name (after PLAIN): {"Usual care": "var(--navy)", "Drug B": "var(--red)"}.
# A series not named here is given a colour of its own the first time it appears, the same on every chart of the page.
COLOURS = {}
# Words a reader may not know, each with its meaning: [("QALY", "Quality-adjusted life-year: ..."), ...]. The first time a
# word appears in a view's sentences it can be opened by a tap or the keyboard; glossary_block() lists them all.
GLOSSARY = []
DEFAULTS = {}                                                                       # a setting's starting value, by key; a setting not named here starts at its first option
STRUCTURE_OPTIONS_ON = []                                                           # the named options switched on in the runs this page shows (["C1 (excess only)"]); empty for a model with none. Said beside the structure picture: otherwise a reader takes the picture for the model of the results
# Each open finding in a few words, for the side panels, by its number in reports/findings-register.csv: {"4": "price of
# drug B"}. The build stops while an open finding has no entry, so the panels cannot fall behind the register.
SHORT = {}
# The open findings each view's numbers depend on, by the view's id: {"overview": ["4", "19"], "audit": "all"}. A view
# not named here names every open finding. The build stops when a view names a finding that is no longer open. This
# mapping is the assistant's reading of each finding: put it to the lead (Gate 5 confirms the views).
VIEW_FINDINGS = {}


def views():
    """The views of the page, in order. Replace these examples with the views the lead chose (design/dashboard.md,
    "Views to choose from"); the lead confirms them at Gate 5."""
    out = []
    base_dir = run_folder("base case", "runs/base")          # where the latest base case in use wrote its tables
    base = ROOT / base_dir / "results.csv"
    if base.exists():
        cols = next(csv.reader(base.open(encoding="utf-8")))
        out.append(view("overview", "Overview", source=f"The base case ({base_dir}/results.csv)", depends=depends_on("overview"), settings=NO_SETTINGS,
                        blocks=[table("Results of the base case", "One row for each strategy.", f"{base_dir}/results.csv", cols)]))
    sc_dir = run_folder("scenarios", "runs/scenarios")
    sc = ROOT / sc_dir / "results.csv"
    cols = next(csv.reader(sc.open(encoding="utf-8")), []) if sc.exists() else []
    if "scenario" in cols:                         # an example of a setting: the scenario chosen in the panel drives the table
        names = list(dict.fromkeys(r["scenario"] for r in csv.DictReader(sc.open(encoding="utf-8"))))
        sets = list(csv.DictReader((ROOT / "inputs/scenarios.csv").open(encoding="utf-8"))) if (ROOT / "inputs/scenarios.csv").exists() else []
        scenario = setting("scenario", "Scenario", [(n, n, [(r["setting"], r["value"]) for r in sets if r["scenario"] == n]) for n in names],
                           note="A scenario changes only the settings listed under it; everything else is the base case's.")
        out.append(view("scenarios", "Scenarios", source=f"The scenarios ({sc_dir}/results.csv)", depends=depends_on("scenarios"), settings=[scenario], blocks=[
            heading("Selected scenario", "Chosen in the settings panel."),
            selected("scenario", {n: table(f"Results of the scenario: {n}", "One row for each strategy.", f"{sc_dir}/results.csv",
                                           [c for c in cols if c != "scenario"], where={"scenario": n}) for n in names})]))
    out.append(view("model", "Model and data", source="The methods text and the parameter table", depends=depends_on("model"), settings=NO_SETTINGS,
                    blocks=[html("Methods", (ROOT / "reports/methods/methods.md").read_text(encoding="utf-8")
                                 if (ROOT / "reports/methods/methods.md").exists() else "No methods text yet.", contents=True),
                            table("Every input", "Each input with its value, source and status.", "inputs/parameters.csv",
                                  ["name", "label", "value", "unit", "source", "status"])]))
    sv = structure_view()                          # the view every dashboard has (design/dashboard.md, "The structure and its values"); after the methods: the lead's tab order
    if sv:
        out.append(sv)
    ai = ai_view()                                 # the view every dashboard has (design/dashboard.md, "How AI was used")
    if ai:
        out.append(ai)
    return out
# ---------------------------------------------------------------- end of settings


def structure_view(vid="structure", title="Structure and parameters"):
    """The view every dashboard has: the picture of the model's structure beside every value in it, by type, each with
    its source and where it stands. A reader points at a value to see where it acts, and chooses a state or a move to
    see only its values. Built by tools/parameter_board.py (reader_block) from inputs/structure.csv and
    inputs/parameters.csv, or the tables inputs/tables.json lists; the check compares it with the files. The options
    named in STRUCTURE_OPTIONS_ON are said beside the picture, as the picture does not show what they change: without
    that sentence a reader takes the picture for the model of the results. None while the project has no structure.
    Keep it in views() when the views are replaced with the lead's own."""
    sys.path.insert(0, str(ROOT / "tools"))
    import parameter_board
    block = parameter_board.reader_block(ROOT, options_on=STRUCTURE_OPTIONS_ON)
    if not block:
        return None
    tables = parameter_board.table_files(ROOT)
    said = lambda paths: ", ".join(f"inputs/{x.name}" for x in paths)  # noqa: E731
    return view(vid, title, source=f"The structure ({said(tables['structure'])}) and the parameter table{'s' if len(tables['parameters']) > 1 else ''} "
                                   f"({said(tables['parameters'])}), as they stand in this version",
                depends=depends_on(vid), settings="There are no settings on this tab; it shows the structure and the inputs as the project's files hold them.",
                blocks=[block])


def ai_view(vid="ai", title="How AI was used"):
    """The view every dashboard has on the use of AI: five lines in short, who checked the AI's work, the lead's own
    statements once Gate 5 is signed, and where the full report is. Built by tools/ai_use_report.py (dashboard_text)
    from the project's records; it holds no result of the model. The first block carries the fingerprint of the signed
    release it was built from, so the check can tell a page built before the signature. None in a project whose tools
    are older than that report. Keep it in views() when the views are replaced with the lead's own."""
    try:
        import ai_use_report
    except ImportError:
        return None
    t = ai_use_report.dashboard_text(ROOT)
    blocks = [html("In short", t["short"]), html("Who checked the AI's work", t["checked"]), html("The lead's statements, and the full report", t["report"])]
    blocks[0]["release"] = t["release"]
    return view(vid, title, source="The project's own records (the activity log, the signatures, the validation report, the signed release), as they stood when this page was built",
                depends="This tab shows no result of the model: it says how AI was used in making it, and who checked.",
                settings="There are no settings on this tab.", blocks=blocks)


def view(vid, title, source, depends, blocks, settings=NO_SETTINGS, run=None):
    return {"id": vid, "title": title, "source": source, "depends": depends, "settings": settings, "blocks": blocks, "run": run}


def setting(key, label, options, note="", kind=None, place=None):
    """A select in the side panel. options = [(value, label, [(name, value), ...], group), ...]; the pairs are shown under the
    select for the chosen option; `group` (optional) heads the options that follow it, in a list of contents or a picker.
    `note` says what every option holds fixed. For a long text read one section at a time (the notes at the top say how):
    kind="menu": the setting is navigation (the sections), drawn as a list of contents and not as a select;
    place="page": the choice is made on the page, by a picker(key, ...) block beside what it changes, and not in the panel."""
    return {"key": key, "label": label, "note": note, **({"kind": kind, "one": label[:-1] if label.endswith("s") else label} if kind else {}), **({"place": place} if place else {}),
            "options": [[str(o[0]), str(o[1]), [[str(a), str(b)] for a, b in (o[2] if len(o) > 2 else [])]] + ([str(o[3])] if len(o) > 3 and o[3] else []) for o in options]}


def selected(key, variants):
    """The block that follows the setting `key`: one block for each of the setting's option values; None where an option has
    nothing to show in this place (a long text has one `selected` for each place that some of its sections fill)."""
    return {"type": "selected", "key": key, "variants": {str(v): b if b is not None else {"type": "none"} for v, b in variants.items()}}


def contents(key, title, groups, how=""):
    """Cards for the sections of a long text, one line each: groups = [(group heading, [(value, label, one line), ...]), ...],
    the values being options of the menu setting `key`. A card opens its section."""
    return {"type": "contents", "key": key, "title": title, "how": how, "groups": [[g, [list(x) for x in items]] for g, items in groups]}


def pager(key, order, here):
    """Previous and Next under a section: order = [(value, label), ...] of the menu setting `key` in reading order; here = the value shown."""
    i = [v for v, _ in order].index(here)
    return {"type": "pager", "key": key, "prev": list(order[i - 1]) if i else None, "next": list(order[i + 1]) if i + 1 < len(order) else None}


def related(links, title="See also"):
    """A row of links to other views or sections: links = [(words, address), ...], an address being a view's id with the
    choices it sets ("scenarios?scenario=lower%20price"). The check fails a link to a view or a choice that is not there."""
    return {"type": "related", "title": title, "links": [list(x) for x in links]}


def picker(key, label, note=""):
    """The select of a setting placed on the page (setting(..., place="page")), in a box at the top of its view; the values
    that define the chosen option stand beside it."""
    return {"type": "picker", "key": key, "label": label, "note": note}


def hero(plain, bold, text, buttons=()):
    return {"type": "hero", "plain": plain, "bold": bold, "text": text, "buttons": [list(b) for b in buttons]}


def heading(title, how=""):
    return {"type": "heading", "title": title, "how": how}


def bars(title, how, rows, xlabel, base=None, baselabel=None, digits=0, run=None):
    """One value for each row, from zero; rows = [(label, value), ...]. A value read with value() or read() records where
    it was read; a negative value is drawn in red with its value; a base line's value is written in its key, and a value
    label it would cross is moved past it. A row with no value (None, NaN) is drawn as "no value"."""
    n, trace = _numbers()
    b = {"type": "bars", "title": title, "how": how, "rows": [[words(r[0]), n(r[1], f"rows.{i}.1")] for i, r in enumerate(rows)], "xlabel": xlabel,
         "base": n(base, "base"), "baselabel": baselabel, "digits": digits}
    return _finish(b, trace, run)


def _run_row(run):
    r = next((x for x in csv.DictReader((ROOT / "runs/run-log.csv").open(encoding="utf-8")) if x["run"] == run), None)
    if r is None:
        raise SystemExit(f"no run called {run} in runs/run-log.csv")
    return r


def run_size(run):
    """The size of a run, from its row in runs/run-log.csv, in words with its numbers recorded as read: "250,000 simulated
    patients", or "1,000 draws of 5,000 simulated patients". A block given run= shows it as "From a run of ..." (DB-62)."""
    r = _run_row(run)
    count = lambda v: said(int(float(v)))      # noqa: E731
    p, d = (r.get("patients") or "").strip(), (r.get("draws") or "").strip()
    if d:
        return f"{count(d)} draws" + (f" of {count(p)} simulated patients" if p else "")
    return f"{count(p)} simulated patients" if p else f"the run {run}"


def run_folder(analysis, default=None):
    """The output folder of the latest run in use of one kind of analysis ("base case", "scenarios", "one-way",
    "probabilistic"), from runs/run-log.csv, so that a view reads what the analyses wrote whatever the run was called
    (base-v3, base-after-fix); `default` where no such run is recorded yet. Where the record of results
    (reports/results-of-record.csv) has a row for the analysis, its folder is read instead, and a later run is said."""
    log = ROOT / "runs/run-log.csv"
    runs = [r for r in csv.DictReader(log.open(encoding="utf-8"))] if log.exists() else []
    live = [r for r in runs if (r.get("analysis") or "").strip().lower() == analysis and (r.get("status") or "").strip() not in k.RUN_STATUSES
            and (r.get("output_folder") or "").strip()]
    latest = live[-1]["output_folder"].strip().rstrip("/") if live else None
    if any(r.get("quantity", "").lower() == analysis for r in k.results_of_record(ROOT)):
        folder = k.of_record(analysis, root=ROOT)
        folder = folder.rsplit("/", 1)[0] if (ROOT / folder).is_file() else folder
        if latest and k.record_place(latest) != folder:
            print(f"NOTE  dashboard/build.py: the page shows the {analysis} of record, {folder}; a later run in use, {latest}, is not on it. "
                  f"When the lead signs that run, write its folder into {k.RECORD}.")
        return folder
    return latest or default


def made_from(file, *sources):
    """Say which result files a table of the page was made from, where a script writes a table for the page and the page
    reads that one: made_from("reports/dashboard-data/limits.csv", k.of_record("limits of the refit")). The check then
    holds the sources, not the table, to the record of results. The script reads each source through k.of_record(), so
    that the file said here is the file it read. Returns `file`, for table() or rows()."""
    gone = [x for x in sources if not (ROOT / x).is_file()]
    if gone or not sources:
        raise SystemExit(f"made_from(\"{file}\"): name the files it was made from; not there: {', '.join(gone) or 'none named'}")
    MADE_FROM[file] = [k.record_place(x) for x in sources]
    return file


def run_pill(run, kind="full"):
    """The kind of run behind a view, for the pill in its side panel, from the run's row in runs/run-log.csv."""
    r = _run_row(run)
    count = lambda v: said(int(float(v)))      # noqa: E731  read from the run log, and recorded as read: the check does not take a small number on trust
    if (r.get("draws") or "").strip():
        return ("psa", f"Uncertainty analysis: {count(r['draws'])} draws" + (f" of {count(r['patients'])} simulated patients" if (r.get("patients") or "").strip() else ""))
    return (kind, f"{count(r['patients'])} simulated patients for each strategy" if (r.get("patients") or "").strip() else f"Run {run}")


def num(v):
    """A cell of a file as the page holds it: a whole number, a number, or the text. A cell a computer wrote as a missing
    number (nan, inf) is None, written as null and drawn as "no value": NaN in the data block makes the page blank in a
    browser, while Python reads it. An empty cell stays empty. The check reads the file with the same rule."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return v if math.isfinite(v) else None
    try:
        x = int(v) if str(v).strip().lstrip("-").isdigit() else float(v)
    except (TypeError, ValueError):
        return v
    return x if math.isfinite(x) else None


class Num(float):
    """A number read from a file by value() or read(): it keeps where it was read (file, row, column), so a card or a
    chart given it records the place (read_from), and the check reads the number there again. Arithmetic gives a plain
    number: a number worked out in the build has no place in a file, and the check says so."""
    def __new__(cls, x, src):
        o = float.__new__(cls, x)
        o.src = src
        return o


_FILES = {}


def rows(file, where=None):
    """The rows of `file` (a CSV in the project) where each column of `where` has its value, each a dict that knows its
    file and row, for value(): [(r["strategy"], value(r, "cost")) for r in rows("runs/base/results.csv")]."""
    if file not in _FILES:
        with (ROOT / file).open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            _FILES[file] = (reader.fieldnames or [], list(reader))
    head, all_ = _FILES[file]
    gone = [c for c in (where or {}) if c not in head]
    if gone:
        raise SystemExit(f"rows: {file} has no column {', '.join(gone)}")
    return [dict(r, _file=file, _row=i) for i, r in enumerate(all_) if all(r.get(c) == str(v) for c, v in (where or {}).items())]


def value(row, column):
    """The number in one column of a row of rows(), recorded with its place; None where the cell is empty or nan."""
    if column not in _FILES[row["_file"]][0]:
        raise SystemExit(f"value: {row['_file']} has no column {column}")
    x = num(row[column])
    if x is None or x == "":
        return None
    if isinstance(x, str):
        raise SystemExit(f"value: {row['_file']}, row {row['_row'] + 2}, column {column} holds \"{x[:40]}\", not a number")
    return Num(x, (row["_file"], row["_row"], column))


def read(file, column, where=None):
    """One number of a file: the column of the one row where each column of `where` has its value. read("runs/base/results.csv",
    "cost", {"strategy": "Drug B"}). The build stops when no row or more than one row matches."""
    found = rows(file, where)
    if len(found) != 1:
        raise SystemExit(f"read: {len(found)} rows of {file} where {where}; one was expected")
    return value(found[0], column)


def _numbers():
    """n(x, place) for the numbers of a card or a chart, and the record of where each was read (read_from)."""
    trace = {}

    def n(x, place):
        if x is None:
            return None
        if isinstance(x, str):
            try:
                x = float(x)
            except ValueError:
                raise SystemExit(f"{place}: \"{x[:40]}\" is not a number")
        if isinstance(x, float) and math.isnan(x):        # a missing value (None, or NaN as pandas gives it): null, drawn as "no value"
            return None
        if isinstance(x, Num):
            trace[place] = list(x.src)
            return float(x)
        return x
    return n, trace


def _finish(b, trace, run):
    if trace:
        b["read_from"] = trace
    if run:
        b["size"] = run_size(run)
    return b


def words(x):
    """Plain words for a name a file carries (PLAIN), for a label on screen."""
    return PLAIN.get(str(x), x) if isinstance(x, str) else x


def table(title, how, file, columns, where=None, digits=None, labels=None, scale=None, run=None):
    """Rows of `file` (a CSV in the project), the named columns, optionally only rows where column == value for each
    item of `where`. `digits` maps a column to its rounding on screen and `scale` to a display scale ({"share": 100}
    shows a share as a percentage: say so in its label); the data keep the value as written, and the download holds what
    the screen shows. A value of the file named in PLAIN is shown in plain words. The build stops on a column the file
    does not have: shown as empty cells, it would pass the check, which compares empty with empty."""
    with (ROOT / file).open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        found = list(reader)
        head = reader.fieldnames or []
    gone = [c for c in list(columns) + list(where or {}) if c not in head]
    if gone:
        raise SystemExit(f"table '{title}': {file} has no column {', '.join(gone)}")
    out = [[num(r.get(c, "")) for c in columns] for r in found if all(r.get(c) == v for c, v in (where or {}).items())]
    b = {"type": "table", "title": title, "how": how, "columns": labels or columns, "rows": out, "digits": [(digits or {}).get(c) for c in columns],
         "scale": [(scale or {}).get(c) for c in columns], "show": {v: PLAIN[v] for row in out for v in row if isinstance(v, str) and v in PLAIN},
         "from": {"file": file, "columns": columns, "where": where or {}}}
    return _finish(b, {}, run)


def lines(title, how, x, series, xlabel, ylabel, digits=2, run=None):
    """Lines over x; series = [(name, ys), ...]. Each series has its strategy's colour (COLOURS); a missing y is a gap."""
    n, trace = _numbers()
    b = {"type": "lines", "title": title, "how": how, "x": [num(v) for v in x],
         "series": [{"name": words(name), "y": [n(y, f"series.{i}.y.{j}") for j, y in enumerate(ys)]} for i, (name, ys) in enumerate(series)],
         "xlabel": xlabel, "ylabel": ylabel, "digits": digits}
    return _finish(b, trace, run)


def hbars(title, how, rows, xlabel, base=None, digits=0, baselabel=None, run=None):
    """A tornado: rows = [(input, answer with the input at its low end, at its high end), ...], from the base case to each
    end, the low end and the high end in two colours with a key. Only the inputs that move the answer are drawn; the
    chart says how many others change nothing (DB-68)."""
    def same(a, z):
        return a is not None and z is not None and abs(float(a) - float(z)) <= 1e-12 * max(1.0, abs(float(a)), abs(float(z)))
    clean = lambda x: None if x is None or (isinstance(x, float) and math.isnan(x)) else x      # noqa: E731
    moves = [r for r in rows if not ((same(clean(r[1]), base) and same(clean(r[2]), base)) if base is not None else same(clean(r[1]), clean(r[2])))]
    n, trace = _numbers()
    b = {"type": "hbars", "title": title, "how": how, "rows": [[words(r[0]), n(r[1], f"rows.{i}.1"), n(r[2], f"rows.{i}.2")] for i, r in enumerate(moves)],
         "xlabel": xlabel, "base": n(base, "base"), "baselabel": baselabel, "digits": digits, "still": len(rows) - len(moves)}
    return _finish(b, trace, run)


def scatter(title, how, series, xlabel, ylabel, digits=0, run=None):
    n, trace = _numbers()
    b = {"type": "scatter", "title": title, "how": how,
         "series": [{"name": words(name), "points": [[n(p[0], f"series.{i}.points.{j}.0"), n(p[1], f"series.{i}.points.{j}.1")] for j, p in enumerate(pts)]}
                    for i, (name, pts) in enumerate(series)], "xlabel": xlabel, "ylabel": ylabel, "digits": digits}
    return _finish(b, trace, run)


def cards(items, run=None):
    """Headline numbers; items = [(label, value, digits, unit), ...]. A value in words ("dominates") is set in small type;
    None or NaN is "no value"."""
    n, trace = _numbers()
    b = {"type": "cards", "items": [{"label": a, "value": v if isinstance(v, str) else n(v, f"items.{i}.value"), "digits": c, "unit": d}
                                    for i, (a, v, c, d) in enumerate(items)]}
    return _finish(b, trace, run)


def glossary_block(title="Words used on this page", how="Each word and what it means here."):
    """The words of GLOSSARY, each with its meaning, as a card (on the model view, say)."""
    return {"type": "glossary", "title": title, "how": how}


def slug(text):
    return "h-" + re.sub(r"[^a-z0-9]+", "-", re.sub(r"[*`]", "", text).lower()).strip("-")


def html(title, text_md, contents=False):
    """Text written in Markdown. A first heading that repeats the card's title ("Methods", or "Methods: the model's name"
    under a card called Methods) is left out, so the title is not shown twice. contents=True starts the text with a line
    of links to its sections (its second-level headings), as playbooks/7-report.md asks of the methods: a link moves the
    page and the focus to its section."""
    lines_ = text_md.lstrip().splitlines()
    first = re.sub(r"^#{1,4}\s+", "", lines_[0]).strip().lower() if lines_ and re.match(r"^#{1,4}\s+", lines_[0]) else None
    if first is not None and (first == title.strip().lower() or first.startswith(title.strip().lower() + ":")):
        text_md = "\n".join(lines_[1:])
    heads = re.findall(r"^## (.+)$", re.sub(r"<!--.*?-->", "", text_md, flags=re.S), flags=re.M)
    out = md(text_md)
    if contents and len(heads) > 1:
        esc = lambda s: re.sub(r"[*`]", "", s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")      # noqa: E731
        out = ('<p class="toc"><b>Contents:</b> ' + " ".join(f'<a href="#{slug(h.strip())}" data-jump>{esc(h.strip())}</a>' for h in heads)
               + "</p>\n" + out)
    return {"type": "html", "title": title, "html": out}


def picture(path, caption):
    """A picture of the project, inside the page. The path is from the project folder, or from the folder of the
    methods text. The build stops on a picture that is not there: a page must not show a broken picture or its markup."""
    import base64
    kinds = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
    for base in (ROOT, ROOT / "reports" / "methods", ROOT / "reports"):
        f = (base / path).resolve()
        if f.is_file() and ROOT.resolve() in f.parents and f.suffix.lower() in kinds:
            data = base64.b64encode(f.read_bytes()).decode("ascii")
            cap = caption.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            return (f"<figure><img alt=\"{cap.replace(chr(34), '&quot;')}\" src=\"data:{kinds[f.suffix.lower()]};base64,{data}\">"
                    + (f"<figcaption>{cap}</figcaption>" if cap else "") + "</figure>")
    raise SystemExit(f"The text names a picture that is not in the project, or is not an .svg, .png or .jpg: {path}")


def md(text):
    """A small Markdown to HTML: headings (each with an id, for the contents line), paragraphs, lists, tables, code, and a
    picture on a line of its own (![caption](reports/structure-NAME.svg): the file is put inside the page, since the page
    loads nothing, and shown at its drawn size in a box that scrolls). Writes no links (the methods text links to no
    other file); HTML comments are dropped."""
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    inline = lambda s: re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", re.sub(r"`([^`]+)`", r"<code>\1</code>", esc(s)))
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    out, para, lst, tab, code = [], [], [], [], None
    def flush():
        nonlocal para, lst, tab
        if para: out.append("<p>" + inline(" ".join(para)) + "</p>"); para = []
        if lst: out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in lst) + "</ul>"); lst = []
        if tab:
            rows = [[c.strip() for c in r.strip("|").split("|")] for r in tab if not re.match(r"^\|[\s\-:|]+\|$", r)]
            out.append("<div class='tw'><table>" + "".join("<tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{inline(c)}</{'th' if i == 0 else 'td'}>"
                       for c in r) + "</tr>" for i, r in enumerate(rows)) + "</table></div>"); tab = []
    for line in text.splitlines():
        if line.startswith("```"):
            if code is None: flush(); code = []
            else: out.append("<pre>" + esc("\n".join(code)) + "</pre>"); code = None
            continue
        if code is not None: code.append(line); continue
        m = re.match(r"^(#{1,4})\s+(.*)", line)
        if m: flush(); h = min(len(m.group(1)) + 1, 5); out.append(f"<h{h} id=\"{slug(m.group(2).strip())}\">{inline(m.group(2))}</h{h}>"); continue
        if line.startswith("|"): tab.append(line); continue
        m = re.match(r"^!\[([^\]]*)\]\(([^()\s]+)\)\s*$", line.strip())
        if m: flush(); out.append(picture(m.group(2), m.group(1))); continue
        if "![" in line:
            raise SystemExit(f"A picture must be on a line of its own, written ![what it shows](path), and this line is not: {line.strip()[:90]}")
        if re.match(r"^\s*[-*]\s+", line): lst.append(re.sub(r"^\s*[-*]\s+", "", line)); continue
        if not line.strip(): flush(); continue
        para.append(line.strip())
    flush()
    return "\n".join(out)


def open_findings():
    """The numbers of the findings that are open in reports/findings-register.csv (their text where the register has no number)."""
    reg = ROOT / "reports/findings-register.csv"
    if not reg.exists() or not reg.stat().st_size:
        return []
    return [(r.get("n") or "").strip() or (r.get("finding") or r.get("id") or "").strip() for r in csv.DictReader(reg.open(encoding="utf-8"))
            if (r.get("status") or "").strip().lower() == "open"]


def depends_on(vid):
    """What a view's numbers depend on, for its side panel: the open findings that touch this view, each in a few words
    (SHORT), and the placeholder inputs. Naming every open finding on every view tells a reader nothing, so
    VIEW_FINDINGS says which findings each view depends on; a view it does not name is given them all. The build stops
    while an open finding has no words in SHORT. A finding named in VIEW_FINDINGS that the lead has since closed is left
    out, with a note: closing a finding at a gate is not a reason for the page to stop building (one project's build
    and check both failed the moment the lead closed one)."""
    ops = open_findings()
    missing = [n for n in ops if n not in SHORT]
    if missing:
        raise SystemExit(f"dashboard/build.py: the open findings {', '.join(missing)} have no words in SHORT. Add a few words for each "
                         "(what the finding is about), so the side panels can name it.")
    names = VIEW_FINDINGS.get(vid, "all")
    names = ops if names == "all" else [str(n) for n in names]
    stale = [n for n in names if n not in ops]
    if stale:
        print(f"NOTE  dashboard/build.py: VIEW_FINDINGS names the findings {', '.join(stale)} for the view {vid}, which are no longer open "
              "in reports/findings-register.csv: left out of the view's panel. Take them out of VIEW_FINDINGS when convenient.")
        names = [n for n in names if n in ops]
    ph = [r["name"] for r in csv.DictReader((ROOT / "inputs/parameters.csv").open(encoding="utf-8"))
          if (r.get("status") or "").strip().lower() == "placeholder"]
    sc = ROOT / "inputs/scenarios.csv"
    ph_sc = sorted({f"{r['scenario']} ({r['setting']})" for r in csv.DictReader(sc.open(encoding="utf-8"))
                    if (r.get("source") or "").strip().lower().startswith("placeholder")}) if sc.exists() and sc.stat().st_size else []
    parts = ["These results depend on the open " + ("findings " if len(names) > 1 else "finding ") + "; ".join(f"{n} ({SHORT[n]})" for n in names) + "."
             if names else "No open finding affects these results."]
    parts.append(f"Placeholder inputs: {', '.join(ph)}." if ph else "No input is a placeholder.")
    if ph_sc:                                        # a scenario's value with no source is a placeholder too
        parts.append(f"Placeholder values in scenarios: {', '.join(ph_sc)}.")
    return " ".join(parts)


def release_state():
    """(state, draft, caution) read from the signed Gate 5 record (reports/release.md), never typed (DB-61). Before it is
    signed as a release: "Draft", with the DRAFT tag. Signed: "Released: v12, 16 Dec 2026" (the version its Release row
    names and the day of the signature), with no DRAFT tag on the page of that version; a later version keeps the tag and
    says which version was released. A Caution row in the signed record (the lead's words for the released results)
    replaces CAUTION. STATE, DRAFT and CAUTION above stay as overrides; the check still fails a page that claims a
    release the record does not hold."""
    if not k.released():
        return "Draft", True, None
    v = re.search(r"\bv\d+\b", k.release_row("Release"))
    m = re.search(r"^Approved by:.*?Date:\s*(\d{4}-\d{2}-\d{2})", (ROOT / "reports/release.md").read_text(encoding="utf-8"), re.M)
    day = ""
    if m:
        try:
            d = datetime.date.fromisoformat(m.group(1))
            day = f"{d.day} {d.strftime('%b %Y')}"
        except ValueError:
            pass
    words = "Released" + (f": {v.group(0)}" if v else "") + (f", {day}" if day else "")
    return words, bool(v) and v.group(0) != next_version(), (k.release_row("Caution") or None)


def groups(views_):
    """The tabs' groups (GROUPS, or the results then the evidence and methods), each view in one."""
    ids = [v["id"] for v in views_]
    gs = GROUPS or [("Results", [i for i in ids if i not in EVIDENCE_VIEWS]), ("Evidence and methods", [i for i in ids if i in EVIDENCE_VIEWS])]
    gs = [{"title": t, "views": [str(i) for i in g]} for t, g in gs if g]
    if sorted(i for g in gs for i in g["views"]) != sorted(ids):
        raise SystemExit("GROUPS must name every view of the page once: " + ", ".join(ids))
    return gs


PALETTE = ["var(--navy)", "var(--red)", "var(--blue)", "var(--purple)", "var(--green)", "var(--amber)", "var(--teal)", "var(--orange)"]


def page_colours(views_):
    """The colour of each strategy (each series name) on every chart: COLOURS, and for a name not in it the next colour
    of the palette the first time it appears. A bar whose label is one of these names takes its colour too (DB-66)."""
    out = dict(COLOURS)
    free = [c for c in PALETTE if c not in out.values()] or PALETTE
    i = 0
    for v in views_:
        for b in blocks_of(v["blocks"]):
            for s in b.get("series", []) if b.get("type") in ("lines", "scatter") else []:
                if s["name"] not in out:
                    out[s["name"]] = free[i % len(free)]
                    i += 1
    return out


def page_extras(views_):
    """What the page shows outside its views: the header's subtitle, pill and band, each setting's starting value, the
    day it was built, the count of open findings in the footer, the tabs' groups, the glossary and the strategies' colours."""
    n = len(open_findings())
    return {"subtitle": SUBTITLE, "pill": PILL, "band": BAND, "draft": release_state()[1] if DRAFT is None else DRAFT, "built": k.now()[:10], "defaults": defaults(views_),
            "open": (f"{n} finding{'s are' if n > 1 else ' is'} still open." if n else ""), "open_view": AUDIT_VIEW,
            "groups": groups(views_), "glossary": [[str(a), str(b)] for a, b in GLOSSARY], "colours": page_colours(views_)}


def blocks_of(blocks):
    """Every block of a view, those inside a setting's variants included."""
    for b in blocks:
        if b.get("type") == "selected":
            yield b
            yield from blocks_of(b["variants"].values())
        else:
            yield b


def defaults(views_):
    """Each setting's starting value, and the faults that would leave a reader with a control that does nothing or a
    blank view: the same key with other options on another view, a starting value that is not an option, a `selected`
    block whose variants are not the setting's options or whose setting is not in its view's panel."""
    options, out = {}, {}
    for v in views_:
        here = {}
        for c in (v["settings"] if isinstance(v["settings"], list) else []):
            values = [o[0] for o in c["options"]]
            if len(values) < 2 or any("." in x for x in values):
                raise SystemExit(f"view {v['id']}, setting {c['key']}: a setting needs at least two options, and no option value may hold a full stop")
            if options.setdefault(c["key"], values) != values:
                raise SystemExit(f"the setting {c['key']} has other options on the view {v['id']} than on an earlier view")
            here[c["key"]] = values
            out[c["key"]] = str(DEFAULTS.get(c["key"], values[0]))
            if out[c["key"]] not in values:
                raise SystemExit(f"DEFAULTS: {out[c['key']]} is not an option of the setting {c['key']}")
        pickers = {b["key"] for b in blocks_of(v["blocks"]) if b.get("type") == "picker"}
        for b in blocks_of(v["blocks"]):
            if b.get("type") in ("contents", "pager", "picker") and b["key"] not in here:
                raise SystemExit(f"view {v['id']}: a {b['type']} block names the setting {b['key']}, which is not in this view's settings")
        for c in (v["settings"] if isinstance(v["settings"], list) else []):
            if (c.get("place") == "page") != (c["key"] in pickers):
                raise SystemExit(f"view {v['id']}: the setting {c['key']} is chosen on the page if and only if a picker block names it (place=\"page\" and picker())")
        for b in blocks_of(v["blocks"]):
            if b.get("type") == "selected":
                if b["key"] not in here:
                    raise SystemExit(f"view {v['id']}: a block follows the setting {b['key']}, which is not in this view's panel")
                if sorted(b["variants"]) != sorted(here[b["key"]]):
                    raise SystemExit(f"view {v['id']}: a block that follows the setting {b['key']} does not have one variant for each of its options")
        used = {b["key"] for b in blocks_of(v["blocks"]) if b.get("type") == "selected"}
        idle = sorted(set(here) - used)
        if idle:
            raise SystemExit(f"view {v['id']}: the setting {', '.join(idle)} is in the panel and no block follows it: it would change nothing")
    return out


def next_version():
    v = ROOT / "versions.csv"
    n = sum(1 for _ in csv.DictReader(v.open(encoding="utf-8"))) if v.exists() else 0
    return f"v{n + 1}"


def nonfinite(x, path=""):
    """The place of the first NaN or infinity in the data, or None."""
    if isinstance(x, float) and not math.isfinite(x):
        return path
    for key, y in (x.items() if isinstance(x, dict) else enumerate(x) if isinstance(x, list) else []):
        found = nonfinite(y, f"{path}.{key}" if path else str(key))
        if found:
            return found
    return None


def where_in(data, path):
    """A place in the data in words: the view and the block's title."""
    x, view, title = data, None, None
    for key in path.split("."):
        x = x[int(key)] if isinstance(x, list) else x.get(key) if isinstance(x, dict) else None
        if isinstance(x, dict) and "id" in x and "blocks" in x:
            view = x["id"]
        if isinstance(x, dict) and (x.get("title") or x.get("label")):
            title = x.get("title") or x.get("label")
    return (f"view {view}, '{title}'" if view else f"'{path.split('.')[0]}'") + f" (at {path})"


def main():
    views_ = views()
    words_, _, signed_caution = release_state()
    caution = signed_caution.rstrip(".") + "." if signed_caution else CAUTION      # the lead's signed words for a release, else CAUTION
    caution = caution if not k.practice_project() or "practice model" in caution.lower() else f"{k.PRACTICE}. {caution}"      # said on every screen
    state = STATE if STATE is not None else words_
    if len(caution) + len(state) > 150:                # the footer holds the caution, the state, the findings, the version and the mark on one line at 1440 px
        print(f"NOTE  the caution and the state of the work are {len(caution) + len(state)} characters together: about 150 fit on the footer's one line at 1440 px")
    data = {"title": TITLE, "caution": caution, "state": state, "version": next_version(), "fingerprint": k.fingerprint(),
            "views": views_, **page_extras(views_), "said": sorted(set(SAID)), **({"made_from": MADE_FROM} if MADE_FROM else {})}
    bad = nonfinite(data)
    if bad:                                            # NaN in the data block: Python reads it, a browser cannot, and the page is blank
        raise SystemExit(f"dashboard/build.py: a number that is NaN or infinite in {where_in(data, bad)}. A missing value is None (drawn as "
                         "\"no value\"); an infinite one is a fault to find in the file or the sum it comes from.")
    css = (KIT_DESIGN / "tokens.css").read_text(encoding="utf-8") if (KIT_DESIGN / "tokens.css").exists() else ""
    font = KIT_DESIGN / "fonts" / "OpenSans-latin-wght.woff2"
    if font.exists():
        css = ("@font-face{font-family:'Open Sans';font-weight:300 800;src:url(data:font/woff2;base64,"
               + base64.b64encode(font.read_bytes()).decode() + ") format('woff2');}\n" + css)
    mark = (KIT_DESIGN / "sheena-mark.svg").read_text(encoding="utf-8") if (KIT_DESIGN / "sheena-mark.svg").exists() else ""
    page = (Path(__file__).with_name("template.html").read_text(encoding="utf-8")
            .replace("/*TOKENS*/", css).replace("<!--MARK-->", mark)
            .replace("/*DATA*/null", json.dumps(data, ensure_ascii=False, allow_nan=False).replace("</", "<\\/")))
    # a trial copy of the builder outside dashboard/ writes its page beside itself, never over the project's page
    out = k.page_path() if Path(__file__).resolve().parent == ROOT / "dashboard" else Path(__file__).with_name("dashboard.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}: {len(data['views'])} views, to be saved as {data['version']}. "
          "Check it: python tools/check.py --changed")


if __name__ == "__main__":
    main()
