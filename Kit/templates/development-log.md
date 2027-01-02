# Development log for a group of projects

Each project keeps its own record of every prompt, decision, check, run and save: its activity log, `log/`, written
with `tools/log.py` and described in `playbooks/activity-log.md`. That log is the record of a project.

This page is for a second, hand-written log that a lead may keep above the projects: for the development of SHEENA
itself, or to tell the story across several models. It is kept outside any one project, one file for the toolkit and,
if wanted, one for each model. Entries are numbered within a file (for example T-01 for the toolkit, H-01 for a
model), newest last. It does not replace a project's activity log, and what it says about a project is taken from
that project's log and files.

## Conventions

- **Times** come from the clock (`python tools/log.py now`), with the time zone stated once.
- **Prompt** is the lead's message word for word. Typos are kept. Where a prompt was long, say so and keep the start.
- A **brief to a helper agent** is written by the assistant, not the lead. Mark it as such.
- **Done** is what the assistant did in that session. Say for each result whether it was run in this session or is
  taken from an earlier session's report.
- **Results** are copied from the run log (`runs/run-log.csv`) or the check output, not written from memory.
- **Decisions** are the lead's answers, with the form field or message they came from. The authoritative list for a
  project is its `decisions.md`.
- **Not done / not checked** closes every entry.
- Where a prompt belongs to two files, enter it in one and cross-reference it in the other.
- **Numbers are taken at the moment of writing.** Several sessions may write to one file. Add an entry with
  `python tools/devlog.py add FILE --prefix T --title "..." --body-file entry.md`, which reads the file then, takes the
  next number and appends in one write; add to an earlier entry with `devlog.py extend FILE T-35 --body-file more.md`,
  which puts the text just before the next entry's heading, not under another session's entry.

## Sessions covered

| Session | Dates | What |
|---|---|---|
| | | |

## Entry

### X-00 · Day, date, time · Short title

**Prompt:** "..."

**Done**
-

**Decisions**
-

**Results**

**Not done / not checked:**
