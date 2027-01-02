# The activity log

**Purpose.** A complete record of how the work was done: every prompt from the lead, every decision, every check,
analysis and saved version, in order, with times from the clock. A co-author, a journal or a reviewer can read what
was asked, what the assistant did, what was run, and what was not checked.

It is part of every project and is not optional. It is kept in the project folder, saved with every version, and
written as the work happens, never afterwards from memory.

## What it is

| File | What |
|---|---|
| `log/activity.jsonl` | The record. One entry per line, added at the end. An entry is never edited or removed |
| `log/activity-log.md` | The same record as a page to read, with a summary, the saved versions and the analyses run. Rebuilt at every save. Do not edit it |

Each entry has a number, the time, the session it belongs to, its kind and its text. Each also carries a fingerprint of
the entry before it, so a later change to an earlier entry shows: `python tools/log.py verify`. The newest entries have
nothing after them yet; they are protected by the saved versions instead: the log must still begin with the log that
was saved in the last version, or `verify` fails. So an entry can be altered unnoticed only between the moment it is
written and the next entry or save.

## Who writes what

**The tools write their own entries.** Nothing to do:

| Tool | Entry |
|---|---|
| `tools/new_project.py` | The project was set up: the route, the name of the model, the draft of SHEENA |
| `tools/check.py` | Each check run: fast or full, how many passed, which failed |
| `tools/save.py` | Each saved version with its note and checks, and whether its dashboard is published |
| `tools/awake.py` | Each long run: the command, how long it took, the most memory it held, how it ended |
| `kit_common.record_run`, called by each analysis script | Each analysis: its name, kind, size and time. The full row is in `runs/run-log.csv` |

**The assistant writes the rest, at the time:**

| When | Command |
|---|---|
| At the start of every session | `python tools/log.py start --assistant "NAME" --model "MODEL"`, with `--developer "..."` and `--settings "..."` where you are told them. It also prints where the project stands |
| On every message from the lead, before anything else | `python tools/log.py prompt "the message, word for word"` (typos kept). For a long message: `--file FILE`. Name attachments with `--attached` |
| Before work larger than a small fix | `python tools/log.py plan "..."` |
| When a decision is made | `python tools/log.py decision "..." --by lead --ref "the form field or message"`. A choice of your own is `--by assistant`. The dated list stays in `decisions.md` |
| When a piece of work is done | `python tools/log.py did "..." --files "..." --run "the command" --result "numbers copied from its output" --not-done "..."`. For work that was read and not run: `--checked "by reading, not run"` |
| When something is found | `python tools/log.py finding "..." --ref N` (the number in the findings register) |
| When a helper agent is used | `python tools/log.py helper "the brief" --result "what it reported" --checked "how its claims were checked" --model "the helper's model"` (the model where you chose it or were told it) |
| When an earlier entry was wrong | `python tools/log.py correct N "what entry N should have said"` |
| Before stopping | `python tools/log.py end --done "..." --not-done "what was not done or not checked"` |

## Rules

- **Log first.** The prompt is recorded before the work it asks for starts. If a session stops without warning, the
  record still holds everything up to the last command.
- **Each chat keeps its own session number.** `log.py start` prints it; give it to every later command (`--session N`),
  and set `SHEENA_SESSION=N` for every other tool that writes to the log (`check.py`, `save.py`, `awake.py`, `form.py`,
  `decide.py`, `cluster.py` and the review and parameter tools; in PowerShell, `$env:SHEENA_SESSION=N`). The answers to
  a form go to the chat that opened it. Without the number an entry goes to the newest
  session, so a second chat in the same folder would take the first chat's work under its own name and model.
- **A save needs the log.** `tools/save.py` refuses to save while the log holds no prompt from the lead for the
  session in progress, or does not say what was done or decided since the last save, or has been changed. Several saves may
  answer one prompt. The record of the work is saved with the work.
- **Word for word.** A prompt is not tidied, shortened or summarised. A summary of a long attachment is a note, not
  the prompt. The one exception: a password, a token or a record of an individual patient inside a message is left
  out, and its place marked, for example "[left out: a password]"; the rest stays word for word.
- **Results are copied, not remembered.** A number in an entry is copied from the output of the command named in the
  entry, or from a file the entry names.
- **Say what was not done.** Every piece of work says what was not run and not checked.
- **Say whether it was run or read.** An entry for work that ran something gives the command (`--run`) and what it
  printed (`--result`). An entry for work that was only read says so: `--checked "by reading, not run"`. The report on
  how AI was used counts the three kinds apart (run; read; neither said), and a reader of AI-assisted work looks at
  that count first: an entry that says neither tells them nothing.
- **Name the model.** Each session names its model as the software gives it, or "not told"; each helper agent's
  entry names the helper's model where you chose it or were told it. The assistant software's own record of which
  model wrote each message is kept with the conversation (`log/transcripts/models.csv`, written at every save: the
  time and the model of each message, none of its words), and the report trusts that record over what the
  assistant wrote. It ties a model to a piece of work by time, so write each entry when the work is done, not
  later in a batch.
- **Times come from the clock.** The tool writes them. For a date in another record (`decisions.md`, `STATUS.md`), take
  it from `python tools/log.py now`. Do not write a date or a time from memory.
- **Nothing is rewritten.** A wrong entry stays; a correction is a new entry that names it.
- **What does not go in.** Passwords, tokens, records of individual patients, and the text of sources whose terms
  forbid copying. The log may be read by people outside the project. Entries may hold names of files and folders;
  the lead reads the log before it is shared.
- **One log per project.** A second, hand-written log across projects is the lead's choice
  (`templates/development-log.md`); it takes what it says about a project from that project's log.

## The whole conversation

The log is what the assistant wrote down. The conversation itself is kept as well: everything the lead wrote,
everything the assistant replied, and every command the assistant ran with what came back, as the assistant software
recorded it. `tools/save.py` exports it at every save (`python tools/transcript.py export`), with nothing for the
assistant or the lead to do.

| File | What |
|---|---|
| `log/transcripts/NAME.jsonl` | One conversation: one entry per line, in order, with the software's times |
| `log/transcripts/NAME.md` | The same as a page to read. A long result is cut short there and is whole in the `.jsonl` |
| `log/transcripts/manifest.csv` | One row per conversation: the software, the period, the number of entries, the size, and the fingerprint (SHA-256) of the file |
| `log/transcript-mark.txt` | The project's mark (below) |

- **How a conversation is known to be this project's.** The project has a mark, a line of letters and digits.
  `python tools/log.py start` prints it at the start of every session and every save prints it, so the software's
  record of the conversation holds it. The export takes each conversation that holds the mark, and each that was
  started in the project folder. Leave the mark in the output; do not type it into another project's conversation.
- **Where it looks.** On this computer, in the stores of GitHub Copilot (its command-line tool and its agent in VS
  Code) and of Claude Code. A conversation held with other software is not found: export it in that software and
  bring the file in, `python tools/transcript.py add FILE --software "NAME"`. A conversation held on another
  computer is exported when a version is saved there. A save that finds none says so.
- **A version holds the conversation up to its save.** What is said after the last save is in no version until the
  next one. The record grows with the conversation (a long day's work can be 10 MB); each save says how large it is.
- **What is left out,** and counted in the first line of each file so that the gap shows: the assistant software's
  own set-up text and bookkeeping, which are not part of the conversation; the assistant's private working notes,
  where the software keeps any; pictures; and anything that looks like a password, a key or a token, which is
  replaced by a note. A helper agent's work is in the record, marked as the helper's.
- **It holds whatever was printed.** A command that printed rows of data put them in the conversation, and the
  export cannot tell a record of a patient from any other line. So:
  - a project with published, aggregate or synthetic data only keeps the record with each version (the default);
  - a project that holds patient-level or otherwise restricted data keeps it beside the versions:
    `python tools/transcript.py keep beside --why "..." --by lead`. The files are then kept in
    `log/transcripts-local/`, outside version control (in a synchronised folder they still reach the lead's cloud
    storage: say so), and each version holds their fingerprints in
    `manifest.csv`, so the record can later be shown to be the one that existed at the save. The lead decides this
    at set-up (`playbooks/0-start.md`), and it can be changed later; what earlier versions hold stays in them;
  - the lead may switch the export off (`keep off --why "..."`). Every save then says that no record is kept.
- **Before it leaves the project** the lead reads it, as with the log. It is never published with the dashboard.
- `python tools/transcript.py status` lists what has been exported and where it is kept.

## Picking up a project that has no log, or an incomplete one

Start the log now (`python tools/log.py start ...`). Then record what came before as one or more notes, each saying
plainly that it was written afterwards and from what (an earlier hand-written log, the saved versions, the run log,
the record of a chat): `python tools/log.py note "Written afterwards from ...: ..."`. Do not enter earlier prompts as
if they had been logged at the time.

## For a publication or a reviewer

- The whole conversation behind the work is in `log/transcripts/` (above), for a reader who wants more than the log.
- `log/activity-log.md` is the document to hand over, with `decisions.md`, `versions.csv`, `runs/run-log.csv`,
  `reports/validation-report.md`, `reports/time-report.md` (once there is a time to report) and, for a legacy model,
  `reports/findings-register.csv`. All are in every saved version from the time they exist, so the record as it stood at any version can be shown (`git show vN:log/activity-log.md`).
- `python tools/log.py stats` gives the counts for the statement on how the AI assistant was used
  (`playbooks/7-report.md`): the period, the number of sessions, the assistants and models, the prompts, the decisions
  by the lead and by the assistant, the checks, the saved versions.
- `python tools/log.py verify` shows that no entry was changed or removed after it was written, within the limit
  stated under "What it is".
- The lead reads the log before it leaves the project. It is not published with the dashboard unless the lead decides
  so and records the decision.

## What the log cannot show

It records what the assistant entered and what the tools did. A command run outside the tools, or work the assistant
did not enter, is not in it; the conversation record ("The whole conversation") holds every command the assistant
ran, for the software it can read. The saved versions show what changed in the files whatever the log says, and the checks
show whether the files pass; read the three together.
