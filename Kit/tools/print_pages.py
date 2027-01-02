#!/usr/bin/env python3
"""Turn a text written in Markdown into a PDF, and each of its pages into a picture to look at.

    python tools/print_pages.py reports/author-summary/summary.md [--out FILE.pdf] [--paper Letter|A4] [--title "..."]
    python tools/print_pages.py reports/results-summary.md --footer "Not of record" --open    a report for the lead
    python tools/print_pages.py --self-test

For every report the lead is to read (results, a review, a plan, a gate document such as the validation report or the
methods) and every document that leaves the project as pages (AGENTS.md, "A report is a PDF in the project and a page
in the browser"). The text is written by hand or built by the project's own script from its files; this tool only lays
it out. It writes, beside the Markdown file (or at --out):

    NAME.html         the report as a web page, in the project's type and colours (design/tokens.css), with nothing
                      loaded from the internet: on a screen, a bar with the project's name, a tab for each ## heading
                      and a link to the PDF, each section in a card, the footer at the foot; on paper, as the PDF.
                      With --open it is opened in the browser once it prints without a problem.
    NAME.pdf          the same, printed by the browser the dashboard check uses (Playwright; Chrome or Edge if its own
                      browser is not installed)
    NAME-pages/page-01.png ...    one picture for each page, where the computer can make them (macOS: sips; elsewhere
                      pdftoppm, if installed). Look at every one: a table split over two pages, a heading left at the
                      foot of a page, a list numbered on from an earlier list. Where no picture can be made, the tool
                      says so: open the PDF and look at each page.

    NAME-pages/pages.txt          the words of each page, read back from the PDF, and what a check of the words found:
                      a heading that did not reach the PDF or that ends a page, markup left in the words, a short
                      table (12 rows or fewer, with little text) split over two pages, a page that is nearly empty (these are problems, and the
                      tool then ends with code 1); a longer table and the pages it runs over (a note). This is the
                      check to use where the pictures cannot be looked at: in some assistant software, opening a
                      picture has ended the session (AGENTS.md, "Looking at a picture can end the session"). It does
                      not see what only an eye sees (a column too narrow, a picture cut off, type too small): say in
                      your report that the pages were checked by their words only.
    python tools/print_pages.py NAME.pdf --read [--footer "..."]    the same check on a PDF printed before
Before printing, the text is read for plain words (tools/plain.py): a name from the code in the running text, an
abbreviation never written out, a sentence of more than 40 words, each printed as a PLAIN line. They stop nothing here;
a page that goes to a person outside the project is put right first.

The Markdown it reads: headings (#, ##, ###, ####), paragraphs, lists with - or * and numbered lists, tables, **bold**,
`code`, and fenced code. For a report that leaves the project: a line holding only
[[new page]] (or the comment <!-- new page -->, which a reader of the plain text does not see) starts a new page; a table column whose rule ends with a colon (---:) is set to the right, for numbers;
--footer "TEXT" prints the text and the page number at the foot of every page; a paragraph that begins **Table or
**Figure (a caption) is kept on the page of what follows it; a table of up to 12 rows is not split over two pages,
unless it holds more text than about half a page (it then breaks between rows); a bar inside a cell is written \|;
pictures are printed at the full width of the text, or narrower with --figure-width PERCENT; --compact prints a long
report in smaller type (text 9.5 pt, tables 8.5 pt). It writes no links and no pictures. No Word file is made and none is needed; if the lead asks
for one, that is a new package for the project (python-docx), added to requirements.txt with the lead's say-so.
Needs playwright for the PDF; the page (.html) is written without it.
"""
import argparse
import base64
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import webbrowser
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
DESIGN = TOOLS.parent / "design"
PRINT_CSS = """
figure{margin:8pt 0;break-inside:avoid}figure img{width:100%;max-width:100%;height:auto;display:block}figcaption{font-size:9pt;color:#5d6b82;margin-top:3pt}
p.cap{break-after:avoid;margin-bottom:3pt}table.keep{break-inside:avoid}
body{font-family:var(--font, Arial, sans-serif);color:var(--text, #1b2a41);font-size:10.5pt;line-height:1.45;margin:0}
h1{font-size:19pt;color:var(--navy, #002856);margin:0 0 6pt}h2{font-size:14pt;color:var(--title, #0b3a7a);margin:16pt 0 4pt}
h3{font-size:11.5pt;color:var(--title, #0b3a7a);margin:12pt 0 3pt}h4{font-size:10.5pt;margin:10pt 0 2pt}
h1,h2,h3,h4{break-after:avoid}p{margin:0 0 7pt;orphans:3;widows:3}ul,ol{margin:0 0 7pt 18pt;padding:0}li{margin:0 0 2pt}
table{border-collapse:collapse;width:100%;font-size:9pt;margin:4pt 0 10pt}th,td{border-bottom:1px solid var(--border-soft, #dfe5ee);padding:3pt 5pt;text-align:left;vertical-align:top}
th{color:var(--text-muted, #5d6b82)}tr{break-inside:avoid}thead{display:table-header-group}
.newpage{break-after:page}td.r,th.r{text-align:right}td.r{white-space:nowrap}th{vertical-align:bottom}
code{font-size:9pt;overflow-wrap:anywhere}pre{white-space:pre-wrap;background:var(--bg-soft, #e8edf4);padding:6pt;font-size:8.5pt;break-inside:avoid}
"""
# how a report looks on the screen (tools/print_pages.py --open), from the pages the lead's projects made for results
# (December 2026); nothing here reaches the PDF, which is printed with the rules above
SCREEN_CSS = """
.rh,.rf{display:none}
@media screen{
:root{--pad:28px}html{scroll-behavior:smooth}
body{font-size:15px;line-height:1.55;background:var(--bg, #f4f6fa)}
.rh{display:flex;flex-wrap:nowrap;gap:2px 18px;align-items:center;position:sticky;top:0;z-index:5;background:var(--white, #fff);border-bottom:3px solid var(--navy, #002856);padding:6px var(--pad)}
.rh .name{font-weight:700;color:var(--navy, #002856);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:34%}.rh nav{display:flex;gap:4px;overflow-x:auto;flex:1;min-width:0}
.rh nav a,.rh .pdf{color:var(--navy, #002856);text-decoration:none;text-transform:uppercase;font-size:12px;font-weight:700;letter-spacing:.04em;padding:10px;white-space:nowrap;border-bottom:3px solid transparent}
.rh nav a:hover,.rh nav a:focus,.rh .pdf:hover{border-bottom-color:var(--red, #D11947)}.rh .pdf{margin-left:auto;color:var(--blue, #1f6dc9)}
main{display:block;max-width:1100px;margin:0 auto;padding:22px var(--pad) 40px}
h1{font-size:26px;line-height:1.25}h2{font-size:19px;margin-top:0}h3{font-size:15px}h4{font-size:14px}
section{background:var(--white, #fff);border-top:3px solid var(--navy, #002856);border-radius:var(--radius, 8px);box-shadow:var(--shadow, 0 1px 3px rgba(0,40,86,.12));padding:18px 20px;margin:0 0 18px;scroll-margin-top:64px}
p,ul,ol{max-width:900px}.scroll{overflow-x:auto}table{font-size:13.5px}th,td{padding:6px 10px}
code{font-size:13px}pre{font-size:13px}figcaption{font-size:13px}
.rf{display:block;background:var(--navy, #002856);color:var(--white, #fff);padding:12px var(--pad);font-size:13px}
}
@media screen and (max-width:860px){:root{--pad:14px}.rh{flex-wrap:wrap}.rh .name{max-width:75%}.rh nav{order:3;flex-basis:100%}section{scroll-margin-top:108px}}
"""


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def frame(body, name, pdf, footer=""):
    """The report on a screen: a bar with the project's name, a tab for each second-level heading and a link to the
    PDF; each of those sections in a card; the footer's words in a bar at the foot."""
    body = body.replace("<table", '<div class="scroll"><table').replace("</table>", "</table></div>")
    parts = re.split(r"(?=<h2>)", body)
    tabs, out = [], [parts[0]] if parts[0].strip() else []
    for i, part in enumerate(parts[1:], 1):
        title = re.sub(r"<[^>]+>", "", re.match(r"<h2>(.*?)</h2>", part, re.S).group(1))
        tab = re.split(r"(?<=\S)\s*(?:[:;(]|, )", title)[0]                   # a tab holds the start of the heading
        if len(tab) > 30:
            tab = tab[:30].rsplit(" ", 1)[0] + "…"
        tabs.append(f'<a href="#s{i}" title="{title.replace(chr(34), "&quot;")}">{tab}</a>')
        out.append(f'<section id="s{i}">{part}</section>')
    return (f'<header class="rh"><span class="name">{esc(name)}</span><nav aria-label="Sections">{"".join(tabs)}</nav>'
            f'<a class="pdf" href="{urllib.parse.quote(pdf)}">PDF</a></header>\n<main>' + "\n".join(out) + "</main>"
            + (f'\n<footer class="rf">{esc(footer)}</footer>' if footer else ""))


def picture(path, caption, bases):
    """A picture on a line of its own (![caption](reports/structure-NAME.svg)), put inside the page. Looked for from each
    folder in `bases`; one that is not found is said so on the page, in words, never as its markup."""
    kinds = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
    cap = caption.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    for base in bases:
        f = Path(base) / path
        if f.is_file() and f.suffix.lower() in kinds:
            return (f"<figure><img alt=\"{cap.replace(chr(34), '&quot;')}\" src=\"data:{kinds[f.suffix.lower()]};base64,"
                    f"{base64.b64encode(f.read_bytes()).decode('ascii')}\">" + (f"<figcaption>{cap}</figcaption>" if cap else "") + "</figure>")
    return f"<p><b>[Picture not found: {path}]</b></p>"


def to_html(text, bases=()):
    """A small Markdown to HTML: enough for a report. Each numbered list is its own list, so its numbers start at 1."""
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")      # noqa: E731
    inline = lambda s: re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", re.sub(r"`([^`]+)`", r"<code>\1</code>", esc(s)))      # noqa: E731
    text = re.sub(r"^<!--\s*new page\s*-->\s*$", "[[new page]]", text, flags=re.M)      # the same mark, unseen where the text is read as it is
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    out, para, items, kind, tab, code = [], [], [], None, [], None

    def flush():
        nonlocal para, items, kind, tab
        if para:
            text_ = " ".join(para)
            cap = ' class="cap"' if re.match(r"\*\*(Table|Figure) ", text_) else ""      # a caption stays with what follows
            out.append(f"<p{cap}>" + inline(text_) + "</p>")
            para = []
        if items:
            out.append(f"<{kind}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{kind}>")
            items, kind = [], None
        if tab:
            rule = next((r for r in tab if re.match(r"^\s*\|[\s\-:|]+\|\s*$", r)), "")
            right = [c.strip().endswith(":") and not c.strip().startswith(":") for c in rule.strip().strip("|").split("|")]
            cl = lambda k: ' class="r"' if k < len(right) and right[k] else ""      # noqa: E731
            rows = [[c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))]      # a bar written \| inside a cell is a bar of the text, not the end of the cell
                    for r in tab if not re.match(r"^\s*\|[\s\-:|]+\|\s*$", r)]
            head = "<thead><tr>" + "".join(f"<th{cl(k)}>{inline(c)}</th>" for k, c in enumerate(rows[0])) + "</tr></thead>" if rows else ""
            out.append(("<table class=\"keep\">" if len(rows) <= 12 and sum(len(c) for r in rows for c in r) <= 2500 else "<table>") + head + "<tbody>" + "".join("<tr>" + "".join(f"<td{cl(k)}>{inline(c)}</td>" for k, c in enumerate(r)) + "</tr>" for r in rows[1:]) + "</tbody></table>")
            tab = []
    for line in text.splitlines():
        if line.startswith("```"):
            if code is None:
                flush()
                code = []
            else:
                out.append("<pre>" + esc("\n".join(code)) + "</pre>")
                code = None
            continue
        if code is not None:
            code.append(line)
            continue
        if line.strip() == "[[new page]]":
            flush()
            out.append('<div class="newpage"></div>')
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            flush()
            out.append(f"<h{len(m.group(1))}>{inline(m.group(2))}</h{len(m.group(1))}>")
            continue
        if line.lstrip().startswith("|"):
            if para or items:
                flush()
            tab.append(line)
            continue
        m = re.match(r"^!\[([^\]]*)\]\(([^()\s]+)\)\s*$", line.strip())
        if m:
            flush()
            out.append(picture(m.group(2), m.group(1), bases))
            continue
        if "![" in line:                               # a picture written wrongly is said so, not printed as its markup
            flush()
            out.append(f"<p><b>[A picture line that could not be read: {esc(line.strip()[:90])}]</b></p>")
            continue
        m = re.match(r"^\s*(?:([-*])|(\d+)[.)])\s+(.*)", line)
        if m:
            want = "ul" if m.group(1) else "ol"
            if para or tab or (kind and kind != want):
                flush()
            kind = want
            items.append(m.group(3))
            continue
        if not line.strip():
            flush()
            continue
        if items and line.startswith(" "):               # a list item that runs on to the next line
            items[-1] += " " + line.strip()
            continue
        if tab or items:
            flush()
        para.append(line.strip())
    flush()
    return "\n".join(out)


def page(text, title, bases=(), extra_css="", report=None):
    """`report`: {"name", "pdf", "footer"} to lay the page out on a screen as a report (frame)."""
    css = (DESIGN / "tokens.css").read_text(encoding="utf-8") if (DESIGN / "tokens.css").exists() else ""
    font = DESIGN / "fonts" / "OpenSans-latin-wght.woff2"
    if font.exists():
        css = ("@font-face{font-family:'Open Sans';font-weight:300 800;src:url(data:font/woff2;base64,"
               + base64.b64encode(font.read_bytes()).decode() + ") format('woff2');}\n" + css)
    body = to_html(text, bases)
    screen = ""
    if report:
        body, screen = frame(body, **report), SCREEN_CSS
    return (f"<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            f"<title>{title}</title><style>{css}{PRINT_CSS}{screen}{extra_css}</style></head><body>{body}</body></html>")


def launch(pw):
    for channel in (None, "chrome", "msedge"):
        try:
            return pw.chromium.launch(channel=channel) if channel else pw.chromium.launch()
        except Exception:                              # noqa: BLE001
            continue
    raise SystemExit("No browser for playwright: install Chrome or Edge, or run: python -m playwright install chromium")


def print_pdf(html_file, pdf, paper="Letter", pictures=None, footer=""):
    """Print the page to a PDF; returns (number of pages, number of pictures made). Each picture is one page, printed
    on its own and turned into a PNG by the system's tool."""
    from playwright.sync_api import sync_playwright
    opts = {"format": paper, "margin": {"top": "18mm", "bottom": "18mm", "left": "16mm", "right": "16mm"}, "print_background": True}
    foot = lambda pt: {"display_header_footer": True, "header_template": "<span></span>", "footer_template": (      # noqa: E731
        f'<div style="font-family:Open Sans,Arial,sans-serif;font-size:{pt}pt;color:#5d6b82;width:100%;padding:0 {2 * pt}mm 8mm;display:flex;'
        f'justify-content:space-between"><span>{footer.replace("&", "&amp;").replace("<", "&lt;")}</span>'
        '<span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>')} if footer else {}
    opts.update(foot(8))
    made = 0
    with sync_playwright() as pw:
        b = launch(pw)
        p = b.new_page()
        p.goto(Path(html_file).resolve().as_uri())
        p.pdf(path=str(pdf), **opts)
        n = len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", Path(pdf).read_bytes()))
        tool = "sips" if sys.platform == "darwin" and shutil.which("sips") else "pdftoppm" if shutil.which("pdftoppm") else None
        # for the pictures each page is printed on paper twice the size at twice the scale: the same page, with enough
        # points for the system's tool (72 to the inch on macOS) to give a picture that can be read
        w, h = ("17in", "22in") if paper == "Letter" else ("420mm", "594mm")
        big = {"width": w, "height": h, "scale": 2, "print_background": True, "margin": {"top": "36mm", "bottom": "36mm", "left": "32mm", "right": "32mm"}}
        big.update(foot(16))
        if pictures is not None and tool:
            Path(pictures).mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory() as d:
                for i in range(1, n + 1):
                    one, png = Path(d) / f"{i}.pdf", Path(pictures) / f"page-{i:02d}.png"
                    p.pdf(path=str(one), page_ranges=str(i), **big)
                    if tool == "sips":
                        # through JPEG, which has no transparency: straight to PNG the paper is see-through, and a
                        # viewer that shows it on black makes the text unreadable
                        jpg = Path(d) / f"{i}.jpg"
                        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "best", str(one), "--out", str(jpg)], capture_output=True)
                        subprocess.run(["sips", "-s", "format", "png", str(jpg), "--out", str(png)], capture_output=True)
                    else:
                        subprocess.run(["pdftoppm", "-png", "-r", "90", "-singlefile", str(one), str(png.with_suffix(""))], capture_output=True)
                    made += png.exists()
        b.close()
    return n, made


# ---------------------------------------------------------------- the pages as text: a check that opens no picture
def pdf_pages(pdf):
    """The words of each page of a PDF this tool printed, in reading order: a list of pages, each a list of lines. Reads
    the file itself (the browser's PDFs keep, for every font, the table that turns its codes back into letters), so
    it needs no other package and shows nothing on screen. Returns None for a PDF it cannot read (another program's,
    or one whose fonts carry no such table): say then that the pages were not checked."""
    import zlib
    try:
        data = Path(pdf).read_bytes()
        objs, pos = {}, 0
        for m in re.finditer(rb"(?<![0-9])(\d+) 0 obj", data):
            if m.start() < pos:
                continue                                   # inside the stream of the object before
            end, st = data.find(b"endobj", m.end()), data.find(b"stream", m.end())
            if 0 <= st < end:                              # a stream: its length is in its dictionary
                head = data[m.end():st]
                ln = re.search(rb"/Length (\d+)(?! \d+ R)", head)
                start = st + 6 + (2 if data[st + 6:st + 8] == b"\r\n" else 1)
                body = data[start:start + int(ln.group(1))] if ln else data[start:data.find(b"endstream", start)]
                pos = start + len(body)
                if b"FlateDecode" in head:
                    body = zlib.decompress(body)
                objs[int(m.group(1))] = (head, body)
            else:
                objs[int(m.group(1))] = (data[m.end():end], b"")
                pos = end

        def kids(n):
            head = objs[n][0]
            if re.search(rb"/Type\s*/Pages\b", head):
                return [x for k in re.findall(rb"(\d+) 0 R", re.search(rb"/Kids\s*\[(.*?)\]", head, re.S).group(1)) for x in kids(int(k))]
            return [n]
        root = next(n for n, (h, _) in objs.items() if re.search(rb"/Type\s*/Catalog\b", h))
        order = kids(int(re.search(rb"/Pages (\d+) 0 R", objs[root][0]).group(1)))

        def table(n):                                      # a font's table from codes to letters
            text = objs[n][1].decode("latin1")
            width = len(re.search(r"begincodespacerange\s*<([0-9A-Fa-f]+)>", text).group(1)) // 2
            uni = lambda h: bytes.fromhex(h).decode("utf-16-be", "replace")      # noqa: E731
            out = {}
            for block in re.findall(r"beginbfchar(.*?)endbfchar", text, re.S):
                for a, b in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]*)>", block):
                    out[int(a, 16)] = uni(b)
            for block in re.findall(r"beginbfrange(.*?)endbfrange", text, re.S):
                for a, b, c in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(<[0-9A-Fa-f]+>|\[[^\]]*\])", block):
                    if c.startswith("["):
                        for i, h in enumerate(re.findall(r"<([0-9A-Fa-f]+)>", c)):
                            out[int(a, 16) + i] = uni(h)
                    else:
                        first = uni(c[1:-1])
                        for i in range(int(b, 16) - int(a, 16) + 1):
                            out[int(a, 16) + i] = first[:-1] + chr(ord(first[-1]) + i)
            return width, out
        tables = {}
        token = re.compile(r"/(\w+) ([-\d.]+) Tf|([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+) Tm|([-\d.]+) ([-\d.]+) Td"
                           r"|<([0-9A-Fa-f\s]*)>\s*Tj|\[([^\]]*)\]\s*TJ")
        pages = []
        for n in order:
            head = objs[n][0]
            res = re.search(rb"/Resources (\d+) 0 R", head)
            fonts_in = objs[int(res.group(1))][0] if res else head
            fd = re.search(rb"/Font\s*<<(.*?)>>", fonts_in, re.S)
            fonts = {}
            for name, ref in re.findall(rb"/(\w+) (\d+) 0 R", fd.group(1) if fd else b""):
                fhead = objs[int(ref)][0]
                tu = re.search(rb"/ToUnicode (\d+) 0 R", fhead)
                if tu:
                    if int(tu.group(1)) not in tables:
                        tables[int(tu.group(1))] = table(int(tu.group(1)))
                    ws, fc, fm = re.search(rb"/Widths\s*\[([^\]]*)\]", fhead), re.search(rb"/FirstChar (\d+)", fhead), re.search(rb"/FontMatrix\s*\[\s*([-\d.]+)", fhead)
                    widths = ([float(w) * abs(float(fm.group(1))) for w in ws.group(1).split()], int(fc.group(1))) if ws and fc and fm else ([], 0)
                    fonts[name.decode()] = tables[int(tu.group(1))] + widths      # (bytes to a code, codes to letters, each code's width in ems, the first code)
            cont = re.search(rb"/Contents\s*(\[[^\]]*\]|\d+ 0 R)", head)
            stream = b"\n".join(objs[int(x)][1] for x in re.findall(rb"(\d+) 0 R", cont.group(1))).decode("latin1") if cont else ""
            lines, font, size, x, y, last = [], None, 10.0, 0.0, None, None
            for m in token.finditer(stream):
                if m.group(1):
                    font, size = fonts.get(m.group(1)), abs(float(m.group(2))) or 10.0
                elif m.group(3):
                    x, y = float(m.group(7)), float(m.group(8))
                elif m.group(9):
                    x, y = x + float(m.group(9)), (y or 0.0) + float(m.group(10))
                else:
                    if font is None:
                        return None                        # words with no table to read them by
                    width, tab, ems, first = font
                    hexes = [m.group(11)] if m.group(11) is not None else re.findall(r"<([0-9A-Fa-f\s]*)>", m.group(12))
                    said, run = "", 0.0
                    for h in hexes:
                        h = re.sub(r"\s", "", h)
                        for i in range(0, len(h), 2 * width):
                            code = int(h[i:i + 2 * width], 16)
                            said += tab.get(code, "")
                            run += (ems[code - first] if 0 <= code - first < len(ems) else 0.5) * size
                    if last is None or abs(y - last[1]) > 0.5:
                        lines.append(said)
                    else:                                  # the same line: a wide gap after the last letter is the next column of a table
                        lines[-1] += (" | " if x - last[0] > max(1.2 * size, 12) else "") + said
                    last = (x + run, y)
            pages.append([re.sub(r"\s+", " ", t).strip() for t in lines if t.strip()])
        return pages
    except Exception:                                  # noqa: BLE001 a file that is not laid out as expected is not read, and that is said
        return None


def squeeze(text):
    return re.sub(r"[\s|]+", "", text)


def text_check(pages, html, footer=""):
    """What can be told about printed pages from their words alone: (problems, notes, the report as text). For when the
    pictures of the pages cannot be looked at (AGENTS.md, "Looking at a picture can end the session"). It finds a
    heading that did not reach the PDF or that stands as the last line of a page, markup left in the words (**, a
    backtick, a table's rule, {{ }}), a short table split over two pages (12 rows or fewer and little text: one the
    page asks the browser to keep whole), and a page that is nearly empty; it notes each other table that runs over
    more than one page, with the pages. It cannot see what only an eye sees: a column too
    narrow, a picture cut off, type too small. Say so where the pages were checked this way only."""
    import html as htmllib
    plain = lambda t: htmllib.unescape(re.sub(r"<[^>]+>", "", t)).strip()      # noqa: E731
    foot = squeeze(footer)
    body = [[ln for ln in pg if not re.search(r"Page \d+ of \d+$", ln) and not (foot and squeeze(ln) == foot)] for pg in pages]
    keys = ["".join(squeeze(ln) for ln in pg) for pg in body]
    problems, notes = [], []
    where = lambda key, start=0: next((i for i in range(start, len(keys)) if key and key in keys[i]), None)      # noqa: E731
    at = 0
    for level, inner in re.findall(r"<h([1-4])[^>]*>(.*?)</h\1>", html, re.S):
        title = plain(inner)
        pg = where(squeeze(title), at)
        if pg is None:
            problems.append(f"the heading \"{title}\" is not in the words of the PDF")
            continue
        at = pg
        last = squeeze(body[pg][-1]) if body[pg] else ""
        if last and (last == squeeze(title) or squeeze(title).endswith(last)) and pg < len(pages) - 1:
            problems.append(f"page {pg + 1} ends with the heading \"{title}\": what it heads begins on the next page")
    for n, pg in enumerate(body, 1):
        for ln in pg:
            mark = re.search(r"\*\*|`|\|\s*:?-{3,}|\{\{|\}\}|\[\[|\]\]|<!--|!\[|^#{1,4} ", ln)
            if mark:
                problems.append(f"page {n} holds markup that was not turned into type (\"{mark.group(0).strip()}\"): \"{ln[:90]}\"")
        words = sum(len(ln.split()) for ln in pg)
        if words < 25 and n < len(body) and len(body) > 1:
            problems.append(f"page {n} is nearly empty ({words} word{'s' if words != 1 else ''}): a forced new page, or something that would not fit, left it so")
    for t, (attrs, tab) in enumerate(re.findall(r"<table([^>]*)>(.*?)</table>", html, re.S), 1):
        rows = [[plain(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)] for r in re.findall(r"<tr[^>]*>(.*?)</tr>", tab, re.S)]
        bodyrows = rows[1:] if "<thead" in tab else rows
        if not bodyrows:
            continue
        place = lambda r: where(squeeze("".join(r))) if squeeze("".join(r)) else None      # noqa: E731
        first, last = place(bodyrows[0]), place(bodyrows[-1])
        name = f"table {t} (\"{' | '.join(rows[0])[:60]}\", {len(bodyrows)} row{'s' if len(bodyrows) != 1 else ''})"
        if first is None or last is None:
            notes.append(f"{name}: its first or last row was not found whole on one page (a row broken across two pages, or a cell with a picture)")
        elif first != last and "keep" in attrs:       # a table of few rows and little text: the page asks the browser to keep it whole
            problems.append(f"{name} is split over pages {first + 1} and {last + 1}: a table this short should stand on one page")
        elif first != last:
            notes.append(f"{name} runs from page {first + 1} to page {last + 1}")
    out = [f"The pages as text: {len(pages)} page{'s' if len(pages) != 1 else ''}. Checked by their words only, with no picture opened: headings, markup left over, "
           "tables split, pages nearly empty. Not seen this way: widths, pictures, the size of type.", ""]
    out += [f"PROBLEM  {x}" for x in problems] + [f"NOTE     {x}" for x in notes] + ([] if problems or notes else ["Nothing found."])
    for n, pg in enumerate(body, 1):
        out += ["", f"---------- page {n} of {len(pages)}: {sum(len(ln.split()) for ln in pg)} words ----------"] + pg
    return problems, notes, "\n".join(out) + "\n"


def self_test():
    md = ("# A summary\n\nFirst paragraph with **bold** and `code`.\n\n## What changed\n\n1. One\n2. Two\n\nText between.\n\n1. Again one\n\n- a point\n- another\n  that runs on\n\n"
          "| Item | Value |\n|---|---|\n" + "".join(f"| row {i} | {i * 7} |\n" for i in range(120)) + "\n### A third level\n\n```\nx <- 1\n```\n")
    h = to_html(md)
    pic = Path(tempfile.mkdtemp(prefix="sheena-print-pic-"))
    (pic / "a.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg' width='10' height='10'/>", encoding="utf-8")
    hp = to_html("Text.\n\n![The structure](a.svg)\n\n![Gone](b.svg)\n", [pic])
    shutil.rmtree(pic, ignore_errors=True)
    tests = [("headings, bold and code are written", "<h1>A summary</h1>" in h and "<b>bold</b>" in h and "<code>code</code>" in h and "<h3>A third level</h3>" in h),
             ("a numbered list after other text starts again at one (two lists, not one)", h.count("<ol>") == 2 and "<ol><li>One</li><li>Two</li></ol>" in h),
             ("a list item that runs on to the next line stays one item", "<li>another that runs on</li>" in h),
             ("a table has its heading row and all its rows", h.count("<tr>") == 121 and "<thead><tr><th>Item</th>" in h),
             ("fenced code is kept as written", "<pre>x &lt;- 1</pre>" in h)]
    tests.append(("a picture on a line of its own is put inside the page with its caption; one that is missing is said so in words",
                  "data:image/svg+xml;base64," in hp and "<figcaption>The structure</figcaption>" in hp and "[Picture not found: b.svg]" in hp and "![" not in hp
                  and "could not be read" in to_html("![a](x.svg)(y.svg)\n", [])))
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("skipped: printing to PDF needs playwright (run with a project's Python)")
    else:
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "summary.md"
            src.write_text(md, encoding="utf-8")
            r = subprocess.run([sys.executable, str(Path(__file__).resolve()), str(src)], capture_output=True, text=True)
            pdf, pics = Path(d) / "summary.pdf", sorted((Path(d) / "summary-pages").glob("page-*.png")) if (Path(d) / "summary-pages").exists() else []
            n = len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", pdf.read_bytes())) if pdf.exists() else 0
            tests.append(("the PDF is written and its pages are counted (a table of 120 rows needs more than one)", r.returncode == 0 and n >= 2 and f"{n} pages" in r.stdout))
            can = (sys.platform == "darwin" and shutil.which("sips")) or shutil.which("pdftoppm")
            tests.append(("one picture for each page where the computer can make them; otherwise it says so",
                          (len(pics) == n and all(x.stat().st_size > 2000 for x in pics)) if can else "no picture" in r.stdout.lower()))
            pages = pdf_pages(pdf)
            words = (Path(d) / "summary-pages" / "pages.txt")
            tests.append(("the words of each page are read back from the PDF, in order, and written beside the pictures",
                          pages is not None and len(pages) == n and pages[0][0] == "A summary" and any("row 119 | 833" in ln for pg in pages[1:] for ln in pg)
                          and "First paragraph with bold and code." in pages[0] and words.exists() and "page 1 of" in words.read_text()))
            pr, no, _ = text_check(pages, (Path(d) / "summary.html").read_text(encoding="utf-8")) if pages else ([], [], "")
            tests.append(("a sound document has no problem; its long table is noted with the pages it runs over", pr == [] and len(no) == 1 and "runs from page 1 to page" in no[0]))
            web = (Path(d) / "summary.html").read_text(encoding="utf-8")
            tests.append(("the web page has the project's name, a tab for each section and a link to the PDF, each section in a card",
                          f'<span class="name">{Path(d).resolve().name}</span>' in web and '<a href="#s1" title="What changed">What changed</a>' in web
                          and '<a class="pdf" href="summary.pdf">PDF</a>' in web and '<section id="s1"><h2>What changed</h2>' in web))
            tests.append(("the bar of the web page is on the screen only: none of it reaches the PDF",
                          pages is not None and not any(Path(d).resolve().name in ln or "WHAT CHANGED" in ln for pg in pages for ln in pg)))
            tests.append(("a page opened from a form has no report bar", '<header class="rh">' not in page(md, "summary")))
            framed = frame(to_html("## How the model works, in plain words\n\nA.\n\n## A very long heading that goes on and on without any break\n"), "P", "a b.pdf")
            tests.append(("a tab holds the start of a long heading, and the link to a PDF with a space still works",
                          ">How the model works</a>" in framed and ">A very long heading that goes…</a>" in framed and 'href="a%20b.pdf"' in framed))
            seen = Path(d) / "opened.txt"
            (Path(d) / "browser.py").write_text("import sys\nopen(sys.argv[1], 'a').write(sys.argv[2] + '\\n')\n", encoding="utf-8")
            env = dict(os.environ, BROWSER=f"{sys.executable} {Path(d) / 'browser.py'} {seen} %s")
            r3 = subprocess.run([sys.executable, str(Path(__file__).resolve()), str(src), "--footer", "Not of record", "--open"], capture_output=True, text=True, env=env)
            opened = seen.read_text() if seen.exists() else ""
            tests.append(("--open opens the web page of a sound report, whose footer stands on the screen",
                          r3.returncode == 0 and opened.strip().endswith("summary.html") and '<footer class="rf">Not of record</footer>' in (Path(d) / "summary.html").read_text()))
            bad = Path(d) / "bad.md"
            bad.write_text("# Title\n\n" + "Words to fill the page. " * 20 + "\n\nA line with **bold left open and {{a_mark}}.\n\n<!-- new page -->\n\nFew words.\n\n"
                           "<!-- new page -->\n\n## The last heading\n\nEnd.\n", encoding="utf-8")
            r2 = subprocess.run([sys.executable, str(Path(__file__).resolve()), str(bad), "--open"], capture_output=True, text=True, env=env)
            tests.append(("markup left in the words and a page nearly empty are each found, the tool then ends with code 1, and the page is not opened",
                          r2.returncode == 1 and "markup that was not turned into type" in r2.stdout and "page 2 is nearly empty" in r2.stdout
                          and "bad.html" not in seen.read_text() and "Not opened" in r2.stdout))
            two = [["A heading", "| A | B |".replace("|", "").strip(), "one 1"], ["two 2", "The end of it all and some more words"]]
            html2 = "<h2>A heading</h2><table class=\"keep\"><thead><tr><th>A</th><th>B</th></tr></thead><tr><td>one</td><td>1</td></tr><tr><td>two</td><td>2</td></tr></table><h2>Lost</h2>"
            pr2, _, _ = text_check(two, html2)
            tests.append(("a short table split over two pages, and a heading that did not reach the PDF, are found",
                          any("is split over pages 1 and 2" in x for x in pr2) and any("\"Lost\" is not in the words" in x for x in pr2)))
            pr3, _, _ = text_check([["Some words", "A heading"], ["what it heads"]], "<h2>A heading</h2>")
            tests.append(("a heading left as the last line of a page is found", any("page 1 ends with the heading" in x for x in pr3)))
            (Path(d) / "other.pdf").write_bytes(b"%PDF-1.4 not a pdf this tool made")
            tests.append(("a PDF that cannot be read back is said to be unchecked, not passed", pdf_pages(Path(d) / "other.pdf") is None))
            if can and pics:                       # byte 25 of a PNG is its colour type: 6 is colour with transparency
                tests.append(("the pictures have a white page, not a see-through one (unreadable in a viewer that shows it on black)", pics[0].read_bytes()[25] != 6))
    for name, ok in tests:
        print(("ok       " if ok else "PROBLEM  ") + name)
    good = all(ok for _, ok in tests)
    print("self-test:", "the text is turned into pages as it should be" if good else "THE SELF-TEST FAILED")
    return 0 if good else 1


def main():
    if "--self-test" in sys.argv[1:]:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--out")
    ap.add_argument("--paper", default="Letter", choices=["Letter", "A4"])
    ap.add_argument("--title")
    ap.add_argument("--footer", default="", help="a line printed at the foot of every page, with the page number")
    ap.add_argument("--compact", action="store_true", help="smaller type for a long report: text 9.5 pt, tables 8.5 pt")
    ap.add_argument("--figure-width", type=int, default=100, help="width of pictures as a percentage of the text width (60 to 100)")
    ap.add_argument("--read", action="store_true", help="FILE is a PDF this tool printed before: check its pages by their words only, print nothing again")
    ap.add_argument("--open", action="store_true", help="a finished report for the lead: open its web page in the browser once it prints without a problem")
    a = ap.parse_args()
    src = Path(a.file)
    if not src.is_file():
        print(f"No file at {src}."); return 2
    if a.read:
        pdf, html_file = src.with_suffix(".pdf"), src.with_suffix(".html")
        if not pdf.is_file() or not html_file.is_file():
            print(f"--read needs {pdf.name} and {html_file.name} side by side, as this tool wrote them."); return 2
        return report_text(pdf, html_file, a.footer)
    pdf = Path(a.out) if a.out else src.with_suffix(".pdf")
    html_file = pdf.with_suffix(".html")
    bases = [src.resolve().parent] + [p for p in src.resolve().parents if (p / "AGENTS.md").exists()][:1]      # beside the text, then the project folder
    if not 60 <= a.figure_width <= 100:
        print("--figure-width must be between 60 and 100."); return 2
    extra = ("body{font-size:9.5pt;line-height:1.4}table{font-size:8.5pt}h2{margin-top:12pt}" if a.compact else "") + (
        f"figure img{{width:{a.figure_width}%;margin:0 auto}}" if a.figure_width != 100 else "")
    project = bases[1] if len(bases) > 1 else bases[0]
    text = src.read_text(encoding="utf-8")
    html_file.write_text(page(text, a.title or src.stem, bases, extra, {"name": project.name, "pdf": pdf.name, "footer": a.footer}), encoding="utf-8")
    try:
        import playwright  # noqa: F401
    except ImportError:
        print(f"Wrote {html_file}. No PDF: playwright is not installed in this Python (templates/requirements.txt).")
        return 1
    pictures = pdf.with_name(pdf.stem + "-pages")
    if pictures.exists():                              # the pictures of an earlier printing would be mistaken for this one's
        for old in pictures.glob("page-*.png"):
            old.unlink()
    sys.path.insert(0, str(TOOLS))
    import kit_common
    plain_problems, plain_notes = kit_common.plain_notes(src.read_text(encoding="utf-8"))
    for x in plain_problems + plain_notes:             # AGENTS.md, "Everything a person reads is in plain words"; a note here stops nothing
        print(f"PLAIN    {x}")
    n, made = print_pdf(html_file, pdf, a.paper, pictures, a.footer)
    print(f"Wrote {pdf.name}: {n} pages" + (f", and {made} pictures in {pictures.name}/. Look at every one, where your software can show a picture "
                                             "safely (AGENTS.md, \"Looking at a picture can end the session\")." if made else
                                             ". No picture of the pages could be made on this computer: open the PDF and look at each page."))
    code = report_text(pdf, html_file, a.footer)
    if a.open:
        if code:
            print("Not opened: put the problems above right, then print again with --open.")
        elif not webbrowser.open(html_file.resolve().as_uri()):
            print(f"No browser could be opened here: give the lead the link to {html_file}.")
        else:
            print(f"Opened {html_file.name} in the browser. Give the lead the links to it and to {pdf.name}.")
    return code


def report_text(pdf, html_file, footer=""):
    """Write NAME-pages/pages.txt (the words of each page, and what the check of the words found) and print the result."""
    pages = pdf_pages(pdf)
    folder = pdf.with_name(pdf.stem + "-pages")
    if pages is None:
        print("The words of the pages could not be read back from the PDF, so the pages were not checked by their text. Look at them.")
        return 0
    problems, notes, text = text_check(pages, html_file.read_text(encoding="utf-8"), footer)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "pages.txt").write_text(text, encoding="utf-8")
    print(f"The pages as text: {folder.name}/pages.txt ({len(problems)} problem{'s' if len(problems) != 1 else ''}, {len(notes)} note{'s' if len(notes) != 1 else ''}). "
          "This is the check to use where the pictures cannot be looked at; it does not see widths, pictures or the size of type.")
    for x in problems:
        print(f"PROBLEM  {x}")
    for x in notes:
        print(f"NOTE     {x}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
