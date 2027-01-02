# 1 The question (Gate 1)

**Purpose.** Agree what decision the model informs, before any model is drawn.

## The assistant does

Draft the whole of `decision-problem.md` first, from what the lead has said, and put it to them in one pass: each
topic with your recommendation filled in and the main alternatives beside it. Do not interview topic by topic. Each
entry is one of four kinds, and the lead is never asked the same thing twice:

- **Filled in.** You are confident: your recommendation is chosen; the lead may change it.
- **Your choice** (`"unsure"` in the form). You are not confident which option is right: nothing is chosen, your
  recommendation is labelled, and one line says why you did not choose. Picking an option is the whole answer.
- **Question** (`"ask"`). You need a fact that is not one of the options (which countries, which products): the answer
  is filled in as far as you can, and a direct question with a free-text box sits under it, with a suggested answer
  where you have one.
- **Already decided** (`"fixed"`). The lead decided it before (the route and the data at set-up): shown, not asked.

The lead corrects the draft in one or two passes; you redraft from their answers and comments. The draft frames the question,
so say plainly that every entry is a proposal, and never fill in a clinical number. The topics:

- **Decision.** Who decides what, and what would change their decision.
- **Population.** Who enters the model, and the subgroups that matter.
- **Strategies.** Every option compared, including current practice.
- **Outcomes.** Clinical outcomes, life-years, QALYs or DALYs, costs, budget.
- **Type of analysis.** Clinical decision analysis, cost-effectiveness, budget impact, burden of disease, cost forecast.
- **Perspective and reference case.** Chosen from a named list (for example the US Second Panel, NICE, the iDSI
  Reference Case, WHO-CHOICE) or stated by the lead. The discount rate and the costs to include follow from it.
  Each reference case was written for a kind of setting (the Second Panel for the United States, NICE for England
  and Wales, iDSI for low- and middle-income settings), and the form says so beside each. If the lead chooses one
  written for another kind of setting than the analysis's, do not take it without remark and do not correct it: ask
  once, before the gate is signed ("iDSI was written for low- and middle-income settings and this analysis is for a
  US payer: is that the one you mean?"), and record the answer with the decision.
- **Time horizon** and why it is long enough.
- **Setting.** Country or countries, year of prices, currency.
- **Data.** What may be used, and any approved exception to the rule on patient-level data.
- **Who reviews.** The colleagues and content experts who will see the work.
- **Engagement and equity.** One entry, kept light: "None planned" is filled in, so the lead who plans neither does
  nothing. The alternatives beside it: patients, the public, clinicians, payers or others affected will help shape
  the study (who, about what, when); the results will be shown by group (by income, region, sex or another
  characteristic) or a priority population weighted; or both. It is asked here because neither can be added once the
  work is done: engagement has to happen during it, and results by group need the groups as subgroups of the
  population above, with their data, from the start. Propose nothing the lead has not said. A report following
  CHEERS 2022 states both (items 19, 21 and 25), and "none" is an accepted statement; the rest of the checklist is
  filled from the project's files when the methods text is built.

Put the draft in a form (`tools/form.py`; `AGENTS.md`, "Forms open in the lead's browser"): write
`reports/forms/gate1-question.json`, starting from `templates/forms/gate1-question.json`: one item for each row of
`decision-problem.md` that the lead has to decide or confirm (its `row` is the row's label), in the page's order,
with a line of help in plain words and the usual options. Fill in every mark in square brackets from what the lead
said; the form does not open while one is left. A request of yours that is not a row of the page (which stored
results the lead wants reproduced first; a file still to come) may be an item of the same form with no `row`: its
answer is kept in the form's record and the activity log and is not written into `decision-problem.md`, so carry
what it decides into `decisions.md` yourself. The amount a year of healthy life is taken to be worth (the
willingness-to-pay threshold) belongs to the reference case where the reference case names one, and is written in
that row; otherwise it is asked with the plan of analyses (`6-analyse.md`, step 4), since no result depends on it
before then. The starter fits a cost-effectiveness question best: for another
kind of question change the options, take out an entry that has no meaning there, and say in the document why. It
leaves out the rows that apply only with patient-level data or a computing cluster: add an item for each where the
lead chose either at set-up. A row that does not apply to this project (a cluster where none is used, patient-level data where there are
none) is not an item: write "Does not apply" and the reason in the document yourself, before the form is opened (a
document edited after the lead signed it has to be signed again). The route, the kind of project, patient-level data (yes or no) and the cluster (none, or its name) were decided
at set-up and are shown as decided, not asked again (`"fixed"`); the name given at set-up is filled in and can still be
changed here. The rows left out are the ones that follow from a "yes" (the "If yes" and "If one" rows). To make a
practice project a real one, at the lead's request take `"fixed"` off the kind of project, put "A real analysis" in
it with `propose`, and have the lead sign again. The form also takes
`"gate": 1`, `"gate_name": "Question"` and `"target": "decision-problem.md"`, and open it. Use `choice` or `multi` items
where the alternatives are clear, and give each a `help` line in plain words. After a draft is saved, read it with
`python tools/form.py status gate1-question`, then update the form: what the lead chose becomes the filled-in answer,
each comment is answered in that entry's help line, and anything new you need becomes a question. Where a comment
changes an answer (or you correct its spelling), put the new wording into the form with
`python tools/form.py propose gate1-question KEY "new wording" --why "..."`: the lead sees it filled in, marked
"Proposed", with the signed answer beside it, and only checks and signs. Do this after a signature too. A change
written only in `decisions.md` or the target document is lost when the form is signed again. Where the lead typed
free text, keep their words but correct plain typing errors (for example "released or refractor b-all" to "relapsed or
refractory B-ALL"), and list each correction in your next message and in the activity log. Ask only where the meaning
is truly unclear. A correction of spelling is not a change of the question; anything that changes the meaning is. Tell the lead in one line what changed, and open it again.
Before the lead signs, read the completed form back to them as a short paragraph and ask whether it is right. Record each answer in
`decisions.md`; an entry the lead accepted without changing is "Lead (accepted the assistant's proposal)".

## Gate 1

The lead signs in the form, which fills `decision-problem.md` and the Gate 1 row of `sign-off.md`. A later change to
the question is fundamental: mark it (`python tools/form.py fundamental gate1-question --why "..."`), put it in the same
form and have it signed again: the form keeps the earlier version and writes each change to `decisions.md`; Gate 5
confirms what it means for the later gates.

## Common mistakes

- Starting from the model that exists instead of the decision to be made.
- Leaving out current practice as a strategy.
- A horizon too short to show late effects of treatment.

## With the Gate 1 form

Draft this stage's Methods section (in `reports/methods/methods-template.md`) and mark its key decisions; put both in
the form for "Fair as written" or "Change to" (`7-report.md`, "When it is written").

## Once Gate 1 is signed

A natural break: where the chat is long, recommend a new one and give the words that start it (`AGENTS.md`, "Picking
up and leaving off").
