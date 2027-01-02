#!/usr/bin/env python3
"""The project's home page: one page to open, with everything a reader of the project may want, read-only.

    python tools/home.py             build reports/home.html (tools/save.py does this at each save)
    python tools/home.py open        build it and open it in the browser
    python tools/home.py --self-test

Why. The forms are pages the lead's own computer serves while the assistant has them open; once the work is done they
are closed, and what was signed is spread over the project's files. This page stays: it is an ordinary file, saved
with each version, that opens with a double click and needs nothing to be running.

What it holds, each part only where the project has it:
  - where the project stands: the model's name, the version, whether it is released, the gates signed and by whom;
  - the results to read: the dashboard, the results workbook, the methods text, the validation report;
  - what was decided: every form the lead signed or finished, entry by entry, with the lead's notes, who signed, when
    and which version of the signature it is. Read-only: to change an answer the lead opens the form again
    (the assistant: python tools/form.py home), which signs a new version and keeps the old;
  - the record: the decisions, the activity log, the saved versions, the runs, the result tables kept with the version,
    the findings and the null tests.

The page links to the project's files beside it, so it works in the project folder and in any copy of a version. It
states no result: results are read in the dashboard and the workbook, which are built from the result tables. It
changes nothing and sends nothing anywhere.

Uses only the Python standard library, tools/kit_common.py and tools/form.py.
"""
import csv
import datetime
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = "reports/home.html"
GATES = {1: "Question", 2: "Structure", 3: "Evidence", 4: "Validation", 5: "Release"}
RESULTS = (("reports/dashboard.html", "The dashboard", "the results, view by view, with what each depends on"),
           ("reports/results.xlsx", "The results workbook", "every result table and every input, for a spreadsheet"),
           ("reports/methods/methods.md", "The methods text", "how the model works and where its values come from"),
           ("reports/methods/methods.docx", "The methods text, as a document", ""),
           ("reports/validation-report.md", "The validation report", "what was checked and what it showed; the page Gate 4 signs"),
           ("reports/release.md", "The release", "what a version is released for, and what was left out; the page Gate 5 signs"),
           ("reports/ai-use-report.html", "The report on how AI was used", "what the AI did, what people did, which model did each step, and who checked"),
           ("reports/ai-use-report.md", "The report on how AI was used, as text", "the same report, as built from the records"))
RECORD = (("decision-problem.md", "The question", "the page Gate 1 signs"),
          ("reports/structure.md", "The structure", "the page Gate 2 signs; the pictures are beside it"),
          ("reports/parameters.md", "The evidence", "the page Gate 3 signs; the values are in inputs/parameters.csv"),
          ("inputs/parameters.csv", "Every input", "value, source and status of each"),
          ("decisions.md", "The decisions", "each decision, who took it and why"),
          ("sign-off.md", "The signatures", "one row for each gate and version"),
          ("log/activity-log.md", "The activity log", "what the lead asked and what was done, in order"),
          ("versions.csv", "The saved versions", "each with its note and the checks it passed"),
          ("runs/run-log.csv", "The runs", "every analysis, with its size, time and version"),
          ("runs/kept.csv", "The result tables kept with this version", "and those left out, with the reason"),
          ("reports/findings-register.csv", "The findings", "each finding about a legacy model, its status and the decision"),
          ("reports/null-tests.csv", "The null tests", "each test considered, the decision and the result"),
          ("reports/time-report.md", "The time report", "how long the analyses take"),
          ("log/transcripts", "The conversations", "the record of each session, as the assistant software kept it"))
OPENS_AS_TEXT = (".md", ".csv", ".json")


def esc(x):
    return html.escape(str(x if x is not None else ""), quote=True)


def read_csv(path):
    try:
        with path.open(newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


def gates(root):
    """The rows of sign-off.md that are signed: (gate, what, version, by, date)."""
    out = []
    try:
        text = (root / "sign-off.md").read_text(encoding="utf-8")
    except OSError:
        return out
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 6 and re.match(r"^[1-5]\b", cells[0]) and cells[4]:
            out.append((cells[0], cells[1], cells[2], cells[4], cells[5]))
    return out


def forms(root):
    """Every form the lead signed or finished: (title, gate, state in words, [(label, answer, note)])."""
    sys.path.insert(0, str(root / "tools"))
    try:
        import form
    except Exception:                                  # noqa: BLE001  no form tool in this folder: the page goes without the forms
        return []
    out = []
    for path in sorted((root / "reports" / "forms").glob("*.json")):
        if path.name.endswith(".answers.json") or path.name.startswith("."):
            continue
        try:
            spec = form.load_spec(path)
            rec = json.loads((path.parent / f"{spec['id']}.answers.json").read_text(encoding="utf-8"))
        except Exception:                              # noqa: BLE001  a form that cannot be read is left out, not guessed at
            continue
        signed = rec.get("signed") or {}
        if not (signed or rec.get("done")):
            continue
        ans = signed.get("answers") or rec.get("answers") or {}
        rows = []
        for i in spec["items"]:
            a = ans.get(i["key"]) or {}
            if not form.shown(i, ans):
                continue
            asks = form.needs_comment(a.get("value"))
            answer = form.row_text(a) if asks else re.sub(r"^Other:\s*", "", form.entry_text(a))
            note = "" if asks else (a.get("comment") or "").strip()
            rows.append((i.get("label") or i.get("row") or i["key"], answer, note, a.get("fixed", "")))
        if signed:
            state = f"Signed by {signed.get('by', '')} on {str(signed.get('at', ''))[:10]}, version {signed.get('version', '')} of the signature"
            if rec.get("needs_review"):
                state += ". Marked for review: " + "; ".join(r.get("because", "") for r in rec["needs_review"]) + " changed afterwards"
        else:
            state = f"Finished by the lead on {str(rec['done'])[:10]} (not a gate: nothing to sign)"
        gate = spec.get("gate") or spec.get("part_of") or 0
        out.append((spec.get("title", spec["id"]), gate, state, rows, bool(signed)))
    return sorted(out, key=lambda x: (x[1] or 9, x[0]))


def build(root=ROOT, version=""):
    root = Path(root)
    sys.path.insert(0, str(root / "tools"))
    import kit_common as k
    name = k.model_name(root)
    practice, released = k.practice_project(root), k.released(root)
    versions = read_csv(root / "versions.csv")
    version = version or (versions[-1]["version"] if versions else "")
    tokens = (root / "design" / "tokens.css").read_text(encoding="utf-8") if (root / "design" / "tokens.css").exists() else ""

    def link(rel, label, what):
        p = root / rel
        if not p.exists() or (p.is_dir() and not any(p.iterdir())):
            return ""
        href = "../" + rel if not rel.startswith("reports/") else rel[len("reports/"):]
        kind = " <span class='k'>opens as plain text</span>" if p.suffix.lower() in OPENS_AS_TEXT else " <span class='k'>a folder</span>" if p.is_dir() else ""
        return f"<li><a href='{esc(href)}'>{esc(label)}</a>{kind}" + (f"<div class='d'>{esc(what)}</div>" if what else "") + "</li>"

    out = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
           f"<title>{esc(name)}: project home</title><style>{tokens}",
           "*{box-sizing:border-box}body{margin:0;background:var(--bg,#f4f6fa);color:var(--text,#1b2a41);font:15px/1.5 var(--font,system-ui,sans-serif)}"
           "header{background:var(--navy,#002856);color:#fff;padding:18px 24px}header .k{opacity:.75;font-size:13px;letter-spacing:.04em;text-transform:uppercase}"
           "header h1{margin:2px 0 0;font-size:22px}main{max-width:900px;margin:0 auto;padding:20px 16px 60px}"
           "section{background:var(--white,#fff);border:1px solid var(--border-soft,#dfe5ee);border-radius:var(--radius,8px);padding:16px 18px;margin:14px 0}"
           "h2{margin:0 0 8px;font-size:17px;color:var(--title,#002856)}ul{list-style:none;padding:0;margin:0}li{padding:7px 0;border-bottom:1px solid var(--border-soft,#dfe5ee)}"
           "li:last-child{border-bottom:0}a{color:var(--blue,#1f6dc9);font-weight:600}.d,.k{color:var(--text-muted,#5d6b82);font-size:13px}.k{margin-left:6px}"
           "table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;vertical-align:top;padding:6px 8px;border-bottom:1px solid var(--border-soft,#dfe5ee)}"
           "th{color:var(--text-muted,#5d6b82);font-weight:600}.warn{background:var(--warn-bg,#ffe7a0);color:var(--warn-text,#5b4300);border-radius:6px;padding:10px 12px;margin:14px 0;font-weight:600}"
           "details{border-top:1px solid var(--border-soft,#dfe5ee);padding:8px 0}details:first-of-type{border-top:0}summary{cursor:pointer;font-weight:600}"
           "summary .d{font-weight:400;margin-left:6px}.note{color:var(--text-muted,#5d6b82);font-size:13px;margin-top:2px}"
           ":focus-visible{outline:3px solid var(--blue,#1f6dc9);outline-offset:2px}footer{color:var(--text-muted,#5d6b82);font-size:12px;text-align:center;margin-top:24px}"
           "</style></head><body>",
           f"<header><div class='k'>Project home</div><h1>{esc(name)}</h1></header><main>"]
    if practice:
        out.append("<div class='warn'>Practice model, not for use: built for teaching, as a test or as a first sketch; no search of the literature was made.</div>")
    signed = gates(root)
    stand = [f"Version <b>{esc(version)}</b>" if version else "No version saved yet",
             "<b>Released</b> (Gate 5 is signed as a release)" if released else "<b>A draft</b>: not released"]
    out.append("<section><h2>Where it stands</h2><p>" + ". ".join(stand) + ".</p>")
    if signed:
        out.append("<table><tr><th>Gate</th><th>What was approved</th><th>Signature</th><th>By</th><th>Date</th></tr>"
                   + "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in row) + "</tr>" for row in signed) + "</table>")
    else:
        out.append("<p class='d'>No gate is signed yet.</p>")
    out.append("</section>")
    res = "".join(link(*r) for r in RESULTS)
    out.append("<section><h2>The results to read</h2>" + (f"<ul>{res}</ul>" if res else "<p class='d'>Nothing is built yet.</p>")
               + "<p class='d'>This page states no result. Results are read in the dashboard and the workbook, which are built from the result tables.</p></section>")
    fs = forms(root)
    if fs:
        out.append("<section><h2>What was decided in the forms</h2><p class='d'>As signed or finished by the lead. This is a record: to change an answer, "
                   "the form is opened again and signed as a new version, and the old one is kept.</p>")
        for title, gate, state, rows, _ in fs:
            head = (f"Gate {gate}: " if gate else "") + title
            body = "".join(f"<tr><td>{esc(label)}" + (f"<div class='note'>{esc(fixed)}</div>" if fixed else "") + "</td><td>" + (esc(answer) or "<span class='d'>no answer</span>")
                           + (f"<div class='note'>Note to the assistant: {esc(note)}</div>" if note else "") + "</td></tr>" for label, answer, note, fixed in rows)
            out.append(f"<details><summary>{esc(head)}<span class='d'>{esc(state)}</span></summary><table><tr><th>Entry</th><th>Answer</th></tr>{body}</table></details>")
        out.append("</section>")
    pics = sorted((root / "reports").glob("structure-*.svg"))
    if pics:                                           # the drawings themselves: a lead looking for "the diagram" finds it here, not only the page Gate 2 signs
        out.append("<section><h2>The structure, as drawn</h2><p class='d'>The states of the model and the moves between them, one picture for each strategy, "
                   "drawn from the table of states and moves (inputs/structure.csv). Each opens in the browser.</p><ul>"
                   + "".join(f"<li><a href='{esc(p.name)}'>{esc(p.stem[len('structure-'):].replace('-', ' ').capitalize())}</a></li>" for p in pics) + "</ul></section>")
    rec = "".join(link(*r) for r in RECORD)
    if rec:
        out.append(f"<section><h2>The record</h2><ul>{rec}</ul></section>")
    if versions:
        out.append("<section><h2>The saved versions</h2><table><tr><th>Version</th><th>Saved</th><th>What it holds</th><th>Checks</th></tr>"
                   + "".join(f"<tr><td>{esc(v.get('version'))}</td><td>{esc(str(v.get('saved', '')).replace('T', ' '))}</td><td>{esc(v.get('note'))}</td><td>{esc(v.get('checks'))}</td></tr>"
                             for v in reversed(versions[-25:])) + "</table>"
                   + (f"<p class='d'>The last 25 of {len(versions)}; all are in versions.csv.</p>" if len(versions) > 25 else "") + "</section>")
    out.append(f"<footer>Built on {datetime.date.today().isoformat()} from the project's files by tools/home.py. This page changes nothing and sends nothing anywhere."
               "</footer></main></body></html>")
    page = "\n".join(out) + "\n"
    target = root / OUT
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page, encoding="utf-8")
    return target


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="sheena-home-test-"))
    cases = []

    def ok(what, passed):
        cases.append(bool(passed))
        print(("ok       " if passed else "PROBLEM  ") + what)
    try:
        kit = Path(__file__).resolve().parent.parent
        (tmp / "tools").mkdir()
        for f in ("kit_common.py", "form.py", "home.py"):
            shutil.copy(kit / "tools" / f, tmp / "tools" / f)
        if (kit / "design" / "tokens.css").exists():
            (tmp / "design").mkdir()
            shutil.copy(kit / "design" / "tokens.css", tmp / "design" / "tokens.css")
        for d in ("reports/forms", "reports/methods", "runs", "log", "inputs"):
            (tmp / d).mkdir(parents=True)
        (tmp / "decision-problem.md").write_text("| Item | Decision |\n|---|---|\n| Name of the model in text that readers see | Drug <Z> & care |\n| Kind of project | A practice project |\n")
        (tmp / "sign-off.md").write_text("# Sign-off\n\n| Gate | What was approved | Version | Placeholders remaining | Approved by | Date |\n|---|---|---|---|---|---|\n"
                                         "| 1 Question | The question | 2 | 0 | A. Lead | 2026-12-15 |\n| 2 Structure | | | | | |\n")
        (tmp / "versions.csv").write_text("version,saved,note,checks\nv1,2026-12-14T10:00,First <b>version</b>,3 of 3 passed\nv2,2026-12-15T11:00,Second,3 of 3 passed\n")
        (tmp / "reports/dashboard.html").write_text("<html></html>")
        (tmp / "reports/structure-current-practice.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>")
        (tmp / "decisions.md").write_text("# Decisions\n")
        (tmp / "log/transcripts").mkdir()
        spec = {"id": "gate1-question", "title": "The question", "gate": 1, "gate_name": "Question", "target": "decision-problem.md", "items": [
            {"key": "pop", "row": "Population", "label": "Who enters?", "type": "text", "recommended": "Adults"},
            {"key": "out", "row": "Outcomes", "label": "Outcomes", "type": "choice", "options": ["QALYs", "Clinical events (say which in the comment)"], "recommended": "QALYs"},
            {"key": "extra", "row": "Extra", "label": "Hidden entry", "type": "text", "recommended": "x", "show_if": {"key": "out", "value": ["QALYs"]}}]}
        (tmp / "reports/forms/gate1-question.json").write_text(json.dumps(spec))
        (tmp / "reports/forms/gate1-question.answers.json").write_text(json.dumps({"form": "gate1-question", "answers": {"pop": {"value": "A later draft, not signed"}}, "signed": {
            "by": "A. Lead", "at": "2026-12-15T09:30:00", "version": 2, "answers": {
                "pop": {"value": "Adults <65>", "comment": "check the age limit"},
                "out": {"value": "Clinical events (say which in the comment)", "comment": "major bleeds"}, "extra": {"value": "x"}}}}))
        (tmp / "reports/forms/draft.json").write_text(json.dumps({"id": "draft", "title": "Only a draft", "items": [{"key": "a", "label": "A", "type": "text"}]}))
        (tmp / "reports/forms/draft.answers.json").write_text(json.dumps({"form": "draft", "answers": {"a": {"value": "secret draft"}}}))
        r = subprocess.run([sys.executable, str(tmp / "tools" / "home.py")], cwd=tmp, capture_output=True, text=True)
        page = (tmp / OUT).read_text(encoding="utf-8") if (tmp / OUT).exists() else ""
        ok("the page is built, with the model's name, the version and that it is a draft",
           r.returncode == 0 and "Drug &lt;Z&gt; &amp; care" in page and "Version <b>v2</b>" in page and "A draft" in page)
        ok("a practice project says so at the top", "Practice model, not for use" in page)
        ok("the pictures of the structure are linked by the name of their strategy", "The structure, as drawn" in page and "href='structure-current-practice.svg'>Current practice</a>" in page)
        ok("the gates signed are listed with who signed and when, and an unsigned gate is not", "<td>A. Lead</td><td>2026-12-15</td>" in page and "2 Structure" not in page)
        hrefs = re.findall(r"href='([^']+)'", page)
        ok("every link points to a file or folder that is there, from where the page is", hrefs and all((tmp / "reports" / h).resolve().exists() for h in hrefs))
        ok("what the project does not have is not linked", "dashboard.html" in hrefs and not any("results.xlsx" in h or "methods" in h for h in hrefs)
           and "../decisions.md" in hrefs and "../log/transcripts" not in hrefs)
        ok("a signed form is shown entry by entry as it was signed, not as a later draft stands",
           "Gate 1: The question" in page and "Adults &lt;65&gt;" in page and "A later draft, not signed" not in page and "version 2 of the signature" in page)
        ok("a note the answer asked for is part of the answer; any other comment is shown as a note to the assistant",
           "Clinical events: major bleeds" in page and "in the comment" not in page and "Note to the assistant: check the age limit" in page)
        ok("an entry hidden by another answer, and a form that is only a draft, are left out", "Hidden entry" not in page and "secret draft" not in page and "Only a draft" not in page)
        ok("words from the project's files cannot put markup into the page", "<b>version</b>" not in page and "First &lt;b&gt;version&lt;/b&gt;" in page)
        ok("the page runs no script and loads nothing from elsewhere", "<script" not in page and "http://" not in page and "https://" not in page)
        empty = Path(tempfile.mkdtemp(prefix="sheena-home-empty-"))
        (empty / "tools").mkdir()
        for f in ("kit_common.py", "home.py"):
            shutil.copy(kit / "tools" / f, empty / "tools" / f)
        r = subprocess.run([sys.executable, str(empty / "tools" / "home.py")], cwd=empty, capture_output=True, text=True)
        page = (empty / OUT).read_text(encoding="utf-8") if (empty / OUT).exists() else ""
        ok("a project with nothing yet still gets a page, which says so", r.returncode == 0 and "No version saved yet" in page and "No gate is signed yet" in page and "Nothing is built yet" in page)
        shutil.rmtree(empty, ignore_errors=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"{sum(cases)} of {len(cases)} cases pass.")
    return 0 if all(cases) else 1


def main():
    args = sys.argv[1:]
    if "--self-test" in args:
        return self_test()
    version = args[args.index("--version") + 1] if "--version" in args and args.index("--version") + 1 < len(args) else ""
    target = build(ROOT, version)
    if "--quiet" not in args:
        print(f"Wrote {OUT}: the project's home page. Open it with a double click, or: python tools/home.py open")
    if "open" in args:
        webbrowser.open(target.as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
