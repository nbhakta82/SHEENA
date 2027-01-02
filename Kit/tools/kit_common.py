"""Shared helpers for the SHEENA tools: find the project folder, fingerprint the files that make up the model, write the
project's activity log (log/activity.jsonl; see tools/log.py), and record each analysis with its time (runs/run-log.csv;
see tools/time_report.py)."""
import csv
import datetime
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # the project folder is the parent of tools/
STAMP = ROOT / "checks" / "last-check.json"
PUBLISH = ROOT / "publish.json"                        # settings for putting the dashboard on a website; absent if not published
TRACKED = ("engine", "inputs", "checks", "reference", "dashboard", "reports/methods")   # a change in any of these needs a new check
SKIP = {"last-check.json", ".DS_Store"}
SKIP_FOLDERS = {"__pycache__", "work"}                 # caches, and working files that can be made again
RECORD = "reports/results-of-record.csv"   # where the result of record of each reported quantity is; counted like a file of the dashboard's source


def fingerprint():
    """One SHA-256 over the folders in TRACKED (engine, inputs, checks, reference results, dashboard source, methods source)
    and, where the project has one, the record of results (RECORD)."""
    h = hashlib.sha256()
    for folder in TRACKED:
        base = ROOT / folder
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            # the folders skipped are folders inside the project: a project that itself sits under a folder called
            # "work" must not have every file skipped (it had an empty fingerprint, so no edit was ever seen)
            if p.is_file() and p.name not in SKIP and not SKIP_FOLDERS.intersection(p.relative_to(ROOT).parts):
                h.update(str(p.relative_to(ROOT)).encode())
                h.update(p.read_bytes())
    if (ROOT / RECORD).is_file():
        h.update(RECORD.encode())
        h.update((ROOT / RECORD).read_bytes())
    return h.hexdigest()


def tracked_folder(rel):
    """The folder of TRACKED a file belongs to ("reports/methods/methods.md" -> "reports/methods"), or None. The record
    of results counts as the dashboard's: a change to it runs the checks that read the dashboard again."""
    if rel == RECORD:
        return "dashboard"
    return next((t for t in TRACKED if rel == t or rel.startswith(t + "/")), None)


BOOKKEEPING = ("set_by", "set_on", "notes", "evidence_review")      # columns a signature writes; no model code reads them


def material_data(data):
    """A parameter table's bytes as a model check sees them: without the confirmation columns, and with "confirmed" read
    as "proposed", so that signing or confirming values does not send the model checks round again. A value, unit, range,
    distribution, source, label, placeholder or any other column still counts. Any other file: its bytes."""
    try:
        rows = list(csv.reader(io.StringIO(data.decode("utf-8"), newline="")))
        head = [h.strip() for h in rows[0]]
        if not {"name", "status"} <= set(head):
            return data
        blank, status = [i for i, h in enumerate(head) if h in BOOKKEEPING], head.index("status")
        for r in rows[1:]:
            for i in blank:
                if i < len(r):
                    r[i] = ""
            if status < len(r) and r[status].strip() == "confirmed":
                r[status] = "proposed"
        out = io.StringIO()
        csv.writer(out, lineterminator="\n").writerows(rows)
        return out.getvalue().encode("utf-8")
    except (UnicodeDecodeError, csv.Error, IndexError):
        return data


def material_bytes(path):
    return material_data(path.read_bytes())


def file_hashes(root=None, material=False):
    """The SHA-256 of each file that fingerprint() covers, by its path in the project: what tools/check.py --changed
    compares with the last complete pass to tell which checks an edit can affect. With `material`, the parameter tables
    are read as the model checks see them (material_bytes)."""
    root = Path(root) if root else ROOT
    out = {}
    for folder in TRACKED:
        base = root / folder
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file() and p.name not in SKIP and not SKIP_FOLDERS.intersection(p.relative_to(root).parts):
                rel = p.relative_to(root).as_posix()
                read = material_bytes(p) if material and rel.startswith("inputs/") and rel.endswith(".csv") else p.read_bytes()
                out[rel] = hashlib.sha256(read).hexdigest()
    if (root / RECORD).is_file():
        out[RECORD] = hashlib.sha256((root / RECORD).read_bytes()).hexdigest()
    return out


def part_fingerprint(folders=("engine", "inputs", "reference"), root=None):
    """One SHA-256 over some of the tracked folders only: by default those a simulation depends on. For a cache of runs
    that several checks share (playbooks/5-verify.md, "Simulating a shared run once"): a stored run is used only while
    this value and the run's arguments are the ones it was made with, so an edit to the engine, an input or a reference
    file can never be answered from an old run."""
    unknown = [f for f in folders if f not in TRACKED]
    if unknown:
        raise ValueError(f"not a tracked folder: {', '.join(unknown)}; tracked: {', '.join(TRACKED)}")
    h = hashlib.sha256()
    for path, digest in file_hashes(root).items():
        if tracked_folder(path) in folders:
            h.update(path.encode())
            h.update(digest.encode())
    return h.hexdigest()


READS = "checks/reads.json"                            # which tracked folders each full check reads (tools/check.py --changed)


class Reads(frozenset):
    """The tracked folders a full check reads, and the files in them it does not use (`except_files`): a change to one of
    those files alone does not make the check run. Taken from the LMIC hemophilia project (16 Dec 2026), where an edit to
    the probabilistic analysis's own script or table sent every long check round. `quick`: the check takes --quick (a
    smaller sample of the same tests), which check.py --changed passes to it."""
    except_files = frozenset()
    quick = False

    @classmethod
    def of(cls, folders, except_files=(), quick=False):
        r = cls(folders)
        r.except_files = frozenset(except_files)
        r.quick = bool(quick)
        return r


def reads_entry(r):
    """A check's declaration as kept with a pass, to tell later whether it changed."""
    return None if r is None else [sorted(r), sorted(getattr(r, "except_files", ())), bool(getattr(r, "quick", False))]


def side_by_side(root=None):
    """How many declared full checks tools/check.py may run at once ("_side_by_side" in checks/reads.json); 1 unless set."""
    try:
        n = json.loads((Path(root or ROOT) / READS).read_text(encoding="utf-8")).get("_side_by_side", 1)
        return max(1, int(n))
    except (OSError, ValueError, AttributeError, TypeError):
        return 1


def check_reads(scripts, root=None):
    """What each full check is taken to read. checks/reads.json maps a check's path in the project to the list of the
    tracked folders it reads, for example {"checks/full/21_replay.py": ["engine", "inputs", "reference"]}, or to
    {"folders": [...], "except": [file, ...], "why": "..."}: the folders it reads and the files in them it does not use
    (each a path in the project, in one of those folders, that exists). A list of files left out is a claim about the
    check's code: back it with a fast check that reads the code and fails if the check loads an excepted file
    (playbooks/5-verify.md, "Keeping the full check short"). A check that is not listed reads everything, which is
    always safe. Returns ({check: frozenset of folders, or None for
    everything}, problems): a file that is not JSON, a check named that does not exist, or a folder that is not tracked
    is a problem, and then nothing is carried."""
    root = Path(root) if root else ROOT
    table, problems = {s: None for s in scripts}, []
    p = root / READS
    if not p.exists():
        return table, problems
    try:
        given = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(given, dict):
            raise ValueError("it must be one object: {check: [folders]}")
    except ValueError as err:
        return table, [f"{READS} cannot be read: {err}"]
    for name, folders in given.items():
        if name.startswith("_"):                       # "_note": words for the reader
            continue
        if name not in table:
            problems.append(f"{READS} names {name}, which is not a full check of this project")
            continue
        if folders in ("everything", None):
            continue
        excepted, quick = [], False
        if isinstance(folders, dict):
            extra = set(folders) - {"folders", "except", "why", "quick"}
            if extra or not isinstance(folders.get("folders"), list) or not isinstance(folders.get("except", []), list) \
                    or not isinstance(folders.get("quick", False), bool):
                problems.append(f"{READS}, {name}: a longer entry is {{\"folders\": [...], \"except\": [...], \"why\": \"...\", \"quick\": true}}")
                continue
            folders, excepted, quick = folders["folders"], folders.get("except", []), folders.get("quick", False)
        bad = [f for f in folders if f not in TRACKED] if isinstance(folders, list) else [str(folders)]
        if bad:
            problems.append(f"{READS}, {name}: {', '.join(bad)} is not a tracked folder ({', '.join(TRACKED)})")
            continue
        wrong = [f for f in excepted if tracked_folder(f) not in folders or not (root / f).is_file()]
        if wrong:
            problems.append(f"{READS}, {name}: an excepted file must exist in a folder the check reads: {', '.join(wrong)}")
            continue
        table[name] = Reads.of(folders, excepted, quick)
    return table, problems


def tool_hashes(root=None):
    """The SHA-256 of each of the kit's tools (tools/*.py), kept with a full pass: a move to a newer draft changes
    them, and tools/check.py --changed then runs the checks that use a tool that changed (tools_used)."""
    root = Path(root) if root else ROOT
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((root / "tools").glob("*.py"))}


def imported_names(path):
    """The last part of every module or name a Python file imports, over any number of lines; empty if it cannot be read."""
    import ast
    try:
        tree = ast.parse(Path(path).read_text(encoding="utf-8", errors="replace"))
    except (OSError, SyntaxError, ValueError):
        return set()
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[-1] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.update(a.name for a in node.names)
            if node.module:
                names.add(node.module.split(".")[-1])
    return names


def tools_used(script, root=None, also=()):
    """The kit's tools a check uses: the tools/NAME.py it imports, and what those import, and what the shared helpers in
    engine/ and checks/ it imports import in turn. Read from the code (import lines), not from a list someone keeps.
    `also`: paths of tools a last pass knew of, so that one that has since been removed is still seen as used."""
    root = Path(root) if root else ROOT
    tools = {Path(t).stem: root / t for t in also}
    tools.update({p.stem: p for p in (root / "tools").glob("*.py")})
    helpers = {p.stem: p for d in ("engine", "checks") for p in (root / d).rglob("*.py")}
    seen, used, todo = set(), set(), [Path(script) if Path(script).is_absolute() else root / script]
    while todo:
        f = todo.pop()
        if f in seen:
            continue
        seen.add(f)
        for name in imported_names(f):
            if name in tools:
                used.add(tools[name].relative_to(root).as_posix())
                todo.append(tools[name])
            elif name in helpers and helpers[name] != f:
                todo.append(helpers[name])
    return used


def checks_to_run(scripts, baseline, now_files, reads, now_tools=None, root=None, now_material=None, full_size=False):
    """For tools/check.py --changed. `scripts` are the full checks (paths in the project), `baseline` the record of the
    last pass ({"when", "files": {path: sha}, "material": {path: sha}, "reads": {check: entry}, "quick": [check],
    "checks": {check: when it last passed}}), `now_files` the files as they are, `now_material` the same with the
    parameter tables as a model check sees them (file_hashes), `reads` from check_reads. Returns ({check: reason it must
    run}, {check: date of the pass it is carried from}, the changed files). A check runs if it has no pass on record, if
    its own file, its entry in checks/reads.json or a shared helper in checks/ changed, if a file changed in a folder it
    reads (a check that reads everything runs on any change; one that declares its folders does not run for a
    confirmation alone), or, given `now_tools` (tool_hashes), if one of the kit's tools it uses (tools_used) has changed
    since the pass, or the pass kept no record of the tools. With `full_size`, a check whose last pass was a quick one
    runs again. A tool no check uses changes nothing: after a move to a newer draft only the checks that use a changed
    tool run again."""
    old = (baseline or {}).get("files") or {}
    passed = (baseline or {}).get("checks") or {}
    changed = sorted(f for f in set(old) | set(now_files) if old.get(f) != now_files.get(f))
    was_material = (baseline or {}).get("material")
    material = (sorted(f for f in set(was_material) | set(now_material) if was_material.get(f) != now_material.get(f))
                if was_material is not None and now_material is not None else changed)
    helpers = [f for f in changed if tracked_folder(f) == "checks" and f not in scripts and f != READS
               and not re.match(r"checks/fast/[^/]+\.py$", f)]
    entries = (baseline or {}).get("reads")
    run, carried = {}, {}
    for s in scripts:
        if s not in passed:
            run[s] = "no pass on record"
        elif s in changed:
            run[s] = "the check itself changed"
        elif READS in changed and (entries is None or entries.get(s) != reads_entry(reads.get(s))):
            run[s] = f"its entry in {READS} changed" if entries is not None else f"{READS} changed"
        elif helpers:
            run[s] = f"a file the checks share changed ({helpers[0]})"
        else:
            hit = [f for f in (material if reads.get(s) is not None else changed) if f != READS
                   and (reads.get(s) is None or (tracked_folder(f) in reads[s] and f not in getattr(reads[s], "except_files", ())))]
            if hit:
                run[s] = f"{hit[0]} changed" + (f" (and {len(hit) - 1} more)" if len(hit) > 1 else "")
                continue
            if now_tools is not None:
                was = (baseline or {}).get("tools")
                used = tools_used(s, root, also=was or ())
                moved = sorted(t for t in used if was is None or was.get(t) != now_tools.get(t))
                if moved:
                    run[s] = (f"the kit's {moved[0]} it uses changed" + (f" (and {len(moved) - 1} more)" if len(moved) > 1 else "")
                              if was is not None else f"the last pass kept no record of the kit's tools it uses ({moved[0]})")
                    continue
            if full_size and s in (baseline or {}).get("quick", []):
                run[s] = "its last pass was a quick one"
                continue
            carried[s] = passed[s]
    return run, carried, changed


def model_name(root=None):
    """The name the lead uses for the model, for everything a reader sees (AGENTS.md): the row "Name of the model in text
    that readers see" of decision-problem.md once it is filled in (the lead's own wording, signed at Gate 1); else the
    "Model" line of STATUS.md ("- **Model** (the name used in text): NAME", written at set-up and kept true); else the
    name of the project folder."""
    root = Path(root) if root else ROOT
    try:
        row = re.search(r"^\|\s*Name of the model in text that readers see\s*\|(.*)\|\s*$", (root / "decision-problem.md").read_text(encoding="utf-8"), re.M)
    except OSError:
        row = None
    if row and row.group(1).strip():
        return row.group(1).strip()
    try:
        m = re.search(r"^[-*\s]*\**Model\**\s*(?:\([^)]*\))?\s*:\**[ \t]*(\S.*)$", (root / "STATUS.md").read_text(encoding="utf-8"), re.M)
    except OSError:
        m = None
    name = m.group(1).strip(" *") if m else ""
    return name or root.name


UNSIGNED = "Approved by: ________  Date: ________"      # the signature line of every page a gate signs, before it is signed


def is_signed(text):
    """Does a page's signature line carry a name? "Approved by: A. Lead  Date: 2026-01-04" does. A line with nothing,
    with underscores, with "(not yet)" or with only "Date:" after the colon does not: older pages wrote the unsigned
    line as "Approved by:   Date:", which a test for "anything after the colon" read as signed."""
    m = re.search(r"^Approved by:[ \t]*(.*)$", text or "", re.M)
    name = re.split(r"\s+Date:", " " + m.group(1), 1)[0].strip() if m else ""
    return bool(name) and not re.fullmatch(r"[_\s.\-]*|\(?not yet\)?|Date:.*", name, re.I)


def release_row(label, root=None):
    """The entry of one row of the signed release (reports/release.md, "Gate 5 decisions"), as written at signing: ""
    while the release is not signed or the row is empty."""
    root = Path(root) if root else ROOT
    try:
        text = (root / "reports" / "release.md").read_text(encoding="utf-8")
    except OSError:
        return ""
    if not is_signed(text):
        return ""
    m = re.search(r"^\|\s*" + re.escape(label) + r"\s*\|(.*)\|\s*$", text, re.M)
    return m.group(1).strip() if m else ""


def released(root=None):
    """Whether Gate 5 is signed as a release (its Release row says yes, not "No: not yet")."""
    row = release_row("Release", root).lower()
    return bool(row) and not row.startswith("no")


PRACTICE = "Practice model, not for use"


def practice_project(root=None):
    """Whether the project is a practice project (teaching, a test or a first sketch), the lead's choice at set-up: the
    row "Kind of project" of decision-problem.md begins with "A practice project". Such a project has no search of the
    literature, and every product it makes says "Practice model, not for use" (playbooks/0-start.md). A project with
    no such row, or with the row not filled in, is a real analysis."""
    root = Path(root) if root else ROOT
    try:
        row = re.search(r"^\|\s*Kind of project\s*\|(.*)\|\s*$", (root / "decision-problem.md").read_text(encoding="utf-8"), re.M)
    except OSError:
        return False
    return bool(row) and row.group(1).strip().lower().startswith(("practice", "a practice"))


MODEL_FOLDERS = ("engine", "inputs")


def model_hashes(root=None):
    """engine/ and inputs/ as the released model sees them: what the release lock compares (release_lock)."""
    return {p: h for p, h in file_hashes(root, material=True).items() if tracked_folder(p) in MODEL_FOLDERS}


def gate5_record(root=None):
    """(the answers file, the record) of the signed Gate 5 form, or (None, None)."""
    forms = (Path(root) if root else ROOT) / "reports" / "forms"
    for a in sorted(forms.glob("*.answers.json")) if forms.exists() else []:
        if re.search(r"\.v\d+\.answers\.json$", a.name):
            continue
        try:
            rec = json.loads(a.read_text(encoding="utf-8"))
            spec = json.loads((forms / a.name.replace(".answers.json", ".json")).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if spec.get("gate") == 5 and rec.get("signed"):
            return a, rec
    return None, None


def model_covered(model, root=None):
    """Whether the last full pass of the checks on this computer covers this engine/ and inputs/ (model_hashes)."""
    try:
        was = json.loads(((Path(root) if root else ROOT) / "checks" / "last-check.json").read_text(encoding="utf-8"))["baseline"]["material"]
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return {f: h for f, h in was.items() if tracked_folder(f) in MODEL_FOLDERS} == model


def _saved_model_hashes(root, tag):
    """model_hashes of a saved version (its git tag), or None: for a release signed before the signature kept them."""
    try:
        ls = subprocess.run(["git", "ls-tree", "-r", "-z", tag, "--", *MODEL_FOLDERS], cwd=root, capture_output=True)
        if ls.returncode != 0:
            return None
        files = {}
        for entry in filter(None, ls.stdout.split(b"\0")):
            meta, path = entry.split(b"\t", 1)
            rel = path.decode("utf-8", errors="replace")
            if Path(rel).name not in SKIP and not SKIP_FOLDERS.intersection(Path(rel).parts):
                files[rel] = meta.split()[2]
        got = subprocess.run(["git", "cat-file", "--batch"], input=b"".join(o + b"\n" for o in files.values()), cwd=root, capture_output=True)
        if got.returncode != 0:
            return None
    except OSError:
        return None
    out, data, at = {}, got.stdout, 0
    for rel in files:
        end = data.index(b"\n", at)
        size = int(data[at:end].split()[-1])
        blob = data[end + 1:end + 1 + size]
        at = end + 2 + size
        out[rel] = hashlib.sha256(material_data(blob) if rel.startswith("inputs/") and rel.endswith(".csv") else blob).hexdigest()
    return out or None


def release_lock(root=None):
    """None if the model is not released, or it cannot be told what was released, or the released model has passed no
    full check. Else {"version": "v61" or "",
    "changed": [files of engine/ and inputs/ that differ from the released model]}. While nothing has changed the
    release holds: no gate or form is signed again, tools/check.py runs only two silent checks, and every save
    publishes (the lead, 28 December 2026). The released model is the one Gate 5 kept at its signature (model_sha),
    or, for a release signed before that was kept, the saved version the release names."""
    root = Path(root) if root else ROOT
    if not released(root):
        return None
    rec = gate5_record(root)[1]
    if rec is None:
        return None
    m = re.search(r"\bv\d+\b", release_row("Release", root))
    version = m.group(0) if m else ""
    was = rec["signed"].get("model_sha")
    kept = was is not None
    if not kept and version:
        was = _saved_model_hashes(root, version)
    if was is None:
        return None
    now = model_hashes(root)
    changed = sorted(f for f in set(was) | set(now) if was.get(f) != now.get(f))
    new = [f for f in changed if f not in was]
    if new and not kept:                               # a file git leaves out was never in the saved version
        r = subprocess.run(["git", "check-ignore", "-z", "--stdin"], input="\0".join(new) + "\0", cwd=root, capture_output=True, text=True)
        changed = [f for f in changed if f not in set(filter(None, r.stdout.split("\0")))]
    # a signature on a model no full pass covers locks nothing: the checks run until one does (a saved version passed)
    if kept and not changed and not rec["signed"].get("checked") and not model_covered(now, root):
        return None
    return {"version": version, "changed": changed}


IDENTIFIER = re.compile(r'"(mrn|medical_record|medical_record_number|nhs_number|patient_id|patient_name|date_of_birth|birth_date|ssn)"', re.I)


def page_identifiers(page):
    """Fields in the built page that would name or number a person. A narrow test: it finds these field names, not
    every way a page could carry a person's record."""
    try:
        text = Path(page).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return sorted({m.lower() for m in IDENTIFIER.findall(text)})


def page_path():
    """The built dashboard page: `page` in publish.json, else reports/dashboard.html."""
    try:
        return ROOT / json.loads(PUBLISH.read_text()).get("page", "reports/dashboard.html")
    except (OSError, ValueError):
        return ROOT / "reports" / "dashboard.html"


def read_stamp():
    try:
        return json.loads(STAMP.read_text())
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------- the activity log
LOG_DIR = ROOT / "log"
ACTIVITY = LOG_DIR / "activity.jsonl"                  # one entry per line, added at the end, never edited
READABLE = LOG_DIR / "activity-log.md"                 # the same entries as a page to read; made by tools/log.py build
FIRST = "0" * 64                                       # the "previous" value of the first entry
# What the assistant writes: the lead's prompt, a plan, what was done, a decision, a finding, the use of a helper,
# a note, a correction of an earlier entry, the summary at the end of a session.
WRITTEN = ("prompt", "plan", "did", "decision", "finding", "helper", "note", "correct", "end")
# What the tools write themselves.
BY_TOOL = ("session", "setup", "check", "save", "run", "analysis")


def now():
    """The time on this computer's clock, with its offset from UTC. Records take their times from here, never from memory."""
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def log_started():
    return ACTIVITY.exists()


def _lines():
    return [x for x in ACTIVITY.read_text(encoding="utf-8").splitlines() if x.strip()] if ACTIVITY.exists() else []


def read_log():
    """The entries of the activity log, oldest first. Empty if the log has not been started."""
    return [json.loads(line) for line in _lines()]


def log_problems():
    """Faults in the log itself: an entry changed or removed after it was written, or numbers out of order. Empty if sound."""
    if not ACTIVITY.exists():
        return ["the activity log has not been started (python tools/log.py start --assistant NAME)"]
    prev = FIRST
    for i, line in enumerate(_lines(), start=1):
        try:
            e = json.loads(line)
        except ValueError:
            return [f"entry {i} of the activity log cannot be read"]
        if e.get("n") != i:
            return [f"entry {i} of the activity log carries the number {e.get('n')}: an entry was removed or added out of order"]
        if e.get("prev") != prev:
            return [f"entry {i} of the activity log does not follow entry {i - 1} as it was written: an earlier entry was changed or removed"]
        prev = hashlib.sha256(line.encode("utf-8")).hexdigest()
    # The chain cannot show a change to the newest entries: nothing follows them yet. The log saved with the last version can.
    version, saved = _saved_log()
    if saved is not None and _lines()[:len(saved)] != saved:
        return [f"the activity log no longer begins with the log that was saved in {version}: entries saved then were changed or removed"]
    return []


def _saved_log():
    """The activity log as it stood in the last saved version: (version, its lines). (None, None) if there is none."""
    import subprocess
    try:
        tags = subprocess.run(["git", "tag", "--list", "v*"], cwd=ROOT, capture_output=True, text=True)
        numbers = [int(t[1:]) for t in tags.stdout.split() if t[1:].isdigit()]
        if tags.returncode != 0 or not numbers:
            return None, None
        version = f"v{max(numbers)}"
        r = subprocess.run(["git", "show", f"{version}:log/activity.jsonl"], cwd=ROOT, capture_output=True)
        if r.returncode != 0:
            return None, None
        return version, [x for x in r.stdout.decode("utf-8").splitlines() if x.strip()]
    except OSError:
        return None, None


def _session_asked(session, latest):
    """The session number this chat named (tools/log.py --session N, or SHEENA_SESSION), if a session with that number was
    started; otherwise the newest session. Two chats in one folder each keep their own."""
    asked = str(session or os.environ.get("SHEENA_SESSION") or "").strip()
    if asked.isdigit() and 1 <= int(asked) <= latest:
        return int(asked)
    if asked and latest:
        print(f"NOTE  no session {asked} was started here: this entry goes to the newest session, {latest}.", file=sys.stderr)
    return latest


def log_event(kind, text="", session=None, **fields):
    """Add one entry at the end of the activity log and return it. The time comes from the clock. Each entry carries the
    SHA-256 of the line before it, so a later change to an earlier entry shows (tools/log.py verify)."""
    LOG_DIR.mkdir(exist_ok=True)
    lock = LOG_DIR / ".lock"
    for _ in range(200):                               # two commands may write at once: take turns
        try:
            os.close(os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > 30:
                    lock.unlink()                      # left behind by a command that was stopped
            except OSError:
                pass
            time.sleep(0.05)
    else:
        raise RuntimeError("the activity log is in use by another command (log/.lock); try again")
    try:
        lines = _lines()
        latest = 0
        for line in reversed(lines):
            e = json.loads(line)
            if e.get("kind") == "session":
                latest = e.get("session", 0)
                break
        number = latest + 1 if kind == "session" else _session_asked(session, latest)
        entry = {"n": len(lines) + 1, "time": now(), "session": number, "kind": kind, "text": text}
        entry.update({k: v for k, v in fields.items() if v not in (None, "", [], {})})
        entry["prev"] = hashlib.sha256(lines[-1].encode("utf-8")).hexdigest() if lines else FIRST
        line = json.dumps(entry, ensure_ascii=False) + "\n"
        with ACTIVITY.open("a", encoding="utf-8") as f:
            f.write(line)
        raw = line.encode("utf-8")                     # read it back: a synchronised folder can send a write to a copy beside the file
        with ACTIVITY.open("rb") as f:
            f.seek(max(0, ACTIVITY.stat().st_size - len(raw)))
            if f.read() != raw:
                raise RuntimeError(f"entry {entry['n']} was written to the activity log and is not at its end when read back. Look in log/ for a "
                                   "copy left by a synchronised folder (\"activity 2.jsonl\"), and run python tools/log.py verify before going on")
        return entry
    finally:
        try:
            lock.unlink()
        except OSError:
            pass


def log_by_tool(kind, text="", **fields):
    """For the tools' own entries: written only once the log has been started, and a failure to write never stops the tool."""
    if not log_started():
        return None
    try:
        return log_event(kind, text, **fields)
    except Exception as err:                           # noqa: BLE001
        print(f"Warning: the activity log could not be written ({err}).")
        return None


def _minutes(a, b):
    """Minutes from time a to time b (as the log writes them); a very large number where either cannot be read."""
    try:
        return abs((datetime.datetime.fromisoformat(str(b)) - datetime.datetime.fromisoformat(str(a))).total_seconds()) / 60
    except (TypeError, ValueError):
        return 1e9


def log_ready_for_save(session=None):
    """May a version be saved? Yes if the log is sound, holds the lead's prompt for the session in progress, and says what
    was done or decided since the last save. The session is the one this chat named, or the newest; a chat that names its
    session needs its own prompt and its own work, not another chat's. Returns (ready, the reason if not)."""
    problems = log_problems()
    if problems:
        return False, problems[0]
    entries = read_log()
    starts = [i for i, e in enumerate(entries) if e["kind"] == "session"]
    named = bool(session or os.environ.get("SHEENA_SESSION"))
    number = None
    if starts:
        asked = str(session or os.environ.get("SHEENA_SESSION") or "").strip()
        if asked and not any(entries[i].get("session") == (int(asked) if asked.isdigit() else None) for i in starts):
            return False, f"no session {asked} was started here: use the number `python tools/log.py start` printed in this chat"
        number = _session_asked(session, entries[starts[-1]].get("session", 0))
        start = next((i for i in reversed(starts) if entries[i].get("session") == number), starts[-1])
        current = [e for e in entries[start:] if e.get("session") == number]
    else:
        start, current = 0, entries
    if not any(e["kind"] == "prompt" for e in current):
        # a prompt logged just before the session's own start entry, in the same conversation, is this session's prompt
        before = entries[start - 1] if start and not named else None
        if before and before["kind"] == "prompt" and _minutes(before.get("time"), current[0].get("time")) <= 30:
            pass
        else:
            late = next((e for e in reversed(entries[:start]) if e["kind"] == "prompt"), None)
            return False, ("the activity log holds no prompt from the lead for this session"
                           + (f": the last one (entry {late['n']}, {str(late.get('time'))[11:16]}) was logged before this session's start entry "
                              f"(entry {current[0]['n']}, {str(current[0].get('time'))[11:16]}) and more than half an hour or another entry apart, so it counts "
                              "for the session before. Log the lead's words again" if late else "")
                           + " (python tools/log.py prompt \"the lead's words\")")
    since = entries
    for i in range(len(entries) - 1, -1, -1):
        if entries[i]["kind"] == "save":
            since = entries[i + 1:]
            break
    if named and number is not None:
        since = [e for e in since if e.get("session") == number]
    if not any(e["kind"] in ("did", "decision") for e in since):     # a decision by the lead is work worth saving on its own
        return False, ("the activity log says nothing was done or decided since the last save "
                       "(python tools/log.py did \"what was done\", or decision \"what the lead decided\")")
    return True, ""


# ---------------------------------------------------------------- times: this computer, and the run log
RUN_LOG = ROOT / "runs" / "run-log.csv"
# The point at which a long piece of work goes to the lead before it starts (playbooks/6-analyse.md, "Long runs").
# The lead set it at 4 to 6 hours of the lead's own computer (12 Dec 2026); the tools act at the lower end.
LONG_RUN_HOURS = 4
LONG_RUN_HOURS_UPPER = 6
RUN_STATUSES = ("superseded", "comparison only")
RUN_COLUMNS = ("run", "date", "version", "purpose", "strategy", "settings", "seed", "patients", "draws", "seconds", "output_folder",
               "notes", "status", "superseded_by", "analysis", "simulations", "cores", "computer", "jobs", "job_seconds")
ANALYSES = ("base case", "scenarios", "one-way", "probabilistic", "replay", "comparison", "diagnostic", "other")


def computer():
    """This computer in one line: processor, cores, memory, system. Written into the run log so a time can be read later."""
    import platform
    import subprocess
    chip, memory = platform.processor() or platform.machine(), ""
    try:
        if platform.system() == "Darwin":
            chip = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip() or chip
            memory = f"{int(subprocess.run(['sysctl', '-n', 'hw.memsize'], capture_output=True, text=True).stdout) / 2**30:.0f} GB"
        elif platform.system() == "Linux":
            for line in open("/proc/cpuinfo"):
                if line.startswith("model name"):
                    chip = line.split(":", 1)[1].strip()
                    break
            for line in open("/proc/meminfo"):
                if line.startswith("MemTotal"):
                    memory = f"{int(line.split()[1]) / 2**20:.0f} GB"
                    break
    except (OSError, ValueError):
        pass
    system = f"{platform.system()} {platform.release()}".replace("Darwin", "macOS (Darwin)")
    return ", ".join(x for x in (chip, f"{os.cpu_count()} cores", memory, system) if x)


def current_version():
    """The last saved version, with a note if the run is not made from it as saved: "+ unsaved changes" if the engine or the
    inputs have changed since the save, "+ unchecked changes" if the files are not the ones the last full check passed."""
    import csv
    import subprocess
    try:
        rows = list(csv.DictReader((ROOT / "versions.csv").open(newline="", encoding="utf-8")))
        version = rows[-1]["version"] if rows else ""
    except OSError:
        version = ""
    if not version:
        return "none saved"
    g = subprocess.run(["git", "status", "--porcelain", "--", "engine", "inputs", "reference", "tools", "reports/scripts"], cwd=ROOT, capture_output=True, text=True)
    if g.returncode == 0 and g.stdout.strip():
        return version + " + unsaved changes"
    stamp = read_stamp()
    if not stamp or not stamp.get("passed") or stamp.get("level") != "full" or stamp.get("fingerprint") != fingerprint():
        return version + " + unchecked changes"
    return version


def can_record_run(run, analysis):
    import csv
    """Raise, before a run starts, what record_run would refuse after it: a kind of analysis that is not one of ANALYSES,
    or a run name the run log holds already. Call it first in the script that runs an analysis: one project's run of
    half an hour finished with its results on disk and no row in the run log, for "scenario" typed for "scenarios"."""
    if analysis not in ANALYSES:
        raise ValueError(f"analysis must be one of {ANALYSES}, not {analysis!r}: nothing was run")
    if RUN_LOG.exists() and RUN_LOG.stat().st_size:
        with RUN_LOG.open(newline="", encoding="utf-8") as f:
            if any(r.get("run") == run for r in csv.DictReader(f)):
                raise ValueError(f"a run called {run!r} is in runs/run-log.csv already: give this run its own name (for example {run}-2); nothing was run")


def record_run(run, analysis, seconds, patients="", draws="", simulations=1, cores="", purpose="", strategy="", settings="",
               seed="", output_folder="", notes="", computer_name="", version="", jobs="", job_seconds=""):
    """Add one analysis to runs/run-log.csv and to the activity log. Call it from the script that runs the analysis, with the
    time it measured. `analysis` is one of ANALYSES; `simulations` is the number of separate simulations in the run (strategies
    times scenarios); `cores` is the number of processor cores the run used, or, for a run split into jobs on a cluster,
    the cores of one job, with the number of jobs in `jobs` and the run time of the jobs added up in `job_seconds`
    (`seconds` stays the time on the clock). Without them a run of 100 jobs of 8 cores reads as a run on 8 cores. The date, the version and the computer are
    filled in here (the computer and the version unless `computer_name` and `version` give them, as for a run gathered from a
    cluster, which ran from a saved version checked out there; tools/cluster.py). Rows are never
    deleted (playbooks/4-build.md); to mark one superseded, use tools/runs.py."""
    import csv
    if analysis not in ANALYSES:
        raise ValueError(f"analysis must be one of {ANALYSES}, not {analysis!r}")
    row = {"run": run, "date": now()[:10], "version": version or current_version(), "purpose": purpose or analysis, "strategy": strategy,
           "settings": settings, "seed": seed, "patients": patients, "draws": draws, "seconds": round(float(seconds), 1 if float(seconds) >= 10 else 4),      # a short run keeps the figures a rate is taken from
           "output_folder": output_folder, "notes": notes, "status": "", "superseded_by": "", "analysis": analysis,
           "simulations": simulations, "cores": cores, "computer": computer_name or computer(), "jobs": jobs,
           "job_seconds": round(float(job_seconds), 1) if str(job_seconds).strip() else ""}
    busy = busy_note(cores)                            # before the row is written, so that the note is in the run log itself
    if busy:
        row["notes"] = (row["notes"] + "; " if row["notes"] else "") + busy
    RUN_LOG.parent.mkdir(exist_ok=True)
    old, header = [], list(RUN_COLUMNS)
    if RUN_LOG.exists() and RUN_LOG.stat().st_size:
        with RUN_LOG.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            old = list(reader)
            header = list(reader.fieldnames or []) + [c for c in RUN_COLUMNS if c not in (reader.fieldnames or [])]
    if any(r.get("run") == run for r in old):
        raise ValueError(f"a run called {run!r} is in runs/run-log.csv already; give each run its own name (for example "
                         f"{run}-2), so tools/runs.py can tell them apart")
    with RUN_LOG.open("w", newline="", encoding="utf-8") as f:      # written whole, so an older log gains the newer columns
        w = csv.DictWriter(f, fieldnames=header, restval="")
        w.writeheader()
        w.writerows(old + [row])
    if "unsaved" in row["version"] or row["version"] == "none saved":
        import sys
        print(f"Note: run {run!r} came from {row['version']}, not a saved version. Results that will be reported come from a "
              "saved version (playbooks/6-analyse.md): save with tools/save.py, run again, and mark this run superseded "
              "with tools/runs.py.", file=sys.stderr)
    log_by_tool("analysis", run, analysis=analysis, patients=patients, draws=draws, simulations=simulations,
                seconds=row["seconds"], cores=cores, version=row["version"])
    return row


def mark_run(run, status, superseded_by="", reason=""):
    """Mark a row of runs/run-log.csv as `superseded` (by another run in the log) or `comparison only`. The row stays; the
    reason is added to its notes with the date; the change is entered in the activity log. `superseded_by` may be "none yet",
    and filled in later by marking the run again with its replacement. Refused: an unknown run, an unknown status, a run
    marked already (other than filling in "none yet"), `superseded` without a replacement, or a replacement not in the log."""
    import csv
    if status not in RUN_STATUSES:
        raise ValueError(f"status must be one of {RUN_STATUSES}, not {status!r}")
    if not reason.strip():
        raise ValueError("say why (reason)")
    if not RUN_LOG.exists():
        raise ValueError("there is no run log yet")
    with RUN_LOG.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows, header = list(reader), list(reader.fieldnames or [])
    header += [c for c in ("status", "superseded_by") if c not in header]
    names = [r["run"] for r in rows]
    if run not in names:
        raise ValueError(f"no run called {run!r} in the run log")
    if status == "superseded" and not superseded_by:
        raise ValueError("a superseded run needs the run that replaces it (superseded_by)")
    if superseded_by and superseded_by != "none yet" and superseded_by not in names:
        raise ValueError(f"the replacing run {superseded_by!r} is not in the run log; record it first, or write 'none yet'")
    if superseded_by == run:
        raise ValueError("a run cannot replace itself")
    for r in rows:
        if r["run"] == run:
            filling_in = (r.get("status") == "superseded" and (r.get("superseded_by") or "").strip() == "none yet"
                          and status == "superseded" and superseded_by not in ("", "none yet"))
            if (r.get("status") or "").strip() and not filling_in:
                raise ValueError(f"{run!r} is already marked {r['status']!r}")
            r["status"], r["superseded_by"] = status, superseded_by
            r["notes"] = ((r.get("notes") or "") + f"; {status} on {now()[:10]}: {reason}").lstrip("; ")
    with RUN_LOG.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, restval="")
        w.writeheader()
        w.writerows(rows)
    log_by_tool("note", f"run {run} marked {status}" + (f", replaced by {superseded_by}" if superseded_by else "") + f": {reason}")


def busy_run(run, why):
    """Say of a run in runs/run-log.csv that its results stand and its time does not: other work held the computer
    while it ran. The words "computer busy" go into its notes with the date and the reason; tools/time_report.py then
    shows the run and leaves its time out of the engine's rate wherever a run of that kind was timed on a quiet
    computer. Refused: an unknown run, no reason."""
    import csv
    if not (why or "").strip():
        raise ValueError("say what was using the computer (why)")
    with RUN_LOG.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows, header = list(reader), list(reader.fieldnames or [])
    row = next((r for r in rows if r.get("run") == run), None)
    if row is None:
        raise ValueError(f"no run called {run!r} in the run log")
    row["notes"] = ((row.get("notes") or "").strip() + "; " if (row.get("notes") or "").strip() else "") + f"computer busy, said on {now()[:10]}: {why.strip()}"
    with RUN_LOG.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, restval="")
        w.writeheader()
        w.writerows(rows)
    log_by_tool("correct", f"Run {run} marked as timed on a busy computer: {why.strip()}", run=run)
    return row


def correct_run(run, column, value, why):
    """Correct one value of a row of runs/run-log.csv (a number of cores recorded for one job of many, a time recorded
    in other units by an older tool). The row stays, the old value is kept in its notes with the date and the reason,
    and the change is entered in the activity log. Refused: an unknown run or column; the columns that have their own
    command or are never changed (run, status, superseded_by, notes, date, version); a value equal to the old one; no reason."""
    import csv
    if not (why or "").strip():
        raise ValueError("say why (the reason is kept in the row's notes)")
    if not RUN_LOG.exists():
        raise ValueError("there is no run log yet")
    with RUN_LOG.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows, header = list(reader), list(reader.fieldnames or [])
    if column in ("run", "status", "superseded_by", "notes", "date", "version"):
        raise ValueError(f"{column} is not corrected here" + (": use supersede or comparison-only" if column in ("status", "superseded_by") else ""))
    if column not in header and column not in RUN_COLUMNS:
        raise ValueError(f"the run log has no column {column!r}; columns: {', '.join(header)}")
    header += [c for c in RUN_COLUMNS if c not in header]           # an older log gains the newer columns
    hit = [r for r in rows if r["run"] == run]
    if not hit:
        raise ValueError(f"no run called {run!r} in the run log")
    old = (hit[0].get(column) or "").strip()
    if old == str(value).strip():
        raise ValueError(f"{column} of {run} is {old!r} already")
    hit[0][column] = str(value).strip()
    hit[0]["notes"] = ((hit[0].get("notes") or "") + f"; {column} corrected on {now()[:10]} from {old or 'empty'} to {str(value).strip()}: {why.strip()}").lstrip("; ")
    with RUN_LOG.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, restval="")
        w.writeheader()
        w.writerows(rows)
    log_by_tool("note", f"run {run}: {column} corrected from {old or 'empty'} to {str(value).strip()}: {why.strip()}")


def expect_rows(n_read, n_expected, what):
    """Stop if a table that was read does not hold the number of rows it should. A read across a network or from a cloud
    folder can come back short without an error. Call it after every read of a table of results."""
    if int(n_read) != int(n_expected):
        raise RuntimeError(f"{what}: {int(n_read):,} rows were read, {int(n_expected):,} were expected. The file was not read whole; "
                           "copy it to this computer with tools/legacy_files.py copy and read the copy.")
    return int(n_read)


# ---------------------------------------------------------------- the null tests chosen for the model
NULL_TESTS = ROOT / "reports" / "null-tests.csv"
NULL_KINDS = ("same engine", "outside comparator", "identity")


def null_test_notes(table=None, root=None):
    """What reports/null-tests.csv says about the null tests of this model (playbooks/5-verify.md, "Which null tests
    apply"). Returns (problems, notes). A problem fails the full check: a decision with nobody's name on it, a null judged
    not to apply without a reason, a same-engine null with a tolerance other than "identical", a check that is named and
    does not exist. A note is printed and fails nothing: nothing decided yet, a proposal waiting for the lead, a null
    that applies and has no check yet. A project without the table gets neither."""
    import csv
    table = Path(table) if table else NULL_TESTS
    root = Path(root) if root else ROOT
    if not table.exists():
        return [], []
    with table.open(newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if any((v or "").strip() for v in r.values())]
    get = lambda r, k: (r.get(k) or "").strip()      # noqa: E731
    problems, notes = [], []
    if not rows:
        if any((root / "engine").glob("*.py")):
            notes.append("no null test has been proposed for this model yet (reports/null-tests.csv; playbooks/5-verify.md, \"Which null tests apply\")")
        return problems, notes
    for i, r in enumerate(rows, start=1):
        name = get(r, "id") or f"row {i}"
        applies, kind, check = get(r, "applies").lower(), get(r, "kind").lower(), get(r, "check")
        if applies not in ("", "yes", "no"):
            problems.append(f"null test {name}: `applies` is '{get(r, 'applies')}'; it is yes, no, or empty until the lead has decided")
            continue
        if kind and kind not in NULL_KINDS:
            problems.append(f"null test {name}: `kind` is '{get(r, 'kind')}'; it is one of: {', '.join(NULL_KINDS)}")
        if not applies:
            notes.append(f"null test {name} is proposed ({get(r, 'recommendation') or 'no recommendation written'}) and waits for the lead's decision")
            continue
        if not get(r, "decided_by"):
            problems.append(f"null test {name}: marked '{applies}' but `decided_by` is empty; whether a null test applies is the lead's decision")
        elif get(r, "decided_by").lower().startswith("assistant"):
            notes.append(f"null test {name}: '{applies}' is the assistant's choice and waits for the lead's confirmation")
        if applies == "no":
            if not (get(r, "recommendation_reason") or get(r, "note")):
                problems.append(f"null test {name}: judged not to apply, with no reason written")
            continue
        if kind == "same engine" and not get(r, "tolerance").lower().startswith("identical"):
            problems.append(f"null test {name}: both sides are runs of the same engine, so the tolerance is \"identical\", not '{get(r, 'tolerance')}'")
        if not check:
            notes.append(f"null test {name} applies and has no check yet")
        elif not (root / check).exists():
            problems.append(f"null test {name}: its check, {check}, does not exist")
        elif not get(r, "result"):
            notes.append(f"null test {name}: no result is written in the table yet")
    return problems, notes


def null_test_results(outputs, table=None):
    """Write each null test's result into reports/null-tests.csv from what its check printed, so the `result` column is
    read from the run and never typed (AGENTS.md, "Numbers in text come from files"). `outputs` maps a check's path in
    the project ("checks/full/21_null_test.py") to the text it printed. The words come from templates/null-test-check.py:
        "The null test passes."                                             -> passes
        "The null test does not pass."                                      -> does not pass
        "does not pass on the model as built (finding N)" and "The recorded result holds."
                                                                            -> does not pass (finding N); a fuller entry
                                                                               that already starts "does not pass" is kept
                                                                               (for example ", accepted by the lead (decision of DATE)")
    A check that printed none of these, or did not run, leaves its row as it is. Returns the changes made, in words."""
    import csv
    table = Path(table) if table else NULL_TESTS
    if not table.exists():
        return []
    with table.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows, cols = list(reader), list(reader.fieldnames or [])
    if "result" not in cols or "check" not in cols:
        return []
    changes = []
    for r in rows:
        out = outputs.get((r.get("check") or "").strip())
        if out is None or (r.get("applies") or "").strip().lower() != "yes":
            continue
        old = (r.get("result") or "").strip()
        m = re.search(r"does not pass on the model as built \(finding ([^)]*)\)", out)
        if "The null test passes." in out:
            new = "passes"
        elif m and "The recorded result holds." in out:
            new = old if old.startswith("does not pass") else f"does not pass (finding {m.group(1)})"
        elif "The null test does not pass." in out or "The recorded result no longer holds." in out:
            new = old if old.startswith("does not pass") and "The recorded result no longer holds." not in out else "does not pass"
        else:
            continue
        if new != old:
            r["result"] = new
            changes.append(f"{(r.get('id') or '').strip() or r['check']}: {new}" + (f" (was: {old})" if old else ""))
    if changes:
        with table.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
    return changes


RELEASE_WORDS = {"base case": "base case", "scenario": "scenarios", "one-way": "one-way", "probabilistic": "probabilistic"}


def release_problems(root=None):
    """What the signed release (reports/release.md, "Gate 5 decisions") claims and the project does not support. Each
    analysis named in its Analyses row needs a run of that analysis in runs/run-log.csv that is in use (not superseded,
    not a comparison only); each product named in its Products row (workbook, methods, dashboard) needs its file; and
    nothing may be named in its Not done row too. Nothing to check before Gate 5 is signed, or while its Release row
    says no (not yet released: what it names is still to do; release_planned lists it)."""
    import csv
    root = Path(root) if root else ROOT
    rel = root / "reports" / "release.md"
    if not rel.exists():
        return []
    text = rel.read_text(encoding="utf-8")
    if not is_signed(text):
        return []
    row = lambda label: (re.search(r"^\|\s*" + label + r"\s*\|(.*)\|\s*$", text, re.M) or [None, ""])[1].lower()   # noqa: E731
    claimed = row("Analyses")
    # what is not done, without what was only not reviewed: "independent review of the dashboard" is not "no dashboard"
    not_done = "; ".join(s for s in re.split(r"[;.]", row("Not done")) if "review" not in s)
    if row("Release").strip().startswith("no"):     # signed as not yet released: what it names is planned, not claimed
        return []
    practice = ["a practice project is released only as a practice model: the Release row of reports/release.md must say so "
                "(\"Yes: release as vN as a practice model, not for use\"), or say no"] if practice_project(root) and "practice" not in row("Release") else []
    log = root / "runs" / "run-log.csv"
    rows = list(csv.DictReader(log.open(newline="", encoding="utf-8"))) if log.exists() else []
    in_use = {(r.get("analysis") or "").strip() for r in rows if (r.get("status") or "").strip() not in RUN_STATUSES}
    problems = practice
    # the methods text takes the funding and the conflicts of interest from the signed release ({{funding}}, {{conflicts}}):
    # built before the signature, it still says they are to come
    m_dir = root / "reports" / "methods"
    if (m_dir / "methods.md").exists() and (m_dir / "methods-template.md").exists() and "{{funding}}" in (m_dir / "methods-template.md").read_text(encoding="utf-8"):
        built = (m_dir / "methods.md").read_text(encoding="utf-8")
        for label in ("Funding", "Conflicts of interest"):
            said = release_row(label, root)
            if said and said not in built:
                problems.append(f"the methods text does not hold what the signed release says under {label}: build it again "
                                "(python reports/methods/build_methods.py), then the dashboard, before the save")
    for word, analysis in RELEASE_WORDS.items():
        if word in claimed:
            if analysis not in in_use:
                problems.append(f"the release names the {word} analysis, but runs/run-log.csv has no {analysis} run in use")
            if any(re.fullmatch(rf"(?:the |a )?{re.escape(word)}s?(?: sensitivity)?(?: analys[ie]s)?", part.split(":")[0].strip())
                   for part in not_done.split(";")):       # "Scenarios on the price: later" leaves the scenarios that were run released
                problems.append(f"the release names the {word} analysis both as released and as not done")
    products = row("Products")
    files = {"workbook": ["reports/results.xlsx"], "methods": ["reports/methods/methods.md"],
             "dashboard": [page_path().relative_to(ROOT).as_posix() if root == ROOT else "reports/dashboard.html"]}
    for word, paths in files.items():
        if word in products:
            if not any((root / p).exists() for p in paths):
                problems.append(f"the release names the {word}, but {paths[0]} has not been made")
            if word in not_done:
                problems.append(f"the release names the {word} both as released and as not done")
    return problems


AI_REPORT = "reports/ai-use-report.md"                 # the report on how AI was used, built once Gate 5 is signed (tools/ai_use_report.py)
AI_MODELS_MARK = "**AI models on record.**"            # the sentence the report and the methods text both carry, word for word


def ai_report_problems(root=None):
    """What is wrong with the report on how AI was used, once Gate 5 is signed as a release: there is none; it was built
    before the release as it is now signed; a row of one of its tables has an empty cell (a row may say "Not reported",
    with why; it may not be blank); a question of ELEVATE-GenAI, a principle of NICE's draft framework or an item of
    its AI declaration checklist is missing; it claims that the work meets one of the two documents; a practice
    project's report does not say so; or the methods text does not point to it or names other AI models than it does.
    Nothing to check before Gate 5 is signed as a release: a project that stops earlier has no such report."""
    root = Path(root) if root else ROOT
    if not released(root):
        return []
    f, again = root / AI_REPORT, "build it again (python tools/ai_use_report.py build)"
    if not f.exists():
        return [f"Gate 5 is signed as a release and the project has no report on how AI was used ({AI_REPORT}): build it "
                "(python tools/ai_use_report.py build) before the save"]
    text = f.read_text(encoding="utf-8", errors="replace")
    problems = []
    m = re.search(r"<!-- ai-use-report: release=([0-9a-f]*) ", text)
    if not m or m.group(1) != text_sha(root / "reports" / "release.md"):
        problems.append(f"{AI_REPORT} was built before the release as it is now signed (reports/release.md has changed since, or was signed after): {again}")
    blank = [str(i) for i, line in enumerate(text.splitlines(), 1) if line.startswith("|") and not re.fullmatch(r"\|(\s*:?-+:?\s*\|)+\s*", line)
             and any(not c.strip() for c in line.strip()[1:-1].split("|"))]
    if blank:
        problems.append(f"{AI_REPORT} has a row with an empty cell (line {', '.join(blank[:5])}): a row may say \"Not reported\" and why, never nothing; {again}")
    for n, what, found in ((22, "questions of ELEVATE-GenAI", len(re.findall(r"^\| (?:\*\*[^*]+\*\* )?(?:10|[1-9])[abc]\. ", text, re.M))),
                           (20, "items of NICE's AI declaration checklist", len(re.findall(r"^\| (?:[1-9]|1\d|20) \| ", text, re.M))),
                           (10, "principles of NICE's draft framework", sum(1 for x in ("Data compliance", "Responsible use", "Accountability", "Human oversight", "Validation",
                                                                                         "Fairness and equity", "Reproducibility", "AI lifecycle management", "Explainability", "Transparency")
                                                                            if re.search(r"^\| \*\*" + x + r"\.\*\* ", text, re.M)))):
        if found != n:
            problems.append(f"{AI_REPORT} holds {found} of the {n} {what}: it is built, not edited; {again}")
    if re.search(r"\b(complies|compliant|in compliance|conforms|in line|accordance) with (the )?(NICE|ELEVATE|ISPOR)", text, re.I):
        problems.append(f"{AI_REPORT} claims that the work meets one of the two documents: it says what was done and where the record is, and a reader judges; {again}")
    if practice_project(root) and PRACTICE not in text.split("\n## ")[0]:
        problems.append(f"{AI_REPORT} is a practice project's and does not say \"{PRACTICE}\" at its head: {again}")
    methods = root / "reports" / "methods" / "methods.md"
    if methods.exists():
        said = methods.read_text(encoding="utf-8", errors="replace")
        ours = next((line.strip() for line in text.splitlines() if line.startswith(AI_MODELS_MARK)), "")
        if AI_REPORT not in said or (ours and ours not in said):
            problems.append(f"the methods text does not point to {AI_REPORT}, or names other AI models than it does: the methods template needs the fields "
                            "{{ai_models}} and {{ai_report}} under \"Use of an AI assistant\" (playbooks/upgrade.md); then build the methods text again "
                            "(python reports/methods/build_methods.py), which builds the report with it")
    return problems


FINDING_STATUSES = ("open", "decided", "built", "corrected", "resolved", "accepted")


def findings_notes(root=None):
    """What reports/findings-register.csv says (playbooks/route-legacy.md, "After the audit"). Returns (problems, notes).
    A problem fails the full check: a status not in the list; a settled finding (corrected, resolved, accepted) or a
    decided one with nobody's name on it; an open finding with no owner or reason written. A note fails nothing: a
    finding decided or built and not yet on in the corrected model ("a passing state: build it")."""
    import csv
    root = Path(root) if root else ROOT
    reg = root / "reports" / "findings-register.csv"
    if not reg.exists():
        return [], []
    rows = [r for r in csv.DictReader(reg.open(newline="", encoding="utf-8")) if any((v or "").strip() for v in r.values())]
    problems, notes = [], []
    for r in rows:
        n, st = (r.get("n") or "?").strip(), (r.get("status") or "").strip()
        if st not in FINDING_STATUSES:
            problems.append(f"finding {n}: status '{st}' is not one of {', '.join(FINDING_STATUSES)}")
        elif st != "open" and "decided_by" in r and not (r.get("decided_by") or "").strip():
            problems.append(f"finding {n}: {st}, but nobody's name is in decided_by")
        elif st == "open" and not ((r.get("decision") or "") + (r.get("note") or "")).strip():
            problems.append(f"finding {n}: open, with no owner or reason written")
        elif st in ("decided", "built"):
            notes.append(f"finding {n} is {st}, not yet on in the corrected model (once its correction is built and tested, set its status in "
                         "reports/findings-register.csv to built, then corrected: templates/findings-register-columns.md)")
    return problems, notes


def text_sha(path):
    """SHA-256 of a text file with its line endings made the same, so a copy through OneDrive or Windows is not a change."""
    return hashlib.sha256(Path(path).read_text(encoding="utf-8").replace("\r\n", "\n").encode()).hexdigest()


def signed_document_notes(root=None):
    """Signed documents changed after signing. tools/form.py keeps a fingerprint of the form's target document (for
    Gate 4, reports/validation-report.md) at each signature; a document that no longer matches was edited after the lead
    signed it. A note, not a failure: the change is confirmed when Gate 5 is signed (tools/form.py lists it there). Once
    the model is released, nothing (release_lock). Forms signed before this was kept are not checked."""
    root = Path(root) if root else ROOT
    if release_lock(root) is not None:
        return []
    forms = root / "reports" / "forms"
    notes = []
    for a in sorted(forms.glob("*.answers.json")) if forms.exists() else []:
        if re.search(r"\.v\d+\.answers\.json$", a.name):       # the copies of earlier versions
            continue
        try:
            rec = json.loads(a.read_text(encoding="utf-8"))
            spec = json.loads((forms / a.name.replace(".answers.json", ".json")).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        signed, target = rec.get("signed") or {}, spec.get("target")
        if not signed.get("target_sha") or not target:
            continue
        doc = root / target
        if not doc.is_file():
            notes.append(f"{target} was signed in {spec.get('id')} (version {signed.get('version')}) and is now missing")
        elif text_sha(doc) != signed["target_sha"]:
            notes.append(f"{target} changed after {signed.get('by')} signed it ({spec.get('id')}, version {signed.get('version')}, "
                         f"{str(signed.get('at'))[:10]}): confirmed when Gate 5 is signed. Sign it again now only for a fundamental change (AGENTS.md)")
    return notes


def dashboard_reviews(root=None):
    """The dashboard reviews on record, oldest first by the version in the name (v9 before v10)."""
    root = Path(root) if root else ROOT
    num = lambda f: [int(x) for x in re.findall(r"\d+", f.stem)] or [0]      # noqa: E731
    return sorted((root / "reports" / "review").glob("dashboard-review*.md"), key=lambda f: (num(f), f.name))


def dashboard_review_notes(root=None):
    """A dashboard that has been built and has no independent review on record (design/dashboard.md, "Independent
    review by another AI": reports/review/dashboard-review-vN.md). A note, not a failure: the review comes after the
    page passes the check, and the lead may decide to go without one, which the Gate 5 form then says."""
    root = Path(root) if root else ROOT
    try:
        page = root / json.loads((root / "publish.json").read_text()).get("page", "reports/dashboard.html")
    except (OSError, ValueError):
        page = root / "reports" / "dashboard.html"
    records = dashboard_reviews(root)
    if not page.exists():
        return []
    if records:                                        # a record that says no review was made is not a review
        head = records[-1].read_text(encoding="utf-8", errors="replace")[:1500].lower()
        if re.search(r"not (independently )?reviewed|no (independent )?review (was|has been)|not an independent review", head):
            return [f"{records[-1].relative_to(root).as_posix()} says the dashboard was not reviewed by another AI or a colleague: the Gate 5 form and the "
                    "release must say so (\"Not reviewed\", with the lead's reason)"]
        return []
    return ["the dashboard has no independent review on record: before the lead judges it, have a fresh session on a different AI "
            "model review it (playbooks/review-dashboard.md) and keep the review in reports/review/dashboard-review-vN.md"]


def needs_review_notes(root=None, fundamental_only=False):
    """Signed gates marked after a change: by tools/form.py when an earlier gate is signed again with a change (confirmed
    at Gate 5), or by `form.py fundamental` for a change that needs the gate signed again now. Once the model is
    released, nothing (release_lock). A note, not a failure."""
    root = Path(root) if root else ROOT
    if release_lock(root) is not None:
        return []
    forms = root / "reports" / "forms"
    notes = []
    for a in sorted(forms.glob("*.answers.json")) if forms.exists() else []:
        if re.search(r"\.v\d+\.answers\.json$", a.name):
            continue
        try:
            rec = json.loads(a.read_text(encoding="utf-8"))
            spec = json.loads((forms / a.name.replace(".answers.json", ".json")).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        why = rec.get("needs_review") or []
        if not rec.get("signed") or not why:
            continue
        gate = f"Gate {spec.get('gate')} ({spec.get('gate_name') or spec.get('title')})" if spec.get("gate") else spec.get("title") or spec.get("id")
        now = [w for w in why if w.get("fundamental")]
        if now:
            notes.append(f"{gate} needs signing again now, for a fundamental change: {'; '.join(str(w.get('because')) for w in now)}. "
                         f"Reopen the form ({spec.get('id')})")
        elif not fundamental_only:
            notes.append(f"{gate} is signed and {'; '.join(str(w.get('because')) for w in why)} changed after it: confirmed when Gate 5 "
                         "is signed, nothing to do now")
    return notes


def out_of_date_signatures(root=None):
    """What holds a dashboard back from publishing (a version may still be saved): before the release, a gate marked for
    a fundamental change and not yet signed again; after it, an engine or input changed since the release, until Gate 5
    is signed again. The lead may decide to publish anyway (tools/publish.py --decided)."""
    root = Path(root) if root else ROOT
    lock = release_lock(root)
    if lock is not None:
        if not lock["changed"]:
            return []
        more = f" and {len(lock['changed']) - 3} more" if len(lock["changed"]) > 3 else ""
        return [f"the engine or inputs changed since the release {lock['version']} ({', '.join(lock['changed'][:3])}{more}): "
                "sign Gate 5 again; the form lists the changes"]
    return needs_review_notes(root, fundamental_only=True)


def record_publish_decision(version, words, stale, root=None, what="while a signature is out of date",
                            instead="wait until the lead has signed again"):
    """Record once, in the activity log and in decisions.md, the lead's decision to publish a version while a signature
    is out of date (or, with `what`, without something else the page should have first, such as a review by another
    AI before its first upload). Returns False if it was recorded already for this version."""
    root = Path(root) if root else ROOT
    mark = f"Publish {version} {what}"
    dec = root / "decisions.md"
    if dec.exists() and mark in dec.read_text(encoding="utf-8"):
        return False
    log_by_tool("decision", f"{mark}: {words}", by="lead", ref="recorded by the assistant with --decided", out_of_date=stale)
    if dec.exists():
        clean = lambda s: str(s).replace("|", "/").replace("\n", " ")      # noqa: E731
        t = [x for x in dec.read_text(encoding="utf-8").rstrip("\n").splitlines() if x.strip() != "| | | | | |"]
        gist = "; ".join(re.split(r": show the lead|\. Tell the lead|: before the lead judges it", s)[0] for s in stale)      # what is missing, without the instructions
        t.append(f"| {now()[:10]} | {mark} ({clean(gist)}) | {clean(instead)} | {clean(words)} | "
                 "Lead (recorded by the assistant) |")
        dec.write_text("\n".join(t) + "\n", encoding="utf-8")
    return True


RUNNING = Path.home() / ".sheena" / "running"          # one small file for each long piece of work in progress on this computer, any project


def alive(pid):
    try:
        os.kill(int(pid), 0)                           # signal 0: asks only whether the process is there
        return True
    except PermissionError:
        return True
    except (OSError, ValueError, TypeError):
        return False


class Running:
    """While a long piece of work runs (the full check, a run through tools/awake.py), a marker in ~/.sheena/running/
    tells the sessions of other projects on this computer that it is in progress: two SHEENA projects running long
    jobs at once slow each other (one project's full check took twice as long while another searched on every core).
    `with Running("the full check"): ...`; the marker is removed at the end, and one whose process has gone is ignored."""

    def __init__(self, what, folder=None):
        self.what, self.folder, self.path = what, Path(folder) if folder else RUNNING, None

    def __enter__(self):
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            self.path = self.folder / f"{os.getpid()}.json"
            self.path.write_text(json.dumps({"pid": os.getpid(), "project": str(ROOT), "model": model_name(), "what": self.what,
                                             "started": now()}), encoding="utf-8")
        except OSError:                                # a marker that cannot be written never stops the work
            self.path = None
        return self

    def __exit__(self, *a):
        try:
            if self.path:
                self.path.unlink()
        except OSError:
            pass


_OWN = []


def _own_pids():
    """This process and the processes above it (the command that started it, and that command's own starter)."""
    if not _OWN:
        import subprocess
        pid = os.getpid()
        for _ in range(6):
            _OWN.append(pid)
            try:
                pid = int(subprocess.run(["ps", "-o", "ppid=", "-p", str(pid)], capture_output=True, text=True, timeout=5).stdout.strip() or 0)
            except (OSError, ValueError, subprocess.SubprocessError):
                pid = os.getppid() if pid == os.getpid() else 0
            if pid <= 1 or pid in _OWN:
                break
    return _OWN


def other_runs(folder=None):
    """The long pieces of work other processes have in progress on this computer, from their markers: a list of
    {"pid", "project", "model", "what", "started"}. A marker whose process has gone is removed."""
    folder, out = Path(folder) if folder else RUNNING, []
    for p in sorted(folder.glob("*.json")) if folder.exists() else []:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if d.get("pid") in _own_pids():                # this process, or the wrapper that started it (tools/awake.py running the full check)
            continue
        if alive(d.get("pid")):
            out.append(d)
        else:
            try:
                p.unlink()
            except OSError:
                pass
    return out


def busy_lines(folder=None):
    """What else is using this computer, in words, for the start of a full check or a long run: each SHEENA run in
    progress (this project's or another's), and the load when it is high. Empty when the computer is free."""
    lines = [f"another SHEENA run is in progress: {d.get('what')} in {d.get('model') or Path(d.get('project', '')).name}, "
             f"since {str(d.get('started'))[11:16]}" for d in other_runs(folder)]
    try:
        load, n = os.getloadavg()[0], os.cpu_count() or 1
        if load > n / 2:
            lines.append(f"the computer is busy: load {load:.1f} on {n} cores" + ("" if lines else ", from work that is not a SHEENA run "
                         "started through tools/awake.py (other programs, or a run started without it)")
                         + ". A time measured now is not the engine's own: measure again when it is free, or say so beside the time")
    except (AttributeError, OSError):
        pass
    return lines


def busy_note(cores=""):
    """A note for the run log when other work was using the computer as the run ended, so a slow time can be read later:
    the one-minute load average, less the cores the run itself used, above half the computer's cores. Empty otherwise,
    and where the system gives no load average."""
    if os.environ.get("SHEENA_NO_BUSY_NOTE"):          # a tool's own self-test: its made-up runs are not timed
        return ""
    try:
        load = os.getloadavg()[0]
    except (AttributeError, OSError):
        return ""
    try:
        own = float(cores or 1)
    except ValueError:
        own = 1.0
    n = os.cpu_count() or 1
    return f"computer busy: load {load:.1f} on {n} cores as the run ended" if load - own > n / 2 else ""


OBJECTION = re.compile(r"Lead says (?:something is wrong|the description of .*? is wrong or incomplete) \((\d{4}-\d{2}-\d{2})\): ")
SETTLED = "Settled ("


def open_objection(notes):
    """What the lead said is wrong with a parameter, if it has not been settled since: the text after the last "Lead
    says something is wrong (DATE): ..." in the row's notes (written by tools/parameter_board.py and
    tools/source_review.py), unless a "Settled (DATE): ..." note follows it (tools/parameter_board.py settle). Empty if
    none. A value with an open objection is not confirmed by any form until the assistant has settled it and the lead
    has seen it again."""
    notes = notes or ""
    last = None
    for m in OBJECTION.finditer(notes):
        last = m
    if not last or SETTLED in notes[last.end():]:
        return ""
    return notes[last.end():].strip()


def icer_text(d_cost, d_effect, unit="QALY", fmt="{:,.0f}"):
    """The words for an incremental result of A against B, from A's extra cost and extra effect. Never a negative ratio:
    'dominates' (costs less, gives more), 'is dominated' (costs more, gives less), 'same effect' where the effects are
    equal; otherwise the ratio, saying when both are lower (a saving per unit of effect given up)."""
    if d_effect == 0:
        return "same effect" + ("; costs less" if d_cost < 0 else "; costs more" if d_cost > 0 else "; same cost")
    if d_cost == 0:
        return "dominates (same cost, gives more)" if d_effect > 0 else "is dominated (same cost, gives less)"
    if d_cost < 0 and d_effect > 0:
        return "dominates (costs less, gives more)"
    if d_cost > 0 and d_effect < 0:
        return "is dominated (costs more, gives less)"
    r = fmt.format(d_cost / d_effect)
    return f"{r} per {unit} gained" if d_effect > 0 else f"{r} saved per {unit} given up (costs less, gives less)"


def frontier(strategies, unit="QALY", fmt="{:,.0f}"):
    """The incremental analysis of three or more strategies (playbooks/6-analyse.md, "Incremental results").
    `strategies` is a list of (name, cost, effect). Returns one row for each, in order of cost, as a dictionary:

        name, cost, effect
        status          "on the frontier", "dominated" (another strategy costs no more and gives no less, and is better
                        on at least one), or "extendedly dominated" (a mix of two other strategies gives more effect for
                        the same cost: its ratio is higher than that of the next, more effective strategy)
        compared_with   for a strategy on the frontier: the one before it on the frontier (empty for the first);
                        for a dominated one: a strategy that dominates it; for an extendedly dominated one: the two
                        strategies of the mix
        d_cost, d_effect, icer   against compared_with, for strategies on the frontier only (None otherwise, and for the first)
        text            the words to print: icer_text for the frontier; why it is left out otherwise

    A ratio is only written between neighbours on the frontier. Comparing every strategy with the cheapest one, or with
    "current practice", gives ratios that look acceptable for strategies that a better buy rules out; that is the usual
    mistake this prevents. Ties: equal cost and equal effect are both kept, the second with "same cost and effect"."""
    rows = [{"name": n, "cost": float(c), "effect": float(e), "status": "on the frontier", "compared_with": "", "d_cost": None,
             "d_effect": None, "icer": None, "text": ""} for n, c, e in strategies]
    rows.sort(key=lambda r: (r["cost"], -r["effect"]))
    for r in rows:                                     # strong dominance
        for o in rows:
            if o is not r and o["cost"] <= r["cost"] and o["effect"] >= r["effect"] and (o["cost"] < r["cost"] or o["effect"] > r["effect"]):
                r.update(status="dominated", compared_with=o["name"],
                         text=f"dominated by {o['name']} (costs " + ("more" if r["cost"] > o["cost"] else "the same")
                              + ", gives " + ("less" if r["effect"] < o["effect"] else "the same") + ")")
                break
    while True:                                        # extended dominance: a ratio higher than the next one's
        live = []                                      # one of each point: strategies with the same cost and effect stand together
        for r in rows:
            if r["status"] == "on the frontier" and not any(x["cost"] == r["cost"] and x["effect"] == r["effect"] for x in live):
                live.append(r)
        out = None
        for i in range(1, len(live) - 1):
            a, b, c = live[i - 1], live[i], live[i + 1]
            if b["effect"] == a["effect"] or c["effect"] == b["effect"]:
                continue
            if (b["cost"] - a["cost"]) / (b["effect"] - a["effect"]) > (c["cost"] - b["cost"]) / (c["effect"] - b["effect"]):
                out = (a, b, c)
                break
        if not out:
            break
        a, b, c = out
        for r in [r for r in rows if r["status"] == "on the frontier" and (r["cost"], r["effect"]) == (b["cost"], b["effect"])]:
            r.update(status="extendedly dominated", compared_with=f"{a['name']}; {c['name']}",
                     text=f"extendedly dominated: a mix of {a['name']} and {c['name']} gives more {unit}s for the same cost")
    prev = None
    for r in rows:
        if r["status"] != "on the frontier":
            continue
        if prev is None:
            r["text"] = "the least costly strategy: the others are compared with it in turn"
        else:
            r.update(compared_with=prev["name"], d_cost=r["cost"] - prev["cost"], d_effect=r["effect"] - prev["effect"])
            r["icer"] = r["d_cost"] / r["d_effect"] if r["d_effect"] > 0 and r["d_cost"] > 0 else None
            r["text"] = ("same cost and effect as " + prev["name"] if r["d_cost"] == 0 and r["d_effect"] == 0
                         else icer_text(r["d_cost"], r["d_effect"], unit, fmt) + f", against {prev['name']}")
        prev = r
    return rows


def value_of_information(costs, effects, thresholds):
    """What the draws of a probabilistic analysis say about the decision, at each willingness to pay
    (playbooks/6-analyse.md, step 4). `costs` and `effects` are {strategy: [one value for each draw]}: the same draws, in
    the same order, for every strategy. Net benefit is threshold x effect - cost. Returns one row for each threshold and
    strategy, as a dictionary:

        threshold, strategy
        mean_net_benefit              the strategy's net benefit averaged over the draws
        probability_best              the share of draws in which it has the highest net benefit (the acceptability
                                      curve); a draw that two strategies tie is shared between them, so the shares add up to 1
        expected_loss                 what choosing it gives up on average: the mean, over the draws, of the best net
                                      benefit in that draw minus its own
        highest_expected_net_benefit  "yes" for the strategy to choose at this threshold (the acceptability frontier); it
                                      is not always the one most often best. On a tie, the first in the order given
        evpi, se_evpi                 the expected value of perfect information for one person: the expected loss of the
                                      strategy to choose; and its standard error over the draws (the same on each row
                                      of a threshold)

    For a population, multiply evpi by the number of people the decision affects over the years it holds, discounted: those
    are the lead's numbers. In a patient-level model the chance error within each draw adds to the spread between draws, so
    probability_best is pulled towards an even split and evpi is too high unless each draw has enough patients; say so
    beside the results (Goldhaber-Fiebert et al., Med Decis Making 2025, doi:10.1177/0272989X241305414)."""
    names = list(costs)
    if len(names) < 2 or set(names) != set(effects):
        raise ValueError("costs and effects must name the same strategies, at least two")
    n = len(costs[names[0]])
    if n < 2 or any(len(costs[s]) != n or len(effects[s]) != n for s in names):
        raise ValueError("every strategy needs the same draws, in the same order, for cost and for effect (at least two draws)")
    out = []
    for lam in thresholds:
        nb = {s: [lam * e - c for c, e in zip(costs[s], effects[s])] for s in names}
        mean = {s: sum(nb[s]) / n for s in names}
        top = [max(nb[s][i] for s in names) for i in range(n)]
        wins = dict.fromkeys(names, 0.0)
        for i in range(n):
            best = [s for s in names if nb[s][i] == top[i]]
            for s in best:
                wins[s] += 1 / len(best)
        leader = max(names, key=lambda s: mean[s])               # the first of equals, in the order given
        gaps = [top[i] - nb[leader][i] for i in range(n)]
        evpi = sum(gaps) / n
        se = (sum((g - evpi) ** 2 for g in gaps) / (n - 1)) ** 0.5 / n ** 0.5
        for s in names:
            out.append({"threshold": lam, "strategy": s, "mean_net_benefit": mean[s], "probability_best": wins[s] / n,
                        "expected_loss": sum(top) / n - mean[s] if s != leader else evpi,
                        "highest_expected_net_benefit": "yes" if s == leader else "no", "evpi": evpi, "se_evpi": se})
    return out


def dirichlet_sets(rows=None):
    """The sets of shares that are drawn together in the probabilistic analysis (templates/parameters-columns.md): rows of
    inputs/parameters.csv with the distribution `dirichlet`, their weight in dist_p1 and the name of their set in dist_p2.
    Returns {set: [(name, weight, value), ...]}, in the order of the table. With numpy, one draw of a set is
    rng.dirichlet([weight, ...]), whose numbers are the shares in that order and add up to 1."""
    import csv
    if rows is None:
        with (ROOT / "inputs" / "parameters.csv").open(newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    sets = {}
    for r in rows:
        if (r.get("distribution") or "").strip().lower() == "dirichlet":
            sets.setdefault((r.get("dist_p2") or "").strip(), []).append(((r.get("name") or "").strip(), float(r["dist_p1"]), float(r["value"])))
    return sets


def joint_draw_problems(draws, sets=None, rounding=1e-9):
    """Were the shares of each set drawn together? `draws` is a list of {parameter name: value drawn}, one for each draw
    of the probabilistic analysis. In every draw the members of a set must all be there, lie between 0 and 1 and add up
    to 1 (to `rounding`); shares drawn one by one do not. Returns the problems in words, empty if there are none."""
    sets = dirichlet_sets() if sets is None else sets
    problems = []
    for s, members in sets.items():
        names = [m[0] for m in members]
        missing = [n for n in names if any(n not in d for d in draws)]
        if missing:
            problems.append(f"set {s}: the draws do not hold {', '.join(missing)}")
            continue
        off = [abs(sum(float(d[n]) for n in names) - 1) for d in draws]
        bad = sum(1 for x in off if x > rounding)
        out = sum(1 for d in draws if any(not 0 <= float(d[n]) <= 1 for n in names))
        if bad:
            problems.append(f"set {s}: in {bad} of {len(draws)} draws {', '.join(names)} do not add up to 1 (furthest: {max(off):.3g} away): "
                            "they were not drawn together")
        if out:
            problems.append(f"set {s}: in {out} of {len(draws)} draws a share is below 0 or above 1")
    return problems


# ---------------------------------------------------------------- what every engine needs (templates/engine-*.py use these)
def parameter_values(uses, settings=None, root=None):
    """The values an engine runs with: {name: number} for each name in `uses`, read from inputs/parameters.csv, with
    `settings` ({name: value}, from a scenario, a sensitivity analysis or a test) put in their place. Refused, with the
    reason: a name in `uses` that the table does not hold or whose value is not a number; and a setting that the table
    does not hold, or that the engine does not use (it would change nothing, and read as "this does not matter")."""
    import csv
    root = Path(root) if root else ROOT
    with (root / "inputs" / "parameters.csv").open(newline="", encoding="utf-8-sig") as f:
        table = {r["name"].strip(): r for r in csv.DictReader(f) if (r.get("name") or "").strip()}
    out = {}
    for name in uses:
        if name not in table:
            raise KeyError(f"inputs/parameters.csv has no value called {name!r}, which the engine reads")
        try:
            out[name] = float(str(table[name].get("value", "")).replace(",", ""))
        except ValueError:
            raise ValueError(f"inputs/parameters.csv: the value of {name!r} is not a number ({table[name].get('value')!r})") from None
    for name, v in (settings or {}).items():
        if name not in table:
            raise KeyError(f"no parameter called {name!r} in inputs/parameters.csv: a setting must name a value the table holds")
        if name not in out:
            raise KeyError(f"the engine does not use {name!r}: setting it would change nothing")
        try:
            out[name] = float(v)
        except (TypeError, ValueError):
            raise ValueError(f"the setting of {name!r} is not a number ({v!r})") from None
    import math
    for name, v in out.items():                        # "nan" and "inf" are numbers to Python, and no value of a model
        if not math.isfinite(v):
            raise ValueError(f"the value of {name!r} is {v}, which is not a number a model can run on")
    return out


WITHIN_CYCLE = ("half-cycle", "simpson", "none")


def within_cycle_weights(n_cycles, method="half-cycle"):
    """The weight of each of the n_cycles + 1 points in time at which a model looks at its states (the start, the end of
    each cycle), for adding up time, costs and outcomes (playbooks/2-structure.md, "Time within a cycle"; the lead's
    choice at Gate 2). The weights of every method add up to n_cycles.
        "half-cycle"   half of the first and of the last point, 1 between (the trapezium rule)
        "simpson"      Simpson's 1/3 rule: 1/3, 4/3, 2/3, 4/3, ..., 4/3, 1/3; it needs an even number of cycles
        "none"         each cycle counted as it starts: 1 for every point but the last, which is 0"""
    n = int(n_cycles)
    if n < 1:
        raise ValueError("a model needs at least one cycle")
    if method == "half-cycle":
        return [0.5] + [1.0] * (n - 1) + [0.5]
    if method == "none":
        return [1.0] * n + [0.0]
    if method == "simpson":
        if n % 2:
            raise ValueError(f"Simpson's rule needs an even number of cycles, and the model has {n}: change the horizon by one cycle, or use another method")
        return [1 / 3] + [(4 / 3 if t % 2 else 2 / 3) for t in range(1, n)] + [1 / 3]
    raise ValueError(f"time within a cycle is one of {', '.join(WITHIN_CYCLE)}, not {method!r}")


def discount_weights(n_cycles, cycle_years, rate):
    """The discount weight at each of the n_cycles + 1 points in time: (1 + rate) ^ -(time in years), the rate an
    effective annual rate whatever the cycle length (AGENTS.md, "How the engine is written")."""
    return [(1.0 + float(rate)) ** -(t * float(cycle_years)) for t in range(int(n_cycles) + 1)]


DISTRIBUTIONS = {"beta": "alpha, beta", "gamma": "shape, scale", "lognormal": "mean and standard deviation of the logarithm",
                 "normal": "mean, standard deviation", "uniform": "low, high"}


def draw_parameters(rng, uses, root=None):
    """One draw of the values an engine runs with, for the probabilistic analysis: {name: number} for each name in
    `uses`, each drawn from the distribution its row of inputs/parameters.csv names, with `dist_p1` and `dist_p2` as in
    DISTRIBUTIONS; a row with no distribution, or `fixed`, keeps its value. `rng` is a numpy random generator
    (numpy.random.default_rng(seed)). Shares drawn together (`dirichlet`) and tables of draws (`draws`) are the
    engine's to do (dirichlet_sets; playbooks/3-evidence.md): a row that names one is refused here, so that it is not
    left at its central value unnoticed."""
    import csv
    root = Path(root) if root else ROOT
    with (root / "inputs" / "parameters.csv").open(newline="", encoding="utf-8-sig") as f:
        table = {r["name"].strip(): r for r in csv.DictReader(f) if (r.get("name") or "").strip()}
    out = parameter_values(uses, root=root)
    for name in uses:
        r = table[name]
        d = (r.get("distribution") or "").strip().lower()
        if d in ("", "fixed"):
            continue
        if d not in DISTRIBUTIONS:
            raise ValueError(f"{name}: its distribution is {d!r}; draw_parameters draws {', '.join(DISTRIBUTIONS)}. Draw this one in the engine")
        try:
            a, b = float(r.get("dist_p1", "")), float(r.get("dist_p2", ""))
        except ValueError:
            raise ValueError(f"{name}: a {d} distribution needs two numbers in dist_p1 and dist_p2 ({DISTRIBUTIONS[d]})") from None
        out[name] = float({"beta": lambda: rng.beta(a, b), "gamma": lambda: rng.gamma(a, b), "lognormal": lambda: rng.lognormal(a, b),
                           "normal": lambda: rng.normal(a, b), "uniform": lambda: rng.uniform(a, b)}[d]())
        import math
        if not math.isfinite(out[name]):
            raise ValueError(f"{name}: a draw from its {d} distribution ({a}, {b}) is {out[name]}, which is not a number a model can run on")
    return out


def decision_cell(text):
    """Words for one cell of a table in a Markdown page: a bar in them ("|z|") is written so that it does not end the cell."""
    return str(text).replace("\\|", "|").replace("|", "\\|").replace("\n", " ")


CONFIRMED = re.compile(r"Confirmed by the lead \((\d{4}-\d{2}-\d{2})", re.I)


def unconfirmed_decisions(path=None):
    """The rows of decisions.md still waiting for the lead: their "Decided by" cell says "to be confirmed" and no dated
    note in the row says "Confirmed by the lead (DATE)". A row is never edited, so a later confirmation is that note
    added to the row (AGENTS.md, "How to write to people"); a count that read the last cell only gave 18 for 5.
    Returns [(line number, the decision's words)]."""
    path = Path(path) if path else ROOT / "decisions.md"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for n, line in enumerate(lines, 1):
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if len(cells) < 2 or set(cells[0]) <= set("-: "):
            continue
        if "to be confirmed" in cells[-1].lower() and not CONFIRMED.search(line):
            out.append((n, cells[1][:90]))
    return out


def decision_table_problems(path=None, say=False):
    """Rows of decisions.md whose number of cells is not the heading's: a bar typed into a row's words breaks the table
    from that row on, and nothing else notices. A bar written \\| does not count."""
    path = Path(path) if path else ROOT / "decisions.md"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out, width = [], None
    for n, line in enumerate(lines, 1):
        if not line.strip().startswith("|"):
            width = None
            continue
        cells = len(re.sub(r"\\\|", "", line.strip()).strip("|").split("|"))
        if width is None:
            width = cells
        elif cells != width:
            out.append(f"{path.name}, line {n}: {cells} cells where the table's heading has {width}; a bar (|) in a row's words must be written \\|")
    if say:
        for p in out:
            print("NOTE  " + p)
    return out


def conflict_copies(root=None):
    """Files a synchronised folder left beside the file they copy ("build 2.py" beside "build.py", "table (1).csv"):
    made when a file is rewritten twice within a moment, and the next run may then use the older one with no error.
    Looked for in the folders the full check fingerprints, and in log/ and reports/: a second activity log
    ("activity 2.jsonl", or "activity-COMPUTER.jsonl", as OneDrive wrote on a Mac in December 2026) takes entries the real one then lacks.
    A copy named for this computer is found anywhere; one in log/ with any name after a hyphen. A file a cloud service left half fetched ("x.csv.fetch"
    beside "x.csv") counts too."""
    root = Path(root) if root else ROOT
    out, seen = [], set()
    import socket
    this_computer = socket.gethostname().split(".")[0].lower()
    for top in TRACKED + ("log", "reports"):
        d = root / top
        if not d.is_dir():
            continue
        for f in sorted(d.rglob("*")):
            if f in seen or ".git" in f.parts:
                continue
            seen.add(f)
            if f.name.endswith(".fetch") and f.is_file() and (f.parent / f.name[:-6]).is_file():
                out.append(f"{f.relative_to(root).as_posix()} looks like a copy that a synchronised folder left half fetched beside {f.name[:-6]}: "
                           "check that the file under the plain name is whole, then delete the other")
                continue
            cands = []
            m = re.match(r"^(.*?)(?: (\d+)| \((\d+)\)|-conflict[^.]*| \(conflicted copy[^)]*\))(\.[A-Za-z0-9]+)$", f.name)
            if m:
                cands.append(m.group(1) + m.group(4))
            m = re.match(r"^(.*?\.[A-Za-z0-9]+) \d+(\.[A-Za-z0-9]+)$", f.name)      # "activity.jsonl 2.jsonl": the whole name, a number, the ending again
            if m and m.group(1).endswith(m.group(2)):
                cands.append(m.group(1))
            m = re.match(r"^(.*?)-([A-Za-z0-9][A-Za-z0-9_-]*)(\.[A-Za-z0-9]+)$", f.name)      # "activity-MY-LAPTOP.jsonl": a copy named for the computer that wrote it
            if m and ((top == "log" and m.group(3) == ".jsonl") or m.group(2).lower() == this_computer):
                cands.append(m.group(1) + m.group(3))
            plain = next((c for c in cands if (f.parent / c).is_file()), None)
            if f.is_file() and plain:
                only = log_only_in_copy(f, f.parent / plain) if plain.endswith(".jsonl") else []
                out.append(f"{f.relative_to(root).as_posix()} looks like a copy that a synchronised folder left beside {plain}: "
                           + (f"it holds {len(only)} entr{'y' if len(only) == 1 else 'ies'} the log itself lacks ({'; '.join(only[:3])}). "
                              f"Write {'it' if len(only) == 1 else 'them'} back with python tools/log.py recover \"{f.relative_to(root).as_posix()}\", "
                              "then delete the copy" if only else
                              "compare the two, keep the right one under the plain name and delete the other"))
    return out


def said_in(pattern, path, root=None):
    """The groups of `pattern` in the file `path` as numbers: a count that a text gives is read from the words that state it in a
    signed report, and the build stops when those words are no longer there (the report was reworded or replaced), instead of
    keeping a number nobody can find any more. Use: met, of = said_in(r"(\\d+) of (\\d+) limits met", "reports/validation-report.md")."""
    root = Path(root) if root else ROOT
    m = re.search(pattern, (root / path).read_text(encoding="utf-8"), flags=re.S)
    if not m:
        raise SystemExit(f"{path}: the words that a count of the text is read from are no longer there ({pattern})")
    return [float(x.replace(",", "")) for x in m.groups()]


# ---------------------------------------------------------------- the results of record (playbooks/6-analyse.md, "The results of record")
# Files under runs/ and reports/ that a page may read and that are not results: the registers, the logs and the record itself.
NOT_RESULT_FILES = (RECORD, "runs/run-log.csv", "runs/kept.csv", "reports/findings-register.csv", "reports/null-tests.csv",
                    "reports/methods/decision-register.csv", "reports/structure-sources.csv")


def record_place(text, root=None):
    """A path written one way, so that two ways of writing it compare as equal: from the project folder where it lies
    inside it (an absolute path too), forward slashes, no ".", "..", doubled or final "/". A path outside stays absolute."""
    text = (text or "").strip().replace("\\", "/")
    if not text:
        return ""
    base = Path(os.path.abspath(root or ROOT))
    full = Path(os.path.normpath(base / text))
    if full != base and base not in full.parents:      # the same folder by another name (a link)
        full, base = full.resolve(), base.resolve()
    return full.relative_to(base).as_posix() if full == base or base in full.parents else full.as_posix()


def results_of_record(root=None):
    """The rows of reports/results-of-record.csv (templates/results-of-record-columns.md): for each reported quantity, the
    folder or file that holds its result of record, written when the lead signs. [] where the project has no record."""
    import csv
    path = (Path(root) if root else ROOT) / RECORD
    if not path.is_file():
        return []
    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = [{a.strip(): (b or "").strip() for a, b in r.items() if a} for r in csv.DictReader(f)]
    return [r for r in rows if any(r.values())]


def of_record(quantity, file="", root=None):
    """The path, in the project, of the result of record of `quantity`, for a builder to read instead of a path typed into
    it: of_record("limits of the refit", "fit_limits.csv") where the record names a folder, of_record("base case results")
    where it names the file. Stops when the record has no such quantity or the path is not there."""
    base = Path(root) if root else ROOT
    rows = results_of_record(base)
    found = [r for r in rows if r.get("quantity", "").lower() == quantity.strip().lower()]
    if len(found) != 1 or not record_place(found[0].get("record"), base):
        raise SystemExit(f"of_record(\"{quantity}\"): {RECORD} needs one row for this quantity with its folder or file; it holds: "
                         + (", ".join(r.get("quantity", "") for r in rows) or "nothing"))
    place = record_place(found[0]["record"], base)
    if file:
        if (base / place).is_file() and Path(place).name != file:
            raise SystemExit(f"of_record(\"{quantity}\"): the record names the file {place}, not a folder holding {file}")
        place = place if (base / place).is_file() else f"{place}/{file}"
    if not (base / place).exists():
        raise SystemExit(f"of_record(\"{quantity}\"): {place} is not there (the record of results, {RECORD})")
    return place


def in_record(path, rows, root=None):
    """Whether a file is one these rows of the record name, or lies in a folder they name."""
    path = record_place(path, root)
    places = [record_place(r.get("record"), root) for r in rows]
    return any(p and (path == p or path.startswith(p + "/")) for p in places)


def record_problems(root=None):
    """What is wrong with the record of results itself: (problems, notes). A problem: a row with no quantity or no place,
    a quantity twice, a place that is not there, is the whole of runs/ or reports/, or is the folder of a run since marked
    superseded or comparison only; a report named that is not there; words to read a count with and no report, with no
    count in brackets, or with another number of counts than page_block and page_column can give. A note: a row the lead
    has not signed yet. A project with no record, or an empty one, gets neither."""
    import csv
    root = Path(root) if root else ROOT
    rows = results_of_record(root)
    log = root / "runs" / "run-log.csv"
    status = {}                                       # output folder of a run -> the status of the latest run written there
    if log.is_file():
        with log.open(newline="", encoding="utf-8-sig") as f:
            status = {record_place(r.get("output_folder"), root): (r.get("status") or "").strip() for r in csv.DictReader(f)
                      if record_place(r.get("output_folder"), root)}
    problems, notes, seen = [], [], set()
    for i, r in enumerate(rows, start=1):
        name, words = r.get("quantity", ""), r.get("words", "")
        place, report = record_place(r.get("record"), root), record_place(r.get("report"), root)
        if not name or not place:
            problems.append(f"row {i} has no {'quantity' if not name else 'record (the folder or file)'}")
            continue
        if name.lower() in seen:
            problems.append(f"{name}: written twice; each quantity has one result of record")
        seen.add(name.lower())
        if place in (".", "runs", "reports") or ".." in place.split("/") or Path(place).is_absolute():
            problems.append(f"{name}: \"{place}\" is not a place of one result: name its folder inside the project, or the file")
        elif not (root / place).exists():
            problems.append(f"{name}: {place} is not there")
        for folder, state in status.items():
            if state in RUN_STATUSES and (place == folder or place.startswith(folder + "/")):
                problems.append(f"{name}: {place} is the folder of a run marked {state} in runs/run-log.csv")
        if report and not (root / report).is_file():
            problems.append(f"{name}: the report {report} is not there")
        if words and not report:
            problems.append(f"{name}: has words to read a count with and no report to read them in")
        if words:
            try:
                counts = re.compile(words).groups
            except re.error as e:
                problems.append(f"{name}: words is not a pattern that can be read ({e})")
                counts = None
            labels = [x for x in r.get("page_block", "").split(";") if x.strip()]
            if counts == 0:
                problems.append(f"{name}: words has no count in brackets, so nothing would be compared: write it as (\\d+) of (\\d+)")
            elif counts and r.get("page_column") and counts > 2:
                problems.append(f"{name}: a table gives one or two counts (rows with page_value, all rows), and words reads {counts}")
            elif counts and labels and not r.get("page_column") and counts != len(labels):
                problems.append(f"{name}: words reads {counts} counts and page_block names {len(labels)} cards: one card for each count")
        if not r.get("signed_by"):
            notes.append(f"{name}: the lead has not signed it yet (signed_by is empty)")
    return problems, notes


def cited_rows_exist(rows, column="recorded", record="decisions.md", register="reports/findings-register.csv", root=None):
    """For a list of decisions shown to readers: every 'YYYY-MM-DD HH:MM' a row cites in `column` is a row of the record of
    decisions, and every 'finding N' is in the register. Returns what is missing. It cannot say whether a summary is fair to
    the record; only a reader with the record can (a second AI's review of the list does)."""
    import csv
    root = Path(root) if root else ROOT
    text = (root / record).read_text(encoding="utf-8") if (root / record).is_file() else ""
    have = set()
    if (root / register).is_file():
        with (root / register).open(newline="", encoding="utf-8-sig") as f:
            have = {str(r.get("n") or r.get("number") or "").strip() for r in csv.DictReader(f)}
    bad = []
    for r in rows:
        for stamp in re.findall(r"\d{4}-\d\d-\d\d \d\d:\d\d", r.get(column, "")):
            if f"| {stamp} |" not in text:
                bad.append(f"no row of {record} at {stamp}")
        bad += [f"no finding {n} in the register" for n in re.findall(r"finding (\d+)", r.get(column, ""), flags=re.I) if have and n not in have]
    return bad


STATUS_LIMIT = 20 * 1024         # what assistant software shows of a file before it must ask for more


def status_page_notes(root=None):
    """Notes for the check about the status page: over 20 KB, so that a new chat reads only its first part, or with no 'Start here'
    section before the other sections. In one project the page grew to 110 KB, one paragraph of 86 KB, with the pick-up point
    most of the way down. A note, not a failure: moving the history is the lead's word, and never while another chat is in
    the middle of something."""
    root = Path(root) if root else ROOT
    p = root / "STATUS.md"
    if not p.is_file():
        return []
    text = p.read_text(encoding="utf-8", errors="replace")
    out = []
    heads = re.findall(r"^## (.+)$", text, re.M)
    if heads and not heads[0].lower().startswith("start here"):
        out.append("STATUS.md has no section 'Start here' before its other sections: a new chat that reads only the top of the page "
                   "would not find where to pick up (templates/STATUS.md shows the layout)")
    size = len(text.encode("utf-8"))
    if size > STATUS_LIMIT:
        out.append(f"STATUS.md is {size // 1024} KB, over the {STATUS_LIMIT // 1024} KB that assistant software shows before it must be asked for more: "
                   "move the oldest dated paragraphs, word for word, to STATUS-history.md (with the lead's word, and not while another chat is in the middle of something)")
    return out


def structure_picture_notes(root=None):
    """Notes for the full check about the pictures of the structure (reports/structure-*.svg): one that carries no mark
    of what it was drawn from (drawn by an early version of tools/draw_structure.py, whose pictures of a model with
    many moves could not be read), one whose table has changed since, and one drawn by an earlier version of the tool
    than the project now has. Each is drawn again with `python tools/draw_structure.py` and then looked at."""
    import hashlib
    root = Path(root) if root else ROOT
    tool = root / "tools" / "draw_structure.py"
    if not tool.is_file():
        return []
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()[:12]      # noqa: E731
    old, stale, earlier = [], [], []
    for pic in sorted((root / "reports").glob("structure-*.svg")):
        try:
            m = re.search(r"<!-- drawn from (\S+) ([0-9a-f]{12}) by draw_structure ([0-9a-f]{12}) -->", pic.read_text(encoding="utf-8", errors="replace")[:2000])
        except OSError:
            continue
        table = (root / "inputs" / m.group(1)) if m else None
        if not m:
            old.append(pic.name)
        elif table.is_file() and sha(table) != m.group(2):
            stale.append(pic.name)
        elif sha(tool) != m.group(3):
            earlier.append(pic.name)
    again = "draw again (python tools/draw_structure.py; give --strategies and --title as before), read the size it reports, and look at the result"
    out = []
    if old:
        out.append(f"{len(old)} picture{'s' if len(old) != 1 else ''} of the structure ({', '.join(old[:4])}{'...' if len(old) > 4 else ''}) "
                   f"{'were' if len(old) != 1 else 'was'} drawn by an early version of the tool, whose pictures of a model with many moves could not be read: {again}")
    if stale:
        out.append(f"the table of states and moves changed after {', '.join(stale[:4])}{'...' if len(stale) > 4 else ''} "
                   f"{'were' if len(stale) != 1 else 'was'} drawn: the picture no longer shows the table; {again}")
    if earlier:
        out.append(f"{', '.join(earlier[:4])}{'...' if len(earlier) > 4 else ''} {'were' if len(earlier) != 1 else 'was'} drawn by an earlier version of "
                   f"tools/draw_structure.py than the project now has: {again}")
    return out


# the starters a project makes its own, and where new_project.py puts each (tools/starters.py)
STARTERS = {"dashboard-build.py": "dashboard/build.py", "dashboard-template.html": "dashboard/template.html",
            "dashboard-check.py": "checks/full/30_dashboard.py", "build_methods.py": "reports/methods/build_methods.py",
            "methods-template.md": "reports/methods/methods-template.md", "build_workbook.py": "reports/build_workbook.py",
            "check_workbook.py": "reports/check_workbook.py", "input-check.py": "checks/fast/10_inputs.py",
            "release.md": "reports/release.md", "validation-report.md": "reports/validation-report.md",
            "structure.md": "reports/structure.md", "parameters.md": "reports/parameters.md", "decision-problem.md": "decision-problem.md"}
# the tables a project fills, by their starter: what matters at a move is whether the columns changed
STARTER_TABLES = {"parameters.csv": "inputs/parameters.csv", "structure.csv": "inputs/structure.csv", "states.csv": "inputs/states.csv",
                  "scenarios.csv": "inputs/scenarios.csv", "run-log.csv": "runs/run-log.csv", "null-tests.csv": "reports/null-tests.csv",
                  "findings-register.csv": "reports/findings-register.csv", "decision-register.csv": "reports/methods/decision-register.csv",
                  "results-of-record.csv": RECORD, "gitignore": ".gitignore"}


def starter_tests_lacking(root=None):
    """The tests the kit's starter of the dashboard check makes that the project's own check does not hold, and how many
    the starter has: (lacking, total). Each `bad.append("...")` is a test, known by the words its message begins with."""
    root = Path(root) if root else ROOT
    starter, own = root / "templates" / "dashboard-check.py", root / STARTERS["dashboard-check.py"]
    if not starter.is_file() or not own.is_file():
        return [], 0
    mine = own.read_text(encoding="utf-8", errors="replace")
    stems = []
    for m in re.finditer(r"bad\.append\(\s*f?\"((?:[^\"\\]|\\.)*)\"", starter.read_text(encoding="utf-8", errors="replace")):
        words = re.sub(r"^\{[^}]*\}:\s*", "", m.group(1))            # without the "{where}: " every message begins with
        stem = re.split(r"[{\\]", words)[0].strip()                # up to its first inserted value or escaped quote
        if len(stem) >= 12 and stem not in stems:
            stems.append(stem)
    return [x for x in stems if x not in mine], len(stems)


def starter_notes(root=None):
    """Notes for the full check about a project's own copy of a starter that has fallen behind: a dashboard check kept
    from an early starter passes a page the current one would fail."""
    lacking, total = starter_tests_lacking(root)
    if not lacking:
        return []
    return [f"the project's dashboard check ({STARTERS['dashboard-check.py']}) lacks {len(lacking)} of the {total} tests of the kit's "
            f"current starter (templates/dashboard-check.py), for example: \"{lacking[0][:70]}\". A fault those tests catch can be on the page "
            "unseen: python tools/starters.py lists them; bring them into the project's check (playbooks/upgrade.md, \"Starters the project has made its own\")"]


def expected(what, root=None):
    """The count a project expects of something, from its one table of such counts, inputs/expected-counts.csv
    (what, count, why): expected("variants") gives 25. Builders and checks read the number here instead of each
    stating it, so that adding a variant is one edit, with its reason (playbooks/5-verify.md, "One table of what to
    expect"). Stops, naming the table, when the table or the row is missing or the count is not a whole number."""
    import csv
    path = (Path(root) if root else ROOT) / "inputs" / "expected-counts.csv"
    try:
        with path.open(newline="", encoding="utf-8-sig") as f:
            rows = {(r.get("what") or "").strip(): (r.get("count") or "").strip() for r in csv.DictReader(f)}
    except OSError:
        raise SystemExit(f"expected(\"{what}\"): the project has no inputs/expected-counts.csv (columns: what, count, why)")
    if what not in rows:
        raise SystemExit(f"expected(\"{what}\"): inputs/expected-counts.csv has no row \"{what}\"; it holds: {', '.join(sorted(rows)) or 'nothing'}")
    try:
        return int(rows[what].replace(",", ""))
    except ValueError:
        raise SystemExit(f"expected(\"{what}\"): the count in inputs/expected-counts.csv is not a whole number (\"{rows[what]}\")")


RECOVERED = "As written: "                             # how tools/log.py recover keeps a lost entry, word for word, at the end of a new note


def log_lines_held(live):
    """Every line of the log, and every line a later note has written back (tools/log.py recover), so that an entry
    written back once counts as held."""
    import json
    held = set()
    try:
        lines = [x.strip() for x in Path(live).read_text(encoding="utf-8").splitlines() if x.strip()]
    except OSError:
        return held
    for x in lines:
        held.add(x)
        try:
            text = json.loads(x).get("text") or ""
        except ValueError:
            continue
        if RECOVERED in text:
            held.add(text.split(RECOVERED, 1)[1].strip())
    return held


def log_only_in_copy(copy, live):
    """The entries of a copy of the activity log that the log itself lacks, each as "entry N (kind, time)". A copy a
    synchronised folder left can hold an entry the live log then lost, while the live log gave the next entry the same
    number, so no gap shows (it happened at two saves in a row in one project, and once in another)."""
    import json
    try:
        theirs = [x.strip() for x in Path(copy).read_text(encoding="utf-8").splitlines() if x.strip()]
    except OSError:
        return []
    have = log_lines_held(live)
    out = []
    for x in theirs:
        if x in have:
            continue
        try:
            e = json.loads(x)
            out.append(f"entry {e.get('n')} ({e.get('kind')}, {str(e.get('time'))[:16].replace('T', ' ')})")
        except ValueError:
            out.append("a line that is not an entry")
    return out


def emptied_files(root=None):
    """Files that held something in the last saved version and are now empty, or much smaller: (problems, notes). A
    synchronised folder has emptied files of a project with no error (four in one morning, restored from the saved
    version), and most of a project's files are in no folder the full check fingerprints, so nothing else would stop
    a save that keeps the empty file as the new version. A file now empty is a problem; so is an activity log that is
    shorter than the one saved, since the log only grows. A file under a quarter of its saved size, having lost 2,000
    bytes or more, is a note: a page built again can be shorter, so it is for the assistant to look. Nothing is said
    where the project has no saved version, or git cannot be asked."""
    import subprocess
    root = Path(root) if root else ROOT
    try:
        r = subprocess.run(["git", "ls-tree", "-r", "-l", "-z", "HEAD"], cwd=root, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return [], []
    if r.returncode != 0:
        return [], []
    problems, notes = [], []
    back = "git checkout HEAD -- \"{}\" puts the saved one back"
    for rec in r.stdout.split("\0"):
        head, _, path = rec.partition("\t")
        bits = head.split()
        if len(bits) < 4 or bits[1] != "blob" or not bits[3].isdigit() or int(bits[3]) == 0:
            continue
        was, f = int(bits[3]), root / path
        if Path(path).name.startswith(".") or Path(path).name == "last-check.json":      # the tools' own small records, rewritten at every step
            continue
        try:
            if not f.is_file() or f.is_symlink():
                continue                                   # taken away: a deliberate act that the version's own record shows
            size = f.stat().st_size
        except OSError:
            continue
        if size == 0:
            problems.append(f"{path} is empty, and held {was:,} bytes in the last saved version: a synchronised folder can empty a file with no "
                            f"error. If it was not meant, {back.format(path)}; if the file is no longer needed, delete it")
        elif path == "log/activity.jsonl" and size < was:
            problems.append(f"{path} is shorter than in the last saved version ({size:,} bytes against {was:,}): the log only grows, so entries have "
                            f"been lost. Look in log/ for a copy left beside it, and compare with the saved one (git show HEAD:{path})")
        elif size < was / 4 and was - size >= 2000:
            notes.append(f"{path} is much smaller than in the last saved version ({size:,} bytes against {was:,}): read it, and if it was cut short, "
                         f"{back.format(path)}")
    return problems, notes


CODE_WORD = re.compile(r"`[^`]+`"                                               # anything in backticks
                       r"|\b[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+\b"            # a name with an underscore: infusion_at_exact_age
                       r"|\b[\w-]+\.(?:py|csv|json|jsonl|md|html|js|R|xlsx|trex|svg|txt|rs|cpp|c|h)\b"    # a file name
                       r"|\blines? \d+(?:\s*(?:-|to)\s*\d+)?\b"                # line 212
                       r"|\b[a-z]+[A-Z][a-z]+\w*\b"                             # a name in the code's own capitals: ageAtInfusion
                       r"|\b\w+\(\)")                                           # a function: run_model()


def code_words(text):
    """Words in a text that come from the code and not from the lead's subject: a name with an underscore, a file name,
    a line number, a name with a capital inside it, a function, anything in backticks. Web addresses are left out. For
    what the lead reads to decide (AGENTS.md, "How to write to people"): such a word says what the code calls a
    thing, not what happens."""
    text = re.sub(r"https?://\S+|doi:\S+|\b10\.\d{4,}/\S+", " ", str(text or ""))
    return list(dict.fromkeys(m.group(0) for m in CODE_WORD.finditer(text)))


KNOWN_SHORT = {"SHEENA", "US", "USA", "UK", "EU", "WHO", "PDF", "AI", "OK", "ID", "DOI", "HIV", "AIDS", "COVID", "CSV", "PhD", "MD", "MPH", "MSc", "BSc", "PI"}
TECHNICAL = re.compile(r"technical|appendix|where in the files|for the record|annex", re.I)


def prose_of(markdown):
    """The running text of a Markdown page that a reader reads as sentences: paragraphs, lists and headings, without
    fenced code, tables, web addresses and the sections whose heading says they are technical ("Technical detail",
    "Appendix", "Where in the files"), where names from the code belong. Returns [(line number, text)]."""
    out, fenced, skip, level, hidden = [], False, False, 0, False
    # a starter's marks ("[write: ...]", "[the ...]") are replaced before anyone reads the page; they may run over lines
    # and "(in the files: ...)" points a reader to where a record is kept, which is the place for a file's name
    markdown = re.sub(r"\[(?:write:|the )[^\]]*\]|\(in the files?\b[^)]*\)", lambda m: re.sub(r"[^\n]", " ", m.group(0)), str(markdown or ""))
    for n, line in enumerate(markdown.splitlines(), 1):
        st = line.strip()
        if hidden or st.startswith("<!--"):            # a note for the assistant, not shown on the page, over one line or several
            hidden = "-->" not in st
            continue
        if st.startswith("```"):
            fenced = not fenced
            continue
        if fenced or st.startswith("|") or st.startswith("<!--") or st.startswith("![") or not st:
            continue                                   # a table, a picture with its caption: not running text
        h = re.match(r"^(#{1,6})\s+(.*)", st)
        if h:
            if skip and len(h.group(1)) > level:
                continue
            skip, level = bool(TECHNICAL.search(h.group(2))), len(h.group(1))
            if skip:
                continue
        if skip:
            continue
        out.append((n, re.sub(r"https?://\S+|doi:\S+|\b10\.\d{4,}/\S+|\{\{[^}]*\}\}", " ", st)))      # a {{field}} is filled before anyone reads it
    return out


def plain_notes(markdown):
    """What makes a page harder than it needs to be for a reader who does not write code (AGENTS.md, "Everything a
    person reads is in plain words"): (problems, notes). Problems: names from the code in the running text (code_words).
    Notes: an abbreviation never written out on the page ("QALY" with no "quality-adjusted life-year (QALY)" or
    "QALY (quality-adjusted life-year)" anywhere), and a sentence of more than 40 words. Tables, code and technical
    sections are left alone (prose_of)."""
    prose = prose_of(markdown)
    whole = str(markdown or "")
    problems, notes, seen = [], [], set()
    for n, text in prose:
        words = code_words(text)
        if words:
            problems.append(f"line {n}: names from the code in the text a reader reads ({', '.join(words[:4])}): say what each is, and keep the "
                            "name in a table or a section headed \"Technical detail\"")
    for n, text in prose:
        for ab in re.findall(r"\b([A-Z][A-Z0-9]{1,7}s?)\b", text):
            base = ab[:-1] if ab.endswith("s") and ab[:-1].isupper() else ab
            if base in seen or base in KNOWN_SHORT or not re.search(r"[A-Z].*[A-Z]", base):
                continue
            seen.add(base)
            if not re.search(r"\(\s*" + re.escape(base) + r"s?\s*[),;]|\b" + re.escape(base) + r"s?\s*\((?!\d)[a-z]", whole):
                notes.append(f"line {n}: {base} is never written out on this page: give it in full the first time, with {base} in brackets after it")
    for n, text in prose:
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text):
            if len(sent.split()) > 40:
                notes.append(f"line {n}: a sentence of {len(sent.split())} words (\"{' '.join(sent.split()[:8])}...\"): split it")
    return problems, notes


def next_version(root=None):
    """The version the next save will make ("v7" after six saves): for a page that must say which version it is saved
    in, and which version the full check ran on, before that save exists (tools/save.py then writes the same number)."""
    import csv
    try:
        with (Path(root or ROOT) / "versions.csv").open(newline="", encoding="utf-8") as f:
            return f"v{len(list(csv.DictReader(f))) + 1}"
    except OSError:
        return "v1"


# ---------------------------------------------------------------- what the lead has finished in a form, and the assistant has not read
def form_marks(root=None):
    """{form: (when the lead last pressed Done or signed, the form's title, "signed" or "finished")} for every form of
    the project that has been finished or signed."""
    import json
    d = Path(root or ROOT) / "reports" / "forms"
    out = {}
    for f in sorted(d.glob("*.answers.json")):
        try:
            rec = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        fid = f.name[:-len(".answers.json")]
        if re.search(r"\.v\d+$", fid) and (d / f"{fid.rsplit('.v', 1)[0]}.json").exists():
            continue                                   # an earlier signed version kept beside its form (ID.v2.answers.json): not a form of its own
        signed, done, sent = (rec.get("signed") or {}).get("at") or "", rec.get("done") or "", rec.get("for_assistant") or ""
        if not (signed or done or sent):
            continue
        try:
            title = json.loads((d / f"{fid}.json").read_text(encoding="utf-8")).get("title", fid)
        except (OSError, ValueError):
            title = fid
        last = max(signed, done, sent)
        out[fid] = (last, title, "asked you to explain something in" if last == sent and rec.get("explain_asked")
                    else "sent you, unsigned and with notes to work in," if last == sent else "signed" if last == signed else "finished")
    return out


def form_news(root=None):
    """One line for each form the lead has finished or signed since the assistant last read it (python tools/form.py
    status ID): printed by the tools the assistant runs anyway (the activity log, the checks), so that a signature is
    learnt at the assistant's next step even where nothing told it. The first time, every form as it stands counts as
    read: only what happens afterwards is news."""
    import json
    d = Path(root or ROOT) / "reports" / "forms"
    if not d.is_dir():
        return []
    marks, seen_file = form_marks(root), d / ".seen.json"
    try:
        seen = json.loads(seen_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        try:
            seen_file.write_text(json.dumps({fid: m[0] for fid, m in marks.items()}), encoding="utf-8")
        except OSError:
            pass
        return []
    return [f'the lead {what} the form "{title}" on {mark[:10]} at {mark[11:16]} and you have not read it yet. Read it before anything '
            f"else: python tools/form.py status {fid}" for fid, (mark, title, what) in marks.items() if seen.get(fid) != mark]


def form_read(fid, root=None):
    """The assistant has read the form as it now stands (tools/form.py status)."""
    import json
    d = Path(root or ROOT) / "reports" / "forms"
    marks = form_marks(root)
    try:
        seen = json.loads((d / ".seen.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        seen = {f: m[0] for f, m in marks.items()}
    if fid in marks:
        seen[fid] = marks[fid][0]
    try:
        (d / ".seen.json").write_text(json.dumps(seen), encoding="utf-8")
    except OSError:
        pass


def combine_scenarios(name, path=None):
    """The settings of a run that names one scenario or several joined by '+' (inputs/scenarios.csv): returns
    (overrides, options), the parameters merged and the options switched on combined. Refused: an unknown scenario, and
    two scenarios that set the same parameter or option."""
    import csv
    path = Path(path) if path else ROOT / "inputs" / "scenarios.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig")))     # -sig: a table saved by Excel as "CSV UTF-8" starts with a mark
    known = {r["scenario"] for r in rows}
    overrides, options, set_by = {}, set(), {}
    for part in [x.strip() for x in name.split("+") if x.strip()]:
        if part not in known:
            raise KeyError(f"no scenario called {part!r} in {path.name}; scenarios: {', '.join(sorted(known))}")
        for r in rows:
            if r["scenario"] != part:
                continue
            key = r["setting"].strip()
            if key in set_by and set_by[key] != part:
                raise ValueError(f"scenarios {set_by[key]!r} and {part!r} both set {key}; combine them only if one is changed")
            set_by[key] = part
            if key.startswith("option:"):
                if r["value"].strip().lower() not in ("on", "off"):      # "yes" or "1" would run as the base case under the scenario's name
                    raise ValueError(f"scenario {part!r}: {key} is {r['value']!r}; an option is set to on or off")
                if r["value"].strip().lower() == "on":
                    options.add(key[7:])
            else:
                v = r["value"].strip()
                try:
                    overrides[key] = float(v)
                except ValueError:
                    overrides[key] = v
    return overrides, options


def scenario_options(name, path=None):
    """Every option the scenarios of a run name, switched on or off: for the engine to refuse one it does not know,
    since combine_scenarios returns only those switched on and a misspelt name set to off would pass unseen."""
    import csv
    path = Path(path) if path else ROOT / "inputs" / "scenarios.csv"
    parts = {x.strip() for x in name.split("+") if x.strip()}
    with path.open(encoding="utf-8-sig") as f:
        return {r["setting"].strip()[7:] for r in csv.DictReader(f) if r["scenario"] in parts and r["setting"].strip().startswith("option:")}


def _self_test():
    import sys
    import tempfile
    t = []
    t.append(("a cheaper, better strategy dominates; no ratio", icer_text(-10, 0.5).startswith("dominates")))
    t.append(("a dearer, worse strategy is dominated", icer_text(10, -0.5).startswith("is dominated")))
    t.append(("more cost and more effect gives the ratio", icer_text(1000, 0.5) == "2,000 per QALY gained"))
    t.append(("less cost and less effect says so, with a positive ratio", icer_text(-1000, -0.5).startswith("2,000 saved per QALY given up")))
    t.append(("no negative ratio is ever written", all("-" not in icer_text(c, e) for c in (-5, 5) for e in (-1, 1))))
    t.append(("at the same cost no saving or extra cost is claimed", icer_text(0, 1) == "dominates (same cost, gives more)"
              and icer_text(0, -1) == "is dominated (same cost, gives less)"))
    twins = {x["name"]: x for x in frontier([("A", 0, 0), ("B", 8, 1), ("B2", 8, 1), ("C", 10, 2)])}
    t.append(("identical strategies are judged together: both left out by extended dominance",
              twins["B"]["status"] == twins["B2"]["status"] == "extendedly dominated" and twins["C"]["icer"] == 5))
    mn = Path(tempfile.mkdtemp(prefix="project folder "))
    t.append(("with no STATUS.md the model is called by its folder", model_name(mn) == mn.name))
    (mn / "STATUS.md").write_text("# Status\n\n- **Model** (the name used in text): Relapsed B-ALL CAR-T LMIC\n- **Route:** new\n", encoding="utf-8")
    t.append(("the model's name is read from STATUS.md, not taken from the folder", model_name(mn) == "Relapsed B-ALL CAR-T LMIC"))
    (mn / "decision-problem.md").write_text("| Item | Entry |\n|---|---|\n| Name of the model in text that readers see | |\n", encoding="utf-8")
    t.append(("an empty row of the decision problem leaves the name to STATUS.md", model_name(mn) == "Relapsed B-ALL CAR-T LMIC"))
    (mn / "decision-problem.md").write_text("| Item | Entry |\n|---|---|\n| Name of the model in text that readers see | CAR-T for relapsed B-ALL |\n", encoding="utf-8")
    t.append(("once the lead has named the model in the decision problem, that name is used", model_name(mn) == "CAR-T for relapsed B-ALL"))
    (mn / "decision-problem.md").unlink()
    rf = Path(tempfile.mkdtemp())
    import subprocess as sp_
    gone = sp_.Popen([sys.executable, "-c", "pass"]); gone.wait()
    (rf / f"{gone.pid}.json").write_text(json.dumps({"pid": gone.pid, "project": "/x/Old project", "what": "a run that ended", "started": "2026-01-01T10:00:00"}))
    here = sp_.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    (rf / f"{here.pid}.json").write_text(json.dumps({"pid": here.pid, "project": "/x/Other project", "model": "Other model", "what": "the full check", "started": "2026-01-01T10:05:00"}))
    found = other_runs(rf)
    t.append(("a run in progress in another project is found; the marker of a process that has gone is removed",
              [d["what"] for d in found] == ["the full check"] and not (rf / f"{gone.pid}.json").exists()))
    t.append(("it is said in words, with the project and the time it started", any("the full check in Other model, since 10:05" in x for x in busy_lines(rf))))
    here.kill(); here.wait()
    with Running("a test", rf) as mark:
        mine = mark.path.exists() and other_runs(rf) == []
    t.append(("a run's own marker is written, is not counted among the others, and is removed at the end", mine and not mark.path.exists() and other_runs(rf) == []))
    (mn / "STATUS.md").write_text("# Status\n\n- **Model** (the name used in text):\n- **Route:** new\n", encoding="utf-8")
    t.append(("an empty Model line falls back to the folder, and does not take the next line", model_name(mn) == mn.name))
    nt = Path(tempfile.mkdtemp()) / "null-tests.csv"
    nt.write_text("id,applies,check,result\nN1,yes,c/1.py,\nN2,yes,c/2.py,\nN3,yes,c/3.py,\"does not pass, accepted by the lead (decision of 2026-01-01)\"\nN4,no,c/4.py,\nN5,yes,c/5.py,passes\nN6,yes,c/6.py,passes\n", encoding="utf-8")
    ch = null_test_results({"c/1.py": "x\nThe null test passes.\nPASS", "c/2.py": "The null test does not pass on the model as built (finding 7). Testing\nThe recorded result holds.\nPASS",
                            "c/3.py": "The null test does not pass on the model as built (finding 9).\nThe recorded result holds.", "c/4.py": "The null test passes.",
                            "c/5.py": "The null test does not pass.\nFAIL: 1 problems"}, nt)
    got = {r.split(",")[0]: r.split(",", 3)[3] for r in nt.read_text(encoding="utf-8").splitlines()[1:]}
    t.append(("a null test's result is written from what its check printed; a fuller entry, a test that does not apply and a check that did not run are left",
              got["N1"] == "passes" and got["N2"] == "does not pass (finding 7)" and "accepted by the lead" in got["N3"] and got["N4"] == ""
              and got["N5"] == "does not pass" and got["N6"] == "passes" and len(ch) == 3 and null_test_results({"c/1.py": "The null test passes."}, nt) == []))
    f3 = {x["name"]: x for x in frontier([("None", 0, 10.0), ("A", 1000, 10.5), ("B", 1500, 10.4), ("C", 2500, 10.6), ("D", 4000, 11.5)])}
    t.append(("the frontier: a strategy that costs more and gives less is dominated, with no ratio",
              f3["B"]["status"] == "dominated" and f3["B"]["compared_with"] == "A" and f3["B"]["icer"] is None))
    t.append(("the frontier: a strategy with a higher ratio than the next one is extendedly dominated, with no ratio",
              f3["C"]["status"] == "extendedly dominated" and f3["C"]["compared_with"] == "A; D" and f3["C"]["icer"] is None))
    t.append(("the frontier: ratios are between neighbours on the frontier, not against the cheapest",
              f3["A"]["icer"] == 2000 and f3["A"]["compared_with"] == "None" and f3["D"]["compared_with"] == "A"
              and f3["D"]["icer"] == 3000 and f3["D"]["text"] == "3,000 per QALY gained, against A" and f3["None"]["icer"] is None))
    f4 = frontier([("X", 100, 5.0), ("Y", 50, 6.0)])
    t.append(("the frontier: a cheaper, better strategy leaves the other dominated, and the order is by cost",
              [x["name"] for x in f4] == ["Y", "X"] and f4[1]["status"] == "dominated"))
    f5 = {x["name"]: x for x in frontier([("N", 0, 1.0), ("P", 10, 2.0), ("Q", 30, 2.5), ("R", 35, 3.5), ("S", 80, 3.6)])}
    t.append(("the frontier: extended dominance is looked for again after a strategy is removed",
              f5["Q"]["status"] == "extendedly dominated" and f5["R"]["compared_with"] == "P" and abs(f5["R"]["icer"] - 25 / 1.5) < 1e-12
              and f5["S"]["status"] == "on the frontier"))
    t.append(("an unsettled objection of the lead's is found; a settled one is not; a later one opens it again",
              open_objection("x Lead says something is wrong (2026-12-14): too high") == "too high"
              and open_objection("Lead says something is wrong (2026-12-14): a Settled (2026-12-15): done") == ""
              and open_objection("Lead says the description of pars.R is wrong or incomplete (2026-12-14): b") == "b" and open_objection("") == ""))
    r = Path(tempfile.mkdtemp()); (r / "reports").mkdir(); (r / "runs").mkdir()
    (r / "runs/run-log.csv").write_text("run,analysis,status\nb,base case,\no,one-way,superseded\n", encoding="utf-8")
    (r / "reports/release.md").write_text("| Analyses | Base case; One-way sensitivity |\n| Not done | One-way: later |\n\nApproved by: A. Lead  Date: x\n", encoding="utf-8")
    pr = release_problems(r)
    t.append(("a released analysis with no run in use, or also named as not done, is found", len(pr) == 2 and "one-way" in pr[0]))
    (r / "reports/release.md").write_text("| Analyses | Base case; One-way sensitivity |\n| Not done | One-way on the price of the comparator: later |\n\nApproved by: A. Lead  Date: x\n", encoding="utf-8")
    t.append(("an analysis released is not also 'not done' because a part of it is left for later", not any("both" in x for x in release_problems(r))))
    (r / "reports/release.md").write_text("| Analyses | Base case; One-way |\n\nApproved by:   Date:\n", encoding="utf-8")
    t.append(("a release whose signature line is empty in the older form is not read as signed", release_problems(r) == [] and release_row("Analyses", r) == ""))
    (r / "reports/release.md").write_text("| Analyses | Base case; One-way |\n\nApproved by: ________  Date: ________\n", encoding="utf-8")
    t.append(("nothing is checked before Gate 5 is signed", release_problems(r) == []))
    (r / "reports/release.md").write_text("| Analyses | Base case |\n| Products | Results workbook; Dashboard |\n\nApproved by: A. Lead  Date: x\n", encoding="utf-8")
    (r / "reports/results.xlsx").write_text("x", encoding="utf-8")
    pr = release_problems(r)
    t.append(("a released product with no file is found; one with its file is not", len(pr) == 1 and "dashboard" in pr[0]))
    (r / "reports/release.md").write_text("| Products | Dashboard |\n| Release | No: not yet |\n\nApproved by: A. Lead  Date: x\n", encoding="utf-8")
    t.append(("a release signed as not yet is not checked as released", release_problems(r) == []))
    (r / "reports/dashboard.html").write_text("x", encoding="utf-8")
    (r / "reports/release.md").write_text("| Products | Results workbook; Dashboard |\n| Not done | Independent dashboard review; External validation |\n\nApproved by: A. Lead  Date: x\n", encoding="utf-8")
    t.append(("a review of the dashboard that was not done is not read as a dashboard that was not made", release_problems(r) == []))
    (r / "reports/release.md").write_text("| Products | Results workbook; Dashboard |\n| Not done | Dashboard: later |\n\nApproved by: A. Lead  Date: x\n", encoding="utf-8")
    t.append(("a dashboard named both as released and as not done is still found", len(release_problems(r)) == 1))
    (r / "reports/dashboard.html").unlink()
    (r / "decision-problem.md").write_text("| Kind of project | a real analysis / a practice project (teaching) |\n", encoding="utf-8")
    t.append(("a project whose kind is not filled in, or that has no such row, is a real analysis", not practice_project(r) and not practice_project(r / "none")))
    (r / "decision-problem.md").write_text("| Kind of project | A practice project (teaching, a test or a first sketch): no search of the literature; results never for use |\n", encoding="utf-8")
    (r / "reports/release.md").write_text("| Release | Yes: release as v3 with that note |\n\nApproved by: A. Lead  Date: x\n", encoding="utf-8")
    t.append(("a practice project is known by its row, and cannot be released as if it were for use", practice_project(r) and len(release_problems(r)) == 1))
    (r / "reports/release.md").write_text("| Release | Yes: release as v3 as a practice model, not for use |\n\nApproved by: A. Lead  Date: x\n", encoding="utf-8")
    t.append(("released as a practice model, it passes", release_problems(r) == []))
    (r / "decision-problem.md").unlink()
    (r / "reports/findings-register.csv").write_text("n,status,decided_by,decision,note\n1,fixed,A,,\n2,corrected,,,\n3,open,,,\n4,decided,A,x,\n5,open,,,owner B\n", encoding="utf-8")
    pr, no = findings_notes(r)
    t.append(("the findings register: a wrong status, an unnamed decision and an unowned open finding fail; a decided one is a note",
              len(pr) == 3 and len(no) == 1 and "finding 4" in no[0]))
    fm = r / "reports" / "forms"; fm.mkdir(parents=True)
    (r / "reports/validation-report.md").write_text("| Decision | yes |\r\n", encoding="utf-8")
    (fm / "g4.json").write_text(json.dumps({"id": "g4", "target": "reports/validation-report.md"}), encoding="utf-8")
    (fm / "g4.answers.json").write_text(json.dumps({"signed": {"version": 1, "by": "A", "at": "2026-01-01",
        "target_sha": hashlib.sha256(b"| Decision | yes |\n").hexdigest()}}), encoding="utf-8")
    (fm / "g4.v1.answers.json").write_text(json.dumps({"signed": {"version": 1, "target_sha": "x"}}), encoding="utf-8")
    t.append(("a signed document as signed gives no note (line endings aside); old versions are not read", signed_document_notes(r) == []))
    t.append(("a signed gate that is not marked gives no review note", needs_review_notes(r) == []))
    e = Path(tempfile.mkdtemp()); (e / "inputs").mkdir()
    (e / "inputs/parameters.csv").write_text("name,value,distribution,dist_p1,dist_p2\np_a,0.2,beta,20,80\nc_a,\"1,200\",gamma,100,12\nrate,0.03,fixed,,\n"
                                             "share,0.5,dirichlet,5,set1\nbad,x,,,\n", encoding="utf-8")
    pv = parameter_values(["p_a", "c_a", "rate"], {"p_a": 0.4}, root=e)

    def refused(call):
        try:
            call()
        except (KeyError, ValueError) as err:
            return str(err)
        return ""
    t.append(("an engine's values are read by name, a number with a thousands comma included, with a setting put in its place",
              pv == {"p_a": 0.4, "c_a": 1200.0, "rate": 0.03}))
    t.append(("refused: a value or a setting that is not a finite number (nan, inf, text)",
              "not a number a model can run on" in refused(lambda: parameter_values(["p_a"], {"p_a": float("nan")}, root=e))
              and "not a number a model can run on" in refused(lambda: parameter_values(["p_a"], {"p_a": "inf"}, root=e))
              and "is not a number" in refused(lambda: parameter_values(["p_a"], {"p_a": "high"}, root=e))))
    t.append(("refused: a value the table lacks, one that is not a number, a setting the table lacks, and a setting the engine does not use",
              "no value called" in refused(lambda: parameter_values(["nope"], root=e)) and "not a number" in refused(lambda: parameter_values(["bad"], root=e))
              and "no parameter called" in refused(lambda: parameter_values(["p_a"], {"zzz": 1}, root=e))
              and "would change nothing" in refused(lambda: parameter_values(["p_a"], {"rate": 0.05}, root=e))))
    hc, sp, no = within_cycle_weights(4), within_cycle_weights(4, "simpson"), within_cycle_weights(4, "none")
    t.append(("the weights of time within a cycle: half-cycle, Simpson's rule and none each add up to the number of cycles",
              hc == [0.5, 1, 1, 1, 0.5] and no == [1, 1, 1, 1, 0] and all(abs(sum(w) - 4) < 1e-12 for w in (hc, sp, no))
              and all(abs(x - y) < 1e-12 for x, y in zip(sp, [1 / 3, 4 / 3, 2 / 3, 4 / 3, 1 / 3]))))
    t.append(("Simpson's rule adds up a curve that bends (t squared, from 0 to 4: 64/3) exactly, where the half-cycle correction does not",
              abs(sum(w * x * x for w, x in zip(sp, range(5))) - 64 / 3) < 1e-12 and abs(sum(w * x * x for w, x in zip(hc, range(5))) - 64 / 3) > 0.5))
    t.append(("Simpson's rule with an odd number of cycles, and a method that does not exist, are refused",
              "even number" in refused(lambda: within_cycle_weights(5, "simpson")) and "is one of" in refused(lambda: within_cycle_weights(4, "life table"))))
    dw = discount_weights(4, 0.5, 0.03)
    t.append(("the discount weight is (1 + rate) to the power of minus the time in years, whatever the cycle length",
              dw[0] == 1 and abs(dw[2] - 1 / 1.03) < 1e-12 and abs(dw[4] - 1.03 ** -2) < 1e-12 and discount_weights(3, 1, 0) == [1, 1, 1, 1]))

    class Rng:                                         # stands for a numpy generator: says which distribution was asked for
        beta = staticmethod(lambda a, b: a / (a + b) + 0.01)
        gamma = staticmethod(lambda a, b: a * b + 1)
        lognormal = normal = uniform = staticmethod(lambda a, b: a)
    dp = draw_parameters(Rng, ["p_a", "c_a", "rate"], root=e)
    t.append(("a draw takes each value from its own distribution and leaves a fixed value as it is",
              abs(dp["p_a"] - 0.21) < 1e-12 and dp["c_a"] == 1201 and dp["rate"] == 0.03))
    t.append(("a row drawn as part of a set is refused by the simple draw, not left at its central value",
              "Draw this one in the engine" in refused(lambda: draw_parameters(Rng, ["share"], root=e))))
    t.append(("a project with no dashboard gets no note about its review", dashboard_review_notes(r) == []))
    (r / "reports/dashboard.html").write_text("<html></html>", encoding="utf-8")
    t.append(("a dashboard with no independent review on record is a note", len(dashboard_review_notes(r)) == 1 and "review-dashboard.md" in dashboard_review_notes(r)[0]))
    (r / "reports/review").mkdir()
    (r / "reports/review/dashboard-review-v3.md").write_text("Reviewed.", encoding="utf-8")
    t.append(("once the review is kept in reports/review/, the note is gone", dashboard_review_notes(r) == []))
    (r / "reports/review/dashboard-review-v10.md").write_text("Reviewed.", encoding="utf-8")
    (r / "reports/review/dashboard-review-v9.md").write_text("Not reviewed by another AI.", encoding="utf-8")
    t.append(("the newest review is found by its version number (v10 after v9), not by the order of the letters",
              dashboard_reviews(r)[-1].name == "dashboard-review-v10.md" and dashboard_review_notes(r) == []))
    for n in (9, 10):
        (r / f"reports/review/dashboard-review-v{n}.md").unlink()
    (r / "reports/review/dashboard-review-v4.md").write_text("# Dashboard\n\nNot reviewed by another AI: none was at hand. The maker's own checks follow.", encoding="utf-8")
    t.append(("a record that says no review was made does not count as one", len(dashboard_review_notes(r)) == 1 and "not reviewed" in dashboard_review_notes(r)[0]))
    (r / "reports/review/dashboard-review-v4.md").unlink()
    (r / "reports/release.md").write_text("| Funding | None |\n| Release | Yes: release as v3 |\n\nApproved by: A. Lead  Date: x\n", encoding="utf-8")
    t.append(("the release's rows are read once it is signed, and it counts as released", release_row("Funding", r) == "None" and released(r)))
    (r / "reports/methods").mkdir()
    (r / "reports/methods/methods-template.md").write_text("**Funding.** {{funding}}\n", encoding="utf-8")
    (r / "reports/methods/methods.md").write_text("**Funding.** To be stated by the lead at release (Gate 5).\n", encoding="utf-8")
    t.append(("a methods text built before the signature, which still says the funding is to come, is found", any("build it again" in x for x in release_problems(r))))
    (r / "reports/methods/methods.md").write_text("**Funding.** None\n", encoding="utf-8")
    t.append(("built again, it passes", release_problems(r) == []))
    (r / "reports/release.md").write_text("| Release | No: not yet |\n\nApproved by: A. Lead  Date: x\n", encoding="utf-8")
    t.append(("a release signed as not yet is not released", not released(r)))
    (fm / "g5.json").write_text(json.dumps({"id": "g5", "gate": 5, "gate_name": "Release", "title": "Release"}), encoding="utf-8")
    (fm / "g5.answers.json").write_text(json.dumps({"signed": {"version": 1, "by": "A"}, "needs_review": [{"because": "Gate 1 (Question)", "version": 2, "changes": []}]}), encoding="utf-8")
    t.append(("before the release, a gate marked after a change is a note that Gate 5 will confirm it, and nothing holds publishing",
              len(needs_review_notes(r)) == 1 and needs_review_notes(r)[0].startswith("Gate 5 (Release) is signed and Gate 1 (Question) changed")
              and out_of_date_signatures(r) == []))
    # a release signed before the signature kept the model: the saved version it names says what was released
    q = Path(tempfile.mkdtemp())
    (q / "engine").mkdir(); (q / "inputs").mkdir(); (q / "reports/forms").mkdir(parents=True)
    (q / "engine/model.py").write_text("x = 1\n"); (q / "inputs/parameters.csv").write_text("name,value,status\na,1,proposed\n")
    (q / "reports/release.md").write_text("| Release | Yes: release as v1 |\n\nApproved by: A. Lead  Date: x\n")
    (q / "reports/forms/g5.json").write_text(json.dumps({"id": "g5", "gate": 5})); (q / "reports/forms/g5.answers.json").write_text(json.dumps({"signed": {"version": 1}}))
    for cmd in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "v1"], ["tag", "v1"]):
        sp_.run(["git", "-c", "user.name=Self test", "-c", "user.email=self@test", *cmd], cwd=q, capture_output=True)
    (q / "inputs/parameters.csv").write_text("name,value,status\na,1,confirmed\n")
    (q / "reports/release.md").write_text("| Release | Yes: release as v1 |\nEdited.\n\nApproved by: A. Lead  Date: x\n")
    t.append(("a release with no kept model is compared with the saved version it names; a confirmation changes nothing",
              release_lock(q) == {"version": "v1", "changed": []} and out_of_date_signatures(q) == []))
    (q / "engine/model.py").write_text("x = 2\n")
    t.append(("an engine changed since that version holds publishing until Gate 5 is signed again",
              release_lock(q)["changed"] == ["engine/model.py"] and "sign Gate 5 again" in out_of_date_signatures(q)[0]))
    (q / "page.html").write_text('<script>d = [{"patient_id": 4, "age": 3}]</script><p>patients: 100</p>')
    t.append(("a field in a page that identifies a person is found; a count of patients is not", page_identifiers(q / "page.html") == ["patient_id"]))
    (r / "reports/validation-report.md").write_text("| Decision | yes |\nEdited later.\n", encoding="utf-8")
    t.append(("a signed document edited after signing is a note", len(signed_document_notes(r)) == 1
              and "changed after A signed it" in signed_document_notes(r)[0]))
    d = Path(tempfile.mkdtemp()); f = d / "scenarios.csv"
    f.write_text("scenario,setting,value,reason,source\nA,p_x,0.2,r,\nA,option:late,on,r,\nB,c_y,100,r,\nC,p_x,0.3,r,\n", encoding="utf-8")
    ov, op = combine_scenarios("A+B", f)
    t.append(("two scenarios combine their settings and options", ov == {"p_x": 0.2, "c_y": 100.0} and op == {"late"}))
    try:
        combine_scenarios("A+C", f); t.append(("two scenarios setting the same parameter are refused", False))
    except ValueError:
        t.append(("two scenarios setting the same parameter are refused", True))
    try:
        combine_scenarios("A+Q", f); t.append(("an unknown scenario is refused", False))
    except KeyError:
        t.append(("an unknown scenario is refused", True))
    f.write_text("\ufeffscenario,setting,value,reason,source\nA,p_x,0.2,r,\nA,option:late,off,r,\nB,option:early,yes,r,\n", encoding="utf-8")
    try:
        combine_scenarios("B", f); t.append(("an option set to anything but on or off is refused", False))
    except ValueError as err:
        t.append(("an option set to anything but on or off is refused", "on or off" in str(err)))
    t.append(("a scenarios table saved with a mark at its start (Excel's CSV UTF-8) is read, and the options a scenario names, on or off, are listed",
              combine_scenarios("A", f) == ({"p_x": 0.2}, set()) and scenario_options("A", f) == {"late"} and scenario_options("A+B", f) == {"late", "early"}))
    fp = Path(tempfile.mkdtemp()); (fp / "reports/forms").mkdir(parents=True)
    (fp / "reports/forms/g1.json").write_text('{"title": "The question"}')
    (fp / "reports/forms/g1.answers.json").write_text('{"signed": {"at": "2026-12-15T10:00:00"}}')
    first = form_news(fp)
    (fp / "reports/forms/g2.json").write_text('{"title": "Structure"}')
    (fp / "reports/forms/g2.answers.json").write_text('{"done": "2026-12-15T11:30:00"}')
    (fp / "reports/forms/g3.answers.json").write_text('{"saved": "2026-12-15T11:31:00"}')
    news = form_news(fp)
    t.append(("a form finished after the assistant last looked is news, said until it is read; one signed before, and a draft, are not",
              first == [] and len(news) == 1 and 'finished the form "Structure" on 2026-12-15 at 11:30' in news[0] and "form.py status g2" in news[0]
              and form_news(fp) == news))
    form_read("g2", fp)
    (fp / "reports/forms/g1.answers.json").write_text('{"signed": {"at": "2026-12-15T12:00:00"}, "done": "2026-12-15T09:00:00"}')
    news = form_news(fp)
    t.append(("once read it is no longer news; a form signed again is", len(news) == 1 and 'signed the form "The question" on 2026-12-15 at 12:00' in news[0]))
    form_read("g1", fp)
    (fp / "reports/forms/g1.v1.answers.json").write_text('{"form": "g1", "signed": {"at": "2026-12-15T09:00:00", "version": 1}}')
    t.append(("the earlier version kept when a form is signed again is not taken for a form of its own", form_news(fp) == [] and "g1.v1" not in form_marks(fp)))
    dp = Path(tempfile.mkdtemp()) / "decisions.md"
    dp.write_text("| Date | Decision | By |\n|---|---|---|\n| 1 Dec | Use the absolute value \\|z\\| | Lead |\n| 2 Dec | Use |z| above 2 | Lead |\n")
    t.append(("a row of the decisions table broken by a bar in its words is found; a bar written with a backslash is not, and a cell is written that way",
              len(decision_table_problems(dp)) == 1 and "line 4" in decision_table_problems(dp)[0] and decision_cell("|z|") == "\\|z\\|" and decision_cell("a\\|b") == "a\\|b"))
    page = ("# For the author\n\n<!-- For the assistant:\nfill it from engine/model.py\n-->\n\nThe model gives each patient one QALY (quality-adjusted life-year) a year. The ICER is high.\n\n"
            "The option infusion_at_exact_age is off.\n\n| What | Where |\n|---|---|\n| The rate | engine/model.py line 212 |\n\n"
            "## Technical detail\n\nSee `run_model()` in engine/model.py.\n\n## Next\n\n" + "word " * 45 + "end.\n")
    pr, no = plain_notes(page)
    t.append(("a page's running text is checked for names from the code, abbreviations never written out and very long sentences; "
              "tables and the technical section are left alone",
              len(pr) == 1 and "line 9" in pr[0] and "infusion_at_exact_age" in pr[0]
              and any("ICER is never written out" in x for x in no) and not any("QALY is never" in x for x in no) and any("a sentence of 46 words" in x for x in no)
              and not any("run_model" in x or "line 212" in x for x in pr)))
    dp2 = Path(tempfile.mkdtemp()) / "decisions.md"
    dp2.write_text("| Date | Decision | Options | Reason | Decided by |\n|---|---|---|---|---|\n"
                   "| 1 Dec | Use 3% | 3%; 3.5% | the paper | Assistant, to be confirmed |\n"
                   "| 2 Dec | Keep the cap | keep; drop | reading by the assistant. Confirmed by the lead (2026-12-05): \"yes\" | Lead; reading by the assistant, to be confirmed |\n"
                   "| 3 Dec | Drop the arm | | | Lead |\n")
    t.append(("a decision still to be confirmed is found; one confirmed later by a dated note in its row is not",
              unconfirmed_decisions(dp2) == [(3, "Use 3%")]))
    cp = Path(tempfile.mkdtemp())
    (cp / "engine").mkdir(); (cp / "inputs").mkdir()
    for name in ("engine/build.py", "engine/build 2.py", "engine/model v2.py", "inputs/table.csv", "inputs/table (1).csv", "inputs/site 3.csv"):
        (cp / name).write_text("x")
    found = conflict_copies(cp)
    t.append(("a copy left by a synchronised folder beside its file is found; a file whose own name ends in a number is not",
              len(found) == 2 and any("build 2.py" in x for x in found) and any("table (1).csv" in x for x in found)))
    (cp / "log").mkdir(); (cp / "reports").mkdir()
    for name in ("log/activity.jsonl", "log/activity 2.jsonl", "log/activity.jsonl 2.jsonl", "reports/methods.md", "reports/methods.md.fetch", "reports/figure 2.svg"):
        (cp / name).write_text("x")
    found = conflict_copies(cp)
    (cp / "log/activity.jsonl").write_text('{"n": 1, "kind": "prompt", "time": "2026-12-16T10:00:00"}\n')
    (cp / "log/activity 2.jsonl").write_text('{"n": 1, "kind": "prompt", "time": "2026-12-16T10:00:00"}\n{"n": 2, "kind": "save", "time": "2026-12-16T10:05:00"}\n')
    lost = [x for x in conflict_copies(cp) if x.startswith("log/activity 2.jsonl")]
    t.append(("a copy of the activity log that holds an entry the log lacks names it, and the command that writes it back",
              len(lost) == 1 and "entry 2 (save, 2026-12-16 10:05)" in lost[0] and "log.py recover" in lost[0]))
    (cp / "log/activity.jsonl").write_text("x"); (cp / "log/activity 2.jsonl").write_text("x")
    found = conflict_copies(cp)
    t.append(("a second activity log and a half-fetched copy in log/ and reports/ are found too",
              len(found) == 5 and sum("log/activity" in x for x in found) == 2 and any("methods.md.fetch" in x and "half fetched" in x for x in found)
              and not any("figure 2" in x for x in found)))
    cr = Path(tempfile.mkdtemp())
    (cr / "reports").mkdir()
    (cr / "decisions.md").write_text("| Date | Decision |\n|---|---|\n| 2026-12-20 09:36 | Keep the page to the first model |\n")
    (cr / "reports/findings-register.csv").write_text("n,what\n73,a sentence\n")
    (cr / "reports/validation-report.md").write_text("The fit meets 3 of 9 parts and 360,454 cases.\n")
    t.append(("a list of decisions that cites rows and findings of the record is checked: a missing row and a missing finding are named",
              cited_rows_exist([{"recorded": "2026-12-20 09:36; finding 73"}], root=cr) == []
              and cited_rows_exist([{"recorded": "2026-12-20 09:37; finding 74"}], root=cr)
              == ["no row of decisions.md at 2026-12-20 09:37", "no finding 74 in the register"]))
    def _stops(fn):
        try:
            fn()
        except SystemExit:
            return True
        return False
    t.append(("a count read from the words of a report is read, and the build stops when the words are gone",
              said_in(r"meets (\d+) of (\d+) parts and ([\d,]+) cases", "reports/validation-report.md", cr) == [3.0, 9.0, 360454.0]
              and _stops(lambda: said_in(r"meets (\d+) of (\d+) limits", "reports/validation-report.md", cr))))
    sp = Path(tempfile.mkdtemp())
    t.append(("with no STATUS.md the status page raises nothing", status_page_notes(sp) == []))
    (sp / "STATUS.md").write_text("# Status\n\n## Start here\n\nshort\n\n## The state now\n")
    t.append(("a short status page with 'Start here' first raises nothing", status_page_notes(sp) == []))
    (sp / "STATUS.md").write_text("# Status\n\n## Environment\n\n" + "x" * 22000 + "\n\n## Start here\n")
    t.append(("a status page over 20 KB, or without 'Start here' first, is noted twice", len(status_page_notes(sp)) == 2
              and "no section 'Start here'" in status_page_notes(sp)[0] and "21 KB" in status_page_notes(sp)[1]))
    nc = Path(tempfile.mkdtemp())
    (nc / "log").mkdir(); (nc / "inputs").mkdir()
    import socket
    me = socket.gethostname().split(".")[0]
    for name in ("log/activity.jsonl", "log/activity-MY-LAPTOP.jsonl", "log/activity-notes.csv", "inputs/table.csv", f"inputs/table-{me}.csv", "inputs/table-final.csv"):
        (nc / name).write_text("x")
    found = conflict_copies(nc)
    t.append(("a copy named for the computer that wrote it is found: in log/ whatever the name after the hyphen, elsewhere only this computer's own name",
              len(found) == 2 and any("log/activity-MY-LAPTOP.jsonl" in x for x in found) and any(f"table-{me}.csv" in x for x in found)))
    t.append(("a bracket '(in the files, to open it again: ...)' broken over two lines is a pointer to a record, as '(in the files: ...)' is",
              [w for _, x in prose_of("A line (in the files, to open it again:\npython tools/form.py open x.json) ends.\n") for w in code_words(x)] == []))
    import subprocess
    gp = Path(tempfile.mkdtemp())
    (gp / "log").mkdir(); (gp / "reports").mkdir()
    (gp / "log/activity.jsonl").write_text("x" * 500); (gp / "reports/a.md").write_text("a" * 9000); (gp / "reports/b.md").write_text("b" * 9000)
    (gp / "reports/c.md").write_text("c" * 300); (gp / "reports/d.md").write_text("d" * 300)
    t.append(("with no saved version, nothing is said about emptied files", emptied_files(gp) == ([], [])))
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=gp, capture_output=True, text=True)   # noqa: E731
    if git("init", "-q").returncode == 0 and git("add", "-A").returncode == 0 and git("commit", "-qm", "v1").returncode == 0:
        t.append(("files as they were saved raise nothing", emptied_files(gp) == ([], [])))
        (gp / "reports/a.md").write_text(""); (gp / "reports/b.md").write_text("b" * 1000); (gp / "reports/c.md").write_text("c" * 10)
        (gp / "log/activity.jsonl").write_text("x" * 400); (gp / "reports/d.md").unlink()
        pr, no = emptied_files(gp)
        t.append(("a file emptied since the last saved version and an activity log that is shorter are problems; a file much smaller is a note; "
                  "a small file made smaller, and a file deleted, are neither",
                  len(pr) == 2 and any(x.startswith("reports/a.md is empty") for x in pr) and any(x.startswith("log/activity.jsonl is shorter") for x in pr)
                  and len(no) == 1 and no[0].startswith("reports/b.md is much smaller")))
    t.append(("a page is signed only when its signature line carries a name",
              is_signed("x\nApproved by: A. Lead  Date: 2026-01-04\n") and is_signed("Approved by: Dr Lead")
              and not any(is_signed(x) for x in ("Approved by:   Date:", UNSIGNED, "Approved by: (not yet)  Date: (not yet)", "Approved by:", "no line at all"))))
    t.append(("words from the code are told from plain words",
              code_words("When gene therapy is given at 25 (option infusion_at_exact_age, engine/model.py line 212, `x`, ageAtInfusion, run())")
              == ["infusion_at_exact_age", "model.py", "line 212", "`x`", "ageAtInfusion", "run()"]
              and code_words("Of 20,000 simulated patients, 6,377 (32%) have antibodies; iDSI, mRNA and eGFR are not code. See https://x.org/a_b.html") == []))
    global RUN_LOG
    was_log, RUN_LOG = RUN_LOG, Path(tempfile.mkdtemp()) / "run-log.csv"
    RUN_LOG.write_text("run,analysis\nbase-v1,base case\n")

    def refused(run, kind):
        try:
            can_record_run(run, kind)
        except ValueError as e:
            return str(e)
        return ""
    t.append(("a run's kind and name are refused before the run, not after it",
              "must be one of" in refused("s-v2", "scenario") and "already" in refused("base-v1", "base case") and refused("s-v2", "scenarios") == ""))
    RUN_LOG = was_log
    sp = Path(tempfile.mkdtemp())
    for d in ("tools", "inputs", "reports"):
        (sp / d).mkdir()
    (sp / "inputs/expected-counts.csv").write_text("what,count,why\nvariants,25,the 25 fits of stage 3\nparameters,\"1,049\",all\nbad,many,x\n")

    def stops(what, root=sp):
        try:
            expected(what, root)
        except SystemExit as e:
            return str(e)
        return ""
    t.append(("a count the project expects is read from its one table; a row that is missing, or a count that is not a number, stops with the table's name",
              expected("variants", sp) == 25 and expected("parameters", sp) == 1049 and "has no row \"settings\"" in stops("settings")
              and "not a whole number" in stops("bad") and "has no inputs/expected-counts.csv" in stops("x", sp / "none")))
    (sp / "tools/draw_structure.py").write_text("tool v2"); (sp / "inputs/structure.csv").write_text("a,b\n")
    sha12 = lambda text: hashlib.sha256(text.encode()).hexdigest()[:12]      # noqa: E731
    (sp / "reports/structure-old.svg").write_text("<svg>\n<rect/></svg>")
    (sp / "reports/structure-good.svg").write_text(f"<svg>\n<!-- drawn from structure.csv {sha12('a,b' + chr(10))} by draw_structure {sha12('tool v2')} -->\n</svg>")
    (sp / "reports/structure-stale.svg").write_text(f"<svg>\n<!-- drawn from structure.csv {sha12('x')} by draw_structure {sha12('tool v2')} -->\n</svg>")
    (sp / "reports/structure-earlier.svg").write_text(f"<svg>\n<!-- drawn from structure.csv {sha12('a,b' + chr(10))} by draw_structure {sha12('tool v1')} -->\n</svg>")
    sn = structure_picture_notes(sp)
    t.append(("a picture of the structure drawn by an early tool, one older than its table and one drawn by an earlier tool are each noted; a current one is not",
              len(sn) == 3 and "structure-old.svg" in sn[0] and "structure-stale.svg" in sn[1] and "structure-earlier.svg" in sn[2] and not any("good" in x for x in sn)))
    lp = Path(tempfile.mkdtemp())
    marks = lp / "running"; marks.mkdir()
    (marks / f"{os.getppid()}.json").write_text(json.dumps({"pid": os.getppid(), "what": "tools/check.py --full", "project": "p", "started": now()}))
    t.append(("a run does not count the command that started it as another run", other_runs(marks) == []))
    (cp / "versions.csv").write_text("version,saved,note,checks\nv1,x,y,z\nv2,x,y,z\n")
    t.append(("the version the next save will make is known before the save", next_version(cp) == "v3" and next_version(cp / "none") == "v1"))
    t.append(("the busy note is empty or names the load", busy_note(1) == "" or busy_note(1).startswith("computer busy")))
    # value of information, against a case worked by hand: A costs and gives nothing; B costs 10 and gives 2, 3, 0, 1
    v = {(x["threshold"], x["strategy"]): x for x in value_of_information({"A": [0, 0, 0, 0], "B": [10, 10, 10, 10]},
                                                                           {"A": [0, 0, 0, 0], "B": [2, 3, 0, 1]}, [0, 10])}
    near = lambda a, b: abs(a - b) < 1e-12      # noqa: E731
    t.append(("at 10 per unit, B's net benefit is 10, 20, -10, 0: mean 5, best in 2.5 of 4 draws (one tie), expected loss 2.5",
              near(v[10, "B"]["mean_net_benefit"], 5) and near(v[10, "B"]["probability_best"], 0.625) and near(v[10, "B"]["expected_loss"], 2.5)))
    t.append(("A is best in 1.5 of 4 draws and gives up 7.5 on average; the shares add up to 1",
              near(v[10, "A"]["probability_best"], 0.375) and near(v[10, "A"]["expected_loss"], 7.5)))
    t.append(("B is the one to choose and the value of perfect information is its expected loss, 2.5, with its standard error",
              v[10, "B"]["highest_expected_net_benefit"] == "yes" and v[10, "A"]["highest_expected_net_benefit"] == "no"
              and near(v[10, "A"]["evpi"], 2.5) and near(v[10, "B"]["se_evpi"], 5 / 4 ** 0.5)))      # the gaps are 0, 0, 10, 0: standard deviation 5
    t.append(("at a threshold of 0, A is always best and perfect information is worth nothing",
              near(v[0, "A"]["probability_best"], 1) and near(v[0, "A"]["evpi"], 0) and near(v[0, "B"]["expected_loss"], 10)))
    # the strategy to choose is not always the one most often best: B wins 3 draws of 4 by a little and loses one by a lot
    w = {x["strategy"]: x for x in value_of_information({"A": [0] * 4, "B": [0] * 4}, {"A": [0] * 4, "B": [1, 1, 1, -9]}, [1])}
    t.append(("a strategy most often best (3 of 4 draws) is not the one to choose when its one loss is large",
              near(w["B"]["probability_best"], 0.75) and w["A"]["highest_expected_net_benefit"] == "yes" and near(w["A"]["evpi"], 0.75)))
    try:
        value_of_information({"A": [1, 2], "B": [1]}, {"A": [1, 2], "B": [1]}, [0]); t.append(("strategies with different numbers of draws are refused", False))
    except ValueError:
        t.append(("strategies with different numbers of draws are refused", True))
    # shares drawn together
    import random
    table = [{"name": "p_a", "value": "0.2", "distribution": "dirichlet", "dist_p1": "20", "dist_p2": "split"},
             {"name": "p_b", "value": "0.3", "distribution": "dirichlet", "dist_p1": "30", "dist_p2": "split"},
             {"name": "p_c", "value": "0.5", "distribution": "dirichlet", "dist_p1": "50", "dist_p2": "split"},
             {"name": "u", "value": "0.8", "distribution": "beta", "dist_p1": "8", "dist_p2": "2"}]
    sets = dirichlet_sets(table)
    t.append(("the sets drawn together are read from the table, with their weights", sets == {"split": [("p_a", 20.0, 0.2), ("p_b", 30.0, 0.3), ("p_c", 50.0, 0.5)]}))
    rng = random.Random(7)
    together, apart = [], []
    for _ in range(500):
        g = [rng.gammavariate(a, 1) for _, a, _ in sets["split"]]
        together.append({n: x / sum(g) for (n, _, _), x in zip(sets["split"], g)})
        apart.append({n: rng.betavariate(a, 100 - a) for n, a, _ in sets["split"]})       # each share drawn on its own
    t.append(("shares drawn together add up to 1 in every draw: no problem", joint_draw_problems(together, sets) == []))
    t.append(("shares drawn one by one are caught", len(joint_draw_problems(apart, sets)) == 1 and "not drawn together" in joint_draw_problems(apart, sets)[0]))
    t.append(("a set whose member is missing from the draws is caught", "do not hold p_c" in joint_draw_problems([{"p_a": 0.4, "p_b": 0.6}], sets)[0]))
    # what is fingerprinted: a project that sits under a folder called "work" keeps its files; its own work/ is left out
    w = Path(tempfile.mkdtemp()) / "work" / "project"
    for d in ("engine", "reports/methods", "checks/work"):
        (w / d).mkdir(parents=True)
    (w / "engine/model.py").write_text("x = 1\n"); (w / "reports/methods/methods.md").write_text("m\n"); (w / "checks/work/scratch.csv").write_text("s\n")
    (w / "checks/last-check.json").write_text("{}")
    t.append(("a project under a folder called work has its files hashed; its own work/ folder and the check record are left out",
              sorted(file_hashes(w)) == ["engine/model.py", "reports/methods/methods.md"]))
    before = part_fingerprint(("engine", "inputs", "reference"), w)
    (w / "reports/methods/methods.md").write_text("edited\n")
    same = part_fingerprint(("engine", "inputs", "reference"), w) == before
    (w / "engine/model.py").write_text("x = 2\n")
    t.append(("the fingerprint of the folders a simulation reads ignores an edit to the methods text and moves with the engine",
              same and part_fingerprint(("engine", "inputs", "reference"), w) != before))
    try:
        part_fingerprint(("engine", "inptus"), w); t.append(("a folder that is not tracked is refused", False))
    except ValueError:
        t.append(("a folder that is not tracked is refused", True))
    # the record of results
    rr = Path(tempfile.mkdtemp())
    for d in ("runs/base", "runs/base-v2", "reports/validation/final", "engine"):
        (rr / d).mkdir(parents=True)
    (rr / "reports/validation/fit_limits.csv").write_text("limit,met\na,True\n")
    (rr / "reports/validation/final/fit_limits.csv").write_text("limit,met\na,False\n")
    (rr / "reports/validation-report.md").write_text("0 of 1 limits met\n")
    (rr / "runs/run-log.csv").write_text("run,status,output_folder\nbase,superseded,runs/base\nbase-v2,,runs/base-v2\n")
    before, simulated = file_hashes(rr), part_fingerprint(root=rr)
    t.append(("with no record of results there is nothing to say and nothing more is fingerprinted",
              results_of_record(rr) == [] and record_problems(rr) == ([], []) and RECORD not in before and _stops(lambda: of_record("x", root=rr))))
    head = "quantity,record,report,words,page_block,page_column,page_value,signed_by,signed_on,note\n"
    (rr / RECORD).write_text(head + "limits,reports/validation/final/,reports/validation-report.md,(\\d+) of (\\d+) limits,,,,A. Lead,2026-01-02,\n"
                             "base case,runs/base-v2,,,,,,,,\n", encoding="utf-8")
    rows = results_of_record(rr)
    t.append(("the path of record is read from the record; the older file beside it is not in the record",
              of_record("limits", "fit_limits.csv", rr) == "reports/validation/final/fit_limits.csv"
              and in_record("reports/validation/final/fit_limits.csv", rows) and not in_record("reports/validation/fit_limits.csv", rows)
              and not in_record("reports/validation/final-old/x.csv", rows) and _stops(lambda: of_record("limits", "none.csv", rr))))
    p_, n_ = record_problems(rr)
    t.append(("a sound record has no problem, and a row the lead has not signed is noted", p_ == [] and len(n_) == 1 and "base case" in n_[0]))
    after = file_hashes(rr)
    run, carried, _ = checks_to_run(["checks/full/e.py", "checks/full/d.py"], {"files": before, "checks": {"checks/full/e.py": "x", "checks/full/d.py": "x"}},
                                    after, {"checks/full/e.py": frozenset({"engine"}), "checks/full/d.py": frozenset({"dashboard"})}, root=rr)
    t.append(("a change to the record runs the dashboard's check again and carries the engine's, and leaves the simulations' fingerprint",
              list(run) == ["checks/full/d.py"] and list(carried) == ["checks/full/e.py"]
              and part_fingerprint(root=rr) == simulated and RECORD in after))
    (rr / RECORD).write_text(head + "base case,runs/base,,,,,,A,d,\nbase case,runs,,,,,,A,d,\nx,reports/none,reports/no.md,,,,,A,d,\ny,runs/base-v2,,(\\d+),,,,A,d,\n", encoding="utf-8")
    p_ = " | ".join(record_problems(rr)[0])
    t.append(("a superseded run, a quantity twice, the whole of runs/, a missing place or report and words with no report are each found",
              all(w in p_ for w in ("marked superseded", "written twice", "not a place of one result", "reports/none is not there",
                                    "report reports/no.md", "no report to read"))))
    good = [{"record": "reports/validation/final"}]
    t.append(("an absolute path, \"..\" and a doubled slash are read as the file they are, in the record or not",
              record_place(str(rr / "reports/validation/fit_limits.csv"), rr) == "reports/validation/fit_limits.csv"
              and record_place("reports//validation/final/../fit_limits.csv", rr) == "reports/validation/fit_limits.csv"
              and in_record(str(rr / "reports/validation/final/fit_limits.csv"), good, rr)
              and not in_record("reports/validation/final/../fit_limits.csv", good, rr)
              and not in_record(str(rr / "reports/validation/fit_limits.csv"), good, rr)))
    (rr / RECORD).write_text(head + "".join(f"{q},runs/base-v2,reports/validation-report.md,{w},{b},{c},,A,d,\n" for q, w, b, c in (
        ("none", "0 of 1 limits", "T", "met"), ("three", "(\\d) (\\d) (\\d)", "T", "met"), ("cards", "(\\d) of (\\d)", "Parts", ""))), encoding="utf-8")
    p_ = record_problems(rr)[0]
    t.append(("words with no count in brackets, or with more or fewer counts than the page's place can give, are each a problem",
              len(p_) == 3 and "no count in brackets" in p_[0] and "one or two counts" in p_[1] and "one card for each count" in p_[2]))
    for n, ok in t:
        print(("ok       " if ok else "FAILED   ") + n)
    print(f"{sum(ok for _, ok in t)} of {len(t)} cases pass.")
    return 0 if all(ok for _, ok in t) else 1


if __name__ == "__main__":
    import sys
    sys.exit(_self_test() if sys.argv[1:] == ["--self-test"] else print("python tools/kit_common.py --self-test") or 0)
