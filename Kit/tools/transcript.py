#!/usr/bin/env python3
"""The conversation record: the whole exchange between the lead and the assistant, exported from where the assistant
software keeps it and saved with each version (playbooks/activity-log.md, "The whole conversation").

    python tools/transcript.py export [--version vN] [--quiet]   find this project's conversations and write them out
                                                                 (tools/save.py runs this at every save)
    python tools/transcript.py status                            what is exported, from where, and where it is kept
    python tools/transcript.py keep with|beside|off --why "..." --by lead
                                                              where the record is kept (the lead's decision; --by says who
                                                              decided: "lead", or "Assistant, to be confirmed")
    python tools/transcript.py add FILE --software "NAME"        bring in a conversation exported by hand
    python tools/transcript.py mark                              print the project's mark
    python tools/transcript.py --self-test

The activity log (log/activity.jsonl) is what the assistant wrote down about the work. This is the conversation
itself: everything the lead wrote, everything the assistant replied, and every command it ran with what came back,
in order, with the times the software recorded.

Which conversations are this project's. A project has a mark, a line of letters and digits kept in
log/transcript-mark.txt and printed by `tools/log.py start` and by every save. The assistant software records what a
command prints, so every conversation in which either was run for this project holds the mark. A conversation is
taken if it holds the mark, or if it was started in the project folder. Conversations from before the project had a
mark, started elsewhere, are not found: bring one in with `add`.

Where it looks (on this computer only: a conversation held on another computer is exported when a version is saved
there):
  GitHub Copilot (the CLI and the agent in VS Code)    ~/.copilot/session-state/*/events.jsonl
  Claude Code                                          ~/.claude/projects/*/*.jsonl
Other software: export the conversation by hand in that software and bring the file in with `add`. It is then kept
as it is, and the list says it was not read by this tool.

What is written, for each conversation, in log/transcripts/:
  SOFTWARE-DATE-ID.jsonl   the record: one entry per line (who, when, what; a command with its arguments; its result)
  SOFTWARE-DATE-ID.md      the same as a page to read; a long result is cut short there and is whole in the .jsonl
  manifest.csv             one row per conversation: where it came from, its period, its size and its fingerprint
  models.csv               which AI model wrote each of the assistant's messages, as the software recorded it: one
                           row per message (its time, the model, whether a helper agent wrote it), and no words of
                           the message. Always in log/transcripts/, so saved with the version even when the
                           conversations are kept beside it. The report on how AI was used (tools/ai_use_report.py)
                           reads it: it is the software's record, not the assistant's word. A conversation is kept
                           whole, so the list can hold messages about other work: the report counts for the project
                           only those written within half an hour of an entry of the project's activity log
An export is written again in full each time, so the file of a conversation still going on grows from one version to
the next. A file is never removed; where the software's own copy has gone or become shorter, the earlier export stays.

What is left out, and counted in the first line of each .jsonl so that the gap shows:
  - the assistant software's own set-up text and bookkeeping, which are not part of the conversation;
  - the assistant's private working notes, where the software keeps any;
  - pictures (their number and size are counted);
  - anything that looks like a password, a key or a token, replaced by "[removed: looks like a password or token]".
A conversation holds whatever was printed on the way, which can include rows of data. This tool cannot tell a record
of a patient from any other line. For a project that holds patient-level or otherwise restricted data, keep the
record beside the versions (`keep beside`): it stays on this computer, outside version control, and each version
holds its fingerprint, so that the record can be shown to be the one that existed at the save. `keep off` stops the
export; every save then says so.

Uses only the Python standard library.
"""
import argparse
import csv
import datetime
import hashlib
import json
import mmap
import os
import re
import secrets
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_common import ROOT, now  # noqa: E402

MARK_FILE = Path("log") / "transcript-mark.txt"
WITH, BESIDE = Path("log") / "transcripts", Path("log") / "transcripts-local"
SETTINGS, MANIFEST, INDEX = WITH / "settings.json", WITH / "manifest.csv", BESIDE / "index.json"
COLUMNS = ["file", "software", "session", "first", "last", "entries", "lead_messages", "commands", "bytes", "sha256", "found_by",
           "masked", "kept", "exported", "version", "note"]
MODELS = WITH / "models.csv"
MODEL_COLUMNS = ["file", "software", "model", "helper", "time"]
REMOVED = "[removed: looks like a password or token]"
SECRETS = [re.compile(p) for p in (
    r"\bgh[pousr]_[A-Za-z0-9]{30,}\b", r"\bgithub_pat_[A-Za-z0-9_]{30,}\b", r"\bsk-[A-Za-z0-9_\-]{20,}\b", r"\bAKIA[0-9A-Z]{16}\b",
    r"\bxox[baprs]-[A-Za-z0-9\-]{10,}\b", r"\bBearer\s+[A-Za-z0-9._\-]{20,}\b",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----")]
NAMED = re.compile(r"(?i)\b(pass(?:word|wd)?|pwd|secret|api[_\-]?key|access[_\-]?token|auth[_\-]?token|client[_\-]?secret)"
                   r"((?:\\?[\"'])?[ \t]*[:=][ \t]*(?:\\?[\"'])?)([^\s\"'\\,;)}\]]{6,})")
SHOWN = 25                    # lines of a command's result shown on the page to read; the .jsonl holds all of them


# ---------------------------------------------------------------- the project's mark and setting
def mark(root=None, make=True):
    """The project's mark: made once, kept with the versions, printed by `log.py start` and by every save."""
    f = Path(root or ROOT) / MARK_FILE
    if f.exists() and f.read_text(encoding="utf-8").strip():
        return f.read_text(encoding="utf-8").strip()
    if not make:
        return ""
    f.parent.mkdir(parents=True, exist_ok=True)
    m = "SHEENA-CONVERSATION-" + secrets.token_hex(12)
    f.write_text(m + "\n", encoding="utf-8")
    return m


def setting(root=None):
    f = Path(root or ROOT) / SETTINGS
    try:
        s = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        s = {}
    return s if s.get("keep") in ("with", "beside", "off") else {"keep": "with", "why": "the kit's default", "by": "kit"}


def mask(text):
    """The text with anything that looks like a password, a key or a token replaced; and how many were replaced."""
    n = 0
    for p in SECRETS:
        text, k = p.subn(REMOVED, text)
        n += k
    text, k = NAMED.subn(lambda m: m.group(1) + m.group(2) + REMOVED, text)
    return text, n + k


def mask_all(x):
    """Every piece of text in an entry, masked: (the entry, how many were replaced). The text itself is masked, never
    its written form in the file, so that what is written is always sound."""
    if isinstance(x, str):
        return mask(x)
    if isinstance(x, list):
        got = [mask_all(v) for v in x]
        return [g[0] for g in got], sum(g[1] for g in got)
    if isinstance(x, dict):
        got = {k: mask_all(v) for k, v in x.items()}
        return {k: g[0] for k, g in got.items()}, sum(g[1] for g in got.values())
    return x, 0


# ---------------------------------------------------------------- where the software keeps conversations
def stores(home=None):
    """Every conversation file on this computer: (software, session, file, the folder it was started in or None)."""
    home = Path(home or Path.home())
    for f in sorted((home / ".copilot" / "session-state").glob("*/events.jsonl")):
        cwd = None
        try:
            m = re.search(r"^cwd:\s*(.+?)\s*$", (f.parent / "workspace.yaml").read_text(encoding="utf-8", errors="replace"), re.M)
            cwd = m.group(1).strip().strip("'\"") if m else None
        except OSError:
            pass
        yield "copilot", f.parent.name, f, cwd
    for f in sorted((home / ".claude" / "projects").glob("*/*.jsonl")):
        yield "claude-code", f.stem, f, "slug:" + f.parent.name


def started_in(root, cwd):
    """Whether a conversation was started in the project folder (or a folder inside it)."""
    if not cwd:
        return False
    root = Path(root).resolve()
    if cwd.startswith("slug:"):                          # Claude Code names its folder after the path, other characters as dashes
        return cwd[5:].startswith(re.sub(r"[^A-Za-z0-9]", "-", str(root)))
    try:
        c = Path(cwd).resolve()
    except OSError:
        return False
    return c == root or root in c.parents


def holds(path, text):
    try:
        with open(path, "rb") as f:
            if os.fstat(f.fileno()).st_size == 0:
                return False
            with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
                return m.find(text.encode("utf-8")) != -1
    except (OSError, ValueError):
        return False


# ---------------------------------------------------------------- reading a conversation
def as_text(x):
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    if isinstance(x, list):                             # blocks of text
        return "\n".join(as_text(b.get("text") if isinstance(b, dict) and "text" in b else b.get("content") if isinstance(b, dict) else b) for b in x)
    return json.dumps(x, ensure_ascii=False)


def read_copilot(path):
    """The entries of a Copilot conversation, and what was left out, by kind. A helper agent's work is in the same
    record: its commands carry the helper's own number, its brief is a message the assistant wrote, and its messages
    are told from the assistant's by the commands they ask for (or, for a closing message, by its model)."""
    events, left, owner = [], {}, {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                e = json.loads(line)
            except ValueError:
                left["lines that could not be read"] = left.get("lines that could not be read", 0) + 1
                continue
            d = e.get("data") if isinstance(e.get("data"), dict) else {}
            if e.get("type") == "session.binary_asset":
                left["pictures and other files"] = left.get("pictures and other files", 0) + 1
                left["their size in bytes"] = left.get("their size in bytes", 0) + int(d.get("byteLength") or 0)
                continue
            if e.get("type") in ("tool.execution_start", "tool.execution_complete") and d.get("ownerNativeSessionId"):
                owner[d.get("toolCallId", "")] = str(d["ownerNativeSessionId"])[:8]
            events.append((e.get("type", ""), d, e.get("timestamp", "")))
    main = next((d.get("selectedModel") for t, d, _ in events if t == "session.start"), None)
    helper_models = {d.get("model") for t, d, _ in events if t == "tool.execution_start" and d.get("ownerNativeSessionId")} - {None, main}
    out = []
    for t, d, when in events:
        if t == "user.message":
            source = str(d.get("source") or "")
            if source.startswith("agent"):               # written by the assistant, to a helper agent it started
                out.append({"time": when, "who": "assistant", "kind": "brief to a helper agent", "text": as_text(d.get("content")), "helper": True})
            elif source:                                 # a notice from the software, not the lead's words
                out.append({"time": when, "who": "software", "kind": "notice", "text": as_text(d.get("content"))})
            else:
                names = [str(a.get("displayName") or a.get("name") or a.get("path") or "") for a in d.get("attachments") or [] if isinstance(a, dict)]
                out.append({"time": when, "who": "lead", "kind": "message", "text": as_text(d.get("content")), **({"attached": [n for n in names if n]} if any(names) else {})})
        elif t == "assistant.message":
            if as_text(d.get("content")).strip():
                asked = [r.get("toolCallId", "") for r in d.get("toolRequests") or [] if isinstance(r, dict)]
                helper = any(c in owner for c in asked) if asked else d.get("model") in helper_models
                out.append({"time": when, "who": "assistant", "kind": "message", "text": as_text(d.get("content")), "model": d.get("model", ""),
                            **({"helper": True} if helper else {})})
            if d.get("reasoningText") or d.get("reasoningOpaque"):
                left["working notes of the assistant"] = left.get("working notes of the assistant", 0) + 1
        elif t == "tool.execution_start":
            out.append({"time": when, "who": "assistant", "kind": "command", "tool": d.get("toolName", ""), "id": d.get("toolCallId", ""), "arguments": d.get("arguments"),
                        **({"helper": True, "helper_number": owner[d.get("toolCallId", "")]} if d.get("toolCallId", "") in owner else {})})
        elif t == "tool.execution_complete":
            r = d.get("result") if isinstance(d.get("result"), dict) else {}
            out.append({"time": when, "who": "tool", "kind": "result", "id": d.get("toolCallId", ""), "ok": bool(d.get("success")),
                        "text": as_text(r.get("content") or r.get("detailedContent")), **({"helper": True} if d.get("toolCallId", "") in owner else {})})
        elif t == "human_response.recorded":
            r = d.get("response") if isinstance(d.get("response"), dict) else {}
            out.append({"time": when, "who": "lead", "kind": "answer to a question", "id": d.get("toolCallId", ""),
                        "question": as_text(r.get("message")), "text": as_text(r.get("content"))})
        elif t == "session.start":
            out.append({"time": when or d.get("startTime", ""), "who": "software", "kind": "start",
                        "text": f"Conversation started. Software: GitHub Copilot {d.get('copilotVersion', '')}; model: {d.get('selectedModel', '')}".strip()})
        elif t.startswith("subagent.") and t.split(".")[1] in ("started", "completed", "failed"):
            out.append({"time": when, "who": "software", "kind": "helper", "text": f"Helper agent {t.split('.')[1]}" + "".join(
                f"; {k}: {d[k]}" for k in ("agentName", "agentDisplayName", "model", "error") if isinstance(d.get(k), str))})
        else:
            left["set-up text and bookkeeping of the software"] = left.get("set-up text and bookkeeping of the software", 0) + 1
    return out, left


def read_claude(path):
    """The entries of a Claude Code conversation, and what was left out, by kind."""
    out, left = [], {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                e = json.loads(line)
            except ValueError:
                left["lines that could not be read"] = left.get("lines that could not be read", 0) + 1
                continue
            t, m, when = e.get("type"), e.get("message") if isinstance(e.get("message"), dict) else {}, e.get("timestamp", "")
            helper = {"helper": True} if e.get("isSidechain") else {}
            if t not in ("user", "assistant") or e.get("isMeta"):
                left["set-up text and bookkeeping of the software"] = left.get("set-up text and bookkeeping of the software", 0) + 1
                continue
            content = m.get("content")
            blocks = [{"type": "text", "text": content}] if isinstance(content, str) else [b for b in content or [] if isinstance(b, dict)]
            for b in blocks:
                k = b.get("type")
                if k == "text" and as_text(b.get("text")).strip():
                    out.append({"time": when, "who": "lead" if t == "user" else "assistant", "kind": "message", "text": as_text(b.get("text")),
                                **({"model": m.get("model", "")} if t == "assistant" else {}), **helper})
                elif k == "tool_use":
                    out.append({"time": when, "who": "assistant", "kind": "command", "tool": b.get("name", ""), "id": b.get("id", ""), "arguments": b.get("input"), **helper})
                elif k == "tool_result":
                    out.append({"time": when, "who": "tool", "kind": "result", "id": b.get("tool_use_id", ""), "ok": not b.get("is_error"),
                                "text": as_text(b.get("content")), **helper})
                elif k in ("thinking", "redacted_thinking"):
                    left["working notes of the assistant"] = left.get("working notes of the assistant", 0) + 1
                elif k == "image":
                    left["pictures and other files"] = left.get("pictures and other files", 0) + 1
    return out, left


READERS = {"copilot": read_copilot, "claude-code": read_claude}


# ---------------------------------------------------------------- writing a conversation out
def local(s):
    """A time as the software recorded it (often UTC), shown as this computer's time."""
    try:
        return datetime.datetime.fromisoformat((s or "").replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return (s or "")[:16].replace("T", " ")


def page(head, entries, name):
    """The conversation as a page to read."""
    def fence(text):
        return "~~~~~~\n" + text.replace("~~~~~~", "~~~~~ ~") + "\n~~~~~~"
    when = lambda e: local(e.get("time"))                # noqa: E731
    out = [f"# Conversation: {head['software']}, {local(head['first'])[:10]} to {local(head['last'])[:10]}", "",
           f"Written by `tools/transcript.py` from the record the assistant software keeps ({head['source']}); do not edit this page. "
           f"The record itself is `{name}.jsonl`, one entry per line; the numbers below are its entries.", "",
           f"- Entries: {head['entries']}: {head['lead_messages']} messages from the lead, {head['commands']} commands run by the assistant.",
           f"- Found by: {head['found_by']}.",
           "- Left out: " + ("; ".join(f"{k}: {v:,}" for k, v in head["left_out"].items()) or "nothing") + ".",
           f"- Replaced because it looked like a password, a key or a token: {head['masked']}.",
           f"- A result longer than {SHOWN} lines is cut short on this page and is whole in the record.", ""]
    for e in entries:
        n, who, kind = e["n"], e.get("who"), e.get("kind")
        side = " (helper agent)" if e.get("helper") else ""
        if kind == "message":
            out += [f"## {n}. {'Lead' if who == 'lead' else 'Assistant'}{side} · {when(e)}", "", e.get("text", ""), ""]
            if e.get("attached"):
                out += ["Attached: " + "; ".join(e["attached"]), ""]
        elif kind in ("brief to a helper agent", "notice"):
            out += [f"## {n}. {'Assistant, to a helper agent' if kind.startswith('brief') else 'Notice from the software'} · {when(e)}", "", e.get("text", ""), ""]
        elif kind == "command":
            args = e.get("arguments")
            body = args.get("command") if isinstance(args, dict) and isinstance(args.get("command"), str) else json.dumps(args, ensure_ascii=False, indent=1)
            out += [f"**{n}. Command{side}** · `{e.get('tool', '')}` · {when(e)}", "", fence(body or ""), ""]
        elif kind == "result":
            lines = (e.get("text") or "").splitlines()
            more = f"\n… {len(lines) - SHOWN} more lines: entry {n} of {name}.jsonl" if len(lines) > SHOWN else ""
            out += [f"**{n}. Result**{'' if e.get('ok') else ' (the command failed)'}", "", fence("\n".join(lines[:SHOWN]) + more), ""]
        elif kind == "answer to a question":
            out += [f"## {n}. Lead, answering a question · {when(e)}", "", "Asked: " + (e.get("question") or ""), "", "Answered: " + (e.get("text") or ""), ""]
        else:
            out += [f"*{n}. {e.get('text', '')} · {when(e)}*", ""]
    return "\n".join(out) + "\n"


def write_out(folder, name, head, entries):
    """Write NAME.jsonl and NAME.md; return (bytes, sha256, how many strings were masked)."""
    folder.mkdir(parents=True, exist_ok=True)
    clean, masked = [], 0
    for n, e in enumerate(entries, 1):
        e, k = mask_all(dict(e, n=n))
        masked += k
        clean.append(e)
    head = dict(head, masked=masked)
    body = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in [head] + clean).encode("utf-8")
    text = page(head, clean, name)
    (folder / f"{name}.jsonl").write_bytes(body)                 # both are ready before either is written
    (folder / f"{name}.md").write_text(text, encoding="utf-8")
    return len(body), hashlib.sha256(body).hexdigest(), masked


def read_manifest(root):
    f = Path(root) / MANIFEST
    if not f.exists():
        return []
    with f.open(newline="", encoding="utf-8") as h:
        return list(csv.DictReader(h))


def write_manifest(root, rows):
    f = Path(root) / MANIFEST
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r.get("first", ""), r.get("file", ""))))


def models_of(name, software, entries):
    """Which model wrote each of the assistant's messages in one conversation, as the software recorded it with the
    message: one row per message (the time, the model, whether a helper agent wrote it). A message with no model
    recorded is listed as "not recorded by the software". The software's own name and version come from the
    conversation's first entry, where it gives them."""
    said = next((re.search(r"Software: (.+?);", str(e.get("text", ""))) for e in entries if e.get("who") == "software" and e.get("kind") == "start"), None)
    software = (said.group(1).strip() if said else "") or software
    return [{"file": name, "software": software, "model": str(e.get("model") or "").strip() or "not recorded by the software",
             "helper": "yes" if e.get("helper") else "no", "time": str(e.get("time") or "")}
            for e in entries if e.get("who") == "assistant" and e.get("kind") == "message"]


def read_models(root):
    f = Path(root) / MODELS
    if not f.exists():
        return []
    with f.open(newline="", encoding="utf-8") as h:
        return list(csv.DictReader(h))


def write_models(root, by_file):
    """models.csv: the rows of each conversation in by_file replace that conversation's earlier rows; the others stay."""
    rows = [r for r in read_models(root) if r.get("file") not in by_file] + [r for rows in by_file.values() for r in rows]
    if not rows and not (Path(root) / MODELS).exists():
        return
    (Path(root) / MODELS).parent.mkdir(parents=True, exist_ok=True)
    with (Path(root) / MODELS).open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=MODEL_COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r.get("time", ""), r.get("file", ""), r.get("helper", ""), r.get("model", ""))))


def export(root=None, home=None, version="", quiet=False):
    """Find this project's conversations and write them out. Returns the lines to print (the last one is the summary)."""
    root = Path(root or ROOT)
    s, m = setting(root), mark(root)
    said = [f"Conversation mark: {m}"]
    if s["keep"] == "off":
        return said + [f"NOTE  the conversation record is not being kept (switched off by {s.get('by', '?')} on {s.get('date', '?')}: {s.get('why', '')}). "
                       "To keep it again: python tools/transcript.py keep with --why \"...\" --by lead"]
    folder = root / (WITH if s["keep"] == "with" else BESIDE)
    try:
        index = json.loads((root / INDEX).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        index = {}
    rows = {r["file"]: r for r in read_manifest(root)}
    models = {}
    n_new = n_same = n_kept = 0
    for software, session, path, cwd in stores(home):
        try:
            st = path.stat()
        except OSError:
            continue
        key, seen = str(path), index.get(str(path)) or {}
        same = seen.get("size") == st.st_size and seen.get("mtime") == st.st_mtime
        if same and not seen.get("ours"):
            continue                                     # looked at before, unchanged, and not this project's
        by = "started in the project folder" if started_in(root, cwd) else "the project's mark" if holds(path, m) else ""
        index[key] = {"size": st.st_size, "mtime": st.st_mtime, "ours": bool(by)}
        if not by:
            continue
        name_was = seen.get("name")
        if same and name_was and (folder / f"{name_was}.jsonl").exists() and rows.get(f"{name_was}.jsonl", {}).get("kept") == s["keep"]:
            index[key].update(name=name_was, exported_size=seen.get("exported_size", st.st_size))
            n_same += 1
            continue
        entries, left = READERS[software](path)
        if not entries:
            continue
        times = [e["time"] for e in entries if e.get("time")]
        first, last = (min(times), max(times)) if times else ("", "")
        name = name_was or f"{software}-{(first or now())[:10]}-{session[:8]}"
        before = rows.get(f"{name}.jsonl")
        if before and seen.get("exported_size", 0) > st.st_size and (folder / f"{name}.jsonl").exists():      # the software cut its own copy
            before["note"] = f"the software's copy became shorter ({len(entries)} entries on {now()[:10]}): this earlier export is kept"
            index[key].update(name=name, exported_size=seen["exported_size"])
            n_kept += 1
            continue
        head = {"conversation_record": 1, "software": software, "session": session, "source": str(path).replace(str(Path(home or Path.home())), "~"),
                "found_by": by, "first": first, "last": last, "entries": len(entries),
                "lead_messages": sum(1 for e in entries if e["who"] == "lead" and e["kind"] == "message" and not e.get("helper")),
                "commands": sum(1 for e in entries if e["kind"] == "command"), "left_out": left, "exported": now(), "version": version}
        size, sha, masked = write_out(folder, name, head, entries)
        models[f"{name}.jsonl"] = models_of(f"{name}.jsonl", software, entries)
        rows[f"{name}.jsonl"] = {"file": f"{name}.jsonl", "software": software, "session": session, "first": first, "last": last, "entries": len(entries),
                                 "lead_messages": head["lead_messages"], "commands": head["commands"], "bytes": size, "sha256": sha, "found_by": by,
                                 "masked": masked, "kept": s["keep"], "exported": head["exported"], "version": version, "note": ""}
        index[key].update(name=name, exported_size=st.st_size)
        n_new += 1
        if not quiet:
            said.append(f"  {name}: {len(entries):,} entries, {head['lead_messages']} messages from the lead, {size / 1e6:.1f} MB ({by})")
    (root / INDEX).parent.mkdir(parents=True, exist_ok=True)
    (root / INDEX).write_text(json.dumps(index), encoding="utf-8")
    write_manifest(root, rows.values())
    listed = {r.get("file") for r in read_models(root) if "time" in r}      # a list in an earlier layout is made again
    for name, r in rows.items():                         # a conversation exported before models.csv was kept: read its export
        if name in models or name in listed or not name.endswith(".jsonl"):
            continue
        for place in (WITH, BESIDE):
            f = root / place / name
            if f.exists():
                with f.open(encoding="utf-8", errors="replace") as h:
                    old = [json.loads(line) for line in h if line.strip().startswith("{")]
                models[name] = models_of(name, r.get("software", ""), old)
                break
    write_models(root, models)
    where = "log/transcripts/, saved with the version" if s["keep"] == "with" else "log/transcripts-local/, outside the versions; each version holds each one's fingerprint (log/transcripts/manifest.csv)"
    if not rows:
        said.append("NOTE  no conversation of this project was found on this computer (looked in the GitHub Copilot and Claude Code stores for the "
                    "project's mark). If the assistant is other software, export the conversation there and bring it in: "
                    "python tools/transcript.py add FILE --software \"NAME\"")
    else:
        size = sum(int(r.get("bytes") or 0) for r in rows.values()) / 1e6
        said.append(f"Conversation record: {len(rows)} conversation{'s' if len(rows) != 1 else ''}, {size:.1f} MB, in {where} ({n_new} written now, {n_same} unchanged"
                    + (f", {n_kept} kept as exported before" if n_kept else "") + ").")
    return said


def add(root, file, software, version=""):
    """Bring in a conversation exported by hand: kept as it is, with its fingerprint; not read by this tool."""
    root, src = Path(root or ROOT), Path(file)
    if not src.is_file():
        raise SystemExit(f"Not found: {file}")
    s = setting(root)
    if s["keep"] == "off":
        raise SystemExit("The conversation record is switched off for this project (python tools/transcript.py status).")
    folder = root / (WITH if s["keep"] == "with" else BESIDE)
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{re.sub(r'[^a-z0-9]+', '-', software.lower()).strip('-') or 'other'}-{now()[:10]}-{hashlib.sha256(src.read_bytes()).hexdigest()[:8]}{src.suffix.lower() or '.txt'}"
    text, masked = mask(src.read_text(encoding="utf-8", errors="replace"))
    (folder / name).write_text(text, encoding="utf-8")
    body = (folder / name).read_bytes()
    rows = {r["file"]: r for r in read_manifest(root)}
    rows[name] = {"file": name, "software": software, "session": "", "first": "", "last": "", "entries": "", "lead_messages": "", "commands": "",
                  "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(), "found_by": f"brought in by hand from {src.name}", "masked": masked,
                  "kept": s["keep"], "exported": now(), "version": version, "note": "kept as exported by the software; not read by this tool"}
    write_manifest(root, rows.values())
    return name


def keep(root, where, why, by="lead"):
    root = Path(root or ROOT)
    if len(why.split()) < 3:
        raise SystemExit("Say why in a few words (--why): the reason is kept with the setting.")
    (root / SETTINGS).parent.mkdir(parents=True, exist_ok=True)
    (root / SETTINGS).write_text(json.dumps({"keep": where, "why": why, "by": by, "date": now()[:10]}, indent=1) + "\n", encoding="utf-8")
    return {"with": "The conversation record is saved with each version (log/transcripts/).",
            "beside": "The conversation record is kept beside the versions, not in them (log/transcripts-local/; in a synchronised folder it still "
                      "reaches the lead's cloud storage); each version holds its fingerprint. Files already in log/transcripts/ stay there, and in later versions, until they are removed; "
                      "what earlier versions hold stays in them in any case.",
            "off": "The conversation record is no longer exported; every save says so. What earlier versions hold stays in them."}[where]


def status(root=None):
    root = Path(root or ROOT)
    s, rows = setting(root), read_manifest(root)
    out = [f"Kept: {'with each saved version' if s['keep'] == 'with' else 'beside the versions, with its fingerprint in each version' if s['keep'] == 'beside' else 'not kept'} "
           f"(decided by {s.get('by', 'kit')}{', ' + s['date'] if s.get('date') else ''}: {s.get('why', '')})",
           f"Mark: {mark(root, make=False) or 'none yet (made at the next save or session start)'}"]
    for r in rows:
        out.append(f"  {r['file']}: {r['software']}, {local(r['first'])} to {local(r['last'])} (this computer's time), {r['entries'] or '?'} entries, "
                   f"{int(r['bytes'] or 0) / 1e6:.1f} MB, {r['found_by']}" + (f"; {r['note']}" if r.get("note") else ""))
    if not rows:
        out.append("  No conversation exported yet.")
    return out


# ---------------------------------------------------------------- self-test
def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="sheena-transcript-test-"))
    tests = []
    try:
        home, root = tmp / "home", tmp / "Projects" / "A model"
        (root / "log").mkdir(parents=True)
        m = mark(root)
        tests.append(("a project gets a mark once, and keeps it", m.startswith("SHEENA-CONVERSATION-") and mark(root) == m))
        ev = lambda t, d, when="2026-12-14T09:00:00.000Z": json.dumps({"type": t, "timestamp": when, "data": d})      # noqa: E731
        s1 = home / ".copilot/session-state/aaaa1111-0000"
        s1.mkdir(parents=True)
        (s1 / "workspace.yaml").write_text("id: aaaa1111\ncwd: /somewhere/else\n")
        (s1 / "events.jsonl").write_text("\n".join([
            ev("session.start", {"copilotVersion": "1.2", "selectedModel": "model-x"}),
            ev("system.message", {"content": "INTERNAL SET-UP TEXT"}),
            ev("user.message", {"content": "Please check the old model.", "transformedContent": "INTERNAL WRAPPING Please check"}, "2026-12-14T09:01:00.000Z"),
            ev("assistant.message", {"content": "I will start the log.", "model": "model-x", "reasoningText": "PRIVATE NOTES"}, "2026-12-14T09:01:05.000Z"),
            ev("tool.execution_start", {"toolName": "bash", "toolCallId": "c1", "arguments": {"command": "python tools/log.py start"}}, "2026-12-14T09:01:06.000Z"),
            ev("tool.execution_complete", {"toolCallId": "c1", "success": True, "result": {"content": f"Conversation mark: {m}\n" + "\n".join(f"line {i}" for i in range(40))}}, "2026-12-14T09:01:07.000Z"),
            ev("tool.execution_start", {"toolName": "bash", "toolCallId": "c2", "arguments": {"command": "curl -H 'Authorization: Bearer abcdefghijklmnopqrstuvwxyz123456' x"}}),
            ev("tool.execution_complete", {"toolCallId": "c2", "success": False, "result": {"content": "password = hunter2hunter2 and ghp_" + "a" * 36 + "\nsecret:\nnextline_is_not_one \"quoted\" C:\\dir"}}),
            ev("session.binary_asset", {"byteLength": 5000, "data": "AAAA"}),
            ev("user.message", {"content": "The session is now attached to a folder.", "source": "system"}),
            ev("user.message", {"content": "Review this page and report.", "source": "agent-aaaa1111"}),
            ev("tool.execution_start", {"toolName": "view", "toolCallId": "h1", "arguments": {"path": "x"}, "ownerNativeSessionId": "9999abcd-1", "model": "model-z"}),
            ev("tool.execution_complete", {"toolCallId": "h1", "success": True, "result": {"content": "seen"}, "ownerNativeSessionId": "9999abcd-1"}),
            ev("assistant.message", {"content": "Three findings.", "model": "model-z"}),
            ev("human_response.recorded", {"toolCallId": "c3", "response": {"message": "Which route?", "content": {"route": "audit"}}}, "2026-12-14T09:05:00.000Z"),
        ]) + "\n")
        s2 = home / ".copilot/session-state/bbbb2222-0000"
        s2.mkdir(parents=True)
        (s2 / "workspace.yaml").write_text("id: bbbb2222\ncwd: /somewhere/else\n")
        (s2 / "events.jsonl").write_text(ev("user.message", {"content": "Another project altogether."}) + "\n")
        c = home / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(root.resolve()))
        c.mkdir(parents=True)
        (c / "cccc3333.jsonl").write_text("\n".join(json.dumps(x) for x in [
            {"type": "system", "content": "INTERNAL"},
            {"type": "user", "timestamp": "2026-12-15T10:00:00Z", "message": {"role": "user", "content": "Where were we?"}},
            {"type": "assistant", "timestamp": "2026-12-15T10:00:02Z", "message": {"role": "assistant", "model": "model-y", "content": [
                {"type": "thinking", "thinking": "PRIVATE NOTES"}, {"type": "text", "text": "Reading the status."},
                {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "cat STATUS.md"}}]}},
            {"type": "user", "timestamp": "2026-12-15T10:00:03Z", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": "# Status"}]}},
        ]) + "\n")
        said = export(root, home, version="v3")
        rows = {r["software"]: r for r in read_manifest(root)}
        tests.append(("a conversation that holds the project's mark is found, and one started in the project folder; another project's is not",
                      set(rows) == {"copilot", "claude-code"} and len(read_manifest(root)) == 2 and rows["copilot"]["found_by"] == "the project's mark"
                      and rows["claude-code"]["found_by"] == "started in the project folder"))
        cp = (root / WITH / rows["copilot"]["file"]).read_text()
        head, entries = json.loads(cp.splitlines()[0]), [json.loads(x) for x in cp.splitlines()[1:]]
        tests.append(("the record holds the lead's words, the assistant's reply, each command and its whole result, and the answer to a question, in order",
                      [e["kind"] for e in entries] == ["start", "message", "message", "command", "result", "command", "result", "notice", "brief to a helper agent",
                                                       "command", "result", "message", "answer to a question"]
                      and entries[1]["text"] == "Please check the old model." and "line 39" in entries[4]["text"] and entries[12]["question"] == "Which route?"))
        tests.append(("a notice from the software and the assistant's brief to a helper agent are not counted as the lead's words; a helper's commands and messages are marked",
                      head["lead_messages"] == 1 and entries[7]["who"] == "software" and entries[8]["who"] == "assistant" and all(entries[i].get("helper") for i in (8, 9, 10, 11))
                      and not entries[2].get("helper")))
        tests.append(("the software's set-up text, its wrapping of a message, the assistant's working notes and pictures are left out, and counted",
                      all(x not in cp for x in ("INTERNAL", "PRIVATE NOTES", "AAAA")) and head["left_out"].get("working notes of the assistant") == 1
                      and head["left_out"].get("pictures and other files") == 1 and head["left_out"].get("set-up text and bookkeeping of the software") == 1))
        tests.append(("what looks like a password, a key or a token is replaced, and counted",
                      "hunter2" not in cp and "ghp_aaaa" not in cp and "abcdefghijklmnop" not in cp and head["masked"] == 3 and rows["copilot"]["masked"] == "3" and "nextline_is_not_one" in cp
                      and all(json.loads(x) for x in cp.splitlines()) and 'C:\\dir' in entries[6]["text"]))
        md = (root / WITH / rows["copilot"]["file"].replace(".jsonl", ".md")).read_text()
        tests.append(("the page to read shows each message and command, cuts a long result short and says where the rest is",
                      re.search(r"## 2\. Lead · 2026-12-1[345] \d\d:\d\d", md) and "python tools/log.py start" in md and "more lines: entry 5 of" in md and "line 39" not in md))
        body = (root / WITH / rows["copilot"]["file"]).read_bytes()
        tests.append(("the list holds each file's size and fingerprint, and the version it was exported at",
                      rows["copilot"]["sha256"] == hashlib.sha256(body).hexdigest() and rows["copilot"]["bytes"] == str(len(body)) and rows["copilot"]["version"] == "v3"))
        cl = [json.loads(x) for x in (root / WITH / rows["claude-code"]["file"]).read_text().splitlines()[1:]]
        tests.append(("a Claude Code conversation is read the same way", [e["kind"] for e in cl] == ["message", "message", "command", "result"] and cl[3]["text"] == "# Status"))
        who = {(r["model"], r["helper"]): r for r in read_models(root)}
        tests.append(("the models that wrote the assistant's messages are listed as the software recorded them, the helper agent's apart, with the software's name and version",
                      set(who) == {("model-x", "no"), ("model-z", "yes"), ("model-y", "no")} and who[("model-x", "no")]["software"] == "GitHub Copilot 1.2"
                      and who[("model-x", "no")]["time"] == "2026-12-14T09:01:05.000Z" and who[("model-y", "no")]["software"] == "claude-code"
                      and "I will start the log" not in (root / MODELS).read_text()))
        (root / MODELS).unlink()
        again = export(root, home, version="v4")
        tests.append(("a conversation exported before the list of models was kept gets its rows from its export", len(read_models(root)) == 3))
        tests.append(("an export with nothing new writes nothing again", "0 written now, 2 unchanged" in again[-1]))
        with (s1 / "events.jsonl").open("a") as f:
            f.write(ev("user.message", {"content": "And one more thing."}, "2026-12-14T09:10:00.000Z") + "\n")
        export(root, home, version="v5")
        grown = {r["software"]: r for r in read_manifest(root)}["copilot"]
        tests.append(("a conversation that went on is exported again in full, under the same name", grown["file"] == rows["copilot"]["file"] and grown["entries"] == "14" and grown["version"] == "v5"))
        (s1 / "events.jsonl").write_text(ev("user.message", {"content": f"{m} only this is left."}) + "\n")
        export(root, home, version="v6")
        kept = {r["software"]: r for r in read_manifest(root)}["copilot"]
        tests.append(("where the software's copy has become shorter, the earlier export stays", kept["entries"] == "14" and "shorter" in kept["note"]
                      and "And one more thing." in (root / WITH / kept["file"]).read_text()))
        out = keep(root, "beside", "the project holds patient-level data")
        (s1 / "events.jsonl").write_text((s1 / "events.jsonl").read_text() + "".join(ev("user.message", {"content": f"message {i}"}) + "\n" for i in range(12)))
        said = export(root, home, version="v7")
        b = {r["software"]: r for r in read_manifest(root)}["copilot"]
        tests.append(("kept beside the versions: the files go to a folder outside version control, and the list keeps their fingerprints",
                      "beside the versions" in out and b["kept"] == "beside" and (root / BESIDE / b["file"]).exists()
                      and b["sha256"] == hashlib.sha256((root / BESIDE / b["file"]).read_bytes()).hexdigest() and "transcripts-local" in said[-1]))
        tests.append(("the list of models stays with the versions when the conversations are kept beside them",
                      (root / MODELS).exists() and MODELS.parent == WITH and any(r["model"] == "model-y" for r in read_models(root))))
        keep(root, "off", "a teaching example only")
        tests.append(("switched off: nothing is exported, and the save is told so", export(root, home)[-1].startswith("NOTE  the conversation record is not being kept")))
        keep(root, "with", "back to the default")
        extra = tmp / "chat.txt"
        extra.write_text("Lead: hello\nAssistant: hello, api_key=abcdef123456\n")
        name = add(root, extra, "Other Assistant")
        got = {r["file"]: r for r in read_manifest(root)}[name]
        tests.append(("a conversation exported by hand is brought in as it is, masked, and listed as not read by the tool",
                      (root / WITH / name).exists() and "abcdef123456" not in (root / WITH / name).read_text() and "not read by this tool" in got["note"]))
        try:
            keep(root, "off", "no")
            tests.append(("a setting needs its reason", False))
        except SystemExit:
            tests.append(("a setting needs its reason", True))
        empty = tmp / "Projects" / "B"
        (empty / "log").mkdir(parents=True)
        tests.append(("a project with no conversation on this computer is told how to bring one in", "no conversation of this project was found" in export(empty, home)[-1]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, ok in tests:
        print(("ok       " if ok else "PROBLEM  ") + name)
    good = all(ok for _, ok in tests)
    print("self-test:", "conversations are found, read, masked and kept as they should be" if good else "THE SELF-TEST FAILED")
    return 0 if good else 1


def main():
    if "--self-test" in sys.argv[1:]:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("export", "status", "keep", "add", "mark"))
    ap.add_argument("what", nargs="?")
    ap.add_argument("--version", default="")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--why", default="")
    ap.add_argument("--by", default="")
    ap.add_argument("--software", default="")
    a = ap.parse_args()
    if not (ROOT / "AGENTS.md").exists() or not (ROOT / "log").is_dir():
        print("Run this in a project (a folder made by tools/new_project.py)."); return 2
    if a.command == "export":
        print("\n".join(export(version=a.version, quiet=a.quiet)))
    elif a.command == "status":
        print("\n".join(status()))
    elif a.command == "mark":
        print(f"Conversation mark: {mark()}")
    elif a.command == "keep":
        if a.what not in ("with", "beside", "off"):
            print("Say where: with (saved with each version), beside (kept beside the versions, fingerprint in each version) or off."); return 2
        if not a.by.strip():                           # the choice is the lead's: a record that says so must be told so
            print("Say who decided (--by): --by lead when the lead chose it, or --by \"Assistant, to be confirmed\" when you chose it "
                  "and the lead has not yet agreed. The record names whoever is given here."); return 2
        print(keep(ROOT, a.what, a.why, a.by))
    elif a.command == "add":
        if not a.what or not a.software:
            print("Usage: python tools/transcript.py add FILE --software \"NAME\""); return 2
        print(f"Brought in as log/transcripts/{add(ROOT, a.what, a.software, a.version)} (kept as exported; listed in manifest.csv).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
