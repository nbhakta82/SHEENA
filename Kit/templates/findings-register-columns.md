# Columns of `reports/findings-register.csv`

For the audit or update of a legacy model. One row for every point found about the legacy model. The full description
of each finding is in `reports/legacy-description.md` under the same number. Numbers are never reused.

| Column | What goes in it |
|---|---|
| `n` | The finding's number |
| `finding` | One sentence: what the model does (the legacy model, in an audit), and what was expected. This is the technical record: it may name the code |
| `plain` | The same finding as the lead would say it: what happens to patients or to results, with no word from the code (no option name, file or line number). Its first sentence, kept short, becomes the title of the finding's entry in the form; the sentences after it say what it changes, again in plain words, with a number from a run ("Of 20,000 simulated patients, 6,377 have antibodies; the old code gave gene therapy to all of them"), or that no run has measured it. A finding about the model or an input needs both. The `effect` column is the technical record and is shown only under the entry. Needed before the finding is put to the lead: `tools/decide.py findings form` refuses without it |
| `kind` | `model` (changes results), `input` (a value or its source), `reporting` (how results were summarised or labelled), `housekeeping` |
| `status` | `open`, `decided`, `built`, `corrected`, `resolved` or `accepted` (below) |
| `effect` | What it changes, measured on its own: cost and outcome, with the run it came from. "Not measured" if no run isolates it |
| `measured_on` | The run the effect was measured on, by its name in `runs/run-log.csv`. When that run is later replaced (a new fit, a corrected model), the form says that the effect shown was not measured on the model as it now is; measure it again and name the new run |
| `unchanged` | What stays as it is whichever way the lead decides: "the base case, where nobody is tested", "the order of the strategies". Needed, for a finding about the model or an input, before it is put to the lead. A finding about reporting or housekeeping gets a standard line |
| `rerun`, `rerun_here`, `rerun_cluster` | What correcting it would cost in computing: which analyses would be run again (`none` if none), and how long that takes on this computer and on the cluster, from timed runs (`python tools/time_report.py`), in words ("about 16 hours"). Shown in the form beside "Correct it". Left empty, the form says that it has not been worked out |
| `decision` | What the lead decided, in one sentence. The dated entry is in `decisions.md` |
| `decided_by`, `decided_on` | Who decided and when. Empty while open |
| `note` | The source checked, the name of the engine option that applies the correction, or who is looking for a missing source |
| `recommendation`, `recommendation_reason` | Optional, added by the assistant before the findings are put to the lead (`python tools/decide.py findings form`): `correct`, `keep`, `right`, `ask` or `already`, and why in a sentence. The form then has that choice selected and the reason shown. Without them nothing is chosen for the lead. `already` is for a finding that a setting the lead chose earlier has corrected: the reason names that decision, the form offers "It is already corrected, by an earlier decision", and confirming it marks the finding `corrected` with nothing to build |

| Status | Meaning |
|---|---|
| `open` | Not decided, or a source is needed. The note names who will look for it |
| `decided` | The lead decided to change the model and the change is not built yet. A passing state: build it |
| `built` | The change is built as a named option and its effect measured on its own (in `effect`), but it is not yet on in a corrected model. A passing state: add it to the corrected model |
| `corrected` | The lead decided to change the model. The change is a named option in the engine, on in the corrected model |
| `resolved` | Settled without changing the model: a matter of reporting or housekeeping, or a point that was checked and found to be right |
| `accepted` | Kept as it is, and stated as a limitation |

The dashboard's audit view and the methods section are filled from this table, so the status shown to a reader cannot
fall behind it.
