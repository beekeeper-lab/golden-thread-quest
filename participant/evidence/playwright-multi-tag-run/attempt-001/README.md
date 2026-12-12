# Run Single and Combined Tag Selections: how to repeat it

Everything here runs against a made-up customer directory on the computer it is run on. No login is
needed and nothing outside that computer is touched.

## What is here

| File | What it is |
|---|---|
| `PROOF.md` | The write-up: what was built, how a selection is verified, the criteria by number |
| `logs/list-run.txt` | What each selection would pick, listed without running any test |
| `logs/execution-run.txt` | Each selection run, and the two empty selections ending as errors |
| `logs/secret-scan.txt` | The scan of these files and of the tool's files |

Elsewhere in `participant/`:

| File | What it is |
|---|---|
| `context/playwright/selections.md` | The table of eight selections and the tests each is expected to pick |
| `tests/playwright/tools/tag-selection.ts` | The tool: lists, compares, runs |
| `tests/playwright/tools/tag-selection-logic.ts` | The logic, which opens nothing and runs nothing |
| `tests/playwright/tools/tag-selection-logic-check.ts` | The 20 checks of the logic |
| `tests/playwright/selection.config.ts` | Playwright's settings for this quest |
| `tests/playwright/tagged.spec.ts` | The ten tagged tests, from an earlier quest, unchanged |

## To repeat it

From `participant/tests/playwright`, with Node 22.18 or later:

    node --test tools/tag-selection-logic-check.ts     the 20 checks of the logic
    node tools/tag-selection.ts list --dry             lists every selection. Runs no test
    node tools/tag-selection.ts run --dry              runs each selection that may run. About a minute
    node tools/tag-selection.ts run --row G            one selection alone. This one ends with an error

Without `--dry`, `list` and `run` write their record into `logs/`.

## What to expect

Selections A to F run 1, 4, 3, 3, 9 and 2 tests, and every test passes. Selections G and H run nothing
and end with the code 1.
