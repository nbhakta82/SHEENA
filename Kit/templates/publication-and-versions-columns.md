# Columns of the tables that compare a legacy model with its publication and with its other versions

For the audit or update of a legacy model. The kit says "report both" when the code and the publication differ, and
"do not choose" between versions. These three tables are where both are written down.

## `reference/publication/published-inputs.csv`

One row for each input, or group of inputs, the publication states.

| Column | What goes in it |
|---|---|
| `group`, `input` | For example mortality; "Background mortality" |
| `published_value` | The value as printed |
| `published_location` | Table, figure, page or supplement section |
| `published_references` | The reference numbers the publication cites for it |
| `code_value` | The value in the version of record, written as the code writes it (0.035 where the code has 0.035 and the paper says 3.5%; the note says how the paper writes it). The full check looks for this number at `code_location` |
| `code_location` | File and line, or the input file |
| `code_value_NAME`, `code_location_NAME` | Added when more than one version is compared: one pair of columns for each other version, NAME being the version |
| `status` | `agrees`, `differs`, `not in code`, `not in publication`, `to confirm` |
| `finding` | The number in the findings register, for a row that differs |
| `note` | Anything a reader needs, for example "measured" when a command read the value from a workbook |

The publication's reference list may be kept as a table (authors, title, journal, year, DOI): these identify a source.
Abstracts and passages of text are not copied (`playbooks/3-evidence.md`).

## `reference/publication/published-results.csv`

One row for each published result that the audit tries to reproduce: each cell of each results table.

| Column | What goes in it |
|---|---|
| `table`, `row`, `column` | Where the number is printed |
| `published_value` | The value as printed, with its rounding |
| `reproduced_value` | The value from the legacy outputs or the rebuilt engine, filled in by a script |
| `source_of_reproduced_value` | The run or the output file it came from |
| `reproduced_value_NAME` | Added when the outputs of more than one version are compared with the publication: one column for each |
| `status` | `equal` (to the printed rounding), `differs`, `not reproduced by any version held`, `not attempted` |
| `finding`, `note` | As above |

## `reports/version-comparison/differences.csv`

One row for every difference between the version of record and another version, so that none is dropped.

| Column | What goes in it |
|---|---|
| `id` | A number that is never reused |
| `where` | File and line, or input file and cell, in each version |
| `kind` | `value`, `rule`, `structure` (states, strategies, events), `reporting`, `cosmetic` (comments, names, layout) |
| `in_version_of_record`, `in_other_version` | What each does, in a few words |
| `other_version` | Which other version |
| `changes_results` | `yes`, `no`, `not known` |
| `handled_as` | `version setting` (part of the named version), `own setting` (can be switched alone), `reporting code` (both ways reported by the summary code), `not built` (with the reason), `cosmetic` |
| `setting_name` | The name of the setting in the engine, if any |
| `finding` | The number in the findings register, if it is one |
| `how_known` | `run` (a command showed it), `reading` (read in the code, not run), `reading by a helper, sample checked` |
| `note` | |
