# Columns of `inputs/scenarios.csv`

Every scenario the lead named, as rows of settings (`playbooks/6-analyse.md`, step 3). One row per setting that differs
from the base case; a scenario with three changes has three rows. The base case has no rows.

| Column | What goes in it |
|---|---|
| `scenario` | The scenario's short name, the same on each of its rows, and the name the run log records |
| `setting` | The `name` of a parameter in `inputs/parameters.csv`; or `option:NAME` for one of the engine's named options (`playbooks/4-build.md`); or `within_cycle` for the method of time within a cycle (`playbooks/2-structure.md`, step 4), which the starter engines read |
| `value` | For a parameter, the value used instead of the base case's, in the parameter's unit. For an option, `on` or `off` and nothing else (`yes` or `1` is refused, so that it cannot run as the base case under the scenario's name). For `within_cycle`: `half-cycle`, `simpson` or `none` |
| `reason` | Why the scenario sets it, in words |
| `source` | Where a changed value comes from, as in the parameter table; empty for an option. A value with no source starts with `PLACEHOLDER:` and says whose working value it is; the dashboard's side panel then names the scenario among what the results depend on |

**Scenarios combined.** A run may name several scenarios together, written `A+B`. Their settings are merged and
the options they switch on are combined; two scenarios that set the same parameter are refused (`kit_common.combine_scenarios`).
The run log records the combined name.

A scenario switches an option on with a row `option:NAME` and `on`; it never does so by a parameter named `option` or
by editing the engine. The engine reads this table and refuses a `setting` it does not know, so a misspelt name cannot
run silently as the base case. A project that recorded options another way moves them into this table when it next
changes a scenario.
