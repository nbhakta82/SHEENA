#!/usr/bin/env python3
"""The starters a project has made its own, set beside the kit's starters as they now are.

    python tools/starters.py                  each of the project's files that began as a starter: the same as the starter,
                                              or how far it has moved from it; and the tests of the starter's dashboard
                                              check that the project's own check lacks
    python tools/starters.py changed OLD      what changed in each starter between two drafts. OLD is the templates/ folder
                                              of the draft the project comes from, kept before the move
                                              (playbooks/upgrade.md). For every starter that differs: the project's file
                                              made from it, whether that file is still the old starter unchanged, and the
                                              change itself, written to work/starters-diff/NAME.diff to be read and
                                              brought into the project's file
    python tools/starters.py --self-test

A project's dashboard builder, page template, checks, workbook and methods builders begin as copies of files in
templates/ and are then the project's own: a move to a newer draft replaces templates/ and never those copies
(playbooks/upgrade.md, "Starters the project has made its own"). So the copies fall behind without a word: in one
project the dashboard's template and check dated from an early starter through three moves, and five faults that the
current starter's tests catch reached the published page. This tool says where each copy stands. The full check
(tools/check.py --full) prints a note while the project's dashboard check lacks tests the current starter has
(kit_common.starter_notes). Nothing is changed by this tool: bringing a change in is an edit of the project's own
file, checked and saved like any other.

Uses only the Python standard library.
"""
import difflib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_common as k  # noqa: E402

ROOT = k.ROOT


def lines_missing(starter, own):
    """How many of the starter's lines (blank lines and comments left out) the project's copy does not hold."""
    have = {x.strip() for x in own.splitlines()}
    want = [x.strip() for x in starter.splitlines() if x.strip() and not x.strip().startswith(("#", "//"))]
    return sum(1 for x in want if x not in have), len(want)


def report(root=None):
    root = Path(root or ROOT)
    out = []
    for name, place in k.STARTERS.items():
        s, f = root / "templates" / name, root / place
        if not s.is_file():
            continue
        if not f.is_file():
            out.append(f"{place}: the project has no such file (starter: templates/{name})")
            continue
        a, b = s.read_text(encoding="utf-8", errors="replace"), f.read_text(encoding="utf-8", errors="replace")
        if a == b:
            out.append(f"{place}: the same as the starter templates/{name}")
        elif name.endswith(".md") and not name.endswith("-template.md"):      # a page the project fills in: differing from its starter is its purpose
            out.append(f"{place}: filled in by the project (starter: templates/{name}); what changed in the starter between two drafts: starters.py changed OLD")
        else:
            n, of = lines_missing(a, b)
            out.append(f"{place}: the project's own; {n} of the starter's {of} lines are not in it (templates/{name})")
    lacking, total = k.starter_tests_lacking(root)
    if lacking:
        out.append(f"NOTE  {k.STARTERS['dashboard-check.py']} lacks {len(lacking)} of the {total} tests of the starter templates/dashboard-check.py. "
                   "Each is known by the words its message begins with:")
        out += [f"        \"{x[:90]}\"" for x in lacking]
    return out


def changed(old, root=None):
    """For each starter that differs between OLD (the templates/ of the draft before) and templates/ now: one line,
    and the change written to work/starters-diff/NAME.diff."""
    root, old = Path(root or ROOT), Path(old)
    new = root / "templates"
    out_dir = root / "work" / "starters-diff"
    names = sorted({p.relative_to(new).as_posix() for p in new.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
                   | {p.relative_to(old).as_posix() for p in old.rglob("*") if p.is_file() and "__pycache__" not in p.parts})
    out = []
    for name in names:
        a, b = old / name, new / name
        was = a.read_text(encoding="utf-8", errors="replace") if a.is_file() else None
        now = b.read_text(encoding="utf-8", errors="replace") if b.is_file() else None
        if was == now:
            continue
        place = k.STARTERS.get(name)
        own = (root / place) if place else None
        if was is None:
            out.append(f"templates/{name}: new in this draft" + (f"; a project gets it as {place}" + ("" if own.is_file() else " (this project has none: playbooks/upgrade.md, step 4)") if place else ""))
            continue
        if now is None:
            out.append(f"templates/{name}: no longer in the kit")
            continue
        diff = list(difflib.unified_diff(was.splitlines(), now.splitlines(), f"{name} (the draft before)", f"{name} (this draft)", lineterm="", n=2))
        out_dir.mkdir(parents=True, exist_ok=True)
        target = out_dir / (name.replace("/", "__") + ".diff")
        target.write_text("\n".join(diff) + "\n", encoding="utf-8")
        plus, minus = sum(1 for x in diff if x.startswith("+") and not x.startswith("+++")), sum(1 for x in diff if x.startswith("-") and not x.startswith("---"))
        table = k.STARTER_TABLES.get(name)
        if table and name.endswith(".csv"):
            head = lambda t: [c.strip() for c in t.splitlines()[0].split(",")] if t.strip() else []      # noqa: E731
            mine = head((root / table).read_text(encoding="utf-8-sig", errors="replace")) if (root / table).is_file() else None
            added = [c for c in head(now) if c not in (mine if mine is not None else head(was))]
            where = (f"the project has no {table}" if mine is None else
                     f"{table} lacks the column{'s' if len(added) != 1 else ''} {', '.join(added)}: add {'them' if len(added) != 1 else 'it'} to the project's table"
                     if added else f"{table} already has every column of the new starter")
        elif table:
            where = f"{table} is the project's own: bring in the lines that are new"
        elif name.endswith("-columns.md"):
            where = "a page that describes a table's columns: read what changed"
        elif name.startswith("forms/"):
            where = "a form's starter: a form already written in reports/forms/ stays as it is; one written from now on starts from the new starter"
        elif not place:
            where = "placed by hand in a project (a check, an engine): find the project's file that began from it"
        elif not own.is_file():
            where = f"the project has no {place}"
        elif own.read_text(encoding="utf-8", errors="replace") == was:
            where = f"{place} is still the old starter, unchanged: replace it with the new one"
        elif own.read_text(encoding="utf-8", errors="replace") == now:
            where = f"{place} is already the new starter"
        elif name.endswith(".md") and k.is_signed(own.read_text(encoding="utf-8", errors="replace")):
            where = (f"{place} is a page the lead has signed: a row added now changes a signed page and puts the signature out of date. "
                     "Leave it as it is, and bring the new rows in when that gate is next signed (or now, if the lead decides to sign again)")
        else:
            where = f"{place} is the project's own: read the change and bring into it what it needs"
        out.append(f"templates/{name}: {plus} lines added, {minus} taken out ({target.relative_to(root).as_posix()}). {where}")
    return out


def self_test():
    import tempfile
    t = Path(tempfile.mkdtemp(prefix="sheena-starters-"))
    for d in ("templates", "before", "dashboard", "checks/full", "reports"):
        (t / d).mkdir(parents=True)
    check = ('def browser_check():\n    bad = []\n    bad.append(f"{where}: the footer takes more than one line at 1440 px")\n'
             '    bad.append(f"{where}: \'Save image\' splits the word Version from its number")\n    return bad\n')
    (t / "templates/dashboard-check.py").write_text(check)
    (t / "before/dashboard-check.py").write_text(check.replace('    bad.append(f"{where}: \'Save image\' splits the word Version from its number")\n', ""))
    (t / "checks/full/30_dashboard.py").write_text((t / "before/dashboard-check.py").read_text())
    (t / "templates/dashboard-build.py").write_text("TITLE = 'x'\n# a comment\nprint(TITLE)\n")
    (t / "before/dashboard-build.py").write_text("TITLE = 'x'\n# a comment\nprint(TITLE)\n")
    (t / "dashboard/build.py").write_text("TITLE = 'Mine'\nprint(TITLE)\n")
    (t / "templates/release.md").write_text("new row\n"); (t / "before/release.md").write_text("old row\n"); (t / "reports/release.md").write_text("mine\n")
    (t / "templates/structure.md").write_text("| Item | Decision |\n| New row | |\n"); (t / "before/structure.md").write_text("| Item | Decision |\n")
    (t / "reports/structure.md").write_text("| Item | Decision |\n\nApproved by: A. Lead  Date: 2026-12-01\n")
    (t / "templates/engine-cohort.py").write_text("a = 2\n"); (t / "before/engine-cohort.py").write_text("a = 1\n")
    (t / "templates/new-table.csv").write_text("a,b\n")
    (t / "templates/findings-register.csv").write_text("n,finding,plain,status\n"); (t / "before/findings-register.csv").write_text("n,finding,status\n")
    (t / "reports/findings-register.csv").write_text("n,finding,status\n1,x,open\n")
    (t / "templates/forms").mkdir(); (t / "before/forms").mkdir()
    (t / "templates/forms/gate4.json").write_text("{}\n"); (t / "before/forms/gate4.json").write_text("{ }\n")
    rep, ch = report(t), changed(t / "before", t)
    tests = [("a project's copy is said to be its own, with how many of the starter's lines it lacks",
              any(x.startswith("dashboard/build.py: the project's own; 1 of the starter's 2 lines") for x in rep)),
             ("a dashboard check that lacks a test of the current starter is noted, with the test",
              any(x.startswith("NOTE") and "lacks 1 of the 2 tests" in x for x in rep) and any("splits the word Version" in x for x in rep)
              and k.starter_notes(t) and not k.starter_notes(t / "none")),
             ("between two drafts: a starter that did not change is not listed; one that did is, with the change kept to be read",
              not any("dashboard-build.py" in x for x in ch) and any(x.startswith("templates/dashboard-check.py: 1 lines added, 0 taken out") for x in ch)
              and "+    bad.append" in (t / "work/starters-diff/dashboard-check.py.diff").read_text()),
             ("a copy that is still the old starter is to be replaced; one the project changed is to be read and merged; one placed by hand is said to be",
              any("30_dashboard.py is still the old starter, unchanged: replace it" in x for x in ch)
              and any("reports/release.md is the project's own" in x for x in ch)
              and any("reports/structure.md is a page the lead has signed" in x for x in ch) and any("engine-cohort.py" in x and "placed by hand" in x for x in ch)),
             ("a starter new in this draft is named", any(x.startswith("templates/new-table.csv: new in this draft") for x in ch)),
             ("a table whose starter gained a column is said to lack it; a form's starter is said to change only forms written from now on",
              any("reports/findings-register.csv lacks the column plain" in x for x in ch) and any("forms/gate4.json" in x and "from now on" in x for x in ch))]
    (t / "checks/full/30_dashboard.py").write_text(check)
    tests.append(("once the project's check holds the starter's tests, nothing is noted", k.starter_notes(t) == []))
    import shutil
    shutil.rmtree(t, ignore_errors=True)
    for name, ok in tests:
        print(("ok       " if ok else "PROBLEM  ") + name)
    good = all(ok for _, ok in tests)
    print("self-test:", "starters are set beside the project's copies as they should be" if good else "THE SELF-TEST FAILED")
    return 0 if good else 1


def main():
    args = sys.argv[1:]
    if "--self-test" in args:
        return self_test()
    if args and args[0] in ("-h", "--help"):
        print(__doc__); return 0
    if args and args[0] == "changed":
        if len(args) < 2 or not Path(args[1]).is_dir():
            print("python tools/starters.py changed OLD: OLD is the templates/ folder of the draft the project comes from."); return 2
        lines = changed(args[1])
        print("\n".join(lines) if lines else "No starter differs between the two drafts.")
        return 0
    if args:
        print(__doc__); return 2
    print("\n".join(report()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
