#!/usr/bin/env python3
"""Is a page in plain words for the person who will read it? Run it on anything written for a person before it is
shown or sent: a summary, a report the lead signs, questions to a colleague, a letter, the text of an email.

    python tools/plain.py reports/summary-for-anna.md [more files ...]
    python tools/plain.py --self-test

It reads the running text of each page (paragraphs, lists and headings) and leaves alone what is not read as
sentences: tables, code, web addresses, and any section whose heading says it is technical ("Technical detail",
"Appendix", "Where in the files"), which is where names from the code, file names and line numbers belong. It says:

  PROBLEM  a name from the code in the running text (a name with an underscore, a file name, a line number, a
           function, text in backticks): say what it is or does, and keep the name in a table or a technical section
  NOTE     an abbreviation that is never written out on the page (give it in full the first time:
           "quality-adjusted life-year (QALY)"), and a sentence of more than 40 words

It ends with code 1 while a problem stands. The notes are for you to judge: a page for health economists may leave
"QALY" as it is; a page for a patient group may not. tools/print_pages.py runs the same test on every page it prints,
and tools/fillable_pdf.py check on questions for a colleague. The rule is in AGENTS.md, "Everything a person reads is
in plain words". Uses only the Python standard library.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_common as k  # noqa: E402


def check(path):
    problems, notes = k.plain_notes(Path(path).read_text(encoding="utf-8", errors="replace"))
    for x in problems:
        print(f"PROBLEM  {path}, {x}")
    for x in notes:
        print(f"NOTE     {path}, {x}")
    if not problems and not notes:
        print(f"{path}: plain words; nothing found.")
    return problems


def self_test():
    import tempfile
    d = Path(tempfile.mkdtemp(prefix="sheena-plain-"))
    good, bad = d / "good.md", d / "bad.md"
    good.write_text("# For the author\n\nWe ran the model again with your price. Each treated patient then costs 400 dollars more a year.\n\n"
                    "| Where | File |\n|---|---|\n| The price | inputs/parameters.csv |\n", encoding="utf-8")
    bad.write_text("# For the author\n\nThe setting p_relapse_y1 in engine/model.py is 0.2.\n", encoding="utf-8")
    import subprocess
    r1 = subprocess.run([sys.executable, __file__, str(good)], capture_output=True, text=True)
    r2 = subprocess.run([sys.executable, __file__, str(bad)], capture_output=True, text=True)
    tests = [("a plain page passes, with the file named in a table", r1.returncode == 0 and "nothing found" in r1.stdout),
             ("a page with names from the code in its text is refused, naming them", r2.returncode == 1 and "p_relapse_y1" in r2.stdout and "model.py" in r2.stdout)]
    for name, ok in tests:
        print(("ok       " if ok else "PROBLEM  ") + name)
    good_all = all(ok for _, ok in tests)
    print("self-test:", "pages are read for plain words as they should be" if good_all else "THE SELF-TEST FAILED")
    return 0 if good_all else 1


def main():
    args = sys.argv[1:]
    if "--self-test" in args:
        return self_test()
    if not args or args[0] in ("-h", "--help"):
        print(__doc__); return 0 if args else 2
    found = []
    for a in args:
        found += check(a)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
