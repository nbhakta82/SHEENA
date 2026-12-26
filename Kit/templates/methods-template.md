# Methods: {{model}}

<!-- The text of the methods section (playbooks/7-report.md, "The methods section"). reports/methods/build_methods.py fills
each {{field}} from the project's files and writes reports/methods/methods.md; edit this template, never that file.
Replace each mark that begins with "[write" by prose; the build stops while one is left. Keep figures out of the prose:
use a {{field}}. The text has the three layers of playbooks/7-report.md: the model in one page; how the model works
(its sections follow CHEERS 2022); the decisions and how to change them; then the reference tables. The headings under
"How the model works" are named in the table at the end (which CHEERS 2022 item is reported where); the build stops if
a heading named there is missing, so rename a heading in both places. An item that does not apply is not left out: say
that it does not apply and why (for example "No distributional analysis was done, because ...").
In the audit of a legacy model Gates 1 to 3 are not signed (playbooks/route-legacy.md, "Gates on this route"): where a
mark says "as signed at Gate 1, 2 or 3", write instead what the legacy model does, as described in
reports/legacy-description.md and confirmed by the lead in the forms named there, and say that it is a description of
the model as built, not a choice made in this project. -->

Version {{version}}. Reported following CHEERS 2022 (Husereau et al., Value in Health 2022;25(1):3-9); the table at the
end says where each of its 28 items is reported.

## The model in one page

[write: one page a reader can stop after. The question and who decides; who is simulated; the strategies; the kind of
model, its states and what moves people between them, in three or four sentences; the main results (as fields, from
the base case) and the one or two things that most limit them; which inputs are placeholders and which findings are
open. No detail that the sections below give. The structure picture drawn from inputs/structure.csv is the figure that
goes with it: put it after this paragraph, outside these brackets, on a line of its own, written as an exclamation mark,
the caption in square brackets and then ../structure-NAME.svg in round brackets (the path from this file, which a
Markdown viewer, the dashboard and the printed page all read); the dashboard and the printed page then hold the picture itself]

## How the model works

### Background and question

[write: the context, the question the model answers and why it matters for a decision in policy or practice (CHEERS item
3). Then the analysis plan (item 4): in a project built with SHEENA the question, the structure and the inputs are signed
at Gates 1 to 3 before any analysis is run, so those signed documents (decision-problem.md, reports/structure.md,
reports/parameters.md) are the plan; give the dates they were signed and say where a reader can see them, or name a
separate health economic analysis plan if there is one]

### Decision problem and setting

[write: who is modelled, with the characteristics that matter (item 5); the setting and location (item 6); the strategies
compared, including current practice, and why these (item 7); the perspective and why (item 8); the time horizon and why
it is long enough (item 9); the discount rates and the reference case they come from (item 10); all as signed at Gate 1
in decision-problem.md]

### Outcomes and costs

[write: the outcomes used as measures of benefit and of harm (item 11); how each was measured (item 12); how health was
valued, and whose values the quality-of-life weights are (item 13); which costs are counted and how each was valued
(item 14); the currency, the price year, and any conversion or inflation applied (item 15)]

### The model

[write: the kind of model (decision tree, cohort or patient-level) and why this kind (item 16); its states and moves;
the cycle length; how competing risks are combined; whether and how time within a cycle is corrected for (none,
half-cycle, life-table or Simpson's rule) and why; how discounting is applied; the structural assumptions; as signed at
Gate 2 in reports/structure.md. Say where a reader who disagrees with a choice would change it. Say whether the model is
publicly available and where it can be had (item 16)]

### Inputs

{{n_parameters}} parameters, {{sources_said}}, are listed with their sources, values, ranges and distributions in the
results workbook. Placeholders, to be replaced before the results are used: {{placeholders}}.

[write: how the main inputs were found and turned into model values: the search, the rules for conversion (a
probability over several years to a yearly rate; a hazard ratio applied to a rate), and any extrapolation beyond the
data (items 17 and 22), as signed at Gate 3]

### Validation

[write: the checks and the validation steps, what they found and what was changed, as signed at Gate 4 in
reports/validation-report.md; the steps not done and why (item 17). For a model rebuilt from an earlier one: which
version was taken as the version of record and who said so, what the rebuilt engine reproduces (the original output files,
patient by patient, or averages within chance), whether the published results are those of that version, and that the
corrected model is the engine with the corrections the lead decided switched on]

The null tests considered for the model, which of them the lead decided apply, and the result of each:

{{null_tests}}

The points found about an earlier model that this one rebuilds or updates, each with its status and the lead's decision
(in the files: `reports/findings-register.csv`):

{{findings}}

### Analyses

{{analyses}}

[write: how uncertainty was characterised (item 20): the one-way analysis, what each scenario assumes, the probabilistic
analysis with its number of draws and how that number was chosen, and which results are full runs and which limited
runs. How results vary between subgroups (item 18), or that no subgroup was analysed and why. How effects are
distributed across groups, or any adjustment for priority populations (item 19), as decided at Gate 1, or that no
distributional analysis was done and why]

### Engagement with patients and others affected

[write: how patients, the public, clinicians, payers or other stakeholders were engaged in the design of the study
(item 21), as the lead set out at Gate 1 in decision-problem.md, and what difference that made (item 25); or that there
was none. The content experts who reviewed the structure
at Gate 2 are named here]

### Computing

{{computing}}

### Use of an AI assistant

[write: how the assistant was used and what people checked (the whole conversation is kept with each saved version,
in `log/transcripts/`, or on the lead's computer with its fingerprint in each version: say which, and that it can be
asked for): who made the decisions, which the assistant proposed and the
lead confirmed, and what was checked at each gate. Cover, in plain words, the points a reader of AI-assisted work is
asked for (the ISPOR working group's ELEVATE-GenAI guidance on large language models in health economics, Value in Health
2025, doi:10.1016/j.jval.2025.06.018; NICE's draft AI methods for evidence framework, ECD20, 2026): which assistant and
model, and when (the sentence and the list below are filled from the records); what the assistant did itself (it wrote
and ran the code, the checks and the analyses) and what a person decided and signed; how its output was checked for accuracy
and completeness (the checks are scripts; the reproduction or the null tests; the independent review, and whether a
person read the code); how made-up facts were guarded against (no clinical number from the assistant; every source
looked up before it was cited); how the work can be repeated (the activity log holds every prompt, decision and check;
every version is saved); and what data the assistant was given (no patient-level data, or the approval that covers it).
Do not write that the assistant "only supported" the work, and do not write that the work meets either document: the
report on how AI was used says what was done, row by row, and a reader judges]

{{ai_models}}

From the activity log:
<!-- For the assistant: the counts below come from python tools/log.py stats. -->

{{ai_use}}

{{ai_report}}

### Funding and conflicts of interest

**Funding.** {{funding}}

**Conflicts of interest.** {{conflicts}}

## How it was built, checked and limited

Optional for a model built new; for a rebuild or an audit write each, or say why it does not apply
(`playbooks/7-report.md`, "How each section is written").

### How the model was developed

[write: each step, what it was compared with, what it showed, and when and by whom it was signed, from the signed
reports; what the work started from; the rule for gaps]

### How it was checked, and what nobody checked

[write: what was run, what each check can and cannot see, what was not done]

### Known and not hidden

[write: the limits in plain words, one line each, and who has and has not reviewed the model]

## Decisions and how to change them

The key decisions, as questions, with what was considered and chosen:

{{key_decisions}}

Every decision that sets a number, with where it is changed and what it moves when changed on its own. A reader who
disagrees with one marks it "change to" and says to what. The dated record of who decided what stays the record of
decisions (in the files: `decisions.md`).

{{decision_register}}

To change one: edit the file named in its row (an input, a scenario, a named option of the engine), run the analyses
again from a saved version, rebuild this text and the dashboard, and run `python tools/check.py --changed`.

## Reference tables

Every parameter with its value, source and status, the scenarios, and the states and moves are in the tables that
follow this text in the dashboard's Model and data view, and in the results workbook.

## Where each CHEERS 2022 item is reported

{{cheers}}
