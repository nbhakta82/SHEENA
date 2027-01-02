#!/usr/bin/env python3
"""An editable PDF for questions that go to a colleague, and the reading of it when it comes back
(playbooks/questions-to-others.md).

    python tools/fillable_pdf.py check QUESTIONS.md
    python tools/fillable_pdf.py make QUESTIONS.md --out FILE.pdf --return-to ADDRESS --form-id ID [--title "..."]
    python tools/fillable_pdf.py read RETURNED.pdf --questions QUESTIONS.md --form-id ID [--out FOLDER]
    python tools/fillable_pdf.py --self-test

QUESTIONS.md is the plain-language page of the questions (templates/questions-plain.md): a title and a few paragraphs
of introduction, "## " sections (how to answer, which questions matter most, the words used), a section "## The
questions" with one "### N. Short title" heading for each question and its paragraphs under it (numbered from 1, no gaps),
and any "## " sections after it. "- " lines are bullets; **bold** is bold.

`check` refuses a page that is not in plain language: a name from the code (an underscore name, a file name, anything in
backticks, "line 212", a function), or an annotation such as "(Finding 12)". The same words are refused in a form's plain
parts (tools/form.py). Words that are the colleague's own (the program or the drug they use) are not code words. A
questions page that cannot pass is kept in a technical version for the project's record, and a plain page is written.

`make` writes the PDF: the introduction, a box for the colleague's name and the date, then each question with a box under
it to type the answer in (form fields q01, q02, ...; a long question gets a bigger box), and a hidden form id that `read`
uses to know the PDF is this form. The colleague saves the PDF and sends it back. `read` copies the returned PDF
unchanged into FOLDER (default reports/answers-from-others), writes the answers as a table and a page to read, says how many
questions are answered and which are blank, and stops if the PDF is not this form. It writes nothing into decisions.md or
the findings register: the answers go to the lead, in a form, before anything is changed.

Needs reportlab and pypdf (templates/requirements.txt). A colleague whose PDF reader will not let them type can answer by
email, by number.
"""
import csv
import datetime
import html
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kit_common as k  # noqa: E402

ANNOTATION = re.compile(r"\((?:Findings?|Finding no\.?)\s*\d[^)]*\)", re.I)          # "(Finding 12)", "(Findings 1, 24, 25)"
LONG_WORDS = 120                                                                   # a question longer than this gets a bigger box


def need_pdf_libraries():
    try:
        import reportlab  # noqa: F401
        import pypdf  # noqa: F401
    except ImportError:
        sys.exit("fillable_pdf.py needs reportlab and pypdf: install them as templates/requirements.txt says "
                 "(pip install reportlab pypdf)")


# ---------------------------------------------------------------- reading the page
def parse(text):
    """(title, intro, sections before the questions, questions, sections after) from the page's Markdown; a problem is raised as ValueError."""
    text = text.replace("\r\n", "\n")
    m = re.match(r"# (.+)\n", text)
    if not m:
        raise ValueError("the page does not begin with a '# Title' line")
    title = m.group(1).strip()
    parts = re.split(r"(?m)^## ", text[m.end():])
    intro = parts[0].strip()
    secs = [(p.split("\n", 1)[0].strip(), p.split("\n", 1)[1].strip() if "\n" in p else "") for p in parts[1:]]
    names = [n for n, _ in secs]
    if names.count("The questions") != 1:
        raise ValueError("the page needs exactly one '## The questions' section")
    i = names.index("The questions")
    qparts = re.split(r"(?m)^### (\d+)\. ", secs[i][1])
    if qparts[0].strip():
        raise ValueError("text stands under '## The questions' before the first '### 1. Title' heading")
    qs = []
    for j in range(1, len(qparts) - 1, 2):
        head, _, body = qparts[j + 1].partition("\n")
        qs.append((int(qparts[j]), head.strip(), body.strip()))
    if [q[0] for q in qs] != list(range(1, len(qs) + 1)) or not qs:
        raise ValueError(f"the questions are numbered {[q[0] for q in qs]}: 1, 2, 3 ... with no gap is needed")
    for n, head, body in qs:
        if not head or not body:
            raise ValueError(f"question {n} has no title or no text")
    return title, intro, secs[:i], qs, secs[i + 1:]


def problems_of(text):
    """What keeps the page from being plain language: code words, annotations, a character the PDF's font cannot draw."""
    out = []
    try:
        title, intro, before, qs, after = parse(text)
    except ValueError as e:
        return [str(e)]
    shown = text
    words = k.code_words(shown)
    if words:
        out.append("words from the code stand in the questions (say what each is in plain words; the technical version keeps them): " + ", ".join(words[:12]))
    ann = ANNOTATION.findall(shown)
    if ann:
        out.append("annotations stand in the questions (a finding's number belongs in the technical version): " + ", ".join(ann[:6]))
    try:
        shown.encode("cp1252")
    except UnicodeEncodeError as e:
        out.append(f"a character the PDF's font cannot draw: {e.object[e.start:e.end]!r}")
    return out


# ---------------------------------------------------------------- the PDF
def make(qpath, out, return_to, form_id, title=None, footer=None):
    need_pdf_libraries()
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import Flowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer
    from pypdf import PdfReader
    text = Path(qpath).read_text(encoding="utf-8")
    bad = problems_of(text)
    if bad:
        sys.exit("Not made: the questions are not in plain language yet.\n  " + "\n  ".join(bad))
    ptitle, intro, before, qs, after = parse(text)
    ptitle = title or ptitle
    today = datetime.date.today()
    navy, grey = colors.HexColor("#002856"), colors.HexColor("#5d6b82")
    body = ParagraphStyle("body", fontName="Helvetica", fontSize=10, leading=13.5, spaceAfter=5)
    h1 = ParagraphStyle("h1", parent=body, fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=navy, spaceAfter=8)
    h2 = ParagraphStyle("h2", parent=body, fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=navy, spaceBefore=10, spaceAfter=4)
    h3 = ParagraphStyle("h3", parent=body, fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=navy, spaceBefore=12, spaceAfter=4)
    bul = ParagraphStyle("bul", parent=body, leftIndent=14, bulletIndent=2, spaceAfter=3)
    lab = ParagraphStyle("lab", parent=body, fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=navy, spaceBefore=2, spaceAfter=2)
    inline = lambda s: re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(s, quote=False))      # noqa: E731

    class Box(Flowable):
        """A typing box: a form field of the PDF."""

        def __init__(self, name, height, tip, value="", flags="multiline", fill=colors.HexColor("#f4f6fa")):
            super().__init__()
            self.name, self.h, self.tip, self.value, self.flags, self.fill = name, height, tip, value, flags, fill

        def wrap(self, aw, ah):
            self.w = aw
            return aw, self.h

        def draw(self):
            x, y = self.canv.absolutePosition(0, 0)
            self.canv.acroForm.textfield(name=self.name, tooltip=self.tip, value=self.value, x=x, y=y, width=self.w, height=self.h,
                                         borderStyle="solid", borderColor=navy, borderWidth=0.8, fillColor=self.fill, textColor=colors.black,
                                         fontName="Helvetica", fontSize=10, forceBorder=True, fieldFlags=self.flags)

    def blocks(md):
        res = []
        for para in re.split(r"\n\s*\n", md.strip()):
            lines = [ln for ln in para.strip().split("\n") if ln.strip()]
            if not lines:
                continue
            if all(ln.startswith("- ") for ln in lines):
                res += [Paragraph(inline(ln[2:]), bul, bulletText="\u2022") for ln in lines]
            else:
                res.append(Paragraph(inline(" ".join(lines)), body))
        return res

    foot = footer or f"{ptitle} \u00b7 fillable form"

    def page_no(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(grey)
        canvas.drawString(0.8 * inch, 0.5 * inch, foot)
        canvas.drawRightString(letter[0] - 0.8 * inch, 0.5 * inch, f"Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(str(out), pagesize=letter, leftMargin=0.8 * inch, rightMargin=0.8 * inch, topMargin=0.75 * inch, bottomMargin=0.85 * inch,
                            title=ptitle, subject=f"{form_id}, {today.isoformat()}")
    S = [Paragraph(inline(ptitle), h1)] + blocks(intro)
    S.append(Paragraph("How to use this form", h2))
    S.append(Paragraph(inline(f"Type your answer in the blue box under each question, **save the PDF**, and email it back to {return_to}. Any PDF reader that "
                              "fills in forms will do (Preview, Adobe Acrobat Reader, a web browser). If your reader will not let you type, reply by email "
                              "and number each answer."), body))
    S += [Paragraph("Your name", lab), Box("responder_name", 20, "Your name", flags=""), Paragraph("Date", lab), Box("responder_date", 20, "Date of your answers", flags=""),
          Spacer(1, 4), Box("form_id", 1, "Do not change", value=f"{form_id} {today.isoformat()}", flags="readOnly", fill=colors.white)]
    for name, md in before:
        S.append(Paragraph(inline(name), h2))
        S += blocks(md)
    S.append(Paragraph("The questions", h2))
    for n, head, md in qs:
        tall = len(md.split()) > LONG_WORDS
        S.append(KeepTogether([Paragraph(f"{n}. {inline(head)}", h3)] + blocks(md)
                              + [Paragraph("Your answer", lab), Box(f"q{n:02d}", 120 if tall else 78, f"Your answer to question {n}")]))
    for name, md in after:
        S.append(Paragraph(inline(name), h2))
        S += blocks(md)
    S += [Spacer(1, 10), Paragraph(inline(f"Thank you. Please save this PDF and email it to {return_to}."), body)]
    doc.build(S, onFirstPage=page_no, onLaterPages=page_no)
    fields = PdfReader(str(out)).get_fields() or {}
    want = {f"q{n:02d}" for n, _, _ in qs} | {"responder_name", "responder_date", "form_id"}
    if set(fields) != want:
        sys.exit(f"the PDF's fields differ from the {len(want)} expected: {sorted(set(fields) ^ want)}")
    print(f"wrote {out}: {len(PdfReader(str(out)).pages)} pages, {len(qs)} answer boxes, a name, a date and a form id")


# ---------------------------------------------------------------- reading it back
def read(returned, qpath, form_id, out):
    need_pdf_libraries()
    from pypdf import PdfReader
    returned, out = Path(returned).expanduser(), Path(out).expanduser()
    _, _, _, qs, _ = parse(Path(qpath).read_text(encoding="utf-8"))
    fields = PdfReader(str(returned)).get_fields() or {}
    want = [f"q{n:02d}" for n, _, _ in qs] + ["form_id", "responder_name", "responder_date"]
    missing = [w for w in want if w not in fields]
    if missing:
        sys.exit(f"{returned.name} is not the fillable form: it has no box {', '.join(missing)}")
    val = lambda key: str(fields[key].get("/V") or "").strip()      # noqa: E731
    if not val("form_id").startswith(form_id):
        sys.exit(f"{returned.name}: the form id reads {val('form_id')!r}, not {form_id!r}: this is not the form that was sent")
    out.mkdir(parents=True, exist_ok=True)
    stamp, n = datetime.date.today().isoformat(), 1
    while (out / f"answers-{stamp}-{n}.pdf").exists():
        n += 1
    base = out / f"answers-{stamp}-{n}"
    shutil.copy2(returned, base.with_suffix(".pdf"))
    rows = [{"question": i, "title": head, "answer": val(f"q{i:02d}")} for i, head, _ in qs]
    with open(base.with_suffix(".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["question", "title", "answer"])
        w.writeheader()
        w.writerows(rows)
    done = [r for r in rows if r["answer"]]
    md = ["# Answers", "", f"From `{returned.name}`, read on {stamp}. Name given: {val('responder_name') or '(none)'}. Date given: {val('responder_date') or '(none)'}.",
          f"{len(done)} of {len(rows)} questions answered.", ""]
    for r in rows:
        md += [f"## {r['question']}. {r['title']}", "", r["answer"].replace("\r", "\n") or "*(no answer)*", ""]
    base.with_suffix(".md").write_text("\n".join(md), encoding="utf-8")
    back = list(csv.DictReader(open(base.with_suffix(".csv"), newline="", encoding="utf-8")))
    if len(back) != len(rows) or [r["answer"] for r in back] != [r["answer"] for r in rows]:
        sys.exit("the table written does not read back as the answers read")
    print(f"{len(done)} of {len(rows)} answered; name {val('responder_name') or '(none)'!r}, date {val('responder_date') or '(none)'!r}")
    print("not answered: " + (", ".join(str(r['question']) for r in rows if not r['answer']) or "none"))
    print(f"copied the returned PDF unchanged and wrote {base.with_suffix('.csv')} and {base.with_suffix('.md')}")
    return rows


# ---------------------------------------------------------------- the self-test
def self_test():
    try:
        import reportlab  # noqa: F401
        import pypdf  # noqa: F401
    except ImportError:
        print("skipped: reportlab and pypdf are not installed in this Python")
        return 0
    from pypdf import PdfReader, PdfWriter
    good = ("# Questions for a colleague\n\nAbout the model we rebuilt.\n\n## How to answer\n\nOne line is enough.\n\n## The questions\n\n"
            "### 1. A first question\n\nThe files give a weekly chance of 0.4. What was it meant to be?\n\n"
            "### 2. A second question\n\n" + "A long paragraph of words. " * 30 + "\n\nIs that intended?\n\n"
            "### 3. A third question\n\nDoes Lima give no bypassing agents?\n\n## Points kept\n\n- one bleed a week\n")
    t = Path(tempfile.mkdtemp(prefix="fillable-test-"))
    cases, fails = [], 0

    def check(name, ok):
        nonlocal fails
        cases.append(name)
        print(f"{'ok  ' if ok else 'FAIL'}  {name}")
        fails += not ok
    try:
        q = t / "q.md"
        q.write_text(good, encoding="utf-8")
        check("a plain page has no problems", problems_of(good) == [])
        for label, bad_text, needle in (("a name with an underscore", good.replace("A first question", "A first question: p_Mj_Bl_OD"), "code"),
                                        ("a file name", good.replace("Lima give", "Lima give (see inputs.csv)"), "code"),
                                        ("a word in backticks", good.replace("Lima", "`Lima`"), "code"),
                                        ("an annotation (Finding 12)", good.replace("Is that intended?", "Is that intended? (Finding 12)"), "annotation"),
                                        ("a gap in the numbering", good.replace("### 3.", "### 4."), "numbered"),
                                        ("a character the font cannot draw", good.replace("Lima", "Lima \u2264"), "font")):
            found = problems_of(bad_text)
            check(f"refused: {label}", bool(found) and needle in " ".join(found))
        pdf = t / "q.pdf"
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            make(q, pdf, "me@example.org", "TEST-FORM")
        fields = PdfReader(str(pdf)).get_fields()
        check("the PDF has a box for each question, a name, a date and a form id", set(fields) == {"q01", "q02", "q03", "responder_name", "responder_date", "form_id"})
        w = PdfWriter()
        w.append(PdfReader(str(pdf)))
        vals = {"responder_name": "A. Colleague", "q01": "0.04.\nA typo.", "q03": "Caf\u00e9: no"}
        for p in w.pages:
            w.update_page_form_field_values(p, vals, auto_regenerate=False)
        filled = t / "filled.pdf"
        w.write(str(filled))
        with contextlib.redirect_stdout(io.StringIO()):
            rows = read(filled, q, "TEST-FORM", t / "out")
        got = {r["question"]: r["answer"] for r in rows}
        check("her answers are read, with line breaks and accents", got[1] == "0.04.\nA typo." and got[3] == "Caf\u00e9: no" and got[2] == "")
        outs = sorted(p.name for p in (t / "out").iterdir())
        copied = [x for x in outs if x.endswith(".pdf")]
        check("her PDF is copied unchanged beside a table and a page", len(outs) == 3 and len(copied) == 1 and (t / "out" / copied[0]).read_bytes() == filled.read_bytes())
        with contextlib.redirect_stdout(io.StringIO()):
            read(filled, q, "TEST-FORM", t / "out")
        check("a second reading on the same day does not overwrite the first", len(list((t / "out").iterdir())) == 6)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                read(filled, q, "ANOTHER-FORM", t / "out2")
            check("a PDF of another form is refused", False)
        except SystemExit as e:
            check("a PDF of another form is refused", "not the form that was sent" in str(e))
        check("a PDF that is not the form at all is refused", _refused(lambda: read(_plain_pdf(t), q, "TEST-FORM", t / "out3")))
        try:
            make(_write(t / "bad.md", good.replace("Lima", "`Lima`")), t / "x.pdf", "me@example.org", "TEST-FORM")
            check("making a PDF from a page with code words is refused", False)
        except SystemExit as e:
            check("making a PDF from a page with code words is refused", "not in plain language" in str(e))
    finally:
        shutil.rmtree(t, ignore_errors=True)
    print(f"{len(cases) - fails} of {len(cases)} cases pass.")
    return 1 if fails else 0


def _write(path, text):
    path.write_text(text, encoding="utf-8")
    return path


def _plain_pdf(t):
    """A PDF with no form fields at all."""
    from pypdf import PdfWriter
    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    p = t / "blank.pdf"
    w.write(str(p))
    return p


def _refused(fn):
    import contextlib
    import io
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            fn()
    except SystemExit as e:
        return "is not the fillable form" in str(e)
    return False


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--self-test":
        return self_test()

    def opt(name, default=None):
        if name in argv:
            return argv[argv.index(name) + 1]
        return default
    cmd = argv[0]
    if cmd == "check" and len(argv) >= 2:
        found = problems_of(Path(argv[1]).read_text(encoding="utf-8"))
        for p in found:
            print("PROBLEM:", p)
        _, notes = k.plain_notes(Path(argv[1]).read_text(encoding="utf-8"))
        for n in notes:                                # an abbreviation never written out, a very long sentence: for the writer to judge
            print("NOTE:", n)
        print("The questions are in plain language." if not found else f"{len(found)} problem(s): not plain language yet.")
        return 1 if found else 0
    if cmd == "make" and len(argv) >= 2 and opt("--out") and opt("--return-to") and opt("--form-id"):
        make(argv[1], opt("--out"), opt("--return-to"), opt("--form-id"), opt("--title"), opt("--footer"))
        return 0
    if cmd == "read" and len(argv) >= 2 and opt("--questions") and opt("--form-id"):
        read(argv[1], opt("--questions"), opt("--form-id"), opt("--out", "reports/answers-from-others"))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
