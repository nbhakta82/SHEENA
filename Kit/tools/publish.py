#!/usr/bin/env python3
"""Publish the dashboard of the last saved version: a numbered copy in releases/ and the file for the website in dist/.

    python tools/publish.py            publish the dashboard of the last saved version (tools/save.py does this itself)
    python tools/publish.py --status   show what was published last
    python tools/publish.py --decided "who decided, when, in what words"      publish although a signature is out of date
    python tools/publish.py --self-test

Only the page that passed the last full check, and was saved after it, is published:
- the last check was the full check, and it passed;
- the page is the exact file that check saw (its SHA-256), and it carries the fingerprint of that check;
- a version was saved from those files (tools/save.py writes the version number into the record of the check);
- before the page's first upload to a website (publish.json names a repository and nothing was published before), the
  lead's own confirmation that the website is public is in publish.json ("public_confirmed": who, when, in what words;
  never an answer the software gave in the lead's place), and another AI has reviewed the page
  (reports/review/dashboard-review-vN.md; playbooks/review.md). If the lead decides to put it online without that
  review, --decided records the decision as below. Later versions name the review they rest on;
- once Gate 5 is signed as a release, every saved version goes to the website, with no further word or review, while
  engine/ and inputs/ are as released (kit_common.release_lock; the lead, 28 December 2026). A version whose page is
  identical to one published already puts nothing new out: it is not published again under a new number, so the website
  keeps the version its page names;
- nothing holds it back: before the release, no gate marked for a fundamental change (python tools/form.py fundamental)
  is still unsigned; after it, engine/ and inputs/ are as released, or Gate 5 has been signed again. A release with no
  record of its model (signed before this was kept, and the version it names not saved here) keeps the older rule: only
  the version the release names goes out without the lead's word. The version stays saved either way. If the lead
  decides to publish anyway, --decided records the decision, in the lead's words, in the activity log and in
  decisions.md, and the entry in releases/versions.json says what was out of date. The page must then say what state the
  work is in.

Writes, all inside the project folder (both folders are kept out of version control):
  releases/<file>_vN.html                     the numbered copy of each published version
  releases/versions.json                      one entry per published version: version, times, note, size, SHA-256
  dist/<file>.html                            the current page, to open or share
  dist/for GitHub upload/index.html           the same page, for the website
  dist/release.json                           its version and SHA-256, so the upload can tell a complete file from a
                                              partly synchronised one
The settings are in publish.json. The upload to GitHub, and keeping only the newest `keep` versions on GitHub and in
releases/, are done by the Mac that was set up with tools/publish/setup.py (see playbooks/7-report.md).
Uses only the Python standard library.
"""
import argparse
import csv
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

from kit_common import ROOT, PUBLISH, release_row, released, release_lock, dashboard_review_notes, dashboard_reviews, out_of_date_signatures, page_path, read_stamp, record_publish_decision

VERSIONS = ROOT / "versions.csv"
RELEASES = ROOT / "releases"
DIST = ROOT / "dist"
UPLOAD = DIST / "for GitHub upload" / "index.html"
RELEASE = DIST / "release.json"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def saved_version(stamp):
    """The version saved from the checked files, with its row in versions.csv."""
    rows = list(csv.DictReader(VERSIONS.open())) if VERSIONS.exists() else []
    if stamp.get("saved_as"):
        return next((r for r in rows if r["version"] == stamp["saved_as"]), None)
    # Check records written before check.py recorded the page (and save.py the version): the last save, if it came
    # after the check. Newer records without a version were not saved.
    if "page_sha256" not in stamp and rows and rows[-1]["saved"] >= stamp["when"][:16]:
        return rows[-1]
    return None


NOT_AN_ANSWER = re.compile(r"\b(not available|no answer|unanswered|n/?a|skipped|auto(matic(ally)?)?|default|assumed)\b", re.I)


def website(settings):
    owner, name = settings["repository"].split("/")
    return f"https://{owner.lower()}.github.io/{name}/"


def first_upload_refusal(settings, decided):
    """Before a page first goes on a website (anyone can open it): the lead's own confirmation that it may be public, and
    a review of the page by another AI, or the lead's recorded decision to go without one. Returns (message, missing):
    a message if the upload must wait, and the review that is missing, to be recorded with the lead's decision."""
    said = str(settings.get("public_confirmed", "")).strip()
    if len(said.split()) < 3 or NOT_AN_ANSWER.search(said):
        return (f"Not published: this would be the page's first upload to {website(settings)}, which anyone can open.\n"
                "Ask the lead, in the chat or a form, whether this page may be public. Only the lead's own answer counts, never one "
                "the software filled in for them. Then record their words in publish.json:\n"
                '  "public_confirmed": "who, when, in what words"   (playbooks/7-report.md, "Putting the dashboard on a website")'), []
    missing = dashboard_review_notes()
    if missing and len(decided.split()) < 3:
        return ("Not published: this would be the page's first upload to a website, and no other AI has reviewed it:\n"
                + "".join(f"  - {m}\n" for m in missing)
                + "Have the page reviewed before it goes online (playbooks/review.md). If the lead decides to put it online "
                  "without a review, record the decision in the lead's words:\n"
                  '  python tools/publish.py --decided "who decided, when, in what words"'), missing
    return "", missing


def status(settings):
    log = RELEASES / "versions.json"
    entries = json.loads(log.read_text()) if log.exists() else []
    if not entries:
        print("Nothing has been published yet.")
    else:
        e = entries[-1]
        print(f"Last published: {e['version']} ({e['published']}), {e['bytes'] / 1e6:.1f} MB: {e['note']}")
    kept = sorted(RELEASES.glob("*_v*.html")) if RELEASES.exists() else []
    print(f"Numbered copies in releases/: {len(kept)} (the Mac that uploads keeps the newest {settings.get('keep', 5)})")
    if settings.get("repository"):
        owner, name = settings["repository"].split("/")
        print(f"Website: https://{owner.lower()}.github.io/{name}/")
    else:
        print("Website: none set (publish.json has no repository); pages are kept on this computer only.")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--decided", default="")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not PUBLISH.exists():
        print("This project's dashboard is not published (there is no publish.json). See playbooks/7-report.md.")
        return 0
    settings = json.loads(PUBLISH.read_text())
    if a.status:
        return status(settings)
    page = page_path()
    if not page.exists():
        print(f"Not published: {page.relative_to(ROOT)} does not exist. Build the dashboard, check and save.")
        return 1
    stamp = read_stamp()
    if not stamp or not stamp.get("passed") or stamp.get("level") != "full":
        print("Not published: the last check was not a passing check of the longer checks. Run: python tools/check.py --changed, then save.")
        return 1
    digest = sha256(page)
    if stamp.get("page_sha256") and stamp["page_sha256"] != digest:
        print("Not published: the page changed after the last check. Run: python tools/check.py --changed, then save.")
        return 1
    m = re.search(r'"fingerprint"\s*:\s*"([0-9a-f]{64})"', page.read_text(encoding="utf-8", errors="replace"))
    if not m:
        print("Not published: the page does not carry the fingerprint of the files it was built from (design/dashboard.md).")
        return 1
    if m.group(1) != stamp.get("fingerprint"):
        print("Not published: the page was built from other files than those of the last full check. "
              "Rebuild it, run python tools/check.py --changed, then save.")
        return 1
    row = saved_version(stamp)
    if not row:
        print('Not published: no version was saved after the last full check. Run: python tools/save.py --note "..."')
        return 1
    version, stem = row["version"], settings.get("file", "dashboard")

    RELEASES.mkdir(exist_ok=True)
    (DIST / "for GitHub upload").mkdir(parents=True, exist_ok=True)
    log = RELEASES / "versions.json"
    entries = json.loads(log.read_text()) if log.exists() else []
    known = next((e for e in entries if e["version"] == version), None)
    if known and known["sha256"] != digest:
        print(f"Not published: {version} was published before with a different page. Save a new version first.")
        return 1
    twin = next((e for e in entries if e["sha256"] == digest and e["version"] != version), None)
    if twin and not known and (twin.get("online") is True or not settings.get("repository")):      # a save of records only
        print(f"{version} has the same page as {twin['version']}, which is published: nothing new goes to the website, and it keeps "
              f"{twin['version']}, the version the page names.")
        return 0
    lock = release_lock()
    named = re.search(r"\bv(\d+)\b", release_row("Release")) if released() and lock is None else None      # a release with no record of its model
    if named and version != f"v{named.group(1)}" and not known:
        if len(a.decided.split()) < 3:
            print(f"Not published: Gate 5 released v{named.group(1)}, and this is {version}. The website shows the released version "
                  "until the lead decides otherwise. Tell the lead what changed since the release and ask; if the lead decides to put "
                  "this version online, record it in the lead's words:\n"
                  '  python tools/publish.py --decided "who decided, when, in what words"')
            return 1
        record_publish_decision(version, a.decided, [f"Gate 5 released v{named.group(1)}"], what=f"after the release of v{named.group(1)}",
                                instead="keep the released version on the website")
        print(f"Published by the lead's decision although Gate 5 released v{named.group(1)}. The page must say which version was released.")
    stale = out_of_date_signatures()
    if stale and not known:                 # a version already published puts nothing new before a reader
        if len(a.decided.split()) < 3:
            print(f"Not published: {version} is saved, but a signature of the lead's is out of date:")
            for s in stale:
                print(f"  - {s}")
            print("The page is published once the lead has signed again (python tools/form.py list). If the lead decides to "
                  "publish before that, record the decision in the lead's words:\n"
                  '  python tools/publish.py --decided "who decided, when, in what words"')
            return 1
        record_publish_decision(version, a.decided, stale)
        print(f"Published by the lead's decision although {len(stale)} signature(s) are out of date. The page must say what "
              "state the work is in (its state line; design/dashboard.md).")
    online = bool(settings.get("repository"))
    online_before = any(e.get("online") is True for e in entries)      # a release from before this field: not known, so asked again
    if known and online and not online_before:
        twin = None
    if online and not online_before:              # the first upload to the website: readers outside the project will see it
        refusal, unreviewed = first_upload_refusal(settings, a.decided)
        if refusal:
            print(refusal)
            return 1
        if unreviewed:
            record_publish_decision(version, a.decided, unreviewed, what="to a website without a review by another AI",
                                    instead="have another AI review the page first")
            print("Published by the lead's decision without a review by another AI. The Gate 5 form and the release say so.")
    elif online and not known and not (lock is not None and not lock["changed"]):
        reviews = dashboard_reviews()
        print(f"This version rests on the review in {reviews[-1].relative_to(ROOT).as_posix()}. " if reviews else
              "No review by another AI is on record for this page. ",
              end="")
        print("If a view, a setting or the layout changed since that review, another is due before Gate 5 (playbooks/review.md).")
    data = page.read_bytes()
    (RELEASES / f"{stem}_{version}.html").write_bytes(data)
    (DIST / f"{stem}.html").write_bytes(data)
    UPLOAD.write_bytes(data)
    if sha256(UPLOAD) != digest:
        print("Not published: the file for the website was not written in full. Try again.")
        return 1
    now = datetime.datetime.now().isoformat(timespec="minutes")
    if not known:
        entries.append({"version": version, "published": now, "saved": row["saved"], "note": row["note"], "checks": row["checks"],
                        "bytes": len(data), "sha256": digest, "fingerprint": stamp["fingerprint"], "online": online})
        if stale:
            entries[-1].update(signatures_out_of_date=stale, published_anyway=a.decided)
        log.write_text(json.dumps(entries, indent=1))
    elif online and not known.get("online"):
        known["online"] = True
        log.write_text(json.dumps(entries, indent=1))
    # Written last: the upload waits until this file and the page agree. Without a website it is not written, so that
    # an upload set up later sends nothing until the lead's word and a review have been asked for.
    if online:
        RELEASE.write_text(json.dumps({"version": version, "published": now, "sha256": digest, "bytes": len(data)}, indent=1))
    print(f"Published {version}: releases/{stem}_{version}.html and dist/for GitHub upload/index.html ({len(data) / 1e6:.1f} MB).")
    if len(data) > 50e6:
        print("Warning: GitHub warns about files over 50 MB and refuses files over 100 MB.")
    if online:
        print(f"The Mac set up with tools/publish/setup.py uploads it to {website(settings)} within a few minutes.")
    else:
        print("No website is set (publish.json has no repository): the page is kept on this computer only and nothing is uploaded.")
    return 0


def self_test():
    """A scratch project with a saved, checked page: published; not published while a gate needs review or a signed
    document changed; published with the lead's recorded decision; an unchanged version published before is let through."""
    import shutil
    import subprocess
    import tempfile
    here = ROOT / "tools"
    tmp = tempfile.mkdtemp(prefix="sheena-publish-test-")
    tests = []
    try:
        p = Path(tmp) / "project"
        for d in ("tools", "reports/forms", "checks", "log"):
            (p / d).mkdir(parents=True)
        for f in ("kit_common.py", "publish.py"):
            shutil.copy(here / f, p / "tools" / f)
        fp = "a" * 64
        (p / "reports/dashboard.html").write_text(f'<html><script>{{"fingerprint": "{fp}"}}</script></html>')
        (p / "publish.json").write_text(settings_before := '{"name": "T", "file": "dashboard"}')
        (p / "decisions.md").write_text("| Date | Decision | Options considered | Reason | Decided by |\n|---|---|---|---|---|\n")
        (p / "reports/validation-report.md").write_text("as signed\n")

        def save_as(v, same=False):
            if not same:                                # each version its own page, as a rebuild gives
                (p / "reports/dashboard.html").write_text(f'<html><script>{{"fingerprint": "{fp}"}}</script><p>page of v{v}</p></html>')
            (p / "versions.csv").write_text("version,saved,note,checks\n" + "".join(f"v{i},2026-01-01T00:00,note {i},1 of 1\n" for i in range(1, v + 1)))
            (p / "checks/last-check.json").write_text(json.dumps({"when": "2026-01-01T00:00:00", "level": "full", "passed": True, "fingerprint": fp,
                                                                  "page_sha256": sha256(p / "reports/dashboard.html"), "saved_as": f"v{v}", "results": []}))

        def run(*args):
            r = subprocess.run([sys.executable, str(p / "tools/publish.py"), *args], cwd=p, capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        def form(name, gate, **rec):
            (p / f"reports/forms/{name}.json").write_text(json.dumps({"id": name, "title": name, "gate": gate, "gate_name": name, "target": "reports/validation-report.md", "items": []}))
            (p / f"reports/forms/{name}.answers.json").write_text(json.dumps(rec))

        doc_sha = __import__("kit_common").text_sha(p / "reports/validation-report.md")
        form("g4", 4, signed={"version": 1, "by": "Lead", "at": "2026-01-01T00:00:00", "target_sha": doc_sha, "answers": {}})
        save_as(1)
        code, out = run()
        tests.append(("with every signature in date, the saved page is published", code == 0 and (p / "releases/dashboard_v1.html").exists()))
        (p / "publish.json").write_text('{"name": "T", "file": "dashboard", "repository": "Owner/T"}')
        code, out = run()
        tests.append(("a page kept on this computer goes online only with the lead's word and a review, and nothing is waiting to upload",
                      code == 1 and "public_confirmed" in out and not (p / "dist/release.json").exists()))
        (p / "publish.json").write_text(settings_before)
        form("g4", 4, signed={"version": 1, "by": "Lead", "at": "2026-01-01T00:00:00", "target_sha": doc_sha, "answers": {}},
             needs_review=[{"because": "the model's structure changed", "fundamental": True}])
        code, out = run()
        tests.append(("a version published before is let through unchanged (nothing new goes out)", code == 0))
        save_as(2)
        code, out = run()
        tests.append(("a gate marked for a fundamental change: the new version is not published, and the message says why and what to do",
                      code == 1 and "fundamental change" in out and "--decided" in out and not (p / "releases/dashboard_v2.html").exists()))
        code, out = run("--decided", "yes")
        tests.append(("a decision of one word is not a record: still not published", code == 1 and not (p / "releases/dashboard_v2.html").exists()))
        code, out = run("--decided", "Dr Lead, 2 Jan, in the chat: publish it now, I will sign Gate 4 tomorrow")
        entries = json.loads((p / "releases/versions.json").read_text()) if (p / "releases/versions.json").exists() else []
        dec = (p / "decisions.md").read_text()
        tests.append(("with the lead's decision recorded it is published, and decisions.md and the release list say so",
                      code == 0 and (p / "releases/dashboard_v2.html").exists() and "Publish v2 while a signature is out of date" in dec
                      and "I will sign Gate 4 tomorrow" in dec and entries[-1].get("published_anyway") and entries[-1].get("signatures_out_of_date")))
        form("g4", 4, signed={"version": 2, "by": "Lead", "at": "2026-01-03T00:00:00", "target_sha": doc_sha, "answers": {}},
             needs_review=[{"because": "Gate 1 (Question)", "version": 2, "changes": []}])
        (p / "reports/validation-report.md").write_text("edited after signing\n")
        save_as(3)
        code, out = run()
        tests.append(("before the release, an edited signed document and a change to confirm at Gate 5 do not hold a page back",
                      code == 0 and (p / "releases/dashboard_v3.html").exists()))
        (p / "reports/validation-report.md").write_text("as signed\n")
        # the first upload to a website
        shutil.rmtree(p / "releases")
        (p / "publish.json").write_text('{"name": "T", "file": "dashboard", "repository": "Owner/T", "public_confirmed": "the lead: not available"}')
        save_as(4)
        code, out = run()
        tests.append(("a first upload to a website waits for the lead's own word that it may be public; 'not available' is not an answer",
                      code == 1 and "public_confirmed" in out and not (p / "releases/dashboard_v4.html").exists()))
        (p / "publish.json").write_text('{"name": "T", "file": "dashboard", "repository": "Owner/T", "public_confirmed": "Dr Lead, 3 Jan, in the chat: yes, it may be public"}')
        code, out = run()
        tests.append(("with that word, it still waits for a review by another AI, and says how the lead can decide otherwise",
                      code == 1 and "no other AI has reviewed it" in out and "--decided" in out and not (p / "releases/dashboard_v4.html").exists()))
        code, out = run("--decided", "Dr Lead, 3 Jan, in the chat: put it online now, the review can follow")
        dec = (p / "decisions.md").read_text()
        tests.append(("with the lead's decision, it goes online and decisions.md says it went without a review",
                      code == 0 and (p / "releases/dashboard_v4.html").exists() and "Publish v4 to a website without a review by another AI" in dec))
        shutil.rmtree(p / "releases")
        (p / "reports/review").mkdir(parents=True, exist_ok=True)
        (p / "reports/review/dashboard-review-v4.md").write_text("Reviewed by another model.")
        code, out = run()
        tests.append(("with the review on record, the first upload goes ahead", code == 0 and (p / "releases/dashboard_v4.html").exists()))
        (p / "reports/dashboard.html").write_text(f'<html><script>{{"fingerprint": "{fp}"}}</script><p>v5</p></html>')
        save_as(5)
        code, out = run()
        tests.append(("a later version goes out and names the review it rests on",
                      code == 0 and "dashboard-review-v4.md" in out and (p / "releases/dashboard_v5.html").exists()))
        # after the release
        save_as(6, same=True)
        code, out = run()
        tests.append(("a save of records only (the page unchanged) puts nothing new out, and the website keeps the version the page names",
                      code == 0 and "same page as v5" in out and not (p / "releases/dashboard_v6.html").exists()))
        (p / "reports/release.md").write_text("| Release | Yes: release as v7 |\n\nApproved by: A. Lead  Date: 2026-01-05\n")
        (p / "reports/dashboard.html").write_text(f'<html><script>{{"fingerprint": "{fp}"}}</script><p>v7</p></html>')
        save_as(7)
        code, out = run()
        tests.append(("the version Gate 5 released is published", code == 0 and (p / "releases/dashboard_v7.html").exists()))
        (p / "reports/dashboard.html").write_text(f'<html><script>{{"fingerprint": "{fp}"}}</script><p>v8</p></html>')
        save_as(8)
        code, out = run()
        tests.append(("a later version is not published after the release without the lead's word",
                      code == 1 and "released v7" in out and not (p / "releases/dashboard_v8.html").exists()))
        code, out = run("--decided", "Dr Lead, 6 Jan, in the chat: put v8 online, it corrects a label")
        tests.append(("with the lead's word it is published, and decisions.md says so",
                      code == 0 and (p / "releases/dashboard_v8.html").exists() and "Publish v8 after the release of v7" in (p / "decisions.md").read_text()))
        # a release whose model Gate 5 kept: every save publishes while engine and inputs are as released
        (p / "engine").mkdir(); (p / "engine/model.py").write_text("x = 1\n")
        import kit_common as k
        form("g5", 5, signed={"version": 1, "by": "Lead", "at": "2026-01-05T00:00:00", "answers": {}, "model_sha": k.model_hashes(p), "checked": True})

        def page(v):
            (p / "reports/dashboard.html").write_text(f'<html><script>{{"fingerprint": "{fp}"}}</script><p>v{v}</p></html>')
        page(9); save_as(9)
        code, out = run()
        tests.append(("released and the model unchanged: a new version is published with no word and no review asked",
                      code == 0 and (p / "releases/dashboard_v9.html").exists()))
        (p / "engine/model.py").write_text("x = 2\n")
        page(10); save_as(10)
        code, out = run()
        tests.append(("released and the engine changed: not published until Gate 5 is signed again",
                      code == 1 and "sign Gate 5 again" in out and not (p / "releases/dashboard_v10.html").exists()))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, ok in tests:
        print(("ok       " if ok else "PROBLEM  ") + name)
    good = all(ok for _, ok in tests)
    print("self-test:", "a page is held back only by a fundamental change not yet signed, or an engine or input changed since the release; it goes online first only with the lead's word and a review, or by the lead's recorded decision" if good else "THE SELF-TEST FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
