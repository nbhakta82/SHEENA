# 4 Build

**Purpose.** Turn the signed structure and parameter table into one engine. For a legacy model the engine is first
built to reproduce the old model as it is, before the gates of an update are signed (`playbooks/route-legacy.md`,
steps 4 to 7): that engine describes the old model and approves nothing. The corrections and changes of an update
are built after Gates 1 to 3.

## The assistant does

1. **Write the engine** in `engine/` as described in `AGENTS.md` under "How the engine is written".
   - **Start from the starter**, not from an empty file: copy `templates/engine-patient.py` (a patient-level model in
     cycles) or `templates/engine-cohort.py` (a cohort model) to `engine/model.py`. Each is a small working engine
     around a three-state example that holds no clinical number. What is the same in every project is written and
     tested there: values read and replaced by name, scenarios, named options, discounting, time within a cycle, each
     patient's own stream of random numbers, every strategy on the same patients, the count of problems, the draws of
     the probabilistic analysis, the tables of results and the run's row in the run log. What is the project's own is
     the example, which is replaced whole: the states, the strategies, the values read, the options, the chances of a
     cycle, and what is counted for a patient or a state. The head of each file lists these in the order to replace
     them, and gives the lines that hook `templates/own-stream-check.py` and `templates/null-test-check.py` to it.
   - **Before writing, compare the starter with the signed structure** (`reports/structure.md`,
     `inputs/structure.csv`) and say to the lead, in a sentence or two, what fits and what does not. The head of each
     starter names the models it does not fit: events at their own drawn times (a discrete-event simulation), patients
     who affect one another (a queue, infection), a model read from survival curves, a decision tree. For those the
     loop is written new and only the plumbing is kept. The example is nobody's model: never keep a state, a move or a
     value of it because it was there. The check that the engine's moves are exactly the moves of
     `inputs/structure.csv` (step 2) is what shows the example has gone.
   - The example's own test (`python engine/model.py --self-test`) shows the starter working before anything is
     changed. It tests the example and is deleted with it; the project's checks take its place.
   - A run of a starter from the command line that counts a problem (a chance below 0 or above 1, chances that do
     not add up to 1, a value that is not a number, a patient who drew another count of random numbers than was set)
     writes no table and no row of the run log, and says so: its numbers are not results. Keep that when the
     engine's command line is changed.
   - Patient-level model: one function that follows one patient through life, compiled, with integer states and an
     own random number stream per patient.
   - Cohort or arithmetic model: array arithmetic.
   - The engine reads `inputs/`; no clinical number is typed into the code.
   - Settings that differ between scenarios are arguments. One engine serves every strategy and scenario.
   - Replacing a value for a test or a sensitivity analysis is done by name, and a name that does not exist, or
     that would have no effect, is refused with an error. A silent no-effect would read as "this parameter does not
     matter".
   - The chances for one patient in one cycle are worked out in one function, which the simulation calls and the
     checks can call directly. `inputs/states.csv` lists each state's number in the engine and its name in
     `inputs/structure.csv` (columns in `templates/states.csv`: `code`, `state`, `legacy_name` for the name in a
     legacy model, `strategy`).
   - By default every strategy and scenario follows the same simulated patients with the same chance numbers (the
     same seed), so differences between strategies carry less noise.
   - A correction to a legacy model, or any alternative rule, is a named option that is off by default
     (`route-legacy.md`, "After the audit"). The list of options, each with a sentence saying what it does, is in one
     place in the engine. An unknown name is refused.
2. **Write the checks as you go**, in `checks/fast/`:
   - the moves the engine can make are exactly the moves in `inputs/structure.csv`, so the diagram the experts
     approved is the model that runs. Work out the chances for a grid of patients, ages, histories and scenarios,
     collect every move with a chance above zero, and compare the set with the table;
   - no probability is below 0 or above 1, in any cycle of any run. The engine counts these and reports the count;
   - probabilities out of each state sum to 1: test each state's row on its own, in every cycle, to a written rounding
     (for example 1e-8). A test of the whole table's total can pass while two rows are wrong in opposite directions;
   - nobody is lost: patients in equals patients accounted for;
   - no negative costs, times or counts;
   - the same seed gives the same result, on one core and on all cores;
   - extreme values behave: an effect of zero gives the comparator's result, a cost of zero gives zero cost,
     mortality of zero gives survival to the horizon, every utility at 1 gives QALYs equal to life-years, a discount
     rate of zero gives the undiscounted result, and a discounted total is never above the undiscounted one;
   - quantities reported in parts add up to the total (for example QALYs by health state, cost by category);
   - each option, switched on alone, changes what it says and nothing else (in `checks/full/` if it needs a run).
     An option that has an effect only together with another (a rule that applies only once a second rule is on) is
     tested that way and said so where the options are listed: alone it must change nothing, and with its partner it
     must change what the two say and nothing else;
   - each patient's stream of random numbers is the patient's own and each number is used once
     (`checks/full/N_own_stream.py`, started from `templates/own-stream-check.py`). The engine must be able to report
     the numbers it used for a few patients: what the compiled code asked for, in the order of the asking, and
     nothing where a patient had stopped drawing. A record filled in from the stream the engine was given compares
     the stream with itself, and passes on an engine that draws nothing in its cycles. An engine that writes its
     own compiled code (a kernel generated from the structure table) reports its numbers from that generated code:
     the generator adds the line that records each draw where it writes the draw, so the record is made by the code
     that runs and not by a second copy of the logic. A draw whose value is not used can be removed by the compiler, so a number
     that is meant to be skipped must still be drawn in a way the compiler keeps. A replay of legacy random numbers
     cannot see a fault here; this check and the comparison of averages can.
   When a full check is written, say in `checks/reads.json` which tracked folders it reads (a replay or a null test
   usually reads `engine`, `inputs` and `reference`), so that an edit to a page does not send it round again
   (`5-verify.md`, "Keeping the full check short"). Leave a check out of the file when in doubt: it then counts as
   reading everything. A full check that takes more than about 3 minutes also takes `--quick` (a smaller sample) and
   says so there. Files that several checks share go in `checks/` beside them, not in `checks/full/`, where
   every `.py` file is run as a check.
   In a cohort model there are no patients and no random numbers: the checks of seeds, cores and each patient's own
   stream do not apply. Write that in the check's place (one line in `checks/fast/`'s first script is enough), so a
   reader sees it was considered, not forgotten.
3. **Time it.** Run a small case, estimate the time of the full analysis and tell the lead. Every analysis script
   measures its own time and writes its row with `kit_common.record_run(...)` (columns in `templates/times-columns.md`):
   the kind of analysis, the patients, draws and number of simulations, the cores used; the date, version and computer
   are filled in. Analysis scripts live in `engine/` (for example `engine/analyses.py`) and begin:

   ```python
   import sys, time
   from pathlib import Path
   sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
   from kit_common import can_record_run, record_run, expect_rows

   can_record_run("base-500K", "base case")   # before the run: a misspelt kind or a name used before is refused now,
   t0 = time.time()                           # not after half an hour of running
   ...  # run the analysis
   record_run("base-500K", "base case", time.time() - t0, patients=500000, simulations=3, cores=8,
              strategy="A; B; C", settings="...", seed=1, output_folder="runs/base-500K", notes="engine problems 0")
   ```

   `python tools/time_report.py` then writes `reports/time-report.md`: the legacy model's times, the
   engine's, the two side by side, and an estimate for the analyses to come. If the estimate for any analysis is more
   than 4 hours on this computer (the lead's point is 4 to 6 hours), say so with the choices before going on
   (`6-analyse.md`, "Long runs").
4. **Record each run** in `runs/run-log.csv` with `kit_common.record_run(...)`: date, version, settings (including which
   options were on), seed, number of patients, time taken, and in the notes column the number of problems the engine
   reported. The same call enters the run in the activity log. A row is never
   deleted. When a run is found to be wrong or is replaced, mark it with
   `python tools/runs.py supersede RUN --by NEW_RUN --reason "..."`: `superseded` in its `status` column, the run that
   replaces it in `superseded_by` (`--by "none yet"` until there is one, filled in later the same way), and the reason,
   dated, in the notes; nothing else in the row changes. A run made only to compare with a stored run is marked with
   `python tools/runs.py comparison-only RUN --reason "..."`. An empty status means the run stands. Results shown
   to a reader come only from runs that stand.
5. **Read result files whole.** Every read of a table of results checks its number of rows against the number of
   patients or draws it should hold, and stops if they differ: `expect_rows(len(table), 500000, "the file's name")`
   (`AGENTS.md`, "Read files whole").

## A browser copy of the engine in another language

`AGENTS.md` says the engine is Python. A page that recalculates in the browser (`design/dashboard.md`, "Displaying
results, or recalculating in the browser?") holds a second copy of the calculation, usually in JavaScript. Where
that is too slow and the copy is compiled from another language (Rust or C, to WebAssembly), these hold:

- The Python engine stays the engine. The copy is never the source of a reported result, and "Language. Python"
  is not broken by it: the copy is part of the page, not of the model.
- Its source lives in the project (`dashboard/wasm/`), in a tracked folder, so a change to it needs the full check.
  The compiled file is kept in the project too, beside its source, because the page must build on a computer that
  has no compiler.
- The check proves that the compiled file was built from the source that is there: the build writes the SHA-256
  of every source file beside the compiled file, and the check fails if a source file no longer matches (where the
  compiler is installed, it also builds again and compares the result).
- The toolchain (the compiler and its version) is named in `requirements.txt` as a comment and in the methods; it
  is installed only with the lead's agreement, like any new package.
- The parity test of `design/dashboard.md` applies as it does to any browser copy, with its tolerance.

## Rules of thumb

- Write the logic of one patient so that the lead can follow it from top to bottom next to the structure diagram.
- Name variables as the parameter table names them.
- Where the legacy model or the sources leave the logic unclear, stop and ask.

## Output

A working engine, fast checks that pass, a timing estimate. There is no gate here; the gate is validation.
