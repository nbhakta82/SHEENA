# SHEENA

<img src="design/sheena-logo.svg" alt="SHEENA" width="360">

**SHEENA** — **S**imulation support for **H**ealth economics **E**vidence to **E**nable **N**ew **A**nalyses for health interventions and policy.

SHEENA is a way of working for building, checking and updating decision models with an AI coding assistant.
It is written for a clinician who knows the disease and the methods and does not write code.

You decide. The assistant proposes, builds, checks and explains.

## What you need

- An AI assistant that can read files and run commands in a folder on your computer (for example the assistants in
  VS Code, Claude Code or similar). A chat window alone can help you design and review, but cannot run the checks.
- A project folder made from this one. A project is a copy of the whole of SHEENA with the project's own files
  beside it; the assistant makes it with one command (below). One folder per project, not inside this folder.
- Python, which is free. No TreeAge or other licensed modelling program is needed, for new models or for old ones.
  An existing TreeAge file can be read without TreeAge.

## Start

Open this folder in your assistant and say what you want, in your own words. For example:

> I want to build a new model of late effects after Hodgkin lymphoma.

> Can you check our old hemophilia B model?

You do not need a set phrase, a file name or a path. The assistant first checks your computer by itself (Python, git,
disk space, whether your folders are synchronised by OneDrive or similar), then shows you **one short form** in your browser (or, where a page cannot be opened, as a table in its message) with its
recommendation already chosen for each choice: what you are doing, what to call the model, where the project folder
goes, and a few questions on data and sharing. Reply "yes", or change what you want. It then makes the folder, installs
the software and runs the first check (a few minutes), moves into the project folder, and goes on to the first step.

Next time, open the project folder (in `Projects/`, beside this one) and carry on in your own words, for example
"Where were we?". The assistant reads where the work stands before it does anything.

The three routes:

| Route | When | First playbook |
|---|---|---|
| Audit | You have an existing model (TreeAge, R, Excel) and want to know that it does what it says | `playbooks/route-legacy.md` |
| Update | You have an existing model and new data or a new question | `playbooks/route-legacy.md`, then 1 to 7 |
| New | You are starting from a question | `playbooks/1-question.md` |

## The five points where you sign

One picture of the whole process, with what you are asked at each stage, which checks run and where a second AI model
reviews the work: `design/process.md`.

| Gate | You approve |
|---|---|
| 1 Question | Population, strategies, outcomes, perspective, time horizon, reference case |
| 2 Structure | The picture of the model and the type of model |
| 3 Evidence | Every input value and where it came from |
| 4 Validation | The report of what was checked and what was found |
| 5 Release | The results and the wording |

Nothing passes a gate without your signature in `sign-off.md`. You sign in a form the assistant opens in your browser:
its recommendations are already chosen, anything it is unsure of is marked, and you change, comment, save, and sign
when you are content. The form writes the document, the sign-off and the log itself.

Each gate is signed once. Before the release, a signed gate is signed again only for a fundamental change (the question,
the structure, how the model calculates, or which model is the one of record); other changes are asked in the chat, in
plain words with a recommendation, and confirmed when you sign Gate 5. Signing Gate 5 makes the release: the documents
are rebuilt, saved and published, and nothing is signed or checked again while the model and its inputs stay as
released. If they change, the change is checked and you sign Gate 5 once more.

With the structure you also decide which null tests the model is given (for example: a patient who gets no treatment
must come out like the comparator; a scenario that changes nothing must give the base case). The assistant lists the
candidates and recommends for each whether it applies; you choose. The ones that apply are always run, in seconds, and
always reported; what is done about one that does not pass is again your decision.

## The record of the work

Every project keeps an activity log by itself: each message you write, each decision, each check, analysis and saved
version, in order, with the time from the computer's clock. The tools record what they do, the assistant records the
rest as it happens, and a version cannot be saved until the log holds your message for that session and what was done
since the last save. Entries are never edited afterwards, and a
command shows that none was changed. The log is saved with every version as a page you can read and hand to a
co-author, a journal or a reviewer: `log/activity-log.md`. See `playbooks/activity-log.md`.

The conversation itself is kept too, where the lead has not switched it off. At every save the exchange (your messages, the assistant's replies, the
commands it ran and what came back) is exported from the assistant software into `log/transcripts/` and saved with
the version, as a file and as a page to read. It works by itself for GitHub Copilot and Claude Code; for other
software you export the conversation there and the assistant brings it in; a save says when nothing could be exported. For a project with patient-level data
the record is kept beside the versions, not in them, and each version holds its fingerprint (in a synchronised folder it still reaches your cloud storage). You choose this in the first form.

## How long the analyses take

Once a project has a time to report, it keeps a time report, `reports/time-report.md`: how long the old model took to run (for example the hours
of cluster time behind an R model, read from its job logs), how long the rebuilt model takes for the base case and for
the uncertainty analysis, the two side by side for the same amount of work, and an estimate of what larger analyses
would need on your computer. It is rebuilt at every save. See `templates/times-columns.md`. When an estimate for one piece of work is more than 4 to 6 hours of your computer, the assistant stops and asks you whether to run it here, send it to a computing cluster (HPC), or make it smaller. The cluster is an option only if you have access to one: you are asked once, when the project is set up, and "no" is a fine answer. At St. Jude you can choose a guided option that takes you through the St. Jude cluster step by step.

## Sharing the dashboard on a website

If you want a link to share, create an empty repository for the project on GitHub, under your own account or your
group's. The assistant sets it up once, following `playbooks/7-report.md`. After that, each saved and checked version
appears on `https://OWNER.github.io/NAME/` within minutes, unless a gate still has to be signed for a fundamental
change or, after the release, the model or its inputs changed and Gate 5 is not yet signed again. The upload runs on a Mac. To upload from every Mac you work on, run `python3 tools/publish/setup.py --sign-in` and `--all` once on each. The newest five versions are kept on GitHub and in the
project's `releases/` folder; older ones are moved to an archive on your computer, and nothing is deleted.

## What is in SHEENA

| Folder or file | What it is |
|---|---|
| `AGENTS.md` | The standing instructions every assistant reads first |
| `playbooks/` | One page per stage: what you provide, what the assistant does, what you sign |
| `templates/` | The forms and tables a project fills in, including the register of findings about a legacy model, the description of a legacy model, the tables that set the publication and the versions side by side, and starting points for the null-test check and the check of the random-number streams |
| `tools/` | The forms you fill in and sign in your browser (`tools/form.py`), a check of the computer before a project is set up (`tools/preflight.py`), a new project folder with its software set up, the activity log, the time report, keep-awake, check, save, publish (the dashboard of each saved version to the project's own website), finding and copying the files of a legacy model with proof that each copy is whole, the reading of any files you share (a TreeAge or R model, slides, a spreadsheet, a photo of a sketch), the drawing of the model diagram and a check of it, the comparison of two sets of simulated results, the measurement of a dashboard's charts for text that is cut off or crossed by a line, R's random numbers reproduced so that a legacy R run can be replayed, the marking of runs that are replaced, a run prepared for a cluster and brought back, and a check of this folder itself |
| `skills/` | An order of work for a task that spans several pages, with the tool it needs: `skills/model-dashboard/` (building or reviewing a model's dashboard; capturing any dashboard tab by tab); `skills/house-style/` (the look of every page, figure, form and website, and `tools/check_look.py`, which measures it) |
| `design/` | Colours, type and layout for dashboards and figures, the SHEENA name and logo (`brand.md`, `sheena-logo.svg`), and the two reference dashboards to study before building one |

## Reports

Every report meant for you (results, a review, a plan, a gate document) is written once and given to you as a web page,
opened in your browser, and a PDF kept in the project: the question as its title, the answer first, and where each
number comes from.

## Worked examples

Two legacy models have been rebuilt with SHEENA. They are kept beside it, not in it. (Counts as of 29 December 2026.)

| Model | What was done |
|---|---|
| Hemophilia B (R, weekly cycles, costs and QALYs) | The first project started from this folder alone. The 2020 code was run unchanged and the rebuilt engine replays the original base-case files patient by patient; 53 of 57 findings settled, the five gates signed and a version released for quotation. Its list of where SHEENA fell short was used to improve these pages |
| Hodgkin lymphoma late effects (R, yearly cycles, QALYs) | Rebuilt, replayed against the original 2020 output files patient by patient, 27 findings (24 settled, 3 open), the corrections built as options that are off by default, a methods section, and a dashboard on a website; validation signed, not released |

## Working on more than one computer, or as a team

If you work on several computers, ask the assistant to share a project's version history between them; it follows
`playbooks/several-computers.md`, which also covers two chats on one project and what a team needs before several people change one project.

## Moving a project to a newer draft

A project is a copy of SHEENA as it was when the project began; it does not change when SHEENA does. To take a newer
draft into a project, ask the assistant in plain words ("move this project to the latest SHEENA"). It follows
`playbooks/upgrade.md`: it reads what changed since the project's draft, copies in only SHEENA's own files (never the
model, its inputs, its reports or its records), keeps any tool the project has extended, runs the checks, and records
the move. A project may also stay on its draft; that is recorded too.

## Changing SHEENA

After any change to the pages, the templates or the tools, run `python tools/check_kit.py` in this folder. It tests
that every file a page names exists, that no template or tool is forgotten, and that the tools that can test
themselves pass. Projects already started keep the copy of SHEENA they were made with until someone updates it.

## Credit and questions

SHEENA was developed by Nickhill Bhakta, St. Jude Global, St. Jude Children's Research Hospital. Questions: talk to
Nickhill Bhakta.

## Status of SHEENA

The draft number, what changed in each draft, and what has and has not been tested are in `KIT-STATUS.md`. The number
is stated there only, so that it cannot disagree with this page.
