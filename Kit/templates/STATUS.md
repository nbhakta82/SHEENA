# Status

Project built with SHEENA.

Kept true by the assistant as the work goes, so that any session on any computer can pick the work up.
Last update (from the clock: `python tools/log.py now`):

## Start here

Short enough to read whole; a new chat reads this first. Assistant software shows only the first 20 KB of a long file
unless it asks for more, so keep this page under 20 KB and move older dated paragraphs, word for word and oldest first,
to `STATUS-history.md` (`AGENTS.md`, "Picking up and leaving off"). Do not let one paragraph become the running account
of a whole stage.

| Work in progress | Where it stands (two or three sentences) | Read next |
|---|---|---|
| | | |
| **Signed and closed** | | |
| **Waiting for the lead** | | |

Rules in force (for example for two chats in one folder):

## The state now

- **Model** (the name used in text):
- **Route:**
- **Gate reached:**
- **Last saved version** (see `versions.csv`), and what it holds:
- **Not saved since:** what has been built or checked after that version and is not yet saved or published, and what
  it is waiting for.
- **Stored runs in use:** the analyses in `runs/` the current results come from, and when the engine and inputs last
  changed. Runs marked superseded in `runs/run-log.csv` are not in use.
- **Where things stand:**
- **Open questions for the lead:**
- **Next step:**
- **Not yet checked:**
- **Activity log:** `log/activity-log.md` (every prompt, decision, check, run and save; `python tools/log.py show`).
- **Time report:** `reports/time-report.md` (the legacy model's times, the engine's, and what is to come).

## Environment

Written so that another session, or another computer, can make it again. Nothing here is inside a folder that a cloud
service synchronises, or inside the storage of one chat.

- **Python:** where the environment is, and the command that makes it from `requirements.txt`.
- **Version history (git data):** where it is kept.
- **Other software** (for example the version of R that runs a legacy model): where it is, the exact command that
  installed it, and anything that had to be worked round.
- **Files kept elsewhere** (a group share, large original outputs): where, and how they are reached and read.

## How to run things

| To do this | Run |
|---|---|
| Start a session (prints this chat's session number N) | `python tools/log.py start --assistant "NAME" --model "MODEL"` |
| Record the lead's message | `python tools/log.py prompt "..." --session N` |
| Fast checks, while building | `python tools/check.py` |
| Before a save | `SHEENA_SESSION=N python tools/check.py --changed` |
| Before a gate is signed again (a fundamental change, or the engine or inputs after the release) | `python tools/check.py --gate` |
| Every check, before Gate 4 is first signed and before Gate 5 | `python tools/check.py --full` |
| Make the release after Gate 5 is signed (form.py wait does it by itself) | `python tools/release.py` |
| Record what was done | `python tools/log.py did "..." --session N` |
| A finished report for the lead (PDF, web page, opened) | `python tools/print_pages.py FILE.md --footer "..." --open` |
| Time report | `python tools/time_report.py` |
| Save a version | `SHEENA_SESSION=N python tools/save.py --note "what changed and why"` |
| List saved versions | `python tools/save.py --list` |

In a Windows shell, set `SHEENA_SESSION` first (PowerShell: `$env:SHEENA_SESSION=N`), then run the command.
