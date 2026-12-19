#!/usr/bin/env python3
"""Find and copy the files of a legacy model without losing or changing anything.

    python tools/legacy_files.py inventory FOLDER --out reference/inventory.csv [--name "Main*.R" --name "*.trex"]
                                                  [--skip zout --skip zerror] [--depth 12] [--hash-up-to-mb 50]
    python tools/legacy_files.py copy SOURCE legacy/NAME [--manifest FILE] [--name "*.R"] [--skip zout]
    python tools/legacy_files.py move legacy/OLD legacy/NEW --record reference/legacy-moves.csv
    python tools/legacy_files.py refs [--show]
    python tools/legacy_files.py --self-test

inventory  lists every file under FOLDER (or only those matching --name) with its size, the date it was last changed and,
           for files up to the size given, its SHA-256. Copies of the same file anywhere in the tree get the same group
           number, whatever their folder is called, so the versions of a model can be told apart and counted. The dates
           are kept because they show which code was there when which output was written. Nothing is copied or changed.
           --skip leaves out folders by name (folders of thousands of job logs can stall a network drive); --depth limits
           how deep it goes, and the command says so if any folder was too deep to be entered. Files larger than
           --hash-up-to-mb are listed with size and date only and get no group. Without --name every file is listed:
           use that, with --hash-up-to-mb 0, for the folders of outputs, whose dates matter.

copy       copies a file or a folder and then proves the copy: the size must equal the source's, and the SHA-256 of the
           copy must equal the SHA-256 of the source read a second time. A copy from a network or cloud drive can stop
           early without any error; this is how that is caught. A file that fails is tried again (3 times), then reported.
           Each file's path, size, SHA-256, source and source date go into the manifest: manifest.csv in the folder
           copied to (beside the copy, for a single file), so each destination has its own. To keep one list for the
           whole of legacy/, give every copy --manifest legacy/manifest.csv. The copies keep the source's
           dates and are made read-only: files in legacy/ are never edited.

move       moves a file or folder inside legacy/, only when the lead asks for the originals to be tidied (playbooks/
           route-legacy.md, "Tidying the originals"). Nothing is opened for writing: each file's SHA-256 is taken before,
           the move is a rename, and each file's SHA-256 is taken again at its new place and must be the same. It refuses
           if the new place exists already, and checks afterwards that the new place has exactly the name asked for (a
           synchronised folder can rename a folder that was moved or remade, for example to "NAME 2"). Each file's old
           and new path, size and SHA-256 go into the record.

refs       checks every file-and-line reference to the legacy code ("0Pars.R:21", "Main.R:10-14") in the project's tables
           and reports (inputs/, reference/, reports/, decisions.md) against the files in legacy/: the line must exist
           and hold something; in inputs/parameters.csv the quoted line must stand on the line named; in
           reference/publication/published-inputs.csv the numbers of `code_value` must stand on the lines of
           `code_location`. A reference typed from memory goes wrong without anyone seeing it; the full check
           (tools/check.py --full) runs this too. --show lists every reference with the line it points to, to read once.

Read large result files from a local copy made this way, not across the network, and check the number of rows of every
table you read against the number it should have.
Uses only the Python standard library.
"""
import argparse
import csv
import datetime
import fnmatch
import hashlib
import os
import shutil
import stat
import sys
from pathlib import Path


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def changed(path):
    return datetime.datetime.fromtimestamp(os.stat(path).st_mtime).isoformat(timespec="seconds")


def walk(top, names, skip, depth, not_entered=None):
    """Files under top, in a fixed order. names: patterns a file name must match (any); skip: folder names left out.
    Folders deeper than `depth` are not entered; they are added to the list not_entered, so the caller can say so."""
    top = Path(top)
    if top.is_file():
        yield top
        return
    for folder, dirs, files in os.walk(top):
        here = Path(folder)
        level = len(here.relative_to(top).parts)
        if level >= depth and not_entered is not None:
            not_entered += [str((here / d).relative_to(top)) for d in dirs]
        dirs[:] = sorted(d for d in dirs if not any(fnmatch.fnmatch(d, s) for s in skip)) if level < depth else []
        for name in sorted(files):
            if name == ".DS_Store" or (names and not any(fnmatch.fnmatch(name, n) for n in names)):
                continue
            yield here / name


def inventory(a):
    top = Path(a.folder)
    if not top.exists():
        print(f"{top} cannot be reached."); return 1
    rows, groups, unread, not_entered = [], {}, 0, []
    for p in walk(top, a.name, a.skip, a.depth, not_entered):
        try:
            size = os.stat(p).st_size
            digest = sha256(p) if size <= a.hash_up_to_mb * 1e6 else ""
            rows.append({"path": str(p.relative_to(top)) if top.is_dir() else p.name, "bytes": size, "changed": changed(p), "sha256": digest})
        except OSError as err:
            unread += 1
            rows.append({"path": str(p), "bytes": "", "changed": "", "sha256": f"NOT READ: {err}"})
    for r in rows:
        if r["sha256"] and not r["sha256"].startswith("NOT READ"):
            groups.setdefault(r["sha256"], []).append(r)
    numbered = {d: i for i, d in enumerate(sorted(groups, key=lambda d: min(x["path"] for x in groups[d])), start=1)}
    for r in rows:
        r["same_content_group"] = numbered.get(r["sha256"], "")
        r["copies"] = len(groups.get(r["sha256"], [])) or ""
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["path", "bytes", "changed", "sha256", "same_content_group", "copies"])
        w.writeheader(); w.writerows(rows)
    repeated = sum(1 for g in groups.values() if len(g) > 1)
    print(f"{len(rows)} files listed in {out}; {len(groups)} different contents among the {sum(len(g) for g in groups.values())} files read in full; "
          f"{repeated} contents appear in more than one place; {sum(1 for r in rows if r['sha256'] == '')} files listed by size and date only "
          + ("(--hash-up-to-mb 0: no file was read)" if not a.hash_up_to_mb else f"(larger than {a.hash_up_to_mb:g} MB)") + f"; {unread} could not be read.")
    if not_entered:
        print(f"NOT SEARCHED: {len(not_entered)} folders lie deeper than {a.depth} levels and were not entered, for example {not_entered[0]}. "
              "Files in them are not listed. Run again with a larger --depth, or on those folders.")
    if a.skip:
        print("Left out by name: folders called " + ", ".join(a.skip) + ".")
    return 1 if unread else 0


def copy_one(src, dst, copier=shutil.copy2):
    """Copy and prove it. Returns (sha256, bytes) or raises OSError after three failed tries."""
    last = ""
    for _ in range(3):
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists():
            os.chmod(dst, stat.S_IWUSR | stat.S_IRUSR)
        copier(src, dst)
        size = os.stat(src).st_size
        if os.stat(dst).st_size != size:
            last = f"the copy has {os.stat(dst).st_size} bytes, the source {size}"
            continue
        a, b = sha256(src), sha256(dst)
        if a != b:
            last = "the copy and the source read a second time have different contents"
            continue
        os.chmod(dst, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        return b, size
    try:
        dst.unlink()                                   # a wrong copy is not left behind
    except OSError:
        pass
    raise OSError(f"{src}: not copied correctly after 3 tries ({last})")


def copy(a, copier=shutil.copy2):
    src_top, dst_top = Path(a.source), Path(a.dest)
    if not src_top.exists():
        print(f"{src_top} cannot be reached."); return 1
    manifest = Path(a.manifest) if a.manifest else (dst_top if src_top.is_dir() else dst_top.parent) / "manifest.csv"
    rows, failed = [], []
    for p in walk(src_top, a.name, a.skip, a.depth):
        rel = p.relative_to(src_top) if src_top.is_dir() else Path(p.name)
        target = dst_top / rel if src_top.is_dir() else (dst_top / p.name if dst_top.is_dir() or not dst_top.suffix else dst_top)
        try:
            digest, size = copy_one(p, target, copier)
            rows.append({"file": str(target), "bytes": size, "sha256": digest, "source": str(p), "source_changed": changed(p),
                         "copied": datetime.datetime.now().astimezone().isoformat(timespec="seconds")})
        except OSError as err:
            failed.append(str(err))
    manifest.parent.mkdir(parents=True, exist_ok=True)
    new = not manifest.exists()
    with manifest.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["file", "bytes", "sha256", "source", "source_changed", "copied"])
        if new:
            w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} files copied and proved equal to their sources ({sum(r['bytes'] for r in rows) / 1e6:.1f} MB); listed in {manifest}.")
    for x in failed:
        print("PROBLEM:", x)
    return 1 if failed else 0


def move(a):
    src, dst = Path(a.source), Path(a.dest)
    if not src.exists():
        print(f"{src} does not exist."); return 1
    if dst.exists():
        print(f"Not moved: {dst} exists already. Choose a new name; nothing is merged or overwritten."); return 1
    if "legacy" not in src.resolve().parts or "legacy" not in dst.resolve().parent.parts + (dst.resolve().parent.name,):
        print("Not moved: both places must be inside a legacy/ folder (this command only tidies the originals)."); return 1
    is_dir = src.is_dir()                               # asked once: after the move, src no longer exists
    files = list(walk(src, [], [], 64)) if is_dir else [src]
    before = {(p.relative_to(src) if is_dir else Path(p.name)): (sha256(p), os.stat(p).st_size) for p in files}
    dst.parent.mkdir(parents=True, exist_ok=True)
    os.rename(src, dst)
    names = [q.name for q in dst.parent.iterdir()]
    if dst.name not in names:
        print(f"PROBLEM: after the move there is no {dst.name} in {dst.parent} (found: {', '.join(sorted(names))}). A synchronising "
              "service may have renamed it; find it, and tell the lead before going on."); return 1
    rows, bad = [], []
    when = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    for rel, (digest, size) in sorted(before.items()):
        new = dst / rel if is_dir else dst
        if not new.exists() or sha256(new) != digest:
            bad.append(str(rel))
        rows.append({"old": str(src / rel if is_dir else src), "new": str(new), "bytes": size, "sha256": digest,
                     "same_after_move": "yes" if str(rel) not in bad else "NO", "moved": when})
    record = Path(a.record)
    record.parent.mkdir(parents=True, exist_ok=True)
    new_file = not record.exists()
    with record.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["old", "new", "bytes", "sha256", "same_after_move", "moved"])
        if new_file:
            w.writeheader()
        w.writerows(rows)
    if bad:
        print(f"PROBLEM: {len(bad)} files differ or are missing after the move (first: {bad[:5]}). Listed in {record}. Tell the lead."); return 1
    print(f"{len(rows)} files moved from {src} to {dst}, each the same before and after (SHA-256); listed in {record}. "
          "Record the lead's request in decisions.md.")
    return 0


# files a reference to "file:line" can point into: code, and models kept as text (a TreeAge tree is XML)
CODE = (".r", ".py", ".sas", ".do", ".m", ".cpp", ".c", ".h", ".f90", ".jl", ".sh", ".txt", ".ado", ".stan", ".bug", ".trex", ".xml", ".rmd", ".qmd", ".bas", ".vb", ".sql")
SKIP_REFS = ("reports/from-lead/", "reports/forms/", "reference/inventory.csv", "reports/validation/work/")


def legacy_lines(root):
    """{file name: [(path within the project, its lines)]} for every code file under legacy/ (copies of one name are all kept)."""
    out = {}
    top = Path(root) / "legacy"
    if top.is_dir():
        for f in sorted(top.rglob("*")):
            if f.is_file() and f.suffix.lower() in CODE:
                try:
                    out.setdefault(f.name, []).append((f.relative_to(root).as_posix(), f.read_text(encoding="utf-8", errors="replace").splitlines()))
                except OSError:
                    pass
    return out


def references(root):
    """Every reference NAME:LINE or NAME:FROM-TO to a file found in legacy/, in the project's tables and reports:
    [(file it is written in, row or line number there, name, from, to)]."""
    import re
    root = Path(root)
    names = legacy_lines(root)
    if not names:
        return [], names
    pat = re.compile(r"(?<![\w./])(" + "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)) + r"):(\d+)(?:\s*[-–]\s*(\d+))?")
    found = []
    files = [root / "decisions.md"] + [f for d in ("inputs", "reference", "reports") for f in sorted((root / d).rglob("*")) if f.suffix.lower() in (".csv", ".md")]
    for f in files:
        rel = f.relative_to(root).as_posix() if f.exists() else ""
        if not f.is_file() or any(rel.startswith(s) for s in SKIP_REFS) or f.stat().st_size > 2_000_000:
            continue
        for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for m in pat.finditer(line):
                found.append((rel, i, m.group(1), int(m.group(2)), int(m.group(3) or m.group(2))))
    return found, names


def reference_problems(root):
    """The references that point nowhere or to something else, in words (empty when all hold), and how many were checked."""
    import re
    root = Path(root)
    found, names = references(root)
    problems = []
    squeeze = lambda s: re.sub(r"\s+", " ", s).strip()      # noqa: E731

    def text(name, a, b):
        """The lines a to b of each copy of the file that has them."""
        return [squeeze(" ".join(lines[a - 1:b])) for _, lines in names.get(name, []) if 1 <= a <= b <= len(lines)]

    for rel, i, name, a, b in found:
        got = text(name, a, b)
        if not got:
            longest = max(len(lines) for _, lines in names[name])
            problems.append(f"{rel}, line {i}: {name}:{a}{'-' + str(b) if b != a else ''} does not exist ({name} has {longest} lines)")
        elif not any(got):
            problems.append(f"{rel}, line {i}: {name}:{a}{'-' + str(b) if b != a else ''} is an empty line")
    loc = re.compile(r"^\s*(.+?):(\d+)(?:\s*[-–]\s*(\d+))?\s*$")
    par = root / "inputs" / "parameters.csv"
    n_quotes = 0
    if par.exists():
        for r in csv.DictReader(par.open(newline="", encoding="utf-8")):
            m = loc.match(r.get("location") or "")
            q = squeeze(r.get("quote") or "")
            if not (m and q and m.group(1) in names):
                continue
            n_quotes += 1
            got = text(m.group(1), int(m.group(2)), int(m.group(3) or m.group(2)))
            if got and not any(q in g for g in got):
                problems.append(f"inputs/parameters.csv, {r.get('name')}: the quoted line is not at {r['location']} (there: \"{got[0][:80]}\")")
    pub = root / "reference" / "publication" / "published-inputs.csv"
    if pub.exists():
        for r in csv.DictReader(pub.open(newline="", encoding="utf-8")):
            m = loc.match(r.get("code_location") or "")
            v = (r.get("code_value") or "").strip()
            if not (m and m.group(1) in names and v and re.fullmatch(r"[\d.,;\s%eE+-]+", v)):
                continue
            n_quotes += 1
            got = text(m.group(1), int(m.group(2)), int(m.group(3) or m.group(2)))
            missing = [x for x in re.findall(r"\d[\d.]*(?:[eE][+-]?\d+)?", v.replace(",", "")) if got and not any(re.search(r"(?<![\d.])" + re.escape(x.rstrip(".")) + r"(?!\d)", g) for g in got)]
            if missing:
                hint = ""
                for x in missing:                      # 3.5 where the code has 0.035: the same value in another unit
                    for y in (float(x) / 100, float(x) * 100):
                        seen = f"{y:.10g}"
                        if any(re.search(r"(?<![\d.])" + re.escape(seen) + r"(?!\d)", g) for g in got):
                            hint = (f". The line holds {seen}: write code_value as the code has it ({seen}) and say in the note how the paper "
                                    f"writes it ({x}{'%' if y < float(x) else ''})")
                problems.append(f"reference/publication/published-inputs.csv, {r.get('input')}: {', '.join(missing)} is not at {r['code_location']} (there: \"{got[0][:80]}\"){hint}")
    return problems, len(found), n_quotes


def refs(a):
    root = Path(getattr(a, "root", None) or ".").resolve()
    found, names = references(root)
    if not names:
        print("No files under legacy/ of a kind a reference can point into (" + ", ".join(CODE) + "): nothing to check.")
        return 0
    if getattr(a, "show", False):
        for rel, i, name, x, y in found:
            lines = [ln for _, lns in names[name] for ln in lns[x - 1:y]][: (y - x + 1)]
            print(f"{rel}:{i}  {name}:{x}{'-' + str(y) if y != x else ''}  |  {' / '.join(s.strip() for s in lines)[:150] if lines else '(no such line)'}")
    problems, n, q = reference_problems(root)
    for p in problems:
        print("PROBLEM:", p)
    print(f"{n} references to lines of the legacy code checked; {q} of them with the value or the quoted line; {len(problems)} do not hold.")
    return 1 if problems else 0


def self_test():
    import tempfile
    from types import SimpleNamespace as NS
    tmp = Path(tempfile.mkdtemp(prefix="sheena-files-test-"))
    try:
        src = tmp / "share"
        for rel, text in (("HemoB/Rcode/Main.R", "x <- 1\n"), ("Rmodel/Rcode/Main.R", "x <- 1\n"), ("OtherName/Debug/Main.R", "x <- 2\n"),
                          ("HemoB/zout/job1.out", "log\n"), ("HemoB/Output/big.csv", "a\n" * 5000)):
            (src / rel).parent.mkdir(parents=True, exist_ok=True)
            (src / rel).write_text(text)
        tests = []
        inv = NS(folder=str(src), out=str(tmp / "inv.csv"), name=["Main.R"], skip=["zout"], depth=6, hash_up_to_mb=50)
        ok = inventory(inv) == 0
        rows = list(csv.DictReader((tmp / "inv.csv").open()))
        by = {r["path"]: r for r in rows}
        tests.append(("inventory finds the three copies of Main.R, in folders of any name", ok and len(rows) == 3))
        tests.append(("the two identical copies share a group, and the changed one does not",
                      by["HemoB/Rcode/Main.R"]["same_content_group"] == by["Rmodel/Rcode/Main.R"]["same_content_group"] != by["OtherName/Debug/Main.R"]["same_content_group"]))
        inv2 = NS(folder=str(src), out=str(tmp / "inv2.csv"), name=[], skip=["zout"], depth=6, hash_up_to_mb=50)
        inventory(inv2)
        tests.append(("a skipped folder is left out", not any("zout" in r["path"] for r in csv.DictReader((tmp / "inv2.csv").open()))))
        import contextlib
        import io
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            inventory(NS(folder=str(src), out=str(tmp / "inv3.csv"), name=["Main.R"], skip=[], depth=1, hash_up_to_mb=50))
        tests.append(("folders too deep to be entered are reported, not passed over in silence", "NOT SEARCHED" in said.getvalue()))
        cp = NS(source=str(src / "HemoB"), dest=str(tmp / "legacy" / "HemoB"), manifest=str(tmp / "legacy" / "manifest.csv"), name=[], skip=["zout"], depth=6)
        tests.append(("a good copy is accepted", copy(cp) == 0 and (tmp / "legacy/HemoB/Output/big.csv").read_text() == "a\n" * 5000))
        tests.append(("the copy is read-only and keeps the source's date",
                      not os.access(tmp / "legacy/HemoB/Rcode/Main.R", os.W_OK) and changed(tmp / "legacy/HemoB/Rcode/Main.R") == changed(src / "HemoB/Rcode/Main.R")))
        tests.append(("the manifest lists each file with its SHA-256", len(list(csv.DictReader((tmp / "legacy/manifest.csv").open()))) == 2))

        def stops_early(s, d):                       # a copy that stops part way and reports no error
            data = Path(s).read_bytes()
            Path(d).write_bytes(data[:len(data) // 13] if len(data) > 100 else data)
        cp2 = NS(source=str(src / "HemoB"), dest=str(tmp / "legacy2" / "HemoB"), manifest=str(tmp / "legacy2" / "manifest.csv"), name=[], skip=["zout"], depth=6)
        tests.append(("a copy that stops early is caught, and the wrong copy is not left behind",
                      copy(cp2, copier=stops_early) == 1 and not (tmp / "legacy2/HemoB/Output/big.csv").exists()))

        def flips(s, d):                             # the right size, the wrong contents
            data = bytearray(Path(s).read_bytes()); data[0] ^= 1; Path(d).write_bytes(bytes(data))
        cp3 = NS(source=str(src / "HemoB"), dest=str(tmp / "legacy3" / "HemoB"), manifest=str(tmp / "legacy3" / "manifest.csv"), name=[], skip=["zout"], depth=6)
        tests.append(("a copy of the right size with changed contents is caught", copy(cp3, copier=flips) == 1))
        lg = tmp / "proj" / "legacy"
        shutil.copytree(src / "HemoB", lg / "From share" / "HemoB")
        mv = NS(source=str(lg / "From share" / "HemoB"), dest=str(lg / "HemoB 2020"), record=str(tmp / "proj/reference/moves.csv"))
        r = move(mv)
        mrows = list(csv.DictReader((tmp / "proj/reference/moves.csv").open())) if (tmp / "proj/reference/moves.csv").exists() else []
        tests.append(("move: the originals move unchanged, each proved by SHA-256 and recorded", r == 0 and len(mrows) == 3
                      and all(x["same_after_move"] == "yes" for x in mrows) and (lg / "HemoB 2020/Rcode/Main.R").read_text() == "x <- 1\n"
                      and not (lg / "From share/HemoB").exists()))
        (lg / "Other").mkdir()
        tests.append(("move refuses a place that exists already", move(NS(source=str(lg / "HemoB 2020"), dest=str(lg / "Other"),
                                                                        record=str(tmp / "proj/reference/moves.csv"))) == 1
                      and (lg / "HemoB 2020").exists()))
        tests.append(("move refuses anything outside legacy/", move(NS(source=str(src / "OtherName"), dest=str(tmp / "elsewhere"),
                                                                     record=str(tmp / "m.csv"))) == 1 and (src / "OtherName").exists()))
        pr = tmp / "refs"
        for d in ("legacy/code", "inputs", "reference/publication", "reports"):
            (pr / d).mkdir(parents=True)
        (pr / "legacy/code/Pars.R").write_text("# pars\nn <- 20000\np_event <- 0.06\n\ndisc <- 0.035\n")
        cols = "name,value,location,quote\n"
        (pr / "inputs/parameters.csv").write_text(cols + "p_event,0.06,Pars.R:3,p_event <- 0.06\n")
        (pr / "reference/publication/published-inputs.csv").write_text("input,code_value,code_location\nDiscount rate,0.035,Pars.R:5\nPatients,\"20,000\",Pars.R:2\n")
        (pr / "reports/note.md").write_text("The rate is set at Pars.R:5 and the patients at Pars.R:2-3; see also Other.R:9.\n")
        tests.append(("refs: references that hold pass, and a file not in legacy/ is not taken for one", reference_problems(pr) == ([], 5, 3)))
        (pr / "reports/note.md").write_text("The rate is set at Pars.R:16 and nothing at Pars.R:4.\n")
        got = reference_problems(pr)[0]
        tests.append(("refs: a line that does not exist and an empty line are both caught", len(got) == 2 and "does not exist" in got[0] and "empty" in got[1]))
        (pr / "reports/note.md").write_text("")
        (pr / "inputs/parameters.csv").write_text(cols + "p_event,0.06,Pars.R:2,p_event <- 0.06\n")
        tests.append(("refs: a quoted line that stands on another line is caught", len(reference_problems(pr)[0]) == 1))
        (pr / "inputs/parameters.csv").write_text(cols)
        (pr / "reference/publication/published-inputs.csv").write_text("input,code_value,code_location\nDiscount rate,0.035,Pars.R:3\n")
        tests.append(("refs: a value that is not on the line named is caught (0.035 is not 0.06)", len(reference_problems(pr)[0]) == 1))
        (pr / "reference/publication/published-inputs.csv").write_text("input,code_value,code_location\nDiscount rate,3.5,Pars.R:5\n")
        got = reference_problems(pr)[0]
        tests.append(("refs: a percentage where the code holds a fraction is caught, and the message says how to write it",
                      len(got) == 1 and "The line holds 0.035" in got[0] and "(3.5%)" in got[0]))
        (pr / "reference/publication/published-inputs.csv").unlink()
        (pr / "legacy/tree").mkdir(parents=True)
        (pr / "legacy/tree/Model.trex").write_text("<Tree>\n<Variable Name=\"cBleed\" Value=\"120\"/>\n<Variable Name=\"uWell\" Value=\"0.9\"/>\n</Tree>\n")
        (pr / "reports/tree.md").write_text("The cost of a bleed is at Model.trex:2 and the utility at Model.trex:9.\n")
        got = [x for x in reference_problems(pr)[0] if "Model.trex" in x]
        tests.append(("refs: a reference into a TreeAge file is checked like one into code (line 9 of a file of 4 lines is caught)", len(got) == 1 and ":9" in got[0]))
        print()
        for name, ok in tests:
            print(("ok       " if ok else "PROBLEM  ") + name)
        good = all(ok for _, ok in tests)
        print("self-test:", "files are found, copied and proved as they should be" if good else "THE SELF-TEST FAILED")
        return 0 if good else 1
    finally:
        for p in tmp.rglob("*"):
            try:
                os.chmod(p, stat.S_IRWXU)
            except OSError:
                pass
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    if "--self-test" in sys.argv[1:]:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    i = sub.add_parser("inventory"); i.add_argument("folder"); i.add_argument("--out", required=True)
    i.add_argument("--hash-up-to-mb", type=float, default=50)
    c = sub.add_parser("copy"); c.add_argument("source"); c.add_argument("dest"); c.add_argument("--manifest")
    for p in (i, c):
        p.add_argument("--name", action="append", default=[]); p.add_argument("--skip", action="append", default=[])
        p.add_argument("--depth", type=int, default=12)
    m = sub.add_parser("move"); m.add_argument("source"); m.add_argument("dest")
    m.add_argument("--record", default="reference/legacy-moves.csv")
    r = sub.add_parser("refs"); r.add_argument("--show", action="store_true"); r.add_argument("--root", default=".")
    a = ap.parse_args()
    return {"inventory": inventory, "copy": copy, "move": move, "refs": refs}[a.command](a)


if __name__ == "__main__":
    sys.exit(main())
