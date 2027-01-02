# Columns of `reports/null-tests.csv`

The null tests of the model: each one the assistant proposed, whether the lead decided it applies, and what it showed.
One row for each. A null test judged not to apply stays in the table with its reason, so a reader can see it was
considered. `playbooks/5-verify.md`, "Which null tests apply", says how the table is filled.

| Column | What goes in it |
|---|---|
| `id` | N1, N2, ... Never reused |
| `null` | The test in one sentence: what is removed or set, and what the model must then give |
| `kind` | `same engine`, `outside comparator` or `identity` (below) |
| `compared_with` | The other side: a strategy or the base case of this engine; a life table or published curve; a stated value |
| `tolerance` | Written before the first run. `identical`; `identical, rounding 1e-9`; or a limit on the mean difference with its unit, for each column tested |
| `recommendation` | The assistant's: `apply` or `does not apply` |
| `recommendation_reason` | Why, in a sentence. For `does not apply`: what about this model makes the test empty or impossible |
| `applies` | The lead's decision: `yes` or `no`. Empty until the lead has decided |
| `decided_by`, `decided_on` | Who decided and when (the date from the clock). A choice of the assistant's is entered as "assistant, to be confirmed" and the full check keeps saying so |
| `check` | The script that runs it, for example `checks/full/20_null_test.py`. Empty until it is written |
| `result` | `passes`; `does not pass (finding N)`; `does not pass, accepted by the lead (decision of DATE)`. Taken from the check's output |
| `finding` | The number in the findings register, if the result is one |
| `note` | Anything else, for example why the lead decided against the recommendation |

| Kind | The two sides | Tolerance | What a difference means |
|---|---|---|---|
| `same engine` | Two runs of this engine on the same patients or cells: a strategy with the treatment never given against the strategy without it; a scenario that changes nothing against the base case | `identical` (a rounding may be written down) | A fact about the code or the inputs. Reported as a finding; the lead decides what is done about it |
| `outside comparator` | A run of this engine against something that is not one: a life table, a general-population table, a published curve | Set by the lead | A question of structure. The assistant says what it is made of and recommends; the lead chooses |
| `identity` | The model at a limit against the value it must then give: every barrier removed against the stated maximum; full access against the total; a price of zero against a cost of zero | Usually `identical` | A fact about the code or the inputs, as for `same engine` |

`python tools/check.py --full` reads this table. It fails if a decision has nobody's name on it, if a null test was
judged not to apply without a reason, if a `same engine` test has a tolerance other than `identical`, or if a check
named here does not exist. It prints a note while nothing has been proposed, while a proposal waits for the lead, and
while a test that applies has no check or no result yet.
