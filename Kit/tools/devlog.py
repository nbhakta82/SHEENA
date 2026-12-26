#!/usr/bin/env python3
"""Add to a hand-written development log (templates/development-log.md) without two sessions taking the same number.

    python tools/devlog.py add FILE --prefix T --title "Short title" --body-file entry.md
        reads FILE at that moment, takes the next number (T-38 after T-37) and appends the entry in one write,
        holding a lock so a second session waits; prints the number it took
    python tools/devlog.py extend FILE T-35 --body-file more.md
        adds text to the end of entry T-35, just before the next entry's heading (not under another session's entry)
    python tools/devlog.py next FILE --prefix T     prints the number the next entry would take
    python tools/devlog.py --self-test

The heading is "### T-38 · Day, date, time · Short title", with the time from the clock. Uses only the standard library."""
import argparse, datetime, os, re, sys, time
from pathlib import Path

HEAD = re.compile(r"^### ([A-Z]+)-(\d+) ", re.M)


class Lock:
    """A lock file beside the log; a second session waits for it (up to a minute), then refuses."""
    def __init__(self, path):
        self.p = Path(str(path) + ".lock")

    def __enter__(self):
        for _ in range(600):
            try:
                self.fd = os.open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY); return self
            except FileExistsError:
                try:
                    old = time.time() - self.p.stat().st_mtime > 300      # left behind by a session that stopped
                except FileNotFoundError:                                 # released between the two looks: try again at once
                    continue
                if old:
                    self.p.unlink(missing_ok=True)
                time.sleep(0.1)
        sys.exit(f"{self.p.name} is held by another session; try again")

    def __exit__(self, *a):
        os.close(self.fd); self.p.unlink(missing_ok=True)


def next_number(text, prefix):
    nums = [int(n) for p, n in HEAD.findall(text) if p == prefix]
    width = max([len(n) for p, n in HEAD.findall(text) if p == prefix] + [2])
    return f"{prefix}-{(max(nums) + 1 if nums else 1):0{width}d}"


def stamp():
    return datetime.datetime.now().strftime("%a %d %b, %H:%M")


def add(path, prefix, title, body):
    path = Path(path)
    with Lock(path):
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        num = next_number(text, prefix)
        entry = ("" if text.endswith("\n\n") or not text else ("\n" if text.endswith("\n") else "\n\n")) + \
                f"### {num} · {stamp()} · {title}\n\n{body.strip()}\n"
        with path.open("a", encoding="utf-8") as f:
            f.write(entry)
    return num


def extend(path, num, body):
    path = Path(path)
    with Lock(path):
        text = path.read_text(encoding="utf-8")
        m = re.search(rf"^### {re.escape(num)} ", text, re.M)
        if not m:
            sys.exit(f"no entry {num} in {path.name}")
        nxt = HEAD.search(text, m.end())
        cut = nxt.start() if nxt else len(text)
        before = text[:cut].rstrip("\n") + "\n\n" + body.strip() + "\n\n"
        path.write_text(before + text[cut:].lstrip("\n") if nxt else before.rstrip("\n") + "\n", encoding="utf-8")


def self_test():
    import tempfile
    d = Path(tempfile.mkdtemp()); f = d / "log.md"
    f.write_text("# Log\n\n### T-08 · Mon · one\n\nA\n\n### H-03 · Mon · other file's\n\nB\n", encoding="utf-8")
    tests = [("the next number follows the highest of that prefix", next_number(f.read_text(), "T") == "T-09"),
             ("a new prefix starts at 01", next_number(f.read_text(), "Z") == "Z-01")]
    n = add(f, "T", "two", "Body two")
    tests.append(("add takes T-09 and appends one entry", n == "T-09" and f.read_text().count("### T-09") == 1))
    extend(f, "T-08", "Added later")
    t = f.read_text()
    tests.append(("extend puts text at the end of its own entry, before the next heading",
                  t.index("Added later") < t.index("### H-03") and t.index("Added later") > t.index("### T-08")))
    extend(f, "T-09", "Last addition")
    tests.append(("extend works on the last entry", f.read_text().rstrip().endswith("Last addition")))
    import threading
    got = []
    ts = [threading.Thread(target=lambda: got.append(add(f, "T", "race", "x"))) for _ in range(5)]
    [x.start() for x in ts]; [x.join() for x in ts]
    tests.append(("five sessions at once take five different numbers", sorted(got) == ["T-10", "T-11", "T-12", "T-13", "T-14"]))
    tests.append(("no lock is left behind", not (d / "log.md.lock").exists()))
    for name, ok in tests:
        print(("ok       " if ok else "FAILED   ") + name)
    print(f"{sum(ok for _, ok in tests)} of {len(tests)} cases pass.")
    return 0 if all(ok for _, ok in tests) else 1


def main():
    if sys.argv[1:] == ["--self-test"]:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("file"); a.add_argument("--prefix", required=True); a.add_argument("--title", required=True)
    a.add_argument("--body-file", required=True)
    e = sub.add_parser("extend"); e.add_argument("file"); e.add_argument("entry"); e.add_argument("--body-file", required=True)
    n = sub.add_parser("next"); n.add_argument("file"); n.add_argument("--prefix", required=True)
    o = ap.parse_args()
    if o.cmd == "next":
        print(next_number(Path(o.file).read_text(encoding="utf-8"), o.prefix)); return 0
    body = Path(o.body_file).read_text(encoding="utf-8")
    if o.cmd == "add":
        print(f"Added {add(o.file, o.prefix, o.title, body)}."); return 0
    extend(o.file, o.entry, body); print(f"Added to {o.entry}."); return 0


if __name__ == "__main__":
    sys.exit(main())
