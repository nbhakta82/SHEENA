#!/usr/bin/env python3
"""The dashboard check (design/dashboard.md, "What the dashboard check tests"). A starter from the kit, placed in
checks/full/; it runs in the full check. Needs playwright and Chrome, Edge or Playwright's Chromium.

    python checks/full/30_dashboard.py              the check
    python checks/full/30_dashboard.py --show-fail  plants one fault at a time in a copy of the page and shows each test fails
    python templates/dashboard-check.py --self-test (in the kit) builds a scratch project's page with the starters, checks
                                                    it, and shows each test fail

Tests: the page's data block can be read by a browser (NaN or Infinity in it leaves the page blank while Python reads
it); the page is not stale (its fingerprint is that of the current files); its version is the next to be saved, or a
saved version whose stored page is this very page (a save made only for records leaves the page saying the version
before); each table equals the file it came from, the tables inside a setting's variants included, and every column it
names is in the file; where the project has a record of results (reports/results-of-record.csv), every result table is
read from a place it names and each headline count of a signed report is the same on the page; every number of a card, chart or map is read again where the block says it was read (read_from:
file, row, column), and none is without such a place unless its block is in UNTRACED_ALLOWED; no chart or card row is
drawn wholly as "no value"; a tornado draws only inputs that move the answer; on a view whose blocks come from runs of
different sizes each says its run's size; the DRAFT tag, the state of the work and the caution agree with the signed
Gate 5 record (reports/release.md); every view opens without a browser error, draws something, shows no unfilled
placeholder and says in its panel where its numbers come from; every number on screen equals the data block at its
rounding (after its display scale); no view scrolls sideways at 1440 or 390 px; the footer is on one line at 1440 px;
the caution is in the footer and nowhere else; "Built with SHEENA" is in the footer exactly once; each setting changes
what its view shows and "Reset all" restores it, and a view with no setting says so; the page's address keeps each
setting, so a reload or a copied link opens what was on screen (the reloaded view is awaited up to 2 s), and an address
that names no setting opens it at its default; the strip above the header holds the lead's three links and there is no
"Copy link" button; a saved image holds its colours and its
legend (the legend's own keys, whatever spans their words hold); every table, one inside a text included, can be
downloaded and scrolls with a note; on a phone the side panel is one line with a button to open it and "Save image" is
under its card's title; a number in a sentence (a title, a "how" line, the hero, a card's label, the side panel, the
band, a run's size, the glossary) is one the page or a source file holds, not a typed one (a date such as "16 Dec 2026"
is not a number); the text in the charts is not cut off or crossed (tools/check_dashboard_layout.py); and how a reader
moves about the page (nav_check): the tabs in their groups answer the arrow keys, Home and End, a View menu replaces
them on a phone, the header is one compact row and hidden inside another page, body text is 13 to 14 px, a view
without settings has no settings column, a heading over numbers is right-aligned, a wide table keeps its row names in
sight and its note follows its size, a strategy has one colour on every chart, a table's download holds what it shows,
a drawn diagram keeps its drawn size, a word of the glossary opens from the keyboard and a jump link moves the focus. Where the
page has a long text read one section at a time or links between views (navigation_check; nothing is tested of a page without
them): every link names a view and a setting and choice that exist, the list of contents holds every section in order, Next
walks them all with the open one marked once and the address following, Back returns to the section before, a card and a
link open what they name with the focus on the new heading and as a step for Back, a setting chosen on the page has its
select there and not in the panel, and on a phone the list is behind one button, closes when a section is chosen and its
buttons are 40 px high; a test that finds nothing to press fails.
Tests the project adds (cards that follow a setting against their file, live views, patient records) go at the end of
check()."""
import csv, json, math, os, re, shutil, subprocess, sys, tempfile
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import parse_qsl, quote

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1] if HERE.parent.name == "templates" else HERE.parents[2]      # in the kit's templates/ only --self-test is run
sys.path.insert(0, str(ROOT / "tools"))
import kit_common as k

# ---------------------------------------------------------------- settings for the project
# Files a sentence may take a number from, besides the page's own data and the files its tables come from.
TEXT_SOURCES = ["inputs/parameters.csv", "inputs/scenarios.csv", "runs/run-log.csv", "reports/findings-register.csv", "reports/null-tests.csv"]
# Numbers in sentences that are neither a result nor an input, each with the reason it is there: {"2020": "the year of the legacy model"}.
TEXT_NUMBERS_ALLOWED = {}
SMALL = 12                     # whole numbers up to this are words in a sentence ("3 states", "the 10 largest") and are not looked up
# Every dashboard has the view of the structure and its values (design/dashboard.md, "The structure and its values").
# False only where the lead decided to leave it out; the decision and its reason are then in decisions.md.
STRUCTURE_VIEW = True
# Every dashboard has the view "How AI was used" (design/dashboard.md), built by ai_view() in dashboard/build.py. If the lead
# decided to leave it out, set this to False and record the decision in decisions.md.
AI_VIEW = True
# Cards, charts and maps whose numbers are not read from a file with value() or read() in dashboard/build.py, by the
# block's title, each with the reason: {"Chance that each strategy is worth its cost": "worked out from the draws in the browser"}.
UNTRACED_ALLOWED = {}
# Files under runs/ or reports/ that the page reads and that are not results, each with the reason: {"reports/visits.csv":
# "a list of site visits"}. Every other such file must be one the record of results names (reports/results-of-record.csv).
NOT_RESULTS = {}
TRACED = ("cards", "bars", "hbars", "lines", "scatter", "map")      # the kinds of block whose every number is traced to its file
# ---------------------------------------------------------------- end of settings


def data_of(page):
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>', page.read_text(encoding="utf-8"), re.S)
    return json.loads(m.group(1).replace("<\\/", "</")) if m else None


def unreadable(page):
    """The data block as a browser reads it: Python's json takes NaN and Infinity, a browser's JSON.parse does not, and
    the page is then blank while every other test reads the data and passes."""
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>', page.read_text(encoding="utf-8"), re.S)
    if not m:
        return ["the page has no data block"]

    def refuse(word):
        raise ValueError(f"it holds {word}")
    try:
        json.loads(m.group(1), parse_constant=refuse)
    except ValueError as e:
        return [f"the page's data block cannot be read by a browser ({str(e)[:80]}): the page is blank. A missing value must be null: "
                "build the page again with the kit's dashboard/build.py, which writes it so and stops on NaN"]
    return []


def num(v):
    """A cell of a file as the build writes it (dashboard/build.py, num()): a cell written as nan or inf is None."""
    if v is None:
        return None
    try:
        x = int(v) if str(v).strip().lstrip("-").isdigit() else float(v)
    except (TypeError, ValueError):
        return v
    return x if math.isfinite(x) else None


def saved_page(version, page):
    """The page as stored under a saved version, or None."""
    old = subprocess.run(["git", "show", f"{version}:{page.relative_to(ROOT).as_posix()}"], cwd=ROOT, capture_output=True)
    return old.stdout if old.returncode == 0 else None


def files_check(page, data):
    bad = []
    if data["fingerprint"] != k.fingerprint():
        bad.append("stale: the page was built from other files; run python dashboard/build.py")
    v = ROOT / "versions.csv"
    saved = [r["version"] for r in csv.DictReader(v.open(encoding="utf-8"))] if v.exists() else []
    nxt = f"v{len(saved) + 1}"
    # the next save; or any saved version whose stored page is this very page (a save made only for records, a form or
    # a note, leaves the page saying the version before)
    if data["version"] != nxt and not (data["version"] in saved and saved_page(data["version"], page) == page.read_bytes()):
        bad.append(f"version: the page says {data['version']}; it should be {nxt} (the next save), or a saved version with this very page stored under it")
    for i, view in enumerate(data["views"]):
        for b in flat(view["blocks"]):
            f = b.get("from")
            if not f:
                continue
            with (ROOT / f["file"]).open(encoding="utf-8") as fh:
                reader = csv.DictReader(fh)
                found = list(reader)
                head = reader.fieldnames or []
            gone = [c for c in list(f["columns"]) + list(f["where"]) if c not in head]
            if gone:      # a column that is not there is empty on the page and empty in the comparison: it would pass
                bad.append(f"view {view['id']}, table '{b['title']}': names a column that {f['file']} does not have: {', '.join(gone)}")
                continue
            rows = [[num(r.get(c, "")) for c in f["columns"]] for r in found if all(r.get(c) == w for c, w in f["where"].items())]
            if rows != b["rows"]:
                bad.append(f"view {view['id']}, table '{b['title']}': differs from {f['file']}")
    return bad + values_check(data) + release_check(data) + structure_check(data) + ai_check(data) + record_check(data)


def page_reads(data):
    """(file, view, name) for each file a table, card or chart of the page was read from: the name is the block's title,
    or the card's own label. A table that a script wrote for the page (made_from() in dashboard/build.py) stands for the
    files it was made from."""
    made = {k.record_place(f, ROOT): x for f, x in (data.get("made_from") or {}).items()}

    def sources(f, seen=()):
        f = k.record_place(f, ROOT)
        return [x for s in made[f] for x in sources(s, seen + (f,))] if f in made and f not in seen else [f]
    out = []
    for v in data["views"]:
        for b in flat(v["blocks"]):
            read = [(b["from"]["file"], b.get("title"))] if b.get("from") else []
            for place, t in (b.get("read_from") or {}).items():
                card = b.get("type") == "cards" and place.startswith("items.")
                read.append((t[0], b["items"][int(place.split(".")[1])]["label"] if card else b.get("title")))
            out += [(s, v["id"], name or b["type"]) for f, name in dict.fromkeys(read) for s in sources(f)]
    return out


def block_names(row):
    """The blocks a row of the record names (page_block): titles, or card labels, separated by ";"."""
    return [x.strip() for x in row.get("page_block", "").split(";") if x.strip()]


def shown_counts(data, row, signed):
    """What the page gives for the counts of one row of the record, at each place that shows them: [(where, [counts])].
    With page_column, the table titled page_block: the rows with page_value, then all its rows. With page_block alone,
    the cards with those labels. With neither, the report's words wherever the page's own sentences or texts hold them."""
    blocks = [b for v in data["views"] for b in flat(v["blocks"])]
    names, column, wanted = block_names(row), row.get("page_column", ""), row.get("page_value", "")
    out = []
    if column:
        for b in blocks:
            if b.get("type") != "table" or b.get("title") not in names:
                continue
            j = next((list(cols).index(column) for cols in (b["columns"], b["from"]["columns"]) if column in cols), None)
            if j is not None:
                n = sum(1 for r in b["rows"] if wanted in (str(r[j]), str(b.get("show", {}).get(r[j], r[j]))))
                out.append((f"the table '{b['title']}'", [n, len(b["rows"])][:len(signed)]))
    elif names:
        cards = [c for b in blocks if b.get("type") == "cards" for c in b["items"]]
        found = [[c["value"] for c in cards if c["label"] == label] for label in names]
        if all(found):
            out = [(f"the card '{'; '.join(names)}'", [x[min(i, len(x) - 1)] for x in found]) for i in range(max(len(x) for x in found))]
    else:
        def number(x):
            try:
                return float(x.replace(",", ""))
            except (AttributeError, ValueError):
                return x
        texts = [t for _, t in sentences(data)] + [re.sub(r"<[^>]+>", "", b["html"]) for b in blocks if b.get("type") == "html"]
        for text in texts:
            out += [(f"the page's words \"{m.group(0)[:60]}\"", [number(x) for x in m.groups()])
                    for m in re.finditer(row["words"], text, flags=re.S)]
    return out


def record_check(data):
    """The record of results (reports/results-of-record.csv; playbooks/6-analyse.md, "The results of record"): every
    result table the page reads is in a place the record names, a block the record names (page_block) reads from the
    place of its own quantity, and each headline count of a signed report that the record gives words for is the same on
    the page. The other tests compare the page with the file the builder names, so an older table beside the newer one
    passes all of them. A project with no record is not tested."""
    rows = k.results_of_record(ROOT)
    reads = [x for x in page_reads(data) if not x[0].startswith("inputs/") and x[0] not in k.NOT_RESULT_FILES and x[0] not in NOT_RESULTS]
    # results are under runs/ and reports/, and anything outside the project; a named block is held wherever it reads
    loose = lambda f: f.lower().startswith(("runs/", "reports/")) or Path(f).is_absolute()      # noqa: E731
    if not rows:
        report = ROOT / "reports/validation-report.md"
        if any(loose(x[0]) for x in reads) and report.is_file() and k.is_signed(report.read_text(encoding="utf-8")):
            print(f"NOTE  no record of results ({k.RECORD}): nothing shows that the page reads the results the lead signed "
                  "(playbooks/6-analyse.md, \"The results of record\")")
        return []
    bad, seen = [], set()
    problems, notes = k.record_problems(ROOT)
    for n in notes:
        print(f"NOTE  {k.RECORD}: {n}")
    for p in problems:
        bad.append(f"the record of results is not sound ({k.RECORD}): {p}")
    own = {}
    for r in rows:
        for name in block_names(r):
            own.setdefault(name, []).append(r)
    for file, vid, title in reads:
        mine = own.get(title)
        if mine:
            if (file, title) not in seen and not k.in_record(file, mine, ROOT):
                seen.add((file, title))
                places = "; ".join(f"{r.get('quantity')}: {r.get('record')}" for r in mine)
                bad.append(f"a result is read from a place the record does not name for it: view {vid}, '{title}' reads {file}, and the "
                           f"record has {places}. A block that shows two quantities is named in the page_block of both rows")
        elif loose(file) and file not in seen and not k.in_record(file, rows, ROOT):
            seen.add(file)
            bad.append(f"a result is read from a place the record does not name: view {vid}, '{title}' reads {file}. Read the result of record with "
                       f"k.of_record() in dashboard/build.py; if this file is the result of record, write it into {k.RECORD} when the lead signs")
    blocks = [b for v in data["views"] for b in flat(v["blocks"])]
    on_page = {b.get("title") for b in blocks} | {c["label"] for b in blocks if b.get("type") == "cards" for c in b["items"]}
    for name, mine in own.items():
        if name not in on_page:
            bad.append(f"a block the record of results names is not on the page ({mine[0].get('quantity')}): '{name}' is no block's title "
                       "and no card's label, so nothing holds it to its place")
    said = lambda counts: " of ".join(f"{x:g}" if isinstance(x, (int, float)) else str(x) for x in counts)      # noqa: E731
    for r in rows:
        if not r.get("words") or not r.get("report"):
            continue
        try:
            signed = k.said_in(r["words"], r["report"], ROOT)
        except (SystemExit, OSError, ValueError, AttributeError, re.error) as e:
            bad.append(f"a headline count cannot be read from its signed report ({r.get('quantity')}): {e}")
            continue
        if not signed:                                 # no count in brackets: two empty lists would agree (said above, by record_problems)
            continue
        shown = shown_counts(data, r, signed)
        if not shown:
            bad.append(f"a headline count of a signed report is not found on the page ({r.get('quantity')}): page_block, page_column and "
                       f"page_value of {k.RECORD} say where the page shows it")
        for where, counts in shown:
            if counts != signed:
                bad.append(f"a headline count differs from its signed report ({r.get('quantity')}): {r['report']} says {said(signed)}, "
                           f"and {where} gives {said(counts)}")
    return bad


def values_of(b):
    """(place in the block, value) of each number a card, chart or map shows; None where it has no value. A project's own
    kind of block adds its own entry here."""
    t = b.get("type")
    if t == "cards":
        return [(f"items.{i}.value", c["value"]) for i, c in enumerate(b["items"]) if not isinstance(c["value"], str)]
    if t == "bars":
        return [(f"rows.{i}.1", r[1]) for i, r in enumerate(b["rows"])]
    if t == "hbars":
        return [(f"rows.{i}.{j}", r[j]) for i, r in enumerate(b["rows"]) for j in (1, 2)]
    if t == "lines":
        return [(f"series.{i}.y.{j}", y) for i, s in enumerate(b["series"]) for j, y in enumerate(s["y"])]
    if t == "scatter":
        return [(f"series.{i}.points.{j}.{a}", p[a]) for i, s in enumerate(b["series"]) for j, p in enumerate(s["points"]) for a in (0, 1)]
    if t == "map":                                                 # a project's map: values = [[code, name, value], ...]
        return [(f"values.{i}.2", r[2]) for i, r in enumerate(b.get("values", []))]
    return []


def at(b, place):
    x = b
    for key in place.split("."):
        x = x[int(key)] if isinstance(x, list) else x[key]
    return x


def values_check(data):
    """The numbers of the cards, charts and maps (the lead's decision 6, as Global Childhood Cancer's check 36): each is
    read again where the block says it was read (read_from: file, row, column) and must be the number there; a number
    with no such place fails, unless its block is named in UNTRACED_ALLOWED. A chart or a card row drawn wholly as "no
    value" fails; a tornado draws only the inputs that move the answer; and on a view whose blocks come from runs of
    different sizes, each says the size of its run beside it (DB-62)."""
    bad, files = [], {}

    def cell(file, row, column):
        if file not in files:
            path = ROOT / file
            if not path.is_file():
                return "missing file"
            with path.open(encoding="utf-8") as fh:
                reader = csv.DictReader(fh)
                files[file] = (reader.fieldnames or [], list(reader))
        head, rows = files[file]
        if column not in head or not 0 <= row < len(rows):
            return "missing cell"
        return num(rows[row][column])
    for view in data["views"]:
        sizes = {}
        for b in flat(view["blocks"]):
            name = f"view {view['id']}, '{b.get('title') or (b.get('items') or [{}])[0].get('label') or b['type']}'"
            vals = values_of(b)
            if vals and all(v is None for _, v in vals):
                bad.append(f"{name}: every value is missing, so it is drawn wholly as \"no value\": read the right column or row of its file")
            if b.get("type") == "hbars":
                flat_rows = [r[0] for r in b["rows"] if r[1] is not None and r[2] is not None and (r[1] == r[2] == b["base"] if b.get("base") is not None else r[1] == r[2])]
                if flat_rows:
                    bad.append(f"{name}: the tornado draws an input that changes nothing ({flat_rows[0]}): draw only the inputs that move the answer, "
                               "and say how many others change nothing (hbars() in dashboard/build.py does both)")
            if b.get("type") in TRACED and (b.get("title") or "") not in UNTRACED_ALLOWED:
                trace = b.get("read_from") or {}
                extra = [("base", b["base"])] if b.get("base") is not None else []
                loose = [p for p, v in vals + extra if v is not None and p not in trace]
                if loose:
                    bad.append(f"{name}: {len(loose)} number{'s are' if len(loose) > 1 else ' is'} not read from a file (the first at {loose[0]}): read "
                               "each with value() or read() in dashboard/build.py, so the page records where; a number worked out in the build goes "
                               "into a file first, or the block is named in UNTRACED_ALLOWED in this check, with the reason")
                for place, (file, row, column) in trace.items():
                    want, got = cell(file, row, column), at(b, place)
                    if isinstance(want, str) or got is None or want is None or float(got) != float(want):
                        bad.append(f"{name}: shows {got} at {place}, and {file} holds {want} at row {row + 2}, column {column}")
                        break
            if b.get("type") in TRACED or (b.get("type") == "table" and str((b.get("from") or {}).get("file", "")).startswith("runs/")):
                sizes[name] = b.get("size")
        named = sorted({s for s in sizes.values() if s})
        if len(named) > 1 or (named and view.get("run") and not any(s in view["run"][1] for s in named)):
            for name, s in sizes.items():
                if not s:
                    bad.append(f"{name}: the blocks of this view come from runs of different sizes ({'; '.join(named)}), and this one does not "
                               "say the size of its run beside it: give it run= in dashboard/build.py")
                    break
    return bad


def release_check(data):
    """DB-61: the page's release state is read from the signed Gate 5 record (reports/release.md), never typed. A page with
    no DRAFT tag must be the version the record released; a state that says released needs a signed release; once one
    is signed, the state names the version released; and a Caution row signed with it is the page's caution."""
    bad, rel = [], k.released()
    m = re.search(r"\bv\d+\b", k.release_row("Release")) if rel else None
    version, state = (m.group(0) if m else None), str(data.get("state") or "")
    if not data.get("draft") and not (rel and version in (None, data["version"])):
        bad.append(f"the page has no DRAFT tag, but the signed Gate 5 record (reports/release.md) does not release {data['version']}: "
                   "leave DRAFT = None in dashboard/build.py, so the tag is read from the record")
    if not rel and re.search(r"(?<!not )(?<!not yet )\breleased\b", state, re.I):
        bad.append(f"the state of the work says \"{state[:60]}\", but Gate 5 is not signed as a release (reports/release.md): leave STATE = None "
                   "in dashboard/build.py, so the state is read from the record")
    if version and version not in state:
        bad.append(f"the state of the work does not say which version was released ({version}, in the signed reports/release.md): leave "
                   "STATE = None in dashboard/build.py, or name it in your words")
    signed = k.release_row("Caution") if rel else ""
    if signed and signed.rstrip(". ") not in data["caution"]:
        bad.append("the caution is not the one the lead signed with the release (the Caution row of reports/release.md): build the page again")
    return bad


def ai_check(data):
    """The view "How AI was used": there when the project's tools can build it, saying in short what the AI did and who
    checked, and, once Gate 5 is signed as a release, built from the release as it is now signed (the lead's statements
    are in it). It never says that the work meets a guideline."""
    if not (ROOT / "tools" / "ai_use_report.py").exists():
        return []
    blocks = [b for v in data["views"] for b in flat(v["blocks"]) if b.get("type") == "html" and "release" in b]
    if not blocks:
        return (["the page has no view on how AI was used, which every dashboard has (design/dashboard.md): keep ai_view() in views() of dashboard/build.py; "
                 "or, if the lead decided to leave it out, set AI_VIEW = False in this check"] if AI_VIEW else [])
    bad = []
    text = " ".join(b.get("html", "") for v in data["views"] if any(x is blocks[0] for x in flat(v["blocks"])) for b in flat(v["blocks"]))
    if "What the AI did" not in text or "What was checked" not in text:
        bad.append("the view on how AI was used does not hold its lines in short or its table of who checked: build it with ai_view() as the starter does")
    if re.search(r"\b(complies|compliant|in compliance|conforms|in line|accordance) with (the )?(NICE|ELEVATE|ISPOR)", text, re.I):
        bad.append("the view on how AI was used claims that the work meets a guideline: it says what was done, and a reader judges")
    if k.released() and blocks[0].get("release") != k.text_sha(ROOT / "reports" / "release.md"):
        bad.append("the view on how AI was used was built before the release as it is now signed: run python dashboard/build.py")
    return bad


def has_rows(name):
    try:
        with (ROOT / "inputs" / name).open(encoding="utf-8-sig") as f:
            return sum(1 for line in f if line.strip()) > 1
    except OSError:
        return False


def structure_check(data):
    """The view of the structure and its values: there when the project has both, drawn from the structure as the
    tables hold it, with each value's place taken from the parameter tables. The tables, and how applies_to places a
    value ("every state" on each state), are the parameter board's own (tools/parameter_board.py: table_files, moves,
    places), so the check and the board never disagree: inputs/parameters.csv and inputs/structure.csv, or the tables
    inputs/tables.json lists. (Its values are compared with the file cell by cell above, like any table, where they
    come from one table.)"""
    blocks = [(v["id"], b) for v in data["views"] for b in flat(v["blocks"]) if b.get("type") == "structure"]
    if not blocks:
        if STRUCTURE_VIEW and has_rows("structure.csv"):
            return ["the page has no view of the structure and its values, which every dashboard has (design/dashboard.md): keep structure_view() "
                    "in views() of dashboard/build.py; or, if the lead decided to leave it out, set STRUCTURE_VIEW = False in this check"]
        return []
    try:
        import parameter_board as pb
        pb.table_files
    except (ImportError, AttributeError):
        return ["tools/parameter_board.py is missing or older than this check (it has no table_files): copy the kit's"]
    try:
        _, states, moves = pb.moves(ROOT)
        params, _ = pb.read_params(ROOT)
    except ValueError as e:
        return [f"the structure view cannot be checked: {e}"]
    names = "the structure table" + ("s" if len(pb.structure_tables(ROOT)) > 1 else "") + " (" + ", ".join(
        f"inputs/{x.name}" for x in pb.structure_tables(ROOT)) + ")"
    placed = [[x for part in pb.places(p, states, moves) for x in part] for p in params]
    bad = []
    for vid, b in blocks:
        drawn = {html_text_back(m) for m in re.findall(r'data-move="([^"]*)"', b["svg"])}
        if drawn != moves:
            bad.append(f"view {vid}: the picture of the structure does not show the moves of {names} ({len(drawn)} drawn, {len(moves)} in the tables)")
        if len(b["extra"]) != len(b["rows"]) or sorted(i for g in b["groups"] for i in g[1]) != list(range(len(b["rows"]))):
            bad.append(f"view {vid}: the values are not each listed once under a type")
        elif [x["on"] + x["off"] for x in b["extra"]] != placed:
            bad.append(f"view {vid}: the place of a value on the picture is not the one the parameter table gives it (applies_to): build the page again")
    return bad


def html_text_back(s):
    import html
    return html.unescape(s)


def flat(blocks):
    """Every block of a view: the blocks inside a setting's variants are checked too, not only the one first shown."""
    for b in blocks:
        if b.get("type") == "selected":
            yield from flat(b["variants"].values())
        else:
            yield b


CANDIDATE = re.compile(r"\d[\d,]*(?:\.\d+)?")
DATE = re.compile(r"\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{4}\b")      # "16 Dec 2026": a day, not a number


def numbers_in(text):
    """The numbers a sentence states: [(as written, value, decimals, is a percentage)]. Digits that are part of a name
    are left out (v2, base-v2, 2026-12-14, 1.2.3), and so are whole numbers up to SMALL."""
    out = []
    text = DATE.sub(" ", text)
    for m in CANDIDATE.finditer(text):
        s, a, z = m.group(0).rstrip(","), m.start(), m.start() + len(m.group(0).rstrip(","))
        before, before2 = text[a - 1:a], text[a - 2:a - 1]
        after, after2 = text[z:z + 1], text[z + 1:z + 2]
        if before.isalnum() or before == "_" or after.isalpha() or after == "_":
            continue
        if (before in "-/." and before2.isalnum()) or (after in "-/." and after2.isalnum()):
            continue
        value = Decimal(s.replace(",", ""))
        decimals = len(s.split(".")[1]) if "." in s else 0
        if decimals == 0 and value <= SMALL:
            continue
        out.append((s, value, decimals, text[z:].lstrip().startswith("%")))
    return out


def sentences(data):
    """The sentences of the page that a person wrote in dashboard/build.py: (where, text). Table cells are compared with
    their files, text set in Markdown (the methods) has its own builder, and labels taken from the data are not sentences."""
    for key in ("subtitle", "band", "pill", "state", "caution", "open"):
        if data.get(key):
            yield f"the page's {key}", str(data[key])
    for word, meaning in data.get("glossary") or []:
        yield f"the glossary, '{word}'", meaning
    for v in data["views"]:
        where = f"view {v['id']}"
        yield f"{where}, its title", v["title"]
        yield f"{where}, where the numbers come from", v["source"]
        if v.get("run"):
            yield f"{where}, the run pill", v["run"][1]
        if isinstance(v["settings"], str):
            yield f"{where}, the settings", v["settings"]
        else:
            for c in v["settings"]:
                yield f"{where}, the setting {c['key']}", c["label"] + " " + (c.get("note") or "")
        for b in flat(v["blocks"]):
            name = f"{where}, '{b.get('title') or b.get('plain') or b['type']}'"
            for key in ("title", "how", "plain", "bold", "text", "xlabel", "ylabel", "baselabel", "size"):
                if isinstance(b.get(key), str) and not (b["type"] == "html" and key != "title"):
                    yield name, b[key]
            for c in b.get("items", []) if b["type"] == "cards" else []:
                yield name, " ".join(str(x) for x in (c["label"], c.get("unit") or "", c["value"] if isinstance(c["value"], str) else ""))
            for x in b.get("buttons", []):
                yield name, x[0]
            for g in b.get("groups", []) if b["type"] == "contents" else []:
                for x in g[1]:
                    yield name, f"{x[1]}. {x[2]}"
            for x in b.get("links", []) if b["type"] == "related" else []:
                yield name, x[0]


def known_numbers(data, files=True):
    """Every number the page's data holds (its tables, cards, charts and the numbers written with said()), and, with
    `files`, every number in the files its tables come from and in TEXT_SOURCES."""
    known = []

    def walk(x):
        if isinstance(x, bool):
            return
        if isinstance(x, (int, float)):
            known.append(Decimal(repr(float(x))))
        elif isinstance(x, dict):
            for y in x.values():
                walk(y)
        elif isinstance(x, list):
            for y in x:
                walk(y)
    walk(data)
    if not files:
        return known
    files = {b["from"]["file"] for v in data["views"] for b in flat(v["blocks"]) if b.get("from")} | set(TEXT_SOURCES)
    for f in sorted(files):
        path = ROOT / f
        if not path.is_file() or path.stat().st_size > 20_000_000:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        # a table is read cell by cell: read as one text, two numbers side by side ("1000,24") are one number with a comma in it
        pieces = [c for row in csv.reader(text.splitlines()) for c in row] if path.suffix.lower() == ".csv" else [text]
        for piece in pieces:
            for m in CANDIDATE.finditer(piece):
                try:
                    known.append(Decimal(m.group(0).rstrip(",").replace(",", "")))
                except ArithmeticError:
                    pass
    return known


def text_check(data):
    """A number in a sentence must be one the page or a source file holds, at the rounding the sentence gives it (a
    percentage may be the share times 100). A count typed into a sentence passes every other test: nothing compares it
    with anything. A whole number below 1,000 must be on the page itself (in a table, a card, a chart, or written with
    said()): standing somewhere in a source file is not enough, since a small number stands in some file by chance
    ("18 other original files" was typed and passed because 18 was an input)."""
    known, tables, bad = [x for x in known_numbers(data) if x.is_finite()], {}, []
    on_page = {x for x in known_numbers(data, files=False) if x.is_finite()}

    def rounded(decimals, percent):
        if (decimals, percent) not in tables:
            q = Decimal(1).scaleb(-decimals)
            tables[decimals, percent] = {(x * 100 if percent else x).quantize(q, rounding=ROUND_HALF_UP) for x in known if not percent or abs(x) <= 1}
        return tables[decimals, percent]
    for where, text in sentences(data):
        for written, value, decimals, percent in numbers_in(text):
            if written in TEXT_NUMBERS_ALLOWED or written.replace(",", "") in TEXT_NUMBERS_ALLOWED:
                continue
            if value in rounded(decimals, False) or (percent and value in rounded(decimals, True)):
                if decimals == 0 and not percent and value < 1000 and value not in on_page:
                    bad.append(f"{where}: the number {written} in \"{text[:70]}{'...' if len(text) > 70 else ''}\" stands in a source file and nowhere on the "
                               "page, so nothing shows that the sentence took it from there: a small number is in some file by chance. Read it "
                               "from its file in dashboard/build.py and write it with said()")
                continue
            bad.append(f"{where}: the number {written} in \"{text[:70]}{'...' if len(text) > 70 else ''}\" is in no table of the page and no source "
                       "file. Read it from its file in dashboard/build.py and write it with said(); if it is neither a result nor "
                       "an input, list it in TEXT_NUMBERS_ALLOWED in this check, with the reason")
    return bad[:12]


def with_browser(test):
    """Run test(page, data, browser) in a browser of its own; or, called with a browser, in that one. Starting and
    stopping the browser's driver takes seconds, so the check runs its browser tests in one."""
    def run(page, data, b=None):
        if b is not None:
            return test(page, data, b)
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            b = launch(pw)
            try:
                return test(page, data, b)
            finally:
                b.close()
    run.__doc__ = test.__doc__
    return run


def choose(p, c, value):
    """Choose a value of a setting as a reader does: in its select (in the panel, or on the page), or, where the setting is
    navigation, in its list of contents."""
    if c.get("kind") == "menu":
        p.click(f'#panel [data-set="{c["key"]}"][data-val="{value}"]')
    else:
        p.select_option(f"#s-{c['key']}", value)


def restore(p, c, data):
    """Put a setting back: Reset all, which leaves the open section of a list of contents where it is, so a list of contents is chosen again."""
    if c.get("kind") == "menu":
        choose(p, c, data["defaults"][c["key"]])
    else:
        p.click("#reset")


@with_browser
def settings_check(page, data, b):
    """design/dashboard.md, "Settings change something": on each view with settings, choosing another value of each
    setting changes what the view shows, and Reset all restores it; the address keeps the setting (the reloaded view is
    awaited, up to 2 s, not a fixed short wait: fonts and scrollbars settle at their own pace); an address that does not
    name a setting opens it at its default (DB-71); a view with no setting says so in its panel."""
    bad = []
    if True:
        p = b.new_page(viewport={"width": 1440, "height": 900})
        p.goto(page.resolve().as_uri())
        for view in data["views"]:
            p.evaluate(f"location.hash = {json.dumps(view['id'])}")
            p.wait_for_timeout(150)
            if isinstance(view["settings"], str):
                if not view["settings"].strip() or view["settings"] not in p.inner_text("#panel"):
                    bad.append(f"view {view['id']}: it has no settings and its panel does not say so")
                continue
            for c in view["settings"]:
                before = p.inner_text("#view")
                other = next(o[0] for o in c["options"] if o[0] != data["defaults"][c["key"]])
                choose(p, c, other)
                p.wait_for_timeout(150)
                if p.inner_text("#view") == before:
                    bad.append(f"view {view['id']}: setting '{c['label']}' set to '{other}' changes nothing on the view")
                kept = p.evaluate("location.href")                      # the address holds the setting: a reload or a copied link opens what was on screen
                q = b.new_page(viewport={"width": 1440, "height": 900})
                q.goto(kept)
                want = p.inner_text("#view")
                try:
                    q.wait_for_function("w => document.querySelector('#view').innerText === w", arg=want, timeout=2000)
                except Exception:
                    pass
                if q.inner_text("#view") != want:
                    bad.append(f"view {view['id']}: the page's address does not keep '{c['label']}' set to '{other}': a reload or a copied link opens another result")
                q.close()
                restore(p, c, data)
                p.wait_for_timeout(150)
                if p.inner_text("#view") != before:
                    bad.append(f"view {view['id']}: Reset all does not restore the view after '{c['label']}'")
                choose(p, c, other)      # then an address that names no setting: every setting back at its default
                p.wait_for_timeout(150)
                p.evaluate(f"location.hash = {json.dumps(view['id'])}")
                p.wait_for_timeout(150)
                if p.inner_text("#view") != before:
                    bad.append(f"view {view['id']}: opening the address #{view['id']} after '{c['label']}' was set to '{other}' keeps it: an address "
                               "must set every setting it does not name back to its default")
                    restore(p, c, data)
                    p.wait_for_timeout(150)
        p.close()
    return bad


def html_text(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def launch(pw):
    for channel in (None, "chrome", "msedge"):
        try:
            return pw.chromium.launch(channel=channel) if channel else pw.chromium.launch()
        except Exception:
            continue
    raise SystemExit("No browser for playwright: install Chrome or Edge, or run: python -m playwright install chromium")


@with_browser
def browser_check(page, data, b):
    bad = []
    if True:
        for width in (1440, 390):
            p = b.new_page(viewport={"width": width, "height": 900})
            errors = []
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            p.goto(page.resolve().as_uri())
            for view in data["views"]:
                p.evaluate(f"location.hash = {json.dumps(view['id'])}")
                p.wait_for_timeout(150)
                where = f"view {view['id']} at {width} px"
                if p.locator("#view .card").count() == 0:
                    bad.append(f"{where}: draws nothing")
                text = p.inner_text("body")
                if re.search(r"\{[A-Za-z_]+\}", text):
                    bad.append(f"{where}: an unfilled placeholder")
                if width == 390:                     # on a phone the panel is one line with a button, and opens (design/dashboard.md, "A phone is a design")
                    if not p.locator("#fold").is_visible() or p.locator("#panel .pbody").is_visible():
                        bad.append(f"{where}: the settings panel is not folded to one line with a button to open it")
                    else:
                        p.click("#fold")
                if "where the numbers come from" not in p.inner_text("#panel").lower():
                    bad.append(f"{where}: the panel does not say where the numbers come from")
                if width == 390 and p.locator("#panel .pbody").is_visible():
                    p.click("#fold")
                cut = p.evaluate("[...document.querySelectorAll('#view svg text')].map(t => t.textContent).filter(t => t.trim().endsWith('…'))")
                if cut:
                    bad.append(f"{where}: a label in a chart is cut short (\"{cut[0]}\"): shorten the label so that it is shown whole")
                if p.evaluate("document.querySelectorAll('#view table').length !== document.querySelectorAll('#view .tw > table').length || "
                              "document.querySelectorAll('#view table').length !== document.querySelectorAll('#view .dl').length"):
                    bad.append(f"{where}: a table has no 'Download this table' button, or is not in a box that scrolls with a note")
                for title, saved, keys, above in p.evaluate("[...document.querySelectorAll('#view [data-save]')].map(s => { const c = s.closest('.card'); "
                                                     "let saved = ''; try { saved = typeof savedSvg === 'function' ? savedSvg(c) : ''; } catch (e) { saved = 'error: ' + e; } "
                                                     "return [c.querySelector('h2').textContent, saved, [...c.querySelectorAll('.legend > span')].map(k => k.textContent), "
                                                            "s.getBoundingClientRect().top < c.querySelector('h2').getBoundingClientRect().bottom - 1]; })"):
                    if "var(" in saved or not saved.startswith("<svg") or any(html_text(key) not in saved for key in keys):
                        bad.append(f"{where}: 'Save image' on '{title}' gives a picture without its colours or its legend")
                    elif html_text(title) not in saved or html_text(data["caution"].split(" ")[0]) not in saved or f"Version {data['version']}" not in saved:
                        bad.append(f"{where}: 'Save image' on '{title}' gives a picture without its title, the page's caution or its version")
                    if width == 390 and above:
                        bad.append(f"{where}: the 'Save image' button is not under the title of '{title}'")
                # the line under a saved picture is wrapped word by word: whatever the caution's length, "Version vN" stays together
                if p.evaluate("(() => { const s = document.querySelector('#view [data-save]'); if (!s || typeof savedSvg !== 'function') return false; "
                              "const c = s.closest('.card'), was = DATA.caution; let split = false; "
                              "for (let n = 20; n < 120 && !split; n++) { DATA.caution = 'ab '.repeat(40).slice(0, n).trim(); try { split = !savedSvg(c).includes('Version ' + DATA.version); } catch (e) { break; } } "
                              "DATA.caution = was; return split; })()"):
                    bad.append(f"{where}: 'Save image' splits the word Version from its number when the caution has another length: the picture then carries no version a reader can find")
                for vid_, b_ in [(view["id"], x) for x in flat(view["blocks"]) if x.get("type") == "structure"]:
                    # the structure and its values: every value drawn; a state or a move chosen shows its values and lights its place
                    place = next((pl for pl in b_["places"] if any(pl in e["on"] for e in b_["extra"])), None)
                    want = sum(1 for e in b_["extra"] if place in e["on"])
                    n_all = p.locator("#view .sp .spr").count()
                    seen = p.evaluate("(pl) => { const c = document.querySelector('#view .sp'), s = c.querySelector('.spsel'); if (!pl) return null; s.value = pl; "
                                      "s.dispatchEvent(new Event('change', {bubbles: true})); const shown = [...c.querySelectorAll('.spr')].filter(r => !r.hidden).length, "
                                      "lit = [...c.querySelectorAll('.sppic .lit')].map(m => m.dataset.move || m.dataset.state); "
                                      "const mark = [...c.querySelectorAll('.sppic [data-move],.sppic [data-state]')].find(m => (m.dataset.move || m.dataset.state) === pl); "
                                      "mark.dispatchEvent(new MouseEvent('click', {bubbles: true})); "
                                      "return [shown, lit, [...c.querySelectorAll('.spr')].filter(r => !r.hidden).length, c.querySelector('.sppic svg').getBoundingClientRect().width]; }", place)
                    if n_all != len(b_["rows"]):
                        bad.append(f"{where}: the structure view draws {n_all} values; the parameter table has {len(b_['rows'])}")
                    elif seen and (seen[0] != want or seen[1] != [place] or seen[2] != n_all):
                        bad.append(f"{where}: choosing '{place}' in the structure view does not show its {want} values and light its place, or choosing it again does not show them all")
                    elif seen and seen[3] < 200:
                        bad.append(f"{where}: the picture of the structure is too small to read ({seen[3]:.0f} px wide)")
                if p.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"):
                    bad.append(f"{where}: the page scrolls sideways")
                if text.count(data["caution"]) != 1 or data["caution"] not in p.inner_text("footer"):
                    bad.append(f"{where}: the caution is not in the footer exactly once")
                if k.practice_project() and "practice model" not in data["caution"].lower():
                    bad.append(f"{where}: this is a practice project, and the caution does not say \"{k.PRACTICE}\"")
                if text.count("Built with SHEENA") != 1 or "Built with SHEENA" not in p.inner_text("footer"):
                    bad.append(f"{where}: 'Built with SHEENA' is not in the footer exactly once")
                if width == 1440 and view is data["views"][0]:
                    spread = p.evaluate("(() => { const t = [...document.querySelector('footer').children].filter(e => e.offsetParent !== null && e.textContent.trim())"
                                        ".map(e => { const r = e.getBoundingClientRect(); return r.top + r.height / 2; }); return Math.max(...t) - Math.min(...t); })()")
                    if spread > 10:
                        bad.append("the footer takes more than one line at 1440 px: shorten the state of the work or the caution")
                if width == 1440:
                    # a share shown as a percentage carries data-scale="100": compared after scaling (DB-64)
                    for path, digits, shown, scale in p.evaluate("[...document.querySelectorAll('[data-path]')].map(e => [e.dataset.path, +e.dataset.digits, e.textContent, +(e.dataset.scale || 1)])"):
                        v = data
                        for key in path.split("."):
                            v = v[int(key)] if isinstance(v, list) else v[key]
                        want = (Decimal(repr(float(v))) * Decimal(repr(float(scale)))).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)   # as the browser rounds
                        if Decimal(shown.replace(",", "")) != want:
                            bad.append(f"{where}: {shown} on screen, {v} in the data ({path})")
                            break
            strip = p.evaluate("(() => { const n = document.querySelector('nav.sjlinks'); return n ? [...n.querySelectorAll('a')].map(a => a.textContent.trim()) : null; })()")
            if strip != ["St. Jude Global", "Observatory", "Data library"]:          # the lead's three links, above the header of every dashboard (design/site-links.html)
                bad.append(f"the strip above the header at {width} px does not hold the three links (St. Jude Global, Observatory, Data library): {strip}")
            if p.evaluate("[...document.querySelectorAll('button, a')].some(b => /^\\s*copy link\\s*$/i.test(b.textContent))"):
                bad.append(f"a 'Copy link' button at {width} px: the address bar holds the link (the lead, 31 December 2026)")
            if errors:
                bad.append(f"browser errors at {width} px: {errors[:2]}")
            p.close()
    return bad


@with_browser
def nav_check(page, data, b):
    """How a reader moves about the page and reads it (DB-25, DB-40, DB-41, DB-48, DB-64, DB-66, DB-69, DB-73, DB-74, and
    the lead's own rules): the tabs in their groups answer the arrow keys, Home and End; on a phone a View menu replaces
    them; the header is one compact row, hidden when the page is shown inside another; body text is 13 to 14 px; a view
    with no settings has no settings column; a heading over numbers is right-aligned; a wide table keeps its row names
    in sight; the note "wider than the screen" follows a table that changes size; a strategy has one colour on every
    chart; a table's download holds what the table shows; a drawn diagram is not shrunk; a word of the glossary opens
    from the keyboard; a jump link moves the focus."""
    bad = []
    ids = [v["id"] for v in data["views"]]
    p = b.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
    p.goto(page.resolve().as_uri())
    p.wait_for_timeout(200)
    groups = data.get("groups") or [{"views": ids}]
    if p.locator("nav button").count() != len(ids) or p.locator("nav .tabgroup").count() != len(groups) - 1:
        bad.append(f"the tabs are not one for each view, in their {len(groups)} groups with a line between them")
    order = [i for g in groups for i in g["views"]]
    p.locator("nav button").first.focus()
    moved = []
    for key in ("ArrowRight", "End", "Home"):
        p.keyboard.press(key)
        p.wait_for_timeout(120)
        moved.append(p.evaluate("[STATE.view, document.activeElement && document.activeElement.dataset.view]"))
    if len(order) > 1 and moved != [[order[1]] * 2, [order[-1]] * 2, [order[0]] * 2]:
        bad.append("the tabs do not answer the arrow keys, Home and End (role=tablist): each moves to a tab, opens its view and keeps the focus on it")
    if len(order) > 1:                       # Back in the browser returns to the view the reader came from: a move between views is a step in the history
        p.locator(f'nav button[data-view="{order[1]}"]').click()
        p.wait_for_timeout(150)
        p.locator(f'nav button[data-view="{order[0]}"]').click()
        p.wait_for_timeout(150)
        p.go_back()
        p.wait_for_timeout(250)
        try:
            came_from = p.evaluate("STATE.view")
        except Exception:                    # noqa: BLE001  Back left the page altogether
            came_from = None
        if came_from != order[1]:
            bad.append("Back in the browser does not return to the view the reader came from: a move between views must make a step in the history")
    size = p.evaluate("parseFloat(getComputedStyle(document.body).fontSize)")
    if not 13 <= size <= 14:
        bad.append(f"the body text is {size:g} px: a dashboard's is 13 to 14 px (the lead's rule)")
    tall = p.evaluate("document.querySelector('header').getBoundingClientRect().height")
    if tall > 64:
        bad.append(f"the header takes {tall:.0f} px at 1440 px: it is one compact row (title, state pill)")
    names, downloaded = {}, False
    for view in data["views"]:
        p.evaluate(f"location.hash = {json.dumps(view['id'])}")
        p.wait_for_timeout(150)
        where = f"view {view['id']} at 1440 px"
        if isinstance(view["settings"], str) and p.evaluate("document.getElementById('panel').getBoundingClientRect().width < 0.9 * document.getElementById('view').getBoundingClientRect().width"):
            bad.append(f"{where}: it has no settings and still has a settings column beside it: one line above the view says where its numbers come from")
        if p.evaluate("[...document.querySelectorAll('#view .card > .tw table')].some(t => [...t.rows[0].cells].some((th, j) => { const cells = [...t.rows].slice(1).map(r => r.cells[j]).filter(c => c && c.textContent.trim() && c.textContent.trim() !== '–'); "
                      "return cells.length && cells.every(c => c.classList.contains('n')) && getComputedStyle(th).textAlign !== 'right'; }))"):
            bad.append(f"{where}: a heading over a column of numbers is not right-aligned")
        # the note under a table follows the table when it changes size, not only when the view is drawn
        note = p.evaluate("(async () => { const w = document.querySelector('#view .card > .tw'); if (!w) return null; const t = w.querySelector('table'), was = t.style.minWidth, wait = () => new Promise(r => setTimeout(r, 150));"
                          "t.style.minWidth = (w.clientWidth + 400) + 'px'; await wait(); const a = w.classList.contains('wide'); t.style.minWidth = was; await wait(); "
                          "return [a, w.classList.contains('wide') === (w.scrollWidth > w.clientWidth + 1)]; })()")
        if note and note != [True, True]:
            bad.append(f"{where}: the note \"wider than the screen\" is not measured again when a table changes size: it comes and goes from one run to the next")
        for name, col in p.evaluate("[...document.querySelectorAll('#view [data-key]')].map(e => [e.dataset.key, e.getAttribute('stroke') || e.getAttribute('fill')])"):
            names.setdefault(name, set()).add(col)
        small = p.evaluate("[...document.querySelectorAll('#view .sppic svg, #view .prose figure img')].map(e => [e.getBoundingClientRect().width, e.tagName === 'IMG' ? e.naturalWidth : +e.getAttribute('width') || 0]).filter(x => x[1] && x[0] < x[1] - 1)")
        if small:
            bad.append(f"{where}: a drawn diagram is shown at {small[0][0]:.0f} px, shrunk below its drawn size ({small[0][1]:.0f} px): show it at its size in a box that scrolls")
        if p.locator("#view abbr[title]").count():
            p.locator("#view abbr[title]").first.focus()
            p.keyboard.press("Enter")
            if not p.evaluate("!!document.querySelector('#view abbr[title] + .def')"):
                bad.append(f"{where}: a word of the glossary cannot be opened from the keyboard (a meaning shown on hover only is out of reach on a phone)")
        if p.locator("#view [data-jump]").count():
            target = p.locator("#view [data-jump]").first.get_attribute("href")[1:]
            p.locator("#view [data-jump]").first.click()
            p.wait_for_timeout(100)
            if p.evaluate("document.activeElement && document.activeElement.id") != target:
                bad.append(f"{where}: a jump link does not move the focus to its place")
        if not downloaded and p.locator("#view .dl[data-dl]").count():
            # the download holds what the table shows: scaled values and plain labels (DB-64, DB-65)
            pick = p.evaluate("(() => { const all = [...document.querySelectorAll('#view .dl[data-dl]')]; const i = all.findIndex(d => { const b = get(d.dataset.dl); "
                              "return (b.scale || []).some(Boolean) || Object.keys(b.show || {}).length; }); return Math.max(0, i); })()")
            button = p.locator("#view .dl[data-dl]").nth(pick)
            try:
                with p.expect_download(timeout=5000) as dl:
                    button.click()
                text = Path(dl.value.path()).read_text(encoding="utf-8")
            except Exception as e:
                text = None
                bad.append(f"{where}: 'Download this table' gives no file ({str(e)[:60]})")
            if text is not None:
                downloaded = True
                got = list(csv.reader(text.splitlines()))[1:]
                shown = button.evaluate("d => [...d.closest('.card').querySelectorAll('.tw table tr')].slice(1).map(r => [...r.cells].map(c => { const s = c.querySelector('[data-path]'); "
                                        "return s ? [s.textContent, +s.dataset.digits] : [c.textContent.trim(), null]; }))")
                differ = len(got) != len(shown)
                for g_row, s_row in zip(got, shown):
                    for g, (s, d) in zip(g_row, s_row):
                        if d is not None:
                            try:
                                differ |= Decimal(g).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP) != Decimal(s.replace(",", ""))
                            except ArithmeticError:
                                differ = True
                        else:
                            differ |= g != s and not (s == "–" and g == "")
                if differ:
                    bad.append(f"{where}: the download of a table does not hold what the table shows (a value on a display scale, or a label in plain words)")
    for name, cols in names.items():
        if len(cols) > 1:
            bad.append(f"'{name}' is drawn in {len(cols)} colours on the page's charts: one colour for each strategy on every chart, by its name (COLOURS)")
            break
    p.close()
    # on a phone the View menu takes the place of the row of tabs, and a wide table keeps its row names in sight
    p = b.new_page(viewport={"width": 390, "height": 844})
    p.goto(page.resolve().as_uri())
    p.wait_for_timeout(200)
    menu = p.locator("#viewsel")
    if len(ids) > 1 and (not menu.is_visible() or p.locator("nav button").first.is_visible() or p.locator("#viewsel option").count() != len(ids)):
        bad.append("on a phone the View menu does not replace the row of tabs (a select with every view, in the tabs' groups)")
    elif len(ids) > 1:
        menu.select_option(order[-1])
        p.wait_for_timeout(150)
        if p.evaluate("STATE.view") != order[-1]:
            bad.append("on a phone, choosing a view in the View menu does not open it")
    for view in data["views"]:
        p.evaluate(f"location.hash = {json.dumps(view['id'])}")
        p.wait_for_timeout(150)
        kept = p.evaluate("(() => { const w = [...document.querySelectorAll('#view .tw.wide')].find(x => x.querySelector('td')); if (!w) return null; w.scrollLeft = 120; "
                          "const d = w.querySelector('tr:nth-child(2) > :first-child').getBoundingClientRect().left - w.getBoundingClientRect().left; w.scrollLeft = 0; return d; })()")
        if kept is not None and abs(kept) > 2:
            bad.append(f"view {view['id']} at 390 px: a wide table does not keep its row names in sight when it is scrolled sideways")
            break
    p.close()
    # shown inside another page (a combined page), the page's own header is hidden: the other page's bar names the model
    frame = scratch(page).with_name("framed.html")
    frame.write_text(f'<!DOCTYPE html><html><body style="margin:0"><iframe src="{page.resolve().as_uri()}" width="1200" height="800"></iframe></body></html>', encoding="utf-8")
    p = b.new_page(viewport={"width": 1280, "height": 900})
    p.goto(frame.as_uri())
    p.wait_for_timeout(400)
    inner = next((f for f in p.frames if f != p.main_frame), None)
    if inner is None or inner.evaluate("getComputedStyle(document.querySelector('header')).display") != "none":
        bad.append("shown inside another page, the page still shows its own header (window.self !== window.top: hide it)")
    p.close()
    return bad


def addresses(data):
    """Every address the page's own links name: (where, address). The links of a row "See also" and the buttons of the opening block."""
    for v in data["views"]:
        for b in flat(v["blocks"]):
            for x in b.get("links", []) if b.get("type") == "related" else []:
                yield f"view {v['id']}, the link '{x[0]}'", x[1]
            for x in b.get("buttons", []) if b.get("type") == "hero" else []:
                yield f"view {v['id']}, the button '{x[0]}'", x[1]


def links_check(data):
    """Every link of the page names a view, and the settings and choices after its ?, that exist; every card of a list of
    contents names a section of its setting. A row of links or a list of cards that holds none is a fault, not a pass."""
    bad, views = [], {v["id"]: v for v in data["views"]}
    for where, a in addresses(data):
        vid, _, q = a.partition("?")
        if vid not in views:
            bad.append(f"{where}: no view '{vid}'")
            continue
        for key, val in parse_qsl(q, keep_blank_values=True):
            c = next((c for c in views[vid]["settings"] if c["key"] == key), None) if isinstance(views[vid]["settings"], list) else None
            if c is None or val not in [o[0] for o in c["options"]]:
                bad.append(f"{where}: the view '{vid}' has no setting '{key}' with the choice '{val}'")
    for v in data["views"]:
        for b in flat(v["blocks"]):
            if b.get("type") == "related" and not b.get("links"):
                bad.append(f"view {v['id']}: a row of links holds no link")
            if b.get("type") == "contents":
                c = next((c for c in v["settings"] if c["key"] == b["key"]), None) if isinstance(v["settings"], list) else None
                cards = [x[0] for g in b["groups"] for x in g[1]]
                if not cards or c is None or [x for x in cards if x not in [o[0] for o in c["options"]]]:
                    bad.append(f"view {v['id']}: the cards of the contents are none, or name a section that '{b['key']}' does not have")
    return bad


def shown_at(view, kind):
    """The address that shows the first block of this kind in a view: the view, with the choices of the `selected` blocks that hold it; None if the view has none."""
    def walk(blocks, path):
        for b in blocks:
            if b.get("type") == "selected":
                for val, inner in b["variants"].items():
                    found = walk([inner], path + [(b["key"], val)])
                    if found is not None:
                        return found
            elif b.get("type") == kind:
                return path
        return None
    path = walk(view["blocks"], [])
    return None if path is None else view["id"] + ("?" + "&".join(f"{quote(a)}={quote(z)}" for a, z in path) if path else "")


@with_browser
def navigation_check(page, data, b):
    """How a reader moves about a long text (opt-in: nothing is tested of a page that does not use it). Every link of the page
    names a view and a setting and choice that exist. A view whose sections are a list of contents (a setting of kind "menu")
    shows every section in the list, in order, marks the open one once, and Next goes through them all with the address
    following; Back returns to the section before; a card of the contents and a link of "See also" open what they name, put
    the focus on the new heading, and are a step for Back. A setting placed on the page has its select there and not in the
    panel. On a phone the list is behind one button "All ...", a section chosen closes the panel, and the buttons are 40 px
    high. A test that finds nothing to press fails."""
    bad = links_check(data)
    heading = "!!document.activeElement && document.activeElement.tagName === 'H2' && !!document.activeElement.closest('#view')"
    marked = "[...document.querySelectorAll('#panel .toc [aria-current=page]')].map(x => x.dataset.val)"
    p = b.new_page(viewport={"width": 1440, "height": 900})
    p.goto(page.resolve().as_uri())
    p.wait_for_timeout(200)

    def back():
        try:
            p.go_back()
            p.wait_for_timeout(250)
            return True
        except Exception:                                  # noqa: BLE001  Back left the page altogether
            return False
    for v in data["views"]:
        settings = v["settings"] if isinstance(v["settings"], list) else []
        for c in settings:
            p.evaluate(f"location.hash = {json.dumps(v['id'])}")
            p.wait_for_timeout(200)
            if c.get("place") == "page" and (p.locator(f"#view #s-{c['key']}").count() != 1 or p.locator(f"#panel #s-{c['key']}").count()):
                bad.append(f"view {v['id']}: the setting '{c['label']}' is to be chosen on the page, and its select is not there (or is also in the panel)")
            if c.get("kind") != "menu":
                continue
            want = [o[0] for o in c["options"]]
            if p.evaluate("[...document.querySelectorAll('#panel .toc [data-set]')].map(x => x.dataset.val)") != want:
                bad.append(f"view {v['id']}: the list of contents does not hold the {len(want)} sections of '{c['label']}' in order")
                continue
            seen = []
            for _ in want:
                seen.append([p.evaluate(marked), p.evaluate("new URLSearchParams(location.hash.split('?')[1] || '').get(" + json.dumps(c["key"]) + ")") or data["defaults"][c["key"]]])
                if not p.locator("#view .pg.next").count():
                    break
                p.click("#view .pg.next")
                p.wait_for_timeout(120)
            if seen != [[[x], x] for x in want]:
                bad.append(f"view {v['id']}: Next does not go through the sections of '{c['label']}' in order, with the open one marked once and in the address "
                           f"({len(seen)} reached of {len(want)})")
            elif len(want) > 1 and (not back() or p.evaluate(marked) != [want[-2]]):
                bad.append(f"view {v['id']}: Back in the browser does not return to the section before, after Next: a move inside a view must make a step in the history")
        for kind, sel, find in (("contents", ".ccard", "findIndex(x => x.dataset.val !== STATE[x.dataset.set])"),
                                ("related", "a.go", "findIndex(a => { const [h, q] = a.getAttribute('href').slice(1).split('?'); "
                                                    "return h !== STATE.view || [...new URLSearchParams(q || '')].some(([k, z]) => STATE[k] !== z); })")):
            at = shown_at(v, kind)
            if at is None:
                continue
            p.evaluate(f"location.hash = {json.dumps(at)}")
            p.wait_for_timeout(200)
            i = p.evaluate(f"[...document.querySelectorAll('#view {sel}')].{find}")
            if i < 0:
                bad.append(f"view {v['id']}: found no {'card of the contents' if kind == 'contents' else 'link of a row of links'} to press that leads elsewhere")
                continue
            before, button = p.evaluate("JSON.stringify(STATE)"), p.locator(f"#view {sel}").nth(i)
            to = dict(parse_qsl(button.get_attribute("href").partition("?")[2])) if kind == "related" else {button.get_attribute("data-set"): button.get_attribute("data-val")}
            if kind == "related":
                to["view"] = button.get_attribute("href")[1:].partition("?")[0]
            button.click()
            p.wait_for_timeout(200)
            name = "a card of the contents" if kind == "contents" else "a link of 'See also'"
            if any(p.evaluate(f"STATE[{json.dumps(k_)}]") != v_ for k_, v_ in to.items()):
                bad.append(f"view {v['id']}: {name} does not open what it names")
            elif not p.evaluate(heading):
                bad.append(f"view {v['id']}: after {name} is pressed the focus is not on the new heading")
            elif not back() or p.evaluate("JSON.stringify(STATE)") != before:
                bad.append(f"view {v['id']}: Back in the browser does not return from {name}: a move inside a view must make a step in the history")
    p.close()
    p = b.new_page(viewport={"width": 390, "height": 844})
    p.goto(page.resolve().as_uri())
    for v in data["views"]:
        for c in [c for c in (v["settings"] if isinstance(v["settings"], list) else []) if c.get("kind") == "menu"]:
            p.evaluate(f"location.hash = {json.dumps(v['id'])}")
            p.wait_for_timeout(200)
            button = p.locator("#fold b")
            if not button.is_visible() or not button.inner_text().startswith("All "):
                bad.append(f"view {v['id']} at 390 px: the list of contents is not behind one button named 'All ...'")
                continue
            p.click("#fold")
            tall = p.evaluate("[...document.querySelectorAll('#panel .tb')].map(x => x.getBoundingClientRect().height)")
            p.click(f'#panel [data-set="{c["key"]}"][data-val="{c["options"][1][0]}"]')
            p.wait_for_timeout(200)
            if p.locator("#panel .pbody").is_visible() or not p.evaluate(heading):
                bad.append(f"view {v['id']} at 390 px: a section chosen in the list leaves the panel open, or the focus off the new heading")
            tall += p.evaluate("[...document.querySelectorAll('#view .pg, #view .related a')].map(x => x.getBoundingClientRect().height)")
            if not tall or min(tall) < 39.5:
                bad.append(f"view {v['id']} at 390 px: a touch target of the list, Previous or Next, or a link is not 40 px high ({min(tall) if tall else 'none found'})")
    p.close()
    return bad


def check(page):
    if not page.exists():
        return [f"no page at {page.relative_to(ROOT)}: run python dashboard/build.py"]
    data = data_of(page)
    if not data:
        return ["the page has no data block"]
    if unreadable(page):                               # a blank page: the other tests would read the data as Python does and pass
        return unreadable(page)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:                      # one browser for the browser tests: starting and stopping its driver takes seconds
        b = launch(pw)
        try:
            bad = files_check(page, data) + text_check(data) + browser_check(page, data, b) + settings_check(page, data, b) + nav_check(page, data, b) + navigation_check(page, data, b)
        finally:
            b.close()
    layout = ROOT / "tools" / "check_dashboard_layout.py"
    if layout.exists():
        r = subprocess.run([sys.executable, str(layout), str(page), "--routes", ",".join(v["id"] for v in data["views"])],
                           capture_output=True, text=True)
        if r.returncode != 0:
            bad.append("text in the charts: " + " / ".join((r.stdout + r.stderr).strip().splitlines()[-3:]))
    return bad


def scratch(page):
    """Where a copy of the page with a planted fault goes: a folder of its own, removed when the check ends."""
    import atexit
    import shutil
    d = Path(tempfile.mkdtemp(prefix="sheena-dashboard-fault-"))
    atexit.register(shutil.rmtree, d, ignore_errors=True)
    return d / page.name


def changed_copy(page, change):
    """A copy of the page whose data block has been changed by change(data)."""
    t = scratch(page)
    d = data_of(page)
    change(d)
    t.write_text(re.sub(r'(<script id="data" type="application/json">).*?(</script>)',
                        lambda m: m.group(1) + json.dumps(d, ensure_ascii=False).replace("</", "<\\/") + m.group(2), page.read_text(encoding="utf-8"), flags=re.S),
                 encoding="utf-8")
    return t


def show_fail(page):
    """Plant one fault at a time in a copy of the page and show that the test meant to catch it fails."""
    d = data_of(page)
    ok = True

    def report(what, bad):
        nonlocal ok
        ok = ok and bool(bad)
        print(f"{what}: " + ("the check fails, as it should: " + bad[-1][:200] if bad else "THE CHECK DID NOT FAIL"))

    def number(d):
        tb = next(b for v in d["views"] for b in flat(v["blocks"]) if b.get("from") and any(isinstance(x, (int, float)) for r in b["rows"] for x in r))
        r = next(r for r in tb["rows"] if any(isinstance(x, (int, float)) for x in r))
        j = next(i for i, x in enumerate(r) if isinstance(x, (int, float)))
        r[j] = r[j] + 1
    if any(isinstance(x, (int, float)) for v in d["views"] for b in flat(v["blocks"]) if b.get("from") for r in b["rows"] for x in r):
        t = changed_copy(page, number)
        report("Changed one number of a table in a copy", files_check(t, data_of(t)))
    else:
        print("No table of the page holds a number yet: that test was not shown to fail.")

    def typed(d):
        d["views"][0]["title"] += " of 987,654,321 people"
    report("Typed a count into a view's title", text_check(data_of(changed_copy(page, typed))))
    ok = data_faults(page, d, report) and ok
    if k.results_of_record(ROOT):
        ok = record_faults(page, d, report) and ok
    with_settings = [v for v in d["views"] if isinstance(v["settings"], list)]
    if not with_settings:
        print("The page has no settings: the tests of settings were not shown to fail.")
        return page_faults(page, d, report) and ok
    vid, key = with_settings[0]["id"], with_settings[0]["settings"][0]["key"]

    def unify(blocks, default):
        for b in blocks:
            if b.get("type") == "selected":
                if b["key"] == key:
                    b["variants"] = {name: json.loads(json.dumps(b["variants"][default])) for name in b["variants"]}
                unify(b["variants"].values(), default)

    def idle(d):
        unify(next(v for v in d["views"] if v["id"] == vid)["blocks"], d["defaults"][key])
    t = changed_copy(page, idle)
    report(f"Made the setting '{key}' show the same thing whatever is chosen", [x for x in settings_check(t, data_of(t)) if "changes nothing" in x])

    def inside(d):
        b = next((b for v in d["views"] for s in v["blocks"] if s.get("type") == "selected" for b in flat([s]) if b.get("from") and b["rows"]), None)
        if b is not None:
            b["rows"][0][0] = str(b["rows"][0][0]) + " (changed)"
    if any(b.get("from") for v in d["views"] for s in v["blocks"] if s.get("type") == "selected" for b in flat([s])):
        t = changed_copy(page, inside)
        report("Changed a cell of a table that sits inside a setting's variants", files_check(t, data_of(t)))
    else:
        print("No table sits inside a setting's variants: that test was not shown to fail.")
    report("Made the page's address forget the setting chosen",
           [x for x in settings_check(*page_fault(page, "function keep() { if (location.hash !== link())", "function keep() { if (false)")) if "address does not keep" in x])
    report("Let an address that names no setting keep the one chosen before",
           [x for x in settings_check(*page_fault(page, "Object.assign(STATE, DATA.defaults || {});      // a setting the address does not name", "//")) if "back to its default" in x])
    return page_faults(page, d, report) and ok


def data_faults(page, d, report):
    """Faults in what the page holds, each planted in a copy of its data block."""
    ok = True
    blocks = [b for v in d["views"] for b in flat(v["blocks"])]

    def planted(what, change, test, word, needed=True):
        nonlocal ok
        if not needed:
            print(f"{what}: the page has nothing to plant it in, so that test was not shown to fail.")
            return
        t = changed_copy(page, change)
        bad = [x for x in test(t) if word in x]
        ok = ok and bool(bad)
        report(what, bad)

    def first(d, test):
        return next(b for v in d["views"] for b in flat(v["blocks"]) if test(b))

    def nan(d):                                    # as Python's json writes a NaN that was not caught
        b = first(d, lambda b: values_of(b) and any(v is not None for _, v in values_of(b)))
        place = next(p for p, v in values_of(b) if v is not None)
        *path, last = place.split(".")
        holder = at(b, ".".join(path)) if path else b
        holder[int(last) if isinstance(holder, list) else last] = float("nan")
    planted("Wrote a missing value as NaN in the data block", nan, unreadable, "cannot be read by a browser", any(values_of(b) for b in blocks))

    def column(d):
        b = first(d, lambda b: b.get("from"))
        b["from"]["columns"].append("a column the file does not have")
        b["columns"].append("Not in the file")
        for r in b["rows"]:
            r.append("")
        b["digits"].append(None)
    planted("Named a column that the table's file does not have", column, lambda t: files_check(t, data_of(t)), "does not have", any(b.get("from") for b in blocks))
    charted = [b for b in blocks if b.get("type") in TRACED and b.get("type") != "cards" and values_of(b)]

    def empty(d):
        b = first(d, lambda b: b.get("type") in TRACED and b.get("type") != "cards" and values_of(b))
        for place, _ in values_of(b):
            *path, last = place.split(".")
            holder = at(b, ".".join(path))
            holder[int(last)] = None
    planted("Drew a chart with every value missing", empty, lambda t: values_check(data_of(t)), "wholly", bool(charted))
    traced = [b for b in blocks if b.get("read_from")]

    def moved(d):
        b = first(d, lambda b: b.get("read_from"))
        place = next(iter(b["read_from"]))
        *path, last = place.split(".")
        holder = at(b, ".".join(path)) if path else b
        key = int(last) if isinstance(holder, list) else last
        holder[key] = holder[key] + 1
    planted("Changed a number of a card or a chart, which says where it was read", moved, lambda t: values_check(data_of(t)), "holds", bool(traced))

    def untraced(d):
        first(d, lambda b: b.get("read_from")).pop("read_from")
    planted("Took away where the numbers of a card or a chart were read", untraced, lambda t: values_check(data_of(t)), "not read from a file", bool(traced))

    def still(d):
        b = first(d, lambda b: b.get("type") == "hbars" and b.get("base") is not None)
        b["rows"].append(["An input that changes nothing", b["base"], b["base"]])
    planted("Drew an input that changes nothing in a tornado", still, lambda t: values_check(data_of(t)), "changes nothing",
            any(b.get("type") == "hbars" and b.get("base") is not None for b in blocks))
    mixed = [v for v in d["views"] if len({b.get("size") for b in flat(v["blocks"]) if b.get("size")}) > 1]

    def unsized(d):
        v = next(v for v in d["views"] if len({b.get("size") for b in flat(v["blocks"]) if b.get("size")}) > 1)
        next(b for b in flat(v["blocks"]) if b.get("size")).pop("size")
    planted("Left out the run size of a block on a view whose blocks come from runs of different sizes", unsized,
            lambda t: values_check(data_of(t)), "size of its run", bool(mixed))

    def claimed(d):
        if k.released():
            d["state"] = "Draft"
        else:
            d["draft"], d["state"] = False, "Released"
    planted("Typed the state of the work instead of reading it from the signed release", claimed, lambda t: release_check(data_of(t)), "release")
    return ok


def record_faults(page, d, report):
    """For a project with a record of results: a result read from a place it does not name, and, where it gives the words
    of a headline count, the page's count changed. Each planted in a copy of the page's data."""
    ok = True

    def planted(what, change, word):
        nonlocal ok
        bad = [x for x in record_check(data_of(changed_copy(page, change))) if word in x]
        ok = ok and bool(bad)
        report(what, bad)

    def elsewhere(d):
        b = next(b for v in d["views"] for b in flat(v["blocks"]) if b.get("from"))
        b["from"]["file"] = "reports/older-results/table.csv"
        d.pop("made_from", None)
    if any(b.get("from") for v in d["views"] for b in flat(v["blocks"])):
        planted("Read a table from a place the record of results does not name", elsewhere, "does not name")
    row = next((r for r in k.results_of_record(ROOT) if r.get("words") and r.get("report")), None)
    if row is None:
        print("The record of results gives no words of a headline count: that test was not shown to fail.")
        return ok

    def recount(d):
        blocks = [b for v in d["views"] for b in flat(v["blocks"])]
        names, column = block_names(row), row.get("page_column", "")
        if column:
            for b in blocks:
                if b.get("type") == "table" and b.get("title") in names:
                    b["rows"].append(list(b["rows"][0]))
        elif names:
            for c in (c for b in blocks if b.get("type") == "cards" for c in b["items"] if c["label"] == names[0]):
                c["value"] += 1
        else:
            m = re.search(row["words"], (ROOT / row["report"]).read_text(encoding="utf-8"), flags=re.S)
            said = m.group(0)
            for i in range(len(m.groups()), 0, -1):
                a, z = m.start(i) - m.start(), m.end(i) - m.start()
                said = said[:a] + f"{int(float(m.group(i).replace(',', ''))) + 1}" + said[z:]
            d["views"][0]["title"] += ". " + said
    planted("Changed a headline count on the page so that it differs from the signed report", recount, "headline count")
    return ok


def page_fault(page, old, new):
    """A copy of the page with one piece of its own code or style changed, and its data."""
    text = page.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise SystemExit(f"--show-fail: the page does not hold {old!r} exactly once; it was not built from the kit's current "
                         "dashboard/template.html, so this test cannot be shown to fail here")
    t = scratch(page)
    t.write_text(text.replace(old, new), encoding="utf-8")
    return t, data_of(t)


def page_faults(page, d, report):
    """The tests of what the page does, rather than what it holds: each shown to fail on a copy with the fault planted."""
    ok = True
    blocks = [b for v in d["views"] for b in flat(v["blocks"])]

    def shown(what, old, new, word, test=None):
        nonlocal ok
        bad = [x for x in (test or browser_check)(*page_fault(page, old, new)) if word in x]
        ok = ok and bool(bad)
        report(what, bad)

    def unless(what, needed):
        if not needed:
            print(f"{what}: the page has nothing to show it on, so that test was not shown to fail.")
        return needed
    shown("Left the settings panel open on a phone", ".fold b{color:var(--blue);flex:none}aside:not(.open) .pbody{display:none}", ".fold b{color:var(--blue);flex:none}", "not folded")
    shown("Took the Data library link out of the strip above the header", '<a href="https://nbhakta82.github.io/StJudeGlobalObservatory/data.html" target="_blank" rel="noopener">Data library</a></nav>', "</nav>", "three links")
    if any(b.get("type") == "structure" for v in d["views"] for b in flat(v["blocks"])):
        shown("Made choosing a state or a move in the structure view do nothing", "r.hidden = !((!pick || spOn(r).includes(pick))", "r.hidden = !((true)", "structure view")
    else:
        print("The page has no view of the structure: its test was not shown to fail.")
    if any(b.get("type") not in ("table", "html", "cards", "heading", "hero", "selected", "structure", "glossary") for v in d["views"] for b in flat(v["blocks"])):
        shown("Left the page's colours out of a saved image", "css.getPropertyValue(name).trim() || m", "m", "Save image")
        shown("Left the caution out of a saved image", "[DATA.title, DATA.caution, 'Version ' + DATA.version]", "[DATA.title]", "caution or its version")
        shown("Let the word Version be split from its number in a saved image", ".replace(/Version (\\S+)$/, 'Version\\u00a0$1')", "", "splits the word Version")
    else:
        print("The page has no chart: the test of 'Save image' was not shown to fail.")
    if unless("A saved image that takes a number in a key for a key of its own", any(b.get("type") in ("bars", "hbars") and b.get("base") is not None for b in blocks)):
        shown("Let a saved image take every span of a legend for a key (a key whose words hold a number)", "card.querySelectorAll('.legend > span')", "card.querySelectorAll('.legend span')", "Save image")
    if unless("A share shown as a percentage", any(any(b.get("scale") or []) for b in blocks if b.get("type") == "table")):
        shown("Showed a percentage ten times too large", "x = v * s, d =", "x = v * s * (s !== 1 ? 10 : 1), d =", "on screen")
    if any(b.get("type") == "html" and "<table" in b.get("html", "") for v in d["views"] for b in flat(v["blocks"])):
        shown("Took the download button from the tables inside a text", "document.querySelectorAll('.prose table').forEach", "[].forEach", "Download this table")
    else:
        print("No text of the page holds a table: that test was not shown to fail.")
    # how a reader moves about the page and reads it
    nav = dict(test=nav_check)
    shown("Made the tabs deaf to the arrow keys", "const j = {ArrowRight: i + 1", "const j = {Nothing: i + 1", "arrow keys", **nav)
    shown("Made a move between tabs replace the history step, so that Back leaves the view", "if (b) { STATE.view = b.dataset.view; location.hash = link(); } });",
          "if (b) { STATE.view = b.dataset.view; history.replaceState(null, '', link()); render(); } });", "Back in the browser", **nav)
    shown("Kept the row of tabs on a phone, with no View menu", ".vmenu{display:flex;", ".vmenu{display:none;", "View menu", **nav)
    shown("Showed the page's own header inside another page", "if (window.self !== window.top) document.body.classList.add('framed');", "", "own header", **nav)
    shown("Set the body text at 15 px", "font-size:14px;line-height:1.45", "font-size:15px;line-height:1.45", "body text", **nav)
    shown("Made the header two rows deep", "header{background:var(--white);border-bottom:3px solid var(--navy);padding:8px var(--pad)",
          "header{background:var(--white);border-bottom:3px solid var(--navy);padding:30px var(--pad)", "header takes", **nav)
    if unless("A view without settings", any(isinstance(v["settings"], str) for v in d["views"])):
        shown("Gave a view without settings a settings column", "main.nopanel{grid-template-columns:minmax(0,1fr)}", "main.nopanel{}", "settings column", **nav)
    if unless("A table with a column of numbers", any(b.get("type") == "table" and b["rows"] for b in blocks)):
        shown("Left the heading over a column of numbers on the left", "th.n{text-align:right}", "th.n{}", "right-aligned", **nav)
        shown("Measured the width of a table only when its box changes size", "const t = el.querySelector('table'); if (t) WIDE.observe(t);", "", "wider than the screen", **nav)
        shown("Let a wide table lose its row names when scrolled sideways", ".tw.wide tr>:first-child{position:sticky;", ".tw.wide tr>:first-child{position:static;", "row names", **nav)
        shown("Made a table's download hold the file's values, not what is shown", "csv([b.columns].concat(shownRows(b)))", "csv([b.columns].concat(b.rows))", "download", **nav)
    if unless("A strategy on two charts", any(b.get("type") in ("lines", "scatter") for b in blocks)):
        shown("Coloured the strategies by their place in each chart, not by their names", "(DATA.colours || {})[name] || PALETTE[i % PALETTE.length]", "PALETTE[i % PALETTE.length]", "colours", **nav)
    if unless("A drawn diagram", any(b.get("type") == "structure" for b in blocks) or any("<figure" in b.get("html", "") for b in blocks)):
        shown("Shrank the picture of the structure to fit its box", ".sp .sppic svg{max-width:none;display:block}", ".sp .sppic svg{max-width:50%;height:auto;display:block}", "drawn size", **nav)
    if unless("A word of the glossary", bool(d.get("glossary"))):
        shown("Made a word of the glossary open on hover only", "if (a && (e.key === 'Enter' || e.key === ' '))", "if (false)", "keyboard", **nav)
    if unless("A jump link", any("data-jump" in b.get("html", "") for b in blocks)):
        shown("Made a jump link move the page and not the focus", "to.focus({preventScroll: true});", "", "focus", **nav)
    # a long text read one section at a time is opt-in: its tests are shown to fail on a page that has one
    long_view = unless("A long text read one section at a time", any(c.get("kind") == "menu" for v in d["views"] if isinstance(v["settings"], list) for c in v["settings"]))
    if long_view:
        go = dict(test=navigation_check)
        shown("Left the list of contents empty", 'class="toc menu" role="navigation"', 'class="x" role="navigation"', "does not hold", **go)
        shown("Made Next do nothing in a view with a list of contents", 'class="pg ${d[0]}" data-set=', 'class="pg ${d[0]}" data-off=', "Next does not go", **go)
        shown("Left the open section unmarked in the list of contents", """${x[0] === STATE[c.key] ? ' aria-current="page"' : ''}""", "", "Next does not go", **go)
        shown("Made a move between sections replace the history step, so that Back leaves the section", "if (location.hash !== link()) history.pushState(null, '', link()); render();", "keep(); render();", "Back in the browser", **go)
        shown("Left the select of a setting placed on the page also in the panel", "sels = all.filter(c => c.kind !== 'menu' && c.place !== 'page')", "sels = all.filter(c => c.kind !== 'menu')", "chosen on the page", **go)
        shown("Made a card of the contents do nothing", 'class="ccard" data-set=', 'class="ccard" data-off=', "a card of the contents does not open", **go)
        shown("Drew no cards of the contents", "if (b.type === 'contents') return ", "if (b.type === 'contents') return ''; if (false) return ", "found no card", **go)
        shown("Made a link of 'See also' a plain link, with no move of the focus", "e.target.closest('a.go'); if (!a", "e.target.closest('a.none'); if (!a", "focus is not on the new heading", **go)
        shown("Left the phone's panel open after a section is chosen", "document.getElementById('panel').classList.remove('open'); ", "", "leaves the panel open", **go)
        shown("Made the touch targets of the list of contents small on a phone", ".toc .tb,.pg,.related a{min-height:40px}", "", "40 px high", **go)

        def lost(d_, choice):
            v_, b_ = next((v, b) for v in d_["views"] for b in flat(v["blocks"]) if b.get("type") == "related")
            b_["links"][0][1] = f"{v_['id']}?{v_['settings'][0]['key']}=none" if choice else "nowhere?section=none"      # a view that is there, with a choice it has not; or no view
        for what, choice, word in (("Pointed a link of the page at a view that does not exist", False, "no view"),
                                   ("Pointed a link of the page at a choice that its view does not have", True, "has no setting")):
            if unless(what, any(b.get("type") == "related" for v in d["views"] for b in flat(v["blocks"]))):
                t = changed_copy(page, lambda d_, choice=choice: lost(d_, choice))
                bad = [x for x in navigation_check(t, data_of(t)) if word in x]
                ok = ok and bool(bad)
                report(what, bad)
    return ok


SHOW_FAIL_FAULTS = 50        # how many faults --show-fail plants, and shows caught, in the self-test's scratch page


def make_scratch(kit, p):
    """A scratch project with made-up files and the starters, for the self-test."""
    for d in ("tools", "dashboard", "checks/full", "inputs", "runs/base", "runs/scenarios", "runs/oneway", "reports/methods"):
        (p / d).mkdir(parents=True)
    shutil.copytree(kit / "design", p / "design")
    for f in ("kit_common.py", "check_dashboard_layout.py", "parameter_board.py", "draw_structure.py", "ai_use_report.py"):
        shutil.copy(kit / "tools" / f, p / "tools" / f)
    shutil.copy(kit / "templates/dashboard-build.py", p / "dashboard/build.py")
    shutil.copy(kit / "templates/dashboard-template.html", p / "dashboard/template.html")
    shutil.copy(HERE, p / "checks/full/30_dashboard.py")
    (p / "AGENTS.md").write_text("scratch\n")
    (p / "STATUS.md").write_text("# Status\n\n- **Model** (the name used in text): Scratch model\n")
    (p / "inputs/parameters.csv").write_text("name,label,group,value,unit,low,high,source,status,applies_to\n"
                                             "n_people,Simulated people,population,250000,people,,,made up,proposed,everyone at entry\n"
                                             "price,Price of drug B,costs,1200,US$,900,1500,made up,confirmed,Well\n"
                                             "p_ill,Chance of falling ill,progression,0.1,probability,,,made up,placeholder,Well -> Ill\n"
                                             "p_die,Chance of dying when ill,mortality,0.2,probability,,,made up,proposed,Ill → Dead; Well\n")
    (p / "inputs/structure.csv").write_text("from_state,to_state,driven_by,strategies\nWell,Ill,p_ill,\nIll,Dead,p_die,\nWell,Dead,other causes,\n")
    (p / "inputs/scenarios.csv").write_text("scenario,setting,value,reason,source\nlower price,price,900,a lower price,made up\nbase case,price,1200,as it is,made up\n")
    (p / "runs/base/results.csv").write_text("strategy,cost,qaly,alive_10y\nUsual care,20163.5,12.095,0.4123\nDrug B,28831.2,12.632,0.4467\n")
    (p / "runs/base/survival.csv").write_text("year,strategy,alive\n" + "".join(f"{y},{s},{a:.4f}\n" for s, f0 in (("Usual care", 0.91), ("Drug B", 0.93))
                                                                          for y, a in ((y, f0 ** y) for y in range(0, 11))))
    (p / "runs/oneway/results.csv").write_text("input,low,high\nprice,25686.0,31976.4\np_ill,27012.9,30544.7\nn_people,28831.2,28831.2\n")
    (p / "runs/scenarios/results.csv").write_text("scenario,strategy,cost,qaly\nbase case,Usual care,20163.5,12.095\nbase case,Drug B,28831.2,12.632\n"
                                                  "lower price,Usual care,20163.5,12.095\nlower price,Drug B,25686.0,12.632\n")
    (p / "runs/run-log.csv").write_text("run,patients,draws\nbase,250000,\npsa,1000,24\nearlier,777,\noneway,5000,\n")
    (p / "reports/methods/methods.md").write_text("# Methods: Scratch model\n\n## The model\n\nThree states.\n\n## Inputs\n\nTwo inputs.\n\n"
                                                  "| Input | Source |\n|---|---|\n| Price of drug B | made up |\n| Simulated people | made up |\n")
    (p / "reports/findings-register.csv").write_text("n,finding,kind,status\n1,The price of drug B has no source,input,open\n2,A label was wrong,reporting,resolved\n")


# the blocks the self-test puts on the overview: a card, a table with a share as a percentage, lines, a tornado, each with
# the size of its run; every number read with value() or read()
SCRATCH_OVERVIEW = '''blocks=[cards([("Cost with drug B, for each person", read(f"{base_dir}/results.csv", "cost", {"strategy": "Drug B"}), 0, "US$"),
                                ("QALYs with drug B, for each person", read(f"{base_dir}/results.csv", "qaly", {"strategy": "Drug B"}), 2, "")], run="base"),
                         table("Results of the base case", "One row for each strategy; alive_10y is the percentage alive after ten years.", f"{base_dir}/results.csv", cols,
                               digits={"alive_10y": 1}, scale={"alive_10y": 100}, run="base"),
                         lines("Alive, year by year", "One line for each strategy: the share of the simulated people alive.", list(range(11)),
                               [(s, [value(r, "alive") for r in rows(f"{base_dir}/survival.csv", {"strategy": s})]) for s in ("Drug B", "Usual care")],
                               "Years", "Share alive", run="base"),
                         hbars("What moves the cost of drug B", "One bar for each input that moves it: the cost with the input at its low end and at its high end.",
                               [(r["input"], value(r, "low"), value(r, "high")) for r in rows("runs/oneway/results.csv")], "US$ for each person",
                               base=read(f"{base_dir}/results.csv", "cost", {"strategy": "Drug B"}), baselabel="Base case", run="oneway")]'''

# the long view of the starters: the Methods, read one section at a time (the sections are the options of a setting of kind "menu"; each
# place that a section fills is one selected(); the words of the sections are made up here, and carry no number)
SCRATCH_METHODS = '''def methods_view():
    S = [("brief", "The model in brief", "What it is for", "The question, in a few lines.", "The model compares usual care with drug B.",
          "It follows made-up people from health to illness and death, and counts what each strategy costs and gains."),
         ("inputs", "How the model works", "Inputs", "Where each input comes from.", "Every input has a source and a status.",
          "The inputs are listed with the structure of the model, each with the place it acts on."),
         ("checks", "How the model works", "How it was checked", "What was tested, and what was not.", "The model was tested against its own files.",
          "Nothing was compared with a real trial: the results are for discussion only.")]
    links = {"brief": [("The results of the base case", "overview"), ("The inputs", "methods?section=inputs")],
             "inputs": [("The results for a lower price", "scenarios?scenario=lower%20price"), ("Every value of the model", "structure")],
             "checks": [("How AI was used", "ai")]}
    section = setting("section", "Sections", [(k, lab, [], grp) for k, grp, lab, _, _, _ in S], kind="menu")
    detail = setting("detail", "Detail", [("short", "In short"), ("full", "In full")], note="The same sections, with fewer or more words.", place="page")
    blocks = [picker("detail", "How much to read"), selected("section", {k: selected("detail", {"short": html(lab, t), "full": html(lab, t + " " + r)}) for k, _, lab, _, t, r in S}),
              selected("section", {"brief": contents("section", "Every section", [("How the model works", [(k, lab, line) for k, grp, lab, line, _, _ in S if k != "brief"])]), "inputs": None, "checks": None}),
              selected("section", {k: related(links[k]) for k, *_ in S}),
              selected("section", {k: pager("section", [(x[0], x[2]) for x in S], k) for k, *_ in S})]
    return view("methods", "Methods", source="The scratch project's records", depends="This tab shows no result of the model: it says how the model works.",
                settings=[section, detail], blocks=blocks)


'''


def self_test_record(p, run, setting_line, tests):
    """The record of results in the scratch project: an audit view reads the older of two tables of limits (7 of 9 met)
    while the signed report states the newer (3 of 9). Without a record the page passes; with one it fails."""
    old, final = p / "reports/validation/fit_limits.csv", p / "reports/validation/fits-final/fit_limits.csv"
    final.parent.mkdir(parents=True)
    limits = lambda met: "limit,met\n" + "".join(f"L{i},{i <= met}\n" for i in range(1, 10))      # noqa: E731
    old.write_text(limits(7)), final.write_text(limits(3))
    (p / "reports/validation-report.md").write_text("# Validation\n\nThe refit meets 3 of 9 parts.\n\nApproved by: A lead  Date: 2026-01-02\n")
    setting_line("    out.append(methods_view())\n", "    out.append(methods_view())\n" + SCRATCH_AUDIT)
    run("dashboard/build.py")
    code, out = run("checks/full/30_dashboard.py")
    tests.append(("with no record of results, a page that reads the older table passes as before, with a note", code == 0 and "no record of results" in out))
    if code != 0:
        print(out)

    def write_record(page_block="Limits of the refit", column="met", wanted="True"):
        head = "quantity,record,report,words,page_block,page_column,page_value,signed_by,signed_on,note\n"
        rows = "".join(f"{q},{f},,,,,,A lead,2026-01-02,\n" for q, f in (("base case", "runs/base"), ("scenarios", "runs/scenarios"), ("one-way", "runs/oneway")))
        (p / k.RECORD).write_text(head + rows + f"limits of the refit,reports/validation/fits-final,reports/validation-report.md,"
                                  f"meets (\\d+) of (\\d+) parts,{page_block},{column},{wanted},A lead,2026-01-02,\n", encoding="utf-8")

    def inside(code_):
        r = subprocess.run([sys.executable, "-c", "import importlib.util as u, json; s = u.spec_from_file_location('c', 'checks/full/30_dashboard.py'); "
                            "m = u.module_from_spec(s); s.loader.exec_module(m); page = m.k.page_path(); d = m.data_of(page); " + code_],
                           cwd=p, capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def record():
        run("dashboard/build.py")
        out = inside("print(json.dumps(m.record_check(d)))")[1]
        try:
            return json.loads(out.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return [out]
    write_record()
    code, out = run("checks/full/30_dashboard.py")
    tests.append(("once the record is written the page is stale, and the check fails it for reading a table from a place the record does not name and "
                  "for a count (7 of 9) that differs from the signed report's (3 of 9)",
                  code != 0 and "stale" in out and "reads reports/validation/fit_limits.csv" in out and "says 3 of 9, and the table 'Limits of the refit' gives 7 of 9" in out))
    setting_line('"reports/validation/fit_limits.csv", ["limit", "met"]', 'k.of_record("limits of the refit", "fit_limits.csv"), ["limit", "met"]')
    run("dashboard/build.py")
    code, out = run("checks/full/30_dashboard.py")
    tests.append(("a builder that reads the result of record with k.of_record() passes", code == 0 and "The dashboard passes." in out))
    if code != 0:
        print(out)
    code, out = inside("print('caught', m.record_faults(page, d, lambda what, bad: print(what, len(bad))))")
    tests.append(("--show-fail's two faults of the record are each caught", "caught True" in out and "not shown to fail" not in out))
    final.write_text(limits(7))
    bad = record()
    tests.append(("a table in the named place that disagrees with the signed report fails on its count alone", len(bad) == 1 and "gives 7 of 9" in bad[0]))
    final.write_text(limits(3))
    (p / "reports/dashboard-data").mkdir()
    (p / "reports/dashboard-data/limits.csv").write_text(limits(3))
    setting_line('k.of_record("limits of the refit", "fit_limits.csv"), ["limit"', 'made_from("reports/dashboard-data/limits.csv", "reports/validation/fit_limits.csv"), ["limit"')
    bad = record()
    setting_line('"reports/validation/fit_limits.csv"), ["limit"', 'k.of_record("limits of the refit", "fit_limits.csv")), ["limit"')
    tests.append(("a table a script wrote for the page is held to the record by the file it was made from",
                  len(bad) == 1 and "reads reports/validation/fit_limits.csv" in bad[0] and record() == []))
    write_record(page_block="", column="", wanted="")
    setting_line('"One row for each limit."', '"It meets 7 of 9 parts."')
    bad = record()
    setting_line('"It meets 7 of 9 parts."', '"It meets 3 of 9 parts."')
    tests.append(("a count in a sentence of the page is compared with the report's too", len(bad) == 1 and "gives 7 of 9" in bad[0] and record() == []))
    card = {"views": [{"blocks": [{"type": "cards", "items": [{"label": "Parts met", "value": 7}, {"label": "Parts", "value": 9}]}]}]}
    tests.append(("a count on cards is read from the cards the record names", shown_counts(card, {"page_block": "Parts met; Parts"}, [3, 9]) == [("the card 'Parts met; Parts'", [7, 9])]))
    write_record(page_block="A table that is not there")
    bad = record()
    tests.append(("a count that the record places nowhere on the page fails, and so does a named block that is not there",
                  len(bad) == 2 and any("not found on the page" in x for x in bad) and any("is not on the page" in x for x in bad)))
    write_record()
    # planted: the audit table reads the older file, which the record names too, but for another quantity; then an absolute path
    with (p / k.RECORD).open("a", encoding="utf-8") as f:
        f.write("limits of the first fit,reports/validation/fit_limits.csv,,,,,,A lead,2026-01-02,\n")
    old.write_text(limits(3))
    named = '"reports/validation/fit_limits.csv", ["limit"'
    setting_line('made_from("reports/dashboard-data/limits.csv", k.of_record("limits of the refit", "fit_limits.csv")), ["limit"', named)
    bad = record()
    tests.append(("a block the record names that reads the file of another quantity fails", len(bad) == 1 and "does not name for it" in bad[0]))
    setting_line(named, 'str(ROOT / "reports/validation/fit_limits.csv"), ["limit"')
    write_record(page_block="", column="", wanted="")
    bad = record()
    tests.append(("an absolute path does not escape the record", len(bad) == 1 and "reads reports/validation/fit_limits.csv" in bad[0]))
    setting_line('str(ROOT / "reports/validation/fit_limits.csv"), ["limit"', 'k.of_record("limits of the refit", "fit_limits.csv"), ["limit"')
    write_record()
    text = (p / k.RECORD).read_text(encoding="utf-8")
    (p / k.RECORD).write_text(text.replace("meets (\\d+) of (\\d+) parts", "3 of 9 parts"), encoding="utf-8")
    final.write_text(limits(7))
    bad = record()
    tests.append(("words with no count in brackets fail: they would pass a table that contradicts the report", len(bad) == 1 and "no count in brackets" in bad[0]))
    final.write_text(limits(3))
    write_record()
    (p / "runs/run-log.csv").write_text("run,patients,draws,analysis,status,output_folder\nbase,250000,,base case,,runs/base\npsa,1000,24,,,\nearlier,777,,,,\n"
                                        "oneway,5000,,,,\nbase-v2,250000,,base case,,runs/base-v2\n")
    code, out = run("dashboard/build.py")
    said_later = "a later run in use, runs/base-v2" in out and data_of(p / "reports/dashboard.html")["views"][0]["blocks"][1]["from"]["file"] == "runs/base/results.csv"
    log = p / "runs/run-log.csv"
    log.write_text(log.read_text().replace("base case,,runs/base\n", "base case,superseded,runs/base\n"))
    bad = record()
    tests.append(("the builder reads the run folder the record names and says when a later run is not on the page; a named run marked superseded fails",
                  said_later and any("marked superseded" in x for x in bad)))


SCRATCH_AUDIT = '''    out.append(view("audit", "Audit", source="The scratch project's checks", depends=depends_on("audit"),
                    blocks=[table("Limits of the refit", "One row for each limit.", "reports/validation/fit_limits.csv", ["limit", "met"])]))
'''


def self_test():
    """In the kit: a scratch project is given made-up files, its page is built with the starters (a view with a setting
    among them) and checked by this check; then each test is shown to fail, and the builder is shown to stop when its
    words for the open findings fall behind the register, on NaN in a block and on a column its file does not have."""
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("skipped: the dashboard starters' self-test needs playwright (run it with a project's Python)")
        return 0
    kit, p = ROOT, Path(tempfile.mkdtemp(prefix="sheena-dashboard-test-")) / "project"
    make_scratch(kit, p)
    build, tests = p / "dashboard/build.py", []

    def run(script, *args):
        r = subprocess.run([sys.executable, str(p / script), *args], cwd=p, capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def setting_line(old, new):
        text = build.read_text(encoding="utf-8")
        assert text.count(old) == 1, old
        build.write_text(text.replace(old, new), encoding="utf-8")

    def git(*args):
        return subprocess.run(["git", "-c", "user.name=Self test", "-c", "user.email=self@test", *args], cwd=p, capture_output=True, text=True)
    code, out = run("dashboard/build.py")
    tests.append(("the build stops while an open finding has no words for the side panels", code != 0 and "no words in SHORT" in out))
    setting_line("SHORT = {}", 'SHORT = {"1": "price of drug B"}')
    setting_line("VIEW_FINDINGS = {}", 'VIEW_FINDINGS = {"overview": ["1"], "model": ["2"]}')
    code, out = run("dashboard/build.py")
    tests.append(("a view that names a finding no longer open is built without it, with a note; the build does not stop",
                  code == 0 and "no longer open" in out and "2 (" not in json.dumps(data_of(p / "reports/dashboard.html"))))
    setting_line('VIEW_FINDINGS = {"overview": ["1"], "model": ["2"]}', 'VIEW_FINDINGS = {"overview": ["1"], "model": []}')
    setting_line('heading("Selected scenario", "Chosen in the settings panel."),',
                 'bars("Cost of each strategy", "One bar for each strategy; the line is usual care.", [(r["strategy"], value(r, "cost")) for r in rows(f"{base_dir}/results.csv")], "US$ for each person", '
                 'base=read(f"{base_dir}/results.csv", "cost", {"strategy": "Usual care"}), baselabel="Usual care"), heading("Selected scenario", "Chosen in the settings panel."),')
    # the run label of a probabilistic run holds two numbers that stand side by side in the run log ("1000,24")
    setting_line('depends=depends_on("overview"), settings=NO_SETTINGS,', 'depends=depends_on("overview"), run=run_pill("psa"), settings=NO_SETTINGS,')
    setting_line('blocks=[table("Results of the base case", "One row for each strategy.", f"{base_dir}/results.csv", cols)]', SCRATCH_OVERVIEW)
    setting_line('BAND = ""', 'BAND = f"Made-up results: {said(250000)} simulated people for each strategy"')
    setting_line("PLAIN = {}", 'PLAIN = {"p_ill": "Chance of falling ill", "price": "Price of drug B"}')
    setting_line("COLOURS = {}", 'COLOURS = {"Usual care": "var(--navy)", "Drug B": "var(--red)"}')
    setting_line("GLOSSARY = []", 'GLOSSARY = [("QALY", "A quality-adjusted life-year: a year of life weighted by its quality, from 0 (death) to 1 (full health).")]')
    code, out = run("dashboard/build.py")
    if code != 0:
        print(out)
    data = data_of(p / "reports/dashboard.html") if code == 0 else {"views": []}
    ids = [v["id"] for v in data["views"]]
    tests.append(("the starters build a page with a setting: an overview, a view whose table follows the scenario chosen, the model view, the structure with its values, and how AI was used",
                  code == 0 and ids == ["overview", "scenarios", "model", "structure", "ai"] and data["defaults"] == {"scenario": "base case"}))
    over = next((v for v in data["views"] if v["id"] == "overview"), {"blocks": []})
    tornado = next((b for b in over["blocks"] if b.get("type") == "hbars"), {})
    tests.append(("the tabs are in two groups (results; evidence and methods), each card and chart says where each number was read, and the tornado "
                  "leaves out the input that changes nothing and counts it",
                  [g["views"] for g in data.get("groups", [])] == [["overview", "scenarios"], ["model", "structure", "ai"]]
                  and all(b.get("read_from") for b in over["blocks"] if b.get("type") in TRACED) and len(tornado.get("rows", [])) == 2 and tornado.get("still") == 1))
    panels = {v["id"]: v["depends"] for v in data["views"]}
    tests.append(("each view names the open findings it depends on, not every finding on every view",
                  "1 (price of drug B)" in panels.get("overview", "") and "No open finding" in panels.get("model", "")))
    code, out = run("checks/full/30_dashboard.py")
    tests.append(("the page passes the check: tables against files, numbers on screen and where they were read, settings, footer, sentences, layout, "
                  "tabs and View menu, glossary, downloads", code == 0 and "The dashboard passes." in out))
    if code != 0:
        print(out)
    # the long view is opt-in: the page above does not use it and has passed as before; now the Methods, three sections, is added with the new helpers
    setting_line("    sv = structure_view()", "    out.append(methods_view())\n    sv = structure_view()")
    setting_line("# ---------------------------------------------------------------- end of settings", SCRATCH_METHODS + "# ---------------------------------------------------------------- end of settings")
    code, out = run("dashboard/build.py")
    data = data_of(p / "reports/dashboard.html") if code == 0 else {"views": []}
    long_view = next((v for v in data["views"] if v["id"] == "methods"), {"settings": [], "blocks": []})
    tests.append(("the long view builds: a Methods of three sections, a setting that is a list of contents and one chosen on the page, with its contents cards, a row of links, "
                  "Previous and Next", code == 0 and [c.get("kind") for c in long_view["settings"]] == ["menu", None] and long_view["settings"][1].get("place") == "page"
                  and {b.get("type") for b in flat(long_view["blocks"])} >= {"picker", "contents", "related", "pager"}))
    if code != 0:
        print(out)
    setting_line('picker("detail", "How much to read"), ', "")
    code, out = run("dashboard/build.py")
    tests.append(("the build stops on a setting placed on the page that no picker block chooses", code != 0 and "picker block names it" in out))
    setting_line('blocks = [selected("section", {k: selected("detail"', 'blocks = [picker("detail", "How much to read"), selected("section", {k: selected("detail"')
    run("dashboard/build.py")
    code, out = run("checks/full/30_dashboard.py")
    tests.append(("the page with its long view passes the check: the list of contents, Next through every section, Back, the cards, the links and the page's select, on a phone too",
                  code == 0 and "The dashboard passes." in out))
    if code != 0:
        print(out)
    code, out = run("checks/full/30_dashboard.py", "--show-fail")
    caught = out.count("the check fails, as it should")
    tests.append((f"each planted fault fails its test ({caught} faults): a table's number, a typed count, NaN in the data block, a column its file does not have, "
                  "a chart wholly without values, a traced number changed or untraced, a tornado bar that changes nothing, a run size left out, a typed "
                  "release state, an idle setting, a table inside a variant, an address that forgets the setting or keeps one it does not name, a panel left open "
                  "on a phone, a link missing from the strip above the header, a structure view whose choice does nothing, a saved image without its colours, without the caution, with "
                  "the word Version split or with a key that holds a number, a percentage ten times too large, a table in a text with no download, tabs deaf "
                  "to the arrow keys, no View menu on a phone, a header shown inside another page, body text at 15 px, a deep header, a settings column with "
                  "no settings, a heading over numbers on the left, a note measured once, row names lost, a download unlike the screen, colours by place, "
                  "a shrunk diagram, a glossary on hover only, a jump link that leaves the focus, and for the long view an empty list of contents, a Next that does nothing, an open "
                  "section unmarked, a move that leaves no step for Back, a page-placed select also in the panel, a card or a link that does nothing or leaves the focus, no cards, "
                  "a phone panel left open, small touch targets, a link to a view or a choice that is not there",
                  code == 0 and caught == SHOW_FAIL_FAULTS and "DID NOT FAIL" not in out and "not shown to fail" not in out))
    if code != 0 or caught != SHOW_FAIL_FAULTS:
        print(out)
    # the build: NaN in a block stops it with the block named; a table's column its file does not have stops it
    setting_line('("QALYs with drug B, for each person", read(', '("QALYs with drug B, for each person", float("inf") or read(')
    code, out = run("dashboard/build.py")
    tests.append(("the build stops on an infinite number in a block, naming the block, rather than write a data block a browser cannot read",
                  code != 0 and "NaN or infinite" in out and "QALYs with drug B" in out))
    setting_line('("QALYs with drug B, for each person", float("inf") or read(', '("QALYs with drug B, for each person", float("nan") or read(')
    code, out = run("dashboard/build.py")
    card = next((b for v in data_of(p / "reports/dashboard.html")["views"] for b in v["blocks"] if b.get("type") == "cards"), {"items": [{}, {}]}) if code == 0 else {"items": [{}, {}]}
    code2, out = run("checks/full/30_dashboard.py")
    tests.append(("and writes a missing value (NaN) as null, which the page draws as \"no value\" and the check passes", code == 0 and card["items"][1].get("value", 0) is None and code2 == 0))
    if code2 != 0:
        print(out)
    setting_line('("QALYs with drug B, for each person", float("nan") or read(', '("QALYs with drug B, for each person", read(')
    setting_line('digits={"alive_10y": 1}, scale={"alive_10y": 100}, run="base"', 'digits={"alive_10y": 1}, scale={"alive_10y": 100}, run="base") if False else table("Results of the base case", "One row for each strategy.", f"{base_dir}/results.csv", cols + ["no_such_column"], run="base"')
    code, out = run("dashboard/build.py")
    tests.append(("the build stops on a table's column that its file does not have", code != 0 and "has no column no_such_column" in out))
    setting_line('digits={"alive_10y": 1}, scale={"alive_10y": 100}, run="base") if False else table("Results of the base case", "One row for each strategy.", f"{base_dir}/results.csv", cols + ["no_such_column"], run="base"',
                 'digits={"alive_10y": 1}, scale={"alive_10y": 100}, run="base"')
    run("dashboard/build.py")
    setting_line('simulated people for each strategy"', 'simulated people for each strategy, and 777 earlier files"')
    run("dashboard/build.py")
    code, out = run("checks/full/30_dashboard.py")
    tests.append(("a small count typed into a sentence fails although the same number stands in a source file: it is nowhere on the page",
                  code != 0 and "the number 777" in out and "nowhere on the page" in out))
    setting_line('simulated people for each strategy, and 777 earlier files"', 'simulated people for each strategy, and {said(777)} earlier files"')
    run("dashboard/build.py")
    code, out = run("checks/full/30_dashboard.py")
    tests.append(("and passes once it is read and written with said()", code == 0))
    if code != 0:
        print(out)
    setting_line('simulated people for each strategy, and {said(777)} earlier files"', 'simulated people for each strategy"')
    run("dashboard/build.py")
    setting_line("ai = ai_view()", "ai = None")
    run("dashboard/build.py")
    code, out = run("checks/full/30_dashboard.py")
    tests.append(("a page without the view on how AI was used fails the check", code != 0 and "no view on how AI was used" in out))
    setting_line("ai = None", "ai = ai_view()")
    run("dashboard/build.py")
    (p / "reports/release.md").write_text("# Release\n\n| Item | Decision |\n|---|---|\n| Checks by people | Nobody. |\n| Release | Yes: release as v1 with that note |\n\nApproved by: A lead  Date: 2026-01-01\n")
    code, out = run("checks/full/30_dashboard.py")
    tests.append(("a page built before Gate 5 was signed fails once it is: its view on how AI was used lacks what the lead signed, and its state does not name the release",
                  code != 0 and "built before the release as it is now signed" in out and "does not say which version was released" in out))
    run("dashboard/build.py")
    code, out = run("checks/full/30_dashboard.py")
    data = data_of(p / "reports/dashboard.html")
    tests.append(("and built again it passes, with the lead's statement in the view, the state read from the signed record and no DRAFT tag",
                  code == 0 and "Nobody." in (p / "reports/dashboard.html").read_text(encoding="utf-8") and data["state"] == "Released: v1, 1 Jan 2026" and not data["draft"]))
    if code != 0:
        print(out)
    (p / "versions.csv").write_text("version,date,note\nv1,2026-01-01,released\n")
    run("dashboard/build.py")
    code, out = run("checks/full/30_dashboard.py")
    data = data_of(p / "reports/dashboard.html")
    tests.append(("a later version keeps the DRAFT tag and says which version was released", code == 0 and data["version"] == "v2" and data["draft"] and "v1" in data["state"]))
    if code != 0:
        print(out)
    (p / "versions.csv").unlink()
    (p / "reports/release.md").unlink()
    run("dashboard/build.py")
    # a save made only for records (a form, a note) leaves the page saying the version before: accepted while the page is
    # the very one stored under that version
    if git("init", "-q").returncode == 0:
        git("add", "-A"), git("commit", "-q", "-m", "v1"), git("tag", "v1")
        (p / "versions.csv").write_text("version,date,note\nv1,2026-01-01,first\n")
        git("add", "-A"), git("commit", "-q", "-m", "v2: records only"), git("tag", "v2")
        (p / "versions.csv").write_text("version,date,note\nv1,2026-01-01,first\nv2,2026-01-02,records only\n")
        code, out = run("checks/full/30_dashboard.py")
        tests.append(("a page that says an earlier saved version passes while it is the very page stored under that version", code == 0 and "version:" not in out))
        if code != 0:
            print(out)
        page = p / "reports/dashboard.html"
        page.write_text(page.read_text(encoding="utf-8") + "<!-- changed -->\n", encoding="utf-8")
        code, out = run("checks/full/30_dashboard.py")
        tests.append(("and fails once it differs from what was stored there", code != 0 and "version: the page says v1" in out))
        shutil.rmtree(p / ".git", ignore_errors=True)
        (p / "versions.csv").unlink()
        run("dashboard/build.py")
    else:
        print("git is not on this computer: the test of a page that says an earlier saved version was not run")
    setting_line('STATE = None ', 'STATE = "Draft for review by the lead and three content experts before the question, the structure and the evidence are signed again at their gates, with more words than a footer can hold on one line"')
    run("dashboard/build.py")
    code, out = run("checks/full/30_dashboard.py")
    tests.append(("a state of the work too long for one line of the footer fails the check", code != 0 and "more than one line" in out))
    text = build.read_text(encoding="utf-8")
    build.write_text(re.sub(r'^STATE = ".*?"', "STATE = None ", text, flags=re.M), encoding="utf-8")
    self_test_record(p, run, setting_line, tests)
    shutil.rmtree(p.parent, ignore_errors=True)
    for name, ok in tests:
        print(("ok       " if ok else "PROBLEM  ") + name)
    good = all(ok for _, ok in tests)
    print("self-test:", "the dashboard starters build a page that their check passes, and each test can fail" if good else "THE SELF-TEST FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(self_test())
    if HERE.parent.name == "templates":
        print(__doc__)
        sys.exit(0)
    page = k.page_path()
    if "--show-fail" in sys.argv:
        sys.exit(0 if show_fail(page) else 1)
    if not page.exists():
        rel = page.relative_to(ROOT).as_posix()
        saved = subprocess.run(["git", "cat-file", "-e", f"HEAD:{rel}"], cwd=ROOT, capture_output=True).returncode == 0
        if not saved:     # no dashboard built yet: the check starts once dashboard/build.py has written the page
            print(f"NOTE  no dashboard yet ({rel} has never been built or saved); this check starts when it is.")
            sys.exit(0)
        print(f"The dashboard does not pass:\n  {rel} was in the last saved version and is now missing: run python dashboard/build.py")
        sys.exit(1)
    bad = check(page)
    print("The dashboard passes." if not bad else "The dashboard does not pass:\n  " + "\n  ".join(bad))
    sys.exit(1 if bad else 0)
