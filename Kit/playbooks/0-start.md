# 0 Start a project

**Purpose.** Make the project folder, set up the software, start its record and choose the route, while asking the
lead only what a command cannot find out.

## How the lead starts

In their own words. "I want to build a new model of ...", "Can you check our old hemophilia model?", "Let's start
something on Hodgkin lymphoma" are all enough. The lead does not need a set phrase, a file name or a path. Do not ask
them to type one, and do not ask them to make a folder or copy a path: you do that.

## The rule for set-up

**Check, then recommend, then ask once.** Anything a command can find out (which Python is installed, whether git is
there and has a name and email, whether a folder is synchronised by a cloud service, how much disk is free) is checked
by `python tools/preflight.py`, not asked. Everything else is put to the lead in **one form with your recommendation
already chosen**, so they can approve it all in one reply. Nothing is created until they approve.

## The assistant does

1. **Check this computer.** From the SHEENA folder, before asking anything:
   `python tools/preflight.py --name "NAME" --route ROUTE`. Use the name and route the lead's words suggest. If they
   do not say, use "New model" and `new` for now: the check does not depend on them, only the folder names do. It
   changes nothing. It reports each item as *ready*, *will be set up* (by the next step, with no action from the lead),
   *needs the lead*, or *optional*, and recommends the project folder (beside SHEENA, in `Projects/`, which `tools/new_project.py` makes if it is not there; a lead who names
   another place is followed: check it with `python tools/preflight.py --name "NAME" --folder "PLACE"`), the Python
   environment (in `~/ModelKit-envs/`, outside any synchronised folder), and the git data (in `~/ModelKit-versions/`
   when the project folder is synchronised). The name and email for saved versions come from git's own setting or, if
   it has none, are recommended from the most recently used project on this computer (cleaned of "(via assistant)",
   never a placeholder such as "Model kit"); that one *needs the lead*, because another project's name may not be
   theirs, so the Software row shows it as the recommendation for the lead to confirm.
   The check also lists the models already beside SHEENA (earlier projects and folders of legacy model files). Read
   the decision problem or description of any that could touch the lead's topic. **Recommend the route from what you
   find, and say why:** an existing model of the same disease and question points to an audit or an update (name it);
   a related model that could supply part of the evidence (for example the numbers of patients by country) points to
   a new model that draws on it (name it, and what it could supply); nothing related points to a new model ("no
   existing model of X was found beside SHEENA"). Where the lead's words already say (they have an old model, or
   they are starting fresh), follow them, and still mention a related model you found. When the check flags
   *possibly the same model already* (an earlier project or legacy folder whose name shares a distinctive word, such as
   the disease, with the new name), say in the "What you are doing" row which one and how far it got (its route and
   gate), and recommend continuing or updating it rather than a second project of the same model, unless it is
   clearly a different model.
   If something *needs the lead* that you can fix with their permission (for example installing uv, which brings
   its own Python, or starting the Mac's installer for git), offer to do it as an option in the form.
2. **Put one form to the lead,** with the recommendation chosen in each row, as a page in their browser:
   `python tools/setup_form.py open --name "NAME" --route ROUTE --why "what you found, in a sentence or two"` (with
   `--practice` where the lead's words say it is teaching, a test or a first sketch; `--cluster "..."` to recommend
   one). It is the same page as every later form, made before the project exists; it holds the rows below and what
   `tools/preflight.py` found. To change a recommendation, edit the file it names and run `open` again. Tell the
   lead in one line that the page is open and what pressing Done will do. When they have, read the answers with
   `python tools/setup_form.py answers`: it prints each answer, the command for step 3, and what else the answers
   ask of you.
   If the page cannot be opened (the tool says so), show the same rows as a table in your message, which the lead
   accepts with "yes" or changes row by row, and say that the page could not be opened on this computer. The rows:

   | | Recommended | Other options |
   |---|---|---|
   | What you are doing | Build a new model: no existing model of this question was found; the Global Childhood Cancer project could supply patient numbers by country | Check an existing model (audit); update an existing model |
   | Kind of project | A real analysis: its sources are searched for and checked, and its results may be used once you release them | A practice project (teaching, a test of the kit, a first sketch to see whether a question is worth modelling): no search of the literature is made, and everything it makes says "Practice model, not for use" |
   | Name of the model, as readers will see it | "Hodgkin lymphoma late effects model" | Your wording |
   | Project folder | `.../Microsimulation AI Toolkit/Projects/Hodgkin lymphoma late effects model` | Somewhere else |
   | Software | Python 3.9.6 found; environment and version history set up outside OneDrive; saved versions signed "N. Lead <email>" | Another name or email on saved versions |
   | Data | Published, aggregate or synthetic data only | Patient-level data, with an approval you will name |
   | Agreement for the AI assistant | (nothing chosen: only the lead knows) | My institution's agreement with the provider of the assistant software, named; a personal or free account; not known yet |
   | Website for the dashboard | Decide later, when the first dashboard exists | Set up now (you make an empty GitHub repository) |
   | Computing cluster for long runs | None: everything runs on this computer, and you are asked again only if a run would take more than 4 hours | St. Jude HPC (guided: step-by-step help from `playbooks/cluster-st-jude.md`); another cluster: name it and its scheduler (LSF or Slurm) |
   | Hand-written log across projects | No: the project's own activity log is enough | Yes |
   | Record of our conversation | Saved with each version: the whole conversation (your messages, my replies, every command and its result), for anyone who later asks how the work was done | Kept beside the versions, not in them (in a synchronised folder it still reaches your cloud storage), with its fingerprint in each version (recommend this where the Data row says patient-level data); not kept |

   The agreement is asked once, here, because whatever the assistant reads is sent to the company that runs the AI
   model, and the report on how AI was used states the agreement that covers this (`7-report.md`). Never choose it
   for the lead. A project set up before the form asked records it once in the lead's words:
   `python tools/ai_use_report.py agreement "..."`.
   For the cluster row, recommend what the lead's most recent project on this computer recorded under "Computing" in
   its `decision-problem.md`, if any; otherwise "None". Many leads have no cluster: never present one as needed.
   Enter the answer under "Computing" in the new project's `decision-problem.md`.
   A reply that fills the blank rows and objects to nothing is approval of the rest; do not ask again. If you supply
   a value the lead left open (for example the model's name, from their words), say so in your next message and that
   it can still be changed.
   Say in one line under the form what will happen when they say yes: the folder is made, the software installed
   (a few minutes), and the first check run. Say also that the project keeps an activity log of every message,
   decision, check, run and save (`playbooks/activity-log.md`), saved with each version, which is what a co-author or a
   reviewer can be shown. Ask only about the rows the lead must decide; leave out the rows the check settled and show
   them as one line ("Python, git and disk space: ready").
3. **Make and set up the project with one command,** using the approved answers:
   `python tools/new_project.py "FOLDER" --route ROUTE --name "NAME" --setup --env ENV --python PYTHON` (with
   `--practice` where the lead chose a practice project; `setup_form.py answers` prints the whole command), adding
   `--git-data GITDATA` when the folder is synchronised and `--git-name "..." --git-email "..."` when git has no name
   and email of its own. Take every value from `tools/preflight.py --json`. It copies SHEENA whole, makes the project's
   folders, puts the forms from `templates/` in place (in every project the findings register, which stays empty for a
   new model, and the decision register of the methods text; for an audit or an update also the description of the legacy model and the tables that compare the
   publication and the versions), makes the Python
   environment and installs `requirements.txt` into it, starts version control, runs the first check, writes the
   environment into `STATUS.md` and starts the activity log. Tell the lead in a line or two what was set up and
   anything that was not. If a step failed, the command says which and why; fix it or ask, and do not go on as if it
   had worked.
4. **Move into the project folder yourself.** If your assistant can change the folder it works in (some can, with a
   tool or a command), do it now. Only if it cannot, ask the lead to open the project folder in the assistant, and give
   them the folder's name to click on. Do not ask them to type a path.
5. **Keep the set-up form with the project:** `python tools/setup_form.py keep "FOLDER"` puts the form and the
   lead's answers in the project (`reports/forms/setup.json`, `setup.answers.json`) and closes the page. Then
   **start the session and record the lead's messages** (`AGENTS.md`, "Before anything else"). The messages that
   asked for the project and answered the form were written before the folder existed: enter them now, word for word,
   as the first prompts of the new project's log, after one note that says so:
   `python tools/log.py note "The next messages were given in the SHEENA folder, before the project folder was made."`,
   then `python tools/log.py prompt "..."` for each.
   Never start a log in the SHEENA folder itself; the tool refuses.
   Where the set-up choices were put to the lead as a table in the chat (the page could not be opened, or the lead
   asked for the table), there is no form to keep: leave out the first command, and enter the lead's message that
   answered the table among the first prompts. Step 6 then writes each answer into `decisions.md`.
6. **Write the first entries** in `decisions.md` (the route, the name, the answers on data, the website and the logs,
   each decided by the lead through the form) and complete the first `STATUS.md`. Show the lead the planned AI models
   and record what they choose (`AGENTS.md`, "Show the planned AI models at the start"). Take the date from
   `python tools/log.py now`. If the lead chose patient-level data, record the approval in `decision-problem.md` before
   any such file is opened, and record that individual records are never shown or published. Set where the record
   of the conversation is kept if the lead did not take the default: `python tools/transcript.py keep beside --why
   "..." --by lead` (always for patient-level data unless the lead decides otherwise and says why), or `keep off --why "..." --by lead`.
   `--by` is required and names who decided: where you set it before the lead has said so, give
   `--by "Assistant, to be confirmed"` and ask.
7. If the lead chose to set up the website now, follow `playbooks/7-report.md`, "Putting the dashboard on a website".
   Do not assume an account or reuse another project's repository.

Then go straight on to the next playbook in the same session. The lead should not have to say "now start the
question".

## One model to a project

A project has one chain of five gates and one dashboard, so **a second model belongs in a project of its own.** In the Global
Childhood Cancer project (December 2026) a new model was designed beside the rebuilt one: signing the new model's second gate
again marked the rebuilt model's four validation signatures "needs review", and while any is marked a save does not publish the
dashboard, so the lead had to sign four unchanged forms again and the page waited. If the new model uses part of the old one,
start its project with a fixed copy of that part, recorded in its `decisions.md` with the version it was copied from, and say in
both projects' status pages which is which. (Whether SHEENA should let one project hold a chain of gates for each model was put to
the lead on 22 December 2026, who chose to give this advice and build nothing.)

## If the folder already exists

If it is a copy of SHEENA with nothing else in it, put the forms in place by hand as `tools/new_project.py` lists them,
set up the software as its `--setup` step does, and start the log with
`python tools/log.py start --assistant "NAME" --model "MODEL"`.

## The lead provides

- Their goal, in their own words, and approval of the form (or changes to it).
- The existing model files, if any, or where they are. They go in `legacy/`, copied with
  `python tools/legacy_files.py copy`, and are never edited. A TreeAge file can be read without TreeAge; no licensed
  modelling program needs to be installed.

## Next

- Audit or update: `route-legacy.md`.
- New: `1-question.md`.
