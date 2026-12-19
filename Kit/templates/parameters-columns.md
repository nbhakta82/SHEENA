# Columns of `inputs/parameters.csv`

| Column | What goes in it |
|---|---|
| `name` | Short name used in the engine, for example `p_relapse_y1` |
| `label` | The same in plain words |
| `group` | The parameter's type, used to group it on the parameter dashboard: population, transmission, effect, progression, mortality, utilities, costs, setting, table (or another word for the model's own kind) |
| `applies_to` | Where it acts on the approved structure picture: a move "From state → To state", a state, or several separated by ";"; or in words for something outside the picture ("mothers at birth"). Read by `tools/parameter_board.py` |
| `value` | The base-case value. For a table, the file name in `inputs/`. For a setting in words (which product a site uses), the words, with `text` as its unit: such a row has no range and no distribution, and an engine reads it by name like any other |
| `unit` | For example probability, per year, US$ 2025, QALY |
| `time_scale` | The period the value refers to: per cycle, per year, 5-year, one-off |
| `distribution` | For the probabilistic analysis: beta, gamma, lognormal, normal, uniform, fixed, `draws` when the values come from a table of draws, or `dirichlet` for shares that are drawn together (below) |
| `dist_p1`, `dist_p2` | The two parameters of the distribution, as named in the engine's documentation. For `draws`: the file and column. For `dirichlet`: the row's weight, and the name of its set |
| `low`, `high` | Range for one-way sensitivity analysis. Not the bounds of a draw: a `uniform` distribution has its own, in `dist_p1` and `dist_p2` (the same numbers where the draw is to cover the range the lead gave) |
| `source` | Citation, or the name of the data file |
| `location` | Page, table or figure in the source |
| `quote` | The sentence or table cell the value came from, copied exactly |
| `conversion` | Any formula applied to get from the quoted number to `value` |
| `status` | `proposed` (found and checked by the assistant, not yet confirmed by the lead), `confirmed`, `placeholder`, `calibrated` or `legacy` |
| `set_by`, `set_on` | Who confirmed the row and the date |
| `notes` | Anything a reader should know |
| `evidence_review` | Optional. Empty, or "requested by the lead on DATE" when the lead asked the AI to search for more data on its source (`tools/source_review.py`), then "done on DATE: reports/evidence/NAME/review.md" and what was decided (`tools/evidence_review.py`, one parameter at a time) |

A row without a source and a quote must have the status `placeholder`. Rows are `proposed` until the lead signs Gate 3,
then `confirmed` with who and when.

**What a table row quotes.** A row of the group `table` stands for a whole table in a data file or a workbook, and no
sentence holds its value. Its `location` says where the table is in its source (the file, the sheet and range, the
appendix section), and its `quote` is what names the table there, copied exactly: the header line of the data file,
the title cell of the sheet, the heading or caption of the table in the appendix. That is enough for a reader to
find the table and see that it is the one meant; the input check asks for it as for any other row. Fill these
quotes by a script that reads them from the sources, and let a check read them again.

**Shares that are drawn together.** When several probabilities are shares of the same people and must add up to 1
(the branches of a chance node, the split of patients between stages, the moves out of one state with the share that
stays), drawing each on its own lets a draw add up to more than 1. Give each the distribution `dirichlet`, its weight
in `dist_p1` (the count behind the share: the number of patients seen with that outcome, or the share times the number
the source rests on) and the same set name in `dist_p2`. Every share is a row, the remainder included, so the values of
a set add up to 1. The input check tests each set; `kit_common.dirichlet_sets()` gives the engine the sets with their
weights; and `kit_common.joint_draw_problems(draws)`, called from the check of the probabilistic run, fails if the
shares of a set were not drawn together.

`legacy` is for the audit of an existing model: the value is the one in the legacy model, `location` and `quote` give
the line of code or the table it was read from, and the paper or analysis behind it has not been traced. A model is
not released on `legacy` values; at Gate 3 each becomes `confirmed`, or is replaced. Released means signed at Gate 5.
A draft page published earlier by the lead's decision says what state the work is in.
