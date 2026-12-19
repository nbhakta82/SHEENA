# Status

Project built with SHEENA.

Kept true by the assistant as the work goes, so that any session on any computer can pick the work up.
Last update (from the clock: `python tools/log.py now`):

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
| Start a session | `python tools/log.py start --assistant "NAME" --model "MODEL"` |
| Record the lead's message | `python tools/log.py prompt "..."` |
| Fast checks | `python tools/check.py` |
| All checks | `python tools/check.py --full` |
| Record what was done | `python tools/log.py did "..."` |
| Time report | `python tools/time_report.py` |
| Save a version | `python tools/save.py --note "what changed and why"` |
| List saved versions | `python tools/save.py --list` |
