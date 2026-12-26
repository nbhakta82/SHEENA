# Columns of the run log and of the table of legacy times

`python tools/time_report.py` reads both and writes `reports/time-report.md`: how long the legacy model took, how long
the rebuilt engine takes, and what that means for the analyses to come.

## `runs/run-log.csv`: every analysis of the rebuilt engine

One row for each run. The script that runs an analysis writes the row with `kit_common.record_run(...)`, which fills in
the date, the version and the computer. Rows are never deleted.

| Column | What goes in it |
|---|---|
| `run` | A short name, also the name of its folder in `runs/` |
| `date` | From the clock |
| `version` | The saved version the run was made from, with "+ unsaved changes" if the engine or inputs had changed since |
| `purpose` | In words |
| `strategy` | The strategies or scenarios in the run |
| `settings` | Everything that defines the run: tables, options switched on, the version of a legacy model |
| `seed` | |
| `patients` | Simulated patients in one simulation |
| `draws` | Draws of a probabilistic analysis; empty otherwise |
| `seconds` | Time on the clock, measured by the script |
| `output_folder` | |
| `notes` | Including the number of problems the engine reported |
| `status` | Empty: the run stands. `superseded`: wrong or replaced. `comparison only`: made only to compare with a stored run |
| `superseded_by` | The run that replaces a superseded one |
| `analysis` | One of: `base case`, `scenarios`, `one-way`, `probabilistic`, `replay`, `comparison`, `diagnostic`, `other` |
| `simulations` | The number of separate simulations in the run: strategies times scenarios. 1 if one strategy was run |
| `cores` | Processor cores the run used. For a run split into jobs on a cluster: the cores of one job |
| `computer` | Processor, cores, memory and system, from `python tools/time_report.py computer` |
| `jobs` | For a run split into jobs: how many. Empty for a run in one process. Without it a run of 100 jobs of 8 cores reads as a run on 8 cores |
| `job_seconds` | For a run split into jobs: the run time of the jobs added up (`seconds` stays the time on the clock from the first start to the last end). `tools/cluster.py gather` writes both |

Only `status`, `superseded_by` and `notes` change after a row is written, through `tools/runs.py`. A value that was
recorded wrongly is corrected with `python tools/runs.py correct RUN COLUMN VALUE --why "..."`, which keeps the old
value in the notes and enters the change in the activity log; the run log is never edited by hand.

## `reference/legacy-times.csv`: how long the legacy model took

One row for each timed piece of the legacy analysis: a job, a strategy, a set of jobs that were alike.

| Column | What goes in it |
|---|---|
| `analysis` | Exactly one of the run log's words (`base case`, `scenarios`, `one-way`, `probabilistic`, ...), so the two can be set side by side. A row with another word, such as "PSA", is listed but not compared, and the report says so |
| `what` | The job or the strategy, in a few words |
| `software` | For example R 3.5.1, TreeAge Pro 2021 |
| `where_run` | For example a cluster (its scheduler and the cores per job), or a named kind of laptop |
| `patients`, `draws`, `simulations` | The size of one job, as for the run log |
| `jobs` | How many of the analysis's jobs this row stands for. The times in the row are for one job. When the rows are a sample (logs read for 18 of 3,000 jobs), give each row the analysis's jobs divided by the rows read (3,000 / 18 = 166.67; decimals are fine), so the rows add up to the whole analysis, and say in `note` how many logs were read |
| `wall_seconds` | Time on the clock for one job |
| `cpu_seconds` | Processor time for one job, added over its cores |
| `memory_gb` | The most memory one job held |
| `status` | Empty or `completed`. A `failed` job is not counted |
| `source` | The file and line, the job number, or the person |
| `how_known` | `job log`; `author's note`; `file dates` (first and last output written); `printed by the code`; `run in this project`; `scaled` (from a smaller run: say from which) |
| `note` | For example "1 of 3,000 job logs read; the others are taken to be alike" |

**No time on record.** Where a legacy model has no run to time and nobody kept one (a TreeAge file sent without its
output), say so in one row: `analysis` is `none`, the reason goes in `note`, and who said so in `source`. The report
then says that no legacy time is on record and why, in place of a silent "0 legacy times".

`python tools/time_report.py joblog FILES --analysis "base case" --software "R 3.5.1" --add` reads the times that an LSF
cluster wrote at the top of each job's output and adds the completed jobs as rows. For another scheduler, or another
source, enter the rows by hand.
