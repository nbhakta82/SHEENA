# Columns of `reports/results-of-record.csv`

The record of which folder or file holds the result of record for each reported quantity, written when the lead signs
and read by the dashboard's builder and check. One row for each quantity. `playbooks/6-analyse.md`, "The results of
record", says when it is written.

| Column | What goes in it |
|---|---|
| `quantity` | The result in a few words, once each. The starter's builder looks for `base case`, `scenarios`, `one-way` and `probabilistic`, which name a run's folder |
| `record` | The folder or file that holds it, as a path in the project. The narrowest that does: where a folder also holds an older version, name the newer file or its own folder. Never the whole of `runs/` or `reports/` |
| `report` | The signed report that states it, for example `reports/validation-report.md`. Empty if none does |
| `words` | To compare a headline count: the report's own words with each count in brackets, as `(\d+) of (\d+) limits met`. At least one count in brackets, or the check fails. `kit_common.said_in()` reads them. Empty if there is no count to compare |
| `page_block` | The blocks of the page that show this quantity: titles of tables or charts, or card labels, separated by `;`. Each must then read from this row's `record`; a block that shows two quantities is named in both rows. With `words`: where the count is, a table (with `page_column`) or one card for each count, in order. Empty: the words are looked for in the page's own sentences |
| `page_column`, `page_value` | For a table: the column and the value that is counted (`met`, `True`). The first count is the rows with that value, the second, if `words` has one, all the rows |
| `signed_by`, `signed_on` | Who signed it and when (the date from the clock). Empty until the lead has signed: the check says so |
| `note` | Anything else, for example which earlier result it replaces |

The check fails a page that reads a result table (a `.csv` under `runs/` or `reports/`, or outside the project) from a
place the record does not name, a named block that reads another quantity's place, a page whose count differs from the
report's, and a record that names a place that is not there or a run since marked `superseded` or `comparison only`.
Name each block in `page_block` where two results could be taken for each other: a block no row names passes with any
place in the record. A project with no record, or one with no rows, is checked as before.
