# How a SHEENA project runs

One picture of the whole of a project: the stages from set-up to release, and for each, what the lead is asked to
decide or sign, which check runs, and where a second AI model reviews the work. It summarises three rules, which hold
the detail: the gates (`AGENTS.md`, "Who decides what"), which check, when (`playbooks/5-verify.md`, "Which check,
when"), and when a second AI reviews (`playbooks/review.md`, "When a second AI reviews, and how").

![The stages of a project, with what the lead is asked, which check runs and where a second AI model reviews](process-map.svg)

The same, as a table:

| Stage | The lead | The checks | A second AI model |
|---|---|---|---|
| Set-up | Set-up form: the project, new or update, computing, AI agreement | Quick checks as the work goes | - |
| Question (Gate 1) | Signs the question | Quick checks; Before each save: checks of what changed | - |
| Structure (Gate 2) | Shares drawings and files; Signs the structure | Quick checks; Before each save: checks of what changed | - |
| Evidence (Gate 3) | Checks each value and its source; Signs the evidence | Quick checks, including the values; Before each save: checks of what changed | - |
| Build | Decides on findings and on the tests the model must pass | Checks of what changed, before each save and each analysis | - |
| Validation (Gate 4) | Signs the validation | Every check, before first signing | The model and its checks |
| Analyses | Chooses which computer runs long analyses; Judges the dashboard | Checks of what changed, before each save and each analysis | The dashboard, before the lead judges it |
| Release (Gate 5) | Says whether the dashboard may go on a public website; Signs the release | Every check, before signing | The dashboard, before it goes online and if a view changed |
| Newer draft (of SHEENA) | Agrees to move to the newer draft | A quick check of the new SHEENA tools; Then checks of what changed | - |

At any stage: what goes to people outside the project and could change a result or be quoted is reviewed by a second
AI model before it is sent. Every save needs the checks of what changed to pass; an analysis whose results will be reported runs
on checked files. The lead may decide a review is not made: the gate's form then says so, and why. Before Gate 5 a gate
is signed again only for a fundamental change; everything else is asked in the chat and confirmed at Gate 5.

**After Gate 5** the release is made by itself (`tools/release.py`), and no gate is signed, no form opened and no check or
review made while the engine and inputs are as released: a save runs only two silent checks and publishes the page.
When the engine or inputs change (a data set from another project built into the model, for example), what the change
can affect is checked and Gate 5 is signed once again, with the changed files listed.

## What the three rows mean

- **The lead** decides and signs, in forms in the browser for the gates and set lists, and otherwise in the chat. Five
  gates are signed; the other forms record a choice and are not signed. Nothing passes a gate on the assistant's judgement.
- **The checks** are scripts. The quick checks take seconds and run as the work goes. The checks of what changed
  run every longer check that an edit can affect, and carry the others with the date they last passed; a save needs them to
  pass. Answering a form runs no checks. Every check runs, at full size, before Gate 4 is first signed and before Gate 5;
  a page published at a save is the one that save's check passed. A move to a newer draft of SHEENA tests this computer and the tools the project changed, then runs only
  the checks that use a tool that changed.
- **A second AI model** is a fresh session on a different model, given the files and a brief, never the conversation.
  It reviews the model before Gate 4; the dashboard before the lead judges it, before it first goes on a public
  website, and again before Gate 5 if a view or what it says changed; and what goes to people outside the project. What it says is
  checked before it is acted on.

## Technical detail: changing the picture

The picture and the table above are drawn from one list, in `tools/draw_process.py`. Change the list there and run
`python tools/draw_process.py`, never the picture or the table by hand; its self-test fails if the two differ. The
picture keeps to the house style (`skills/house-style/SKILL.md`): check it with `python tools/check_look.py design/process-map.svg`.
