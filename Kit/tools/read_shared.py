#!/usr/bin/env python3
"""Take out what the assistant needs to read from the files a lead shares: diagrams, models, slides, notes, photos.

    python tools/read_shared.py [FILE_OR_FOLDER ...] [--out reports/from-lead]
    python tools/read_shared.py --self-test

With no file named it reads inputs/from-lead/, where the forms put the files a lead drops on them. For each file it
writes a folder under reports/from-lead/ and one line in reports/from-lead/index.md: what kind of file it is, what was
taken out, and what the assistant must do next. The lead's files are never changed.

  pictures (.png .jpg .gif .webp .heic .tif)   a copy the assistant can look at (HEIC and TIFF made into PNG where
                                                the computer can do it); a photo of a drawing on paper is a picture
  PDF                                           nothing taken out: the assistant reads the PDF itself
  PowerPoint (.pptx), Word (.docx), Visio (.vsdx)
                                                the text of each slide or page, in order; the pictures inside;
                                                for each slide, how many boxes and connecting lines it has, so a
                                                drawn diagram can be found and read box by box
  Excel (.xlsx)                                 each sheet's name, its text and numbers (first 400 cells) and how many
                                                formulas it holds
  TreeAge (.trex .trx .tre) and other XML       the names and labels in it and the kinds of element it holds (a tree's
                                                nodes, variables, tables): read as text, no TreeAge needed
  code and text (.R .py .sas .do .m .txt .md .csv .json, shell and cluster job scripts .sh .bsub .slurm ...)
                                                a copy as text, and the lines that name states, moves, probabilities,
                                                rates, costs, utilities, the cycle, the horizon or discounting
  a table of data (.csv .tsv) of more than 200 lines or 200,000 bytes
                                                described, never copied: its size, its number of lines and its first
                                                line. Such a table can hold one row for every simulated patient, or a
                                                person's record, and reports/ is saved and may be shared
A folder is read with everything under it; each file is listed with its place in the folder, so two files of the same
name stay apart.
  older Word and rich text (.doc .rtf)          text, where the computer can convert it
  anything else                                 listed as not read: the assistant asks for a picture or a PDF of it

What is taken out is a reading aid. The assistant still looks at every picture and reads every file it can open,
and says what it could not read. Uses only the Python standard library.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PICTURES = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
CONVERT = {".heic", ".heif", ".tif", ".tiff", ".bmp"}
CODE = {".sh", ".bash", ".zsh", ".bsub", ".lsf", ".slurm", ".sbatch", ".pbs", ".bat", ".ps1", ".r", ".rmd", ".qmd", ".py", ".ipynb", ".sas", ".do", ".m", ".jl", ".txt", ".md", ".csv", ".tsv", ".json",
        ".yaml", ".yml", ".sql", ".stan", ".bug", ".jags"}
XMLISH = {".trex", ".trx", ".tre", ".xml"}
WORDS = re.compile(r"state|transit|matrix|markov|cycle|horizon|discount|prob|rate|hazard|surviv|utilit|qaly|daly|cost|"
                   r"tunnel|absorb|death|mortal|relapse|progress|remission|response|strateg|compar|incremental|icer|"
                   r"\b[pr]_|\bt[pr]_", re.I)
TAGS = {"label", "name", "title", "description", "text", "variable", "comment", "notes", "definition", "value"}


def local(tag):
    return tag.rsplit("}", 1)[-1]


def xml_text(data, keep=None):
    """The text in an XML file, in order; with `keep`, only text inside elements whose name is in it."""
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return [], Counter()
    out, tags = [], Counter()
    for el in root.iter():
        tags[local(el.tag)] += 1
        if el.text and el.text.strip() and (keep is None or local(el.tag).lower() in keep):
            out.append(el.text.strip())
        for k, v in el.attrib.items():
            if keep is not None and local(k).lower() in keep and v.strip():
                out.append(v.strip())
    return out, tags


def num(name):
    m = re.search(r"(\d+)", Path(name).stem)
    return int(m.group(1)) if m else 0


def media(z, dest):
    n = 0
    for m in z.namelist():
        if "/media/" in m and Path(m).suffix.lower() in PICTURES | {".emf", ".wmf", ".svg"}:
            (dest / "images").mkdir(parents=True, exist_ok=True)
            (dest / "images" / Path(m).name).write_bytes(z.read(m))
            n += 1
    return n


def office(path, dest):
    """pptx, docx, vsdx, xlsx: text by slide, page or sheet; the pictures inside; boxes and lines per slide."""
    z = zipfile.ZipFile(path)
    names = z.namelist()
    ext = path.suffix.lower()
    lines, done = [], []
    if ext == ".pptx":
        slides = sorted((m for m in names if re.match(r"ppt/slides/slide\d+\.xml$", m)), key=num)
        diagrams = []
        for m in slides:
            data = z.read(m)
            text, tags = xml_text(data, {"t"})
            boxes, links = tags["sp"], tags["cxnSp"]
            lines += [f"## Slide {num(m)}" + (f"  ({boxes} boxes, {links} connecting lines)" if boxes or links else ""), ""] + text + [""]
            if links >= 2 or (boxes >= 4 and tags["graphicFrame"]):
                diagrams.append(num(m))
            note = f"ppt/notesSlides/notesSlide{num(m)}.xml"
            if note in names:
                nt, _ = xml_text(z.read(note), {"t"})
                if nt:
                    lines += ["Speaker notes:", ""] + nt + [""]
        done.append(f"{len(slides)} slides")
        if diagrams:
            done.append("slides that look like diagrams: " + ", ".join(map(str, diagrams)))
            # a diagram drawn with PowerPoint's own shapes is not a picture inside the file: only its words come out
            done.append("NOT SEEN as drawn: a diagram made of shapes and lines gives its words only, not which box is joined to which. "
                        "Ask the lead for " + ("that slide" if len(diagrams) == 1 else "those slides") + " as a PDF or a picture before describing the structure from it")
    elif ext == ".docx":
        text, _ = xml_text(z.read("word/document.xml"), {"t"}) if "word/document.xml" in names else ([], None)
        lines += text
        done.append(f"{len(text)} pieces of text")
    elif ext == ".vsdx":
        pages = sorted((m for m in names if re.match(r"visio/pages/page\d+\.xml$", m)), key=num)
        for m in pages:
            text, tags = xml_text(z.read(m), {"text"})
            lines += [f"## Page {num(m)}  ({tags['Shape']} shapes, {tags['Connect']} connections)", ""] + text + [""]
        done.append(f"{len(pages)} pages")
    elif ext == ".xlsx":
        shared = xml_text(z.read("xl/sharedStrings.xml"), {"t"})[0] if "xl/sharedStrings.xml" in names else []
        try:
            wb = ET.fromstring(z.read("xl/workbook.xml"))
            sheet_names = [s.get("name") for s in wb.iter() if local(s.tag) == "sheet"]
        except (KeyError, ET.ParseError):
            sheet_names = []
        sheets = sorted((m for m in names if re.match(r"xl/worksheets/sheet\d+\.xml$", m)), key=num)
        formulas = 0
        for k, m in enumerate(sheets):
            root = ET.fromstring(z.read(m))
            cells = []
            for c in root.iter():
                if local(c.tag) != "c":
                    continue
                v = next((x.text for x in c if local(x.tag) == "v"), None)
                f = next((x.text for x in c if local(x.tag) == "f"), None)
                formulas += f is not None
                if v is None:
                    continue
                if c.get("t") == "s" and v.isdigit() and int(v) < len(shared):
                    v = shared[int(v)]
                cells.append(f"{c.get('r')}: {v}" + (f"   (= {f})" if f else ""))
            title = sheet_names[k] if k < len(sheet_names) else Path(m).stem
            lines += [f"## Sheet {title}  ({len(cells)} cells with values)", ""] + cells[:400] + (["…"] if len(cells) > 400 else []) + [""]
        done.append(f"{len(sheets)} sheets ({', '.join(sheet_names)}), {formulas} formulas")
    n = media(z, dest)
    if n:
        done.append(f"{n} pictures inside, in images/")
    return lines, done


def xmlish(path, dest):
    """TreeAge and other XML, plain or zipped: the names and labels, and what kinds of element it holds."""
    data = path.read_bytes()
    parts = []
    if zipfile.is_zipfile(path):
        z = zipfile.ZipFile(path)
        parts = [(m, z.read(m)) for m in z.namelist() if m.lower().endswith((".xml", ".trx", ".tre")) or not Path(m).suffix]
        media(z, dest)
    else:
        parts = [(path.name, data)]
    lines, done, tags_all = [], [], Counter()
    for name, d in parts:
        text, tags = xml_text(d, TAGS)
        tags_all += tags
        seen, uniq = set(), []
        for t in text:
            if t not in seen:
                seen.add(t)
                uniq.append(t)
        if uniq:
            lines += [f"## {name}", ""] + uniq[:600] + (["…"] if len(uniq) > 600 else []) + [""]
    if not tags_all:
        return [], ["could not be read as XML"]
    kinds = ", ".join(f"{t} {n}" for t, n in tags_all.most_common(15))
    lines = ["## Kinds of element (most common first)", "", kinds, ""] + lines
    done.append(f"{sum(tags_all.values())} elements; names and labels taken out")
    return lines, done


DATA = {".csv", ".tsv", ".tab", ".dat"}
DATA_ROWS, DATA_BYTES = 200, 200_000                   # a table longer or larger than this is described, not copied


def table(path, dest):
    """A table of data (.csv, .tsv): its size, its columns and its number of rows. Nothing of its content is copied: a
    table of results can hold one row for every simulated patient, or a real person's record, and reports/ is saved and
    may be shared (AGENTS.md, "No patient-level data"; "Read files whole"). The assistant reads the file where it is."""
    size = path.stat().st_size
    n, head = 0, ""
    with path.open(encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f, 1):
            if n == 1:
                head = line.strip()[:400]
    lines = ["## A table of data: described, not copied", "",
             f"{n:,} lines, {size:,} bytes. First line (usually the column names):", "", "```", head, "```", "",
             "Nothing else of it is copied here. Read it where it is; if it holds one row for each person or each simulated "
             "patient, check its number of rows against the number it should have (`kit_common.expect_rows`)."]
    return lines, [f"a table of {n:,} lines ({size:,} bytes): described, not copied"]


def code(path, dest):
    if path.suffix.lower() in DATA and path.stat().st_size > DATA_BYTES:
        return table(path, dest)
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() in DATA and text.count("\n") > DATA_ROWS:
        return table(path, dest)
    if path.suffix.lower() == ".ipynb":
        try:
            import json
            nb = json.loads(text)
            text = "\n\n".join("".join(c.get("source", [])) for c in nb.get("cells", []))
        except ValueError:
            pass
    rows = text.splitlines()
    hits = [f"{n:>5}  {r.strip()[:160]}" for n, r in enumerate(rows, 1) if WORDS.search(r)]
    lines = [f"## Lines worth reading first ({len(hits)} of {len(rows)})", "", "```"] + hits[:300] + ["```", ""]
    (dest / ("text" + path.suffix.lower())).write_text(text, encoding="utf-8")
    return lines, [f"{len(rows)} lines, copied as text; {len(hits)} name states, moves, risks, costs or the cycle"]


def picture(path, dest):
    ext = path.suffix.lower()
    if ext in PICTURES:
        shutil.copy2(path, dest / f"view{ext}")
        return [], ["a picture: look at it"]
    if shutil.which("sips"):
        r = subprocess.run(["sips", "-s", "format", "png", str(path), "--out", str(dest / "view.png")], capture_output=True)
        if r.returncode == 0 and (dest / "view.png").exists():
            return [], ["a picture, made into view.png: look at it"]
    return [], [f"a picture this computer cannot convert ({ext}): ask for it as PNG or JPEG"]


def oldtext(path, dest):
    if shutil.which("textutil"):
        r = subprocess.run(["textutil", "-convert", "txt", "-stdout", str(path)], capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout.splitlines(), ["text taken out"]
    return [], ["not read on this computer: ask for it as PDF or .docx"]


def read_one(path, out, shown=None, taken=None):
    """`shown` is the file's name as the index lists it (with its folder, when a folder was read); `taken` holds the
    names of the folders already written, so two files with the same name in different folders do not share one."""
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", (shown or path.name).replace("/", "__")).strip("-")
    name, n = stem, 2
    while taken is not None and name in taken:
        name, n = f"{stem}-{n}", n + 1
    if taken is not None:
        taken.add(name)
    dest = out / name
    dest.mkdir(parents=True, exist_ok=True)
    ext = path.suffix.lower()
    try:
        if ext in PICTURES | CONVERT:
            kind, (lines, done) = "picture", picture(path, dest)
        elif ext == ".pdf":
            kind, lines, done = "PDF", [], ["read the PDF itself"]
        elif ext in (".pptx", ".docx", ".vsdx", ".xlsx", ".xlsm"):
            kind = {".pptx": "PowerPoint", ".docx": "Word", ".vsdx": "Visio"}.get(ext, "Excel")
            lines, done = office_as(path, dest, ".xlsx") if ext == ".xlsm" else office(path, dest)
        elif ext in XMLISH:
            kind = "TreeAge" if ext in (".trex", ".trx", ".tre") else "XML"
            lines, done = xmlish(path, dest)
        elif ext in CODE:
            kind, (lines, done) = "code or text", code(path, dest)
        elif ext in (".doc", ".rtf", ".odt", ".pages"):
            kind, (lines, done) = "document", oldtext(path, dest)
        elif ext in (".ppt", ".xls", ".vsd", ".key"):
            kind, lines, done = "older format", [], [f"not read ({ext}): ask for it saved as {'.pptx' if ext in ('.ppt', '.key') else '.xlsx' if ext == '.xls' else '.vsdx'} or PDF"]
        else:
            kind, lines, done = "unknown", [], [f"not read ({ext or 'no extension'}): ask what made it, and for a picture or PDF of it"]
    except (zipfile.BadZipFile, KeyError, ET.ParseError, OSError, UnicodeError) as err:
        kind, lines, done = "unreadable", [], [f"could not be read ({type(err).__name__}): ask for another copy or a PDF"]
    if lines:
        (dest / "text.md").write_text(f"# {path.name}\n\nTaken out by tools/read_shared.py: a reading aid, not the file.\n\n"
                                      + "\n".join(lines) + "\n", encoding="utf-8")
    return {"file": shown or path.name, "kind": kind, "found": "; ".join(done), "folder": dest.name,
            "read": "text.md" if lines else ("view" + next((p.suffix for p in dest.glob("view.*")), "") if any(dest.glob("view.*")) else "")}


def office_as(path, dest, ext):
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / (path.stem + ext)
        shutil.copy2(path, p)
        return office(p, dest)


def gather(args):
    """(file, the name to show it by): for a folder, each file with its place inside the folder. The lists that
    tools/legacy_files.py writes beside its copies (manifest.csv) are the kit's own and are left out."""
    files = []
    for a in args or [str(ROOT / "inputs" / "from-lead")]:
        p = Path(a)
        if p.is_dir():
            for f in sorted(f for f in p.rglob("*") if f.is_file() and not f.name.startswith(".")):
                if f.name == "manifest.csv" and f.read_text(encoding="utf-8", errors="replace").startswith(("path,bytes,sha256", "file,bytes,sha256")):
                    continue
                files.append((f, f.relative_to(p).as_posix()))
        elif p.is_file():
            files.append((p, p.name))
        else:
            print(f"Not found: {p}")
    return files


def run(args, out):
    files = gather(args)
    if not files:
        print("No files to read. The lead's files go in inputs/from-lead/ (a form's drop box puts them there).")
        return 0
    out.mkdir(parents=True, exist_ok=True)
    taken = set()
    rows = [read_one(f, out, shown, taken) for f, shown in files]
    md = ["# Files the lead shared", "", "Written by `tools/read_shared.py`. The lead's files are not changed; what is here is a reading aid.",
          "Look at every picture and read every PDF yourself; say in the review what could not be read.", "",
          "| File | Kind | What was found | Read next |", "|---|---|---|---|"]
    md += [f"| {r['file']} | {r['kind']} | {r['found']} | {r['folder'] + '/' + r['read'] if r['read'] else '—'} |" for r in rows]
    (out / "index.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    for r in rows:
        print(f"{r['file']}: {r['kind']}; {r['found']}")
    print(f"Written: {out / 'index.md'}")
    return 0


def self_test():
    fails = []

    def ok(cond, what):
        print(("ok    " if cond else "FAIL  ") + what)
        if not cond:
            fails.append(what)

    png = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
           b"\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82")
    A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
    with tempfile.TemporaryDirectory() as t:
        src, out = Path(t) / "in", Path(t) / "out"
        src.mkdir()
        box = lambda s: f"<p:sp><p:txBody><a:p><a:r><a:t>{s}</a:t></a:r></a:p></p:txBody></p:sp>"
        with zipfile.ZipFile(src / "model.pptx", "w") as z:
            z.writestr("ppt/slides/slide1.xml", f"<p:sld {A}><p:cSld><p:spTree>{box('Background')}</p:spTree></p:cSld></p:sld>")
            z.writestr("ppt/slides/slide2.xml", f"<p:sld {A}><p:cSld><p:spTree>{box('Well')}{box('Sick')}{box('Dead')}"
                                                 "<p:cxnSp/><p:cxnSp/></p:spTree></p:cSld></p:sld>")
            z.writestr("ppt/notesSlides/notesSlide2.xml", f"<p:notes {A}><a:t>Annual cycles</a:t></p:notes>")
            z.writestr("ppt/media/image1.png", png)
        W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
        with zipfile.ZipFile(src / "notes.docx", "w") as z:
            z.writestr("word/document.xml", f"<w:document {W}><w:body><w:p><w:r><w:t>Relapse goes to salvage</w:t></w:r></w:p></w:body></w:document>")
        S = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
        with zipfile.ZipFile(src / "inputs.xlsx", "w") as z:
            z.writestr("xl/workbook.xml", f'<workbook {S}><sheets><sheet name="Costs"/></sheets></workbook>')
            z.writestr("xl/sharedStrings.xml", f"<sst {S}><si><t>CAR-T price</t></si></sst>")
            z.writestr("xl/worksheets/sheet1.xml", f'<worksheet {S}><sheetData><row><c r="A1" t="s"><v>0</v></c>'
                                                   '<c r="B1"><f>C1*2</f><v>50000</v></c></row></sheetData></worksheet>')
        (src / "tree.trex").write_text('<Tree><Node type="Markov"><Label>Remission</Label></Node><Node type="Terminal">'
                                       '<Label>Dead</Label></Node><Variable name="pRelapse"/></Tree>')
        (src / "model.R").write_text("library(heemod)\nn_states <- 4\nx <- 1\np_relapse <- 0.2  # annual\n")
        (src / "sketch.png").write_bytes(png)
        (src / "paper.pdf").write_bytes(b"%PDF-1.4\n")
        (src / "mystery.xyz").write_bytes(b"\x00\x01")
        (src / "broken.pptx").write_bytes(b"not a zip")
        run([str(src)], out)
        idx = (out / "index.md").read_text()
        ok(idx.count("\n| ") == 10, "every file has a line in the index")
        pp = (out / "model.pptx" / "text.md").read_text()
        ok("## Slide 2  (3 boxes, 2 connecting lines)" in pp and "Sick" in pp and "Annual cycles" in pp,
           "slides: text in order, boxes and lines counted, speaker notes")
        ok("slides that look like diagrams: 2" in idx and (out / "model.pptx" / "images" / "image1.png").exists(),
           "the slide with a diagram is named and the pictures inside are taken out")
        ok("NOT SEEN as drawn" in idx and "as a PDF or a picture" in idx, "a diagram drawn with shapes is said to be read as its words only, with what to ask the lead for")
        ok("Relapse goes to salvage" in (out / "notes.docx" / "text.md").read_text(), "Word text is taken out")
        xl = (out / "inputs.xlsx" / "text.md").read_text()
        ok("A1: CAR-T price" in xl and "B1: 50000   (= C1*2)" in xl and "Costs" in idx and "1 formulas" in idx,
           "Excel: sheet names, text, numbers and formulas")
        tr = (out / "tree.trex" / "text.md").read_text()
        ok("Remission" in tr and "pRelapse" in tr and "Node 2" in tr and "TreeAge" in idx, "a TreeAge file is read as XML: labels, names, kinds")
        r = (out / "model.R" / "text.md").read_text()
        ok("n_states" in r and "p_relapse" in r and "x <- 1" not in r and (out / "model.R" / "text.r").exists(),
           "code is copied and the lines about states and risks are picked out")
        ok((out / "sketch.png" / "view.png").exists() and "look at it" in idx, "a photo is kept as a picture to look at")
        ok("read the PDF itself" in idx and "not read (.xyz)" in idx and "could not be read" in idx,
           "a PDF is left to be read whole; unknown and broken files are named, not skipped")
        ok(sorted(p.name for p in src.iterdir()) == sorted(["model.pptx", "notes.docx", "inputs.xlsx", "tree.trex", "model.R",
                                                            "sketch.png", "paper.pdf", "mystery.xyz", "broken.pptx"]),
           "the lead's files are left as they were")
        src2, out2 = Path(t) / "in2", Path(t) / "out2"
        (src2 / "v1").mkdir(parents=True); (src2 / "v2").mkdir()
        (src2 / "v1" / "pars.R").write_text("p_relapse <- 0.2\n")
        (src2 / "v2" / "pars.R").write_text("p_relapse <- 0.3\n")
        (src2 / "v1" / "patients.csv").write_text("id,age,cost\n" + "".join(f"{i},{40 + i % 30},SECRET{i}\n" for i in range(500)))
        (src2 / "v1" / "small.csv").write_text("state,utility\nWell,0.9\n")
        (src2 / "v1" / "manifest.csv").write_text("file,bytes,sha256,source\nv1/pars.R,17,abc,x\n")
        run([str(src2)], out2)
        idx2 = (out2 / "index.md").read_text()
        ok("| v1/pars.R |" in idx2 and "| v2/pars.R |" in idx2 and "0.2" in (out2 / "v1__pars.R" / "text.md").read_text()
           and "0.3" in (out2 / "v2__pars.R" / "text.md").read_text(),
           "two files of the same name in different folders are listed with their folder and kept apart")
        everything = "".join(f.read_text(errors="replace") for f in out2.rglob("*") if f.is_file())
        ok("described, not copied" in idx2 and "501 lines" in idx2 and "id,age,cost" in everything and "SECRET" not in everything,
           "a long table of data is described (size, lines, first line) and none of its rows is copied")
        ok("Well,0.9" in everything and "manifest.csv" not in idx2, "a short table is copied as before; the kit's own list of copies is left out")
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--out", default=str(ROOT / "reports" / "from-lead"))
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    return run(a.files, Path(a.out))


if __name__ == "__main__":
    sys.exit(main())
