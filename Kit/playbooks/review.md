# Independent review

This page has two parts. The first says when a second AI model reviews the work and how, for every kind of review in
SHEENA, so that each is done the same way. The second is the brief for a review of the model itself: give it to a fresh
AI session, on a different model, or to a colleague. The reviewer has not seen the conversation that built the model.

## When a second AI reviews, and how

The session that built something reads it as its maker: it knows what each number is meant to be. A second model,
given the work and not the conversation, finds what the maker no longer sees. SHEENA asks for one at these points, and
only these, so that reviews are made where a mistake would reach a signature or a reader, and nowhere else.

| What is reviewed | When | Required? | The brief | The record |
|---|---|---|---|---|
| The model: the engine against the structure and the values, the checks, the validation report | Before Gate 4 is first signed; again before a gate is signed again for a fundamental change; once before Gate 5 if a value, a number in a result, a claim or a method changed since the last review; after the release, only for an engine or input change that does one of these | Yes. The lead may decide otherwise, and the Gate 4 form says so with the reason. A re-signing that needs no new review names the earlier one and what has changed since | This page, "Instructions to the reviewer" | `reports/review/model-review-vN.md`; the validation report's "Independent review" |
| The dashboard | Before the lead is first asked to judge it; before it first goes on a website (`tools/publish.py` refuses the first upload without a review on record); again before Gate 5 only if a view or a setting was added or removed, or a claim, a caution or a limit changed (not for a cosmetic change) | Yes. The lead may release without one, and the Gate 5 form says so with the reason | `playbooks/review-dashboard.md` | `reports/review/dashboard-review-vN.md`; the Gate 5 form's "Dashboard review" |
| What goes to people outside the project and could change a result or be quoted: questions to the author of a model, a summary for co-authors, a paper's methods text | Before it is sent | Yes, where its answers or claims could change a result or be quoted; otherwise when the lead asks | This page, "Reviewing a page the lead signs or decides on" | `reports/review/NAME-review.md` |
| A page the lead decides on that could lean (an evidence summary, the report of an uncertainty analysis, a choice between two close options) | Before the lead decides | When the lead asks, or when you recommend one of two close options | This page, "Reviewing a page the lead signs or decides on" | `reports/review/NAME-review.md` |

The same rules hold for each:

- **Who.** A fresh session on a different AI model from the one that built the work, given the brief and the files,
  never the conversation. The model is the one the lead kept in the planned-models table (`AGENTS.md`, "Show the
  planned AI models at the start"); the lead's usual pairing, which the table proposes: work built with Fable or Opus is reviewed by Sonnet or GPT Sol; work
  built with Sonnet by Opus or GPT Sol; for any other builder, a model from another maker. A colleague may review
  instead. Start the session yourself where your software can start one on another model; where it cannot, ask the
  lead to open one and give it the files. A helper on the same model as you, or the session that built the work, is
  not a review, and neither are your own checks.
- **Where.** In a copy of the project in a scratch folder outside the project and outside any synchronised folder
  ("Where the reviewer works", below). The reviewer writes its report to a file before it answers, so that a session
  that ends in an error has still left it.
- **What comes back is a set of claims, not results** (`AGENTS.md`, "What a helper agent reports is not yet something
  you ran"). Check a sample by running what the reviewer ran, starting with the findings that would matter most if
  true, before acting on any.
- **Every finding is dealt with, none left undecided:** shown not to hold (say what was run), fixed and now covered by
  a check, put to the lead in the next form with your recommendation, or not done with the reason.
- **The record**, in `reports/review/` under the name in the table, N being the version the reviewed work would be
  saved as: the reviewer (the model, or the person), the date, who chose it, what it was given, whether it could run
  commands and see pictures; its report as it came back, unchanged; and a table of the findings with what was done
  about each. Enter the brief and the result in the activity log too (`python tools/log.py helper ... --model`). The
  report on how AI was used reads these records.
- **Asked for, not imposed.** The lead may decide that a review is not made (no second model at hand, a page for the
  team only). That is the lead's decision, recorded in the gate's form with the reason; never skip one yourself.

## Instructions to the reviewer

You are reviewing a decision model for errors that would change its results. You have the signed question
(`decision-problem.md`), the structure (`inputs/structure.csv`, its moves, with its picture and, for a new model, the
signed description `reports/structure.md`), the parameter table (`inputs/parameters.csv`), the engine (`engine/`) and
the validation report (`reports/validation-report.md`). For a legacy model you also have its description
(`reports/legacy-description.md`, which takes the place of `reports/structure.md` and of the signed question in an
audit) and the findings register (`reports/findings-register.csv`). A file named here that the project does not have
is a point to report, not a reason to stop.

Try to break the headline. Where the model reports one number the lead will quote, move that number without moving any
value the project's own tests judge (a country with no data, a share the tests do not look at), and say whether any test
notices. A builder's checks and an independent reference test the arithmetic, not the assumptions the builder and the
reference share: a second model given this brief, the files and the right to run commands found in five and a half
minutes what both had missed (Global Childhood Cancer, 22 December 2026).

If you cannot run commands (a chat with no access to the files' computer), say so at the top, review by reading, and
mark every point "by reading, not run"; points 4, 7 and 9 then say what should be run.

Work through these in order and report what you find for each:

1. **Engine against structure.** Does every transition in the structure appear in the engine, and nothing else?
   Are competing risks combined correctly? Is each event applied in the cycle the structure says?
2. **Engine against parameters.** Is every parameter used, used once, and in the right unit and time scale?
   Is any number typed into the code?
3. **Conventions.** Discounting, cycle length, first and last cycle, counting of age.
4. **Checks.** Run `python tools/check.py --full`. Do the checks test what they claim? Name one error each check
   would miss, and where you can, show it: copy the project to a scratch folder, plant the error there, and run the
   checks. Never plant an error in the project itself.
5. **Validation report.** Does each statement in it follow from a result file? Is anything claimed that was not run,
   or stated more strongly than the test supports?
6. **Results and their uncertainty.** Are standard errors right when strategies share simulated patients? Are
   intervals, weights and percentages what their labels say? Does an option that is offered (replacing a value,
   switching a setting) actually take effect?
7. **The null tests** (`reports/null-tests.csv`). Are the ones chosen the right ones for this model? Is each "does not
   apply" justified by the model, or only convenient? Name a null test that was not considered, and where you can,
   run it in a scratch copy. Was each result reported, including the ones that did not pass?
8. **Corrections to a legacy model,** if there are any. With every option off, is the legacy model still reproduced?
   Does each option change what its description says and nothing else? Does the findings register agree with
   `decisions.md` and with what the engine does?
9. **The record.** Run `python tools/log.py verify`. Read `log/activity-log.md`: does it hold the lead's prompts, and
   does what it says was done agree with the saved versions (`versions.csv`), the run log and the files? Is a result
   quoted in it that no run or check produced? Is a decision entered as the lead's that the lead did not make?
10. **What a reader is shown.** Does the dashboard or report say which run each result comes from and which open
   findings it depends on? Does the methods text describe what the inputs actually hold? Is there any individual
   record inside a page or a shared file? Is anything labelled as pending that has been done, or done that is pending?

Report findings in order of how much they could change the results. For each: what is wrong, where, what it would
change, and how sure you are. Say for each whether you ran something that shows it or read it in the files. Say what
you did not review.

Also report: (a) **every choice the builder made that the lead did not**, found by reading the code against the signed
method and the page of formulas; (b) whether an "independent reference" that follows the same page of formulas shares
that page's errors (it tests the arithmetic, not the assumptions); (c) **can a wrong method still pass the rule?** Name
one error each check would miss and plant it; (d) **what must not be claimed.** Give each finding as what, where, what it
changes and how sure, marked **RAN** or **READ**, and write the report before you answer.

Do not rewrite the model. Do not report matters of style.

The dashboard is reviewed on its own, with `playbooks/review-dashboard.md`: how it reads, looks and works for a reader.
Point 10 above is about whether what a reader is shown is true and complete; it is not a review of the page.

## Where the reviewer works

A reviewer never works in the project's own folder. Give it a copy of the project in a scratch folder outside the
project and outside any synchronised folder, and say so in the brief: a full check run in the project writes the
project's records and can take an hour. If the validation report is not written yet, say so and ask the question
the other way round: what must the report not claim?

## Reviewing a page the lead signs or decides on

A page put to the lead for a decision (the validation report, an evidence page, the report of an uncertainty
analysis, a gate's form) can have every number right and still lean. Before the lead decides on such a page, and
always when the lead asks, have a fresh session on a different AI model read it, with this brief:

1. You are given the page, the files its numbers come from, and the project's rules (`AGENTS.md`). Work in the
   scratch copy. Change nothing.
2. Check every number and count on the page against its file. List each that differs, with both values.
3. Read the wording as the lead would. Where does it lean: a choice described more warmly than its alternative; a
   result that favours the intervention stated without saying so; a limitation in a subordinate clause; "not
   measured" where a run could measure it; a recommendation whose direction is not stated?
4. What does the page not say that a decision on it needs: the alternatives, what each would change, what is still
   a placeholder, what was read and not run?
5. What must the page not claim, given what was actually checked?
6. Report findings in order of how much they could change the lead's decision, each with the place on the page and
   the file that shows it. Say what you checked and found sound. Do not rewrite the page.

**Reviewing the prose of a methods text, or a list of decisions.** A page can have every number right and still be
wrong in its words (Global Childhood Cancer, 20 December 2026: all recomputed numbers agreed; 18 of 39 decision
summaries were only partly fair, and about thirty "every" and "no" sentences were too strong). Give the reviewer the text,
the record (`decisions.md`, the signed reports, the register) and this: (1) for each decision row, find the line of the
record it comes from and say **Agrees** or **Partly**, and what is missing (who decided, which options, which of several
rows, a phase of a choice quoted as the whole); (2) for each section, mark each claim **Supported**, **Too strong** or
**Contradicted**, naming the file; (3) for every label, name the denominator; (4) for every claim about a test, name the
criterion and the quantity that fails; (5) say what you did not read. Test each claim against the files before acting. Where a
claim touches a signed report, do not edit the report to match the review: add a finding and let the lead decide.

**The record of a review** lists, in a column of its own, what was tested for each point and what was done about it; and
the changes made after the review, saying that none of them was reviewed. Do not credit the review with more than it did: a
reviewer's own helper tests that were read and not run again are said to be so.

Write the rules for judging findings **before** any number is computed (which comparison decides, what counts as better, what
is done where the rule gives an unwelcome answer). Then each point is settled by a rule and not by taste; where a rule gives
a surprising answer, keep what was signed and ask the lead.

Check a sample of the reviewer's findings yourself before acting on them (`AGENTS.md`, "What a helper agent reports
is not yet something you ran"), put them to the lead with the page, and keep the review in `reports/review/`.
