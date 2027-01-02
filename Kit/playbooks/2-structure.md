# 2 Structure (Gate 2)

**Purpose.** Agree the picture of the disease and its treatment, and the type of model, before any code.

## First: ask what the lead already has

Before drafting anything, open one short form, `gate2-materials`, with no gate to sign. Start from
`templates/forms/gate2-materials.json` and fill in its `[...]` marks; do not copy another project's form, which carries its topic. Give it `"part_of": 2`, so it is shown as a step of Gate 2,
and a `"next"` saying in one sentence what you will do with the answer. The lead finishes it with "Done: send to the
assistant"; the page then says what happens next, and `form.py list` shows it as done. It asks:

- **Do you have anything to share?** A choice the lead must make, nothing chosen for them: "Yes", "No, propose
  options for me", or "Not yet" (start with options; add the files when they come). An empty drop box is not an answer. The next two entries carry `"show_if": {"key": "have", "value": "Yes"}`,
  so they appear only after a "Yes".
- **Anything you already have that shows the structure**: a `"type": "files"` box the lead drops files on. Any kind
  will do: a TreeAge or R model, slides, a spreadsheet, a paper, a Visio drawing, or a phone photo of a sketch on paper.
  The files are copied into `inputs/from-lead/` and nowhere else.
- **Anything to say about them** (optional): which file is the current one, what it was for, what it gets wrong.
- **Published models you trust** (optional): papers or groups whose structure the lead would start from.

The other three are `"optional": true`. "No" is a real answer: it means "propose a structure for me" (below). Say so
in the form's introduction, so the lead does not hunt for something to upload.

## The assistant does

0. **Read what the lead shared, then review it as a second expert.**
   - `python tools/read_shared.py` takes out what can be read from each file and writes `reports/from-lead/index.md`.
     Then look at every picture yourself (a photo of a drawing is read box by box and arrow by arrow), read every PDF,
     and say which files could not be read and what you need instead (usually a PDF or a picture of it).
   - **Render it faithfully first.** Put the lead's structure into `inputs/structure.csv` as drawn, not improved, and
     draw it (`draw_structure.py`). Where the source is unclear (a smudged arrow, two boxes with one name), write the
     reading you chose in the `driven_by` column and ask about it in the Gate 2 form. The lead must be able to see
     that their picture was understood before reading any criticism of it.
   - **A table too fine to draw.** A legacy model's table of moves is often the code's states, not a reader's: a
     state for every week with each kind of event, with staying put counted as a move (247 rows in one model, up to
     16 boxes and 96 arrows for a strategy). `draw_structure.py` reports each picture's size and says when one is
     too wide to read. Keep the code's table as it is, under a name of its own (`inputs/structure-code.csv`): it is
     the technical record, and the audit's references point to it. Write a second table for readers as
     `inputs/structure.csv`, by one rule that you state at the top of `reports/structure.md`: **a state is where a
     patient is between events; an event is what moves them.** A bleed, a relapse or an infusion is an event: it is
     named in `driven_by` on the move it causes (or on a stay, where the patient returns to the same state), and is
     not a box. Say in `reports/structure.md` how each of the code's states maps to a reader's state or event, and
     draw from the reader's table. The picture lists what drives each move under it, by the state the move starts
     from; arrows carry no text, so that they can be read.
   - Draw each proposed option into a folder of its own (`--out reports/proposed/A/structure-diagram.md`, then `B/`):
     the pictures are named after the strategies, so two options drawn into one folder overwrite each other.
     `--title` changes the heading in the picture, not the file's name.
   - Name every strategy in the table. A row with no strategy applies to all the strategies named in other rows; a
     strategy whose moves are all shared (often the comparator) is named in no row and is then neither drawn nor
     checked. Either write the strategies on the shared rows, or give them to both tools:
     `--strategies "Screening; No screening"`.
   - `python tools/check_structure.py` runs the mechanical checks: states no one can reach, loops with no way out,
     states with no risk of death, end states that are not death, repeated moves, the two tables disagreeing.
   - **Then review it as a second modeller and clinician would**, and write `reports/structure-review.md`:
     - fit to the signed question (Gate 1): the population, every strategy compared, the horizon, the outcomes;
     - the states: each patient in exactly one state; a state for each thing that changes costs, outcomes or risks;
       no state that changes none of them;
     - memory: whether a risk depends on how long a patient has been in a state or what happened before (tunnel
       states, trackers or a patient-level model), and whether the model type can carry it;
     - competing risks: death from every state; background mortality after cure; events that exclude each other;
     - timing: the cycle against how fast events happen; what happens within a cycle;
     - the strategies: the comparator is a run of the same model; what each strategy changes is a move or a number,
       not a different picture unless care really differs;
     - evidence: whether each move can be given a number from data that exist (note gaps for Gate 3, do not fill them);
     - precedent: how published models of the same decision were built, where they differ from this one and why.
   - Each finding is ranked **must change** (the model would give a wrong answer), **should consider** (a common or
     better choice exists) or **note**, with the reason and, for method or precedent, the sources (below). Do not soften
     a must-change finding because the structure is the lead's own.
   - Every finding that changes the structure goes into the Gate 2 form as a proposal the lead accepts, changes or
     declines, not as a change already made. The redrawn original stays beside it, so both can be compared.

   **In a practice project** (`AGENTS.md`, "A practice project is marked as one") no search is made. The materials
   form's starter holds each sentence about a search twice, for a real analysis and for a practice project: keep the
   one that applies. Where this page asks for a checked source behind an option or a convention, a practice project
   names none and says so. Review what the lead shared as a second modeller
   would, from what you know of how such models are built, and say at the top of `reports/structure-review.md` and in
   the Gate 2 form that the options were not checked against published models or guidance; `reports/structure-sources.csv`
   then holds only what the lead gave. If the lead shared nothing, propose two or three structures the same way.
   The rest of this step is for a real analysis.

   **Ask how to run the search.** A search of the literature and a review are heavy steps: put the choice of model to
   the lead first, with time, relative cost and your recommendation (`AGENTS.md`, "Before a heavy step"). The Gate 2
   materials form is the place: add an entry for it there.

   **If the lead shared nothing,** propose two or three structures instead of one, each with what it captures, what it
   leaves out, what it needs from the evidence and how long it would take to build and run. Recommend one and say why.
   Base the options on the evidence:
   - published models of the same or a close decision (a systematic review of economic models where one exists,
     then the models themselves);
   - methods guidance from recognised bodies, for example the ISPOR-SMDM Modeling Good Research Practices, NICE
     Decision Support Unit technical support documents, CHEERS 2022 for reporting, and, for low- and middle-income
     settings, the iDSI reference case and WHO guidance;
   - the lead's own field's guidelines for how the disease is treated, so the states follow real care.

   **Sources for structure and method.** These rules apply to every recommendation at this gate, with or without
   material from the lead:
   - Cite only what has been found and checked to exist: look each one up (by DOI, PubMed, or the publisher's page)
     before it is cited. Never cite from memory. If a lookup is not possible in this session, say so and mark the
     source "not checked"; it cannot support a recommendation until it is.
   - Prefer, in this order: guidance from recognised methods bodies; systematic reviews; peer-reviewed models of the
     same decision; other peer-reviewed models. Preprints, conference abstracts and grey literature are named as what
     they are and support nothing alone.
   - Record each source in `reports/structure-sources.csv` (copied from `templates/structure-sources.csv`; columns in
     `templates/structure-sources-columns.md`):
     the citation, its DOI or address, the kind of source, how and when it was checked, and what it is cited for.
     In the review and the form, each recommendation names its sources by their number in that file.
   - Cite what the source says, not what it might imply. Where sources disagree, say so and set them side by side
     (as `AGENTS.md` says for numbers).
   - The same terms apply as for evidence (`3-evidence.md`): no logins or paywalls got round; a reference list may be
     kept, the text of a licensed source is not copied.
   - The review is a second opinion, not a substitute for the clinical and modelling experts: say so in its first line.

1. **Draw the conceptual model** with the lead: health states or events, how patients move between them, what each
   strategy changes, and which patient characteristics matter.
   - List every state and every move in `inputs/structure.csv`: from, to, what drives the move, and the strategies it
     applies to. This table is the one description of the structure.
   - Draw the diagram from the table: `python tools/draw_structure.py`. It writes `reports/structure-diagram.md`,
     one diagram per strategy, in a text format (Mermaid) that most editors, assistants and websites display, and a
     picture of each (`reports/structure-*.svg`) for the forms and the parameter dashboard. No modelling program is
     involved. State names are never shortened in the picture: keep them to a few words in the table. A structure with
     a long chain of states (more than six columns) is drawn more compactly; look at the picture before showing it.
   - Write a one-page description in plain language in `reports/structure.md`.
2. **Propose the type of model** and give the reason. Choose the simplest type that answers the question.

   | Type | Use when |
   |---|---|
   | Decision tree | Short horizon, no recurring events |
   | Cohort state-transition (Markov) | Few states, risks depend on current state and time, no need for patient history |
   | Patient-level state-transition (microsimulation) | Risks depend on a patient's history or characteristics, or many trackers are needed |
   | Discrete-event simulation | Events are best described by time to event, or patients compete for resources |
   | Arithmetic forecast | Quantities times prices; no disease progression |

3. **List the structural assumptions** in `decisions.md`, each with its reason and what would test it.
4. **State the conventions**: cycle length, how competing risks are combined (on the rate scale), what happens in the
   first and last cycle, how age is counted.
   - **Time within a cycle: the half-cycle correction is filled in, and the lead can change it.** A model counts moves
     once a cycle, but in life they happen all through it, so counting everyone where they began the cycle overstates
     time in the earlier state. The published guidance does not agree on the remedy, so the entry of the Gate 2 form
     explains the question and each method, and the lead who has no preference does nothing. Its help line says, in
     plain words, what the question is and what it touches: life-years, QALYs and costs change a little in every
     strategy, and the difference between strategies can change too. Each option carries what it does, what speaks for
     it and what speaks against it, in a sentence or two each, with its source:
     - *Half-cycle correction* (filled in). Counts half of the first and half of the last cycle in each state. For:
       recommended by the ISPOR-SMDM report on state-transition models (Siebert et al., Value in Health 2012,
       doi:10.1016/j.jval.2012.06.014); the most used, and what most reviewers expect; easy to check by hand.
       Against: it can be wrong when costs or quality-of-life weights change from cycle to cycle, and it takes no
       account of discounting within a cycle (Barendregt, Med Decis Making 2009, doi:10.1177/0272989x09340585; Naimark
       et al., Med Decis Making 2013, doi:10.1177/0272989x13501558); its errors need not cancel between strategies
       (Elbasha and Chhatwal, Med Decis Making 2016, doi:10.1177/0272989X15585121).
     - *Simpson's 1/3 rule* (always offered beside it). Weights the cycles in a repeating pattern that follows the
       curve of people leaving a state. For: recommended for the base case, with other methods as sensitivity
       analyses, by Elbasha and Chhatwal (PharmacoEconomics 2016, doi:10.1007/s40273-015-0337-0); the default in the
       DARTH group's teaching code. Against: less familiar to reviewers; harder to check by hand; its weights depend on
       whether the number of cycles is odd or even and are easier to get wrong.
     - *No correction.* Counts each cycle as it starts. For: the simplest; with cycles of a month or less the error is
       small (Naimark et al.). Against: with yearly cycles it overstates time in the earlier state.
     - *The life-table method* is added to the options when the lead asks for it, or when costs or quality-of-life
       weights change from cycle to cycle (Barendregt prefers it for that case).
     A TreeAge model's convention is in the parts of its state rewards (`templates/treeage-read.py` lists every
     part; which parts were counted depends on how the model was run, and is settled against a stored result, not
     assumed).
     In an update of a legacy model, the legacy model's own convention is one more option, and the entry says what
     moving away from it changes; in an audit the legacy convention is kept as built and nothing is asked.
     The engine applies the choice as a named setting. Run the method not chosen (Simpson's rule, or the half-cycle
     correction if the lead chose Simpson's) as a scenario with the base case, so the results show what the choice
     changes; the methods text names the method, the reason, and that difference. The fast checks test the setting
     (with no moves and no discounting, the corrected total equals the horizon). These sources were looked up on
     14 December 2026 (Siebert et al. in full, the others as abstracts): look up again whatever the form cites and
     enter it in `reports/structure-sources.csv`.
   - **Discounting.** State the formula. SHEENA's engines discount with an effective annual rate, 1 / (1 + r) ^ years,
     where years is the time since the start measured in years, whatever the cycle length. Some teaching code (the
     DARTH group's tutorials) instead divides the annual rate by the number of cycles in a year and compounds it each
     cycle; the two agree for yearly cycles and differ slightly for shorter ones. When reproducing a model built the
     other way, build its formula as the legacy behaviour and say so.
5. **Name the outputs** the engine must produce for each patient or cycle, including the ones needed for validation.
6. **Propose the null tests.** List in `reports/null-tests.csv` every null test this structure could be given (with
   the intervention removed the model returns its comparator; a scenario that changes nothing returns the base case;
   at a limit the model gives the value it must), each with a recommendation to apply it or not and the reason. The
   column `kind` takes one of three values, `same engine`, `outside comparator` or `identity`
   (`templates/null-tests-columns.md`); the full check refuses any other. Put
   the list to the lead in one form: `python tools/decide.py null-tests form` writes it from the table, and
   `python tools/decide.py null-tests apply` writes the lead's decisions back into the table, `decisions.md` and the
   log. The lead decides which apply; the tests are then written and run at step 3 of
   `5-verify.md`, "The null test". The assistant does not decide alone that none applies.

## The lead provides

Anything they already have (or "nothing": that is an answer). Clinical judgement on the diagram: is anything missing,
is anything there that does not happen. A decision on each of the review's proposals.

The diagram is the tool for this conversation. Share it with the clinical experts as a picture or a page; they need no
software and no knowledge of the code. Their corrections go into `inputs/structure.csv`, and the diagram is redrawn.

## Gate 2

The lead signs the structure in a form (`tools/form.py`, `"gate": 2`, `"target": "reports/structure.md"`). Start it from
`templates/forms/gate2-structure.json`, whose entries match the rows of `reports/structure.md`: the structure, the
review's proposals, the type of model, the cycle, time within a cycle, the null tests, and whether a content expert has
seen the picture. Fill every mark in square brackets; the form does not open while one is left. For an entry you add,
add a row to `reports/structure.md` first (the tool refuses a form whose rows are missing). It shows the diagram in its introduction
(`"figures"`: each strategy's picture from `reports/`, and the lead's own drawing beside it where they shared one; when
the form offers several structures, each option carries its own pictures, drawn with `--title "Option A"`, and no
picture is shown twice), the
review's proposals as entries, the sources each one cites, and with it the null tests that apply to it (`reports/null-tests.csv`). A content
expert outside the project should see the diagram first where possible.

## Common mistakes

- Improving the lead's structure while rendering it. Draw what they drew, then propose changes they can see.
- A recommendation with no source, or a source cited from memory and never looked up.

- A comparator that is not a run of the model (a life table, a general-population run) next to risk equations fitted in a
  selected cohort. A patient with no treatment will not return the comparator. Ask at this gate where the comparator is
  and, where the evidence allows, model the excess over its background. The null test (`5-verify.md`) will find it later.
- States a patient can enter but never leave, when in life they still face other risks.
- A patient-level model where a cohort model would answer the question in a fraction of the time.
- Very short cycles for a lifetime horizon without a reason. Count the steps per patient and ask whether events could
  be counted per year instead.

## With the Gate 2 form

Draft this stage's Methods section (in `reports/methods/methods-template.md`) and mark its key decisions; put both in
the form for "Fair as written" or "Change to" (`7-report.md`, "When it is written").

## Once Gate 2 is signed

A natural break: where the chat is long, recommend a new one and give the words that start it (`AGENTS.md`, "Picking
up and leaving off").
