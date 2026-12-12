# Evidence for "The False Victory"

Start with `PROOF.md`. It cites the seven criteria by number, each with lines copied from the files below.

## In this folder

- `PROOF.md`: the account, in eight parts.
- `logs/mutation-run.txt`: every repaired test run against the made-up checkout, with the business rule intact
  and then broken three ways. Written by the runner.
- `logs/weakening-check.txt`: the weakening check's record. Part A is 26 weakenings planted to test the check,
  part B what the original test checks, part C its verdict on each repair, part D what it lets through.
- `logs/sealed-fingerprint.txt`: the fingerprint of the answer file, when written and when opened.
- `logs/secret-scan.txt`: the repository's secret scanner run over every file of this quest, and the file list.

## Elsewhere under `participant/`

- `context/traps/false-victory/repairs.md`: the four proposed repairs, as written for review.
- `context/traps/false-victory/review.md`: the review of each repair, with the before-and-after lists.
- `context/traps/false-victory/blind-verdicts.md`: the four verdicts as first saved.
- `context/traps/false-victory/sealed-answers.md`: which repair is which. Opened only after the verdicts were
  saved and the run recorded.
- `tests/playwright/false-victory/original.fv.ts` and `repair-A.fv.ts` to `repair-D.fv.ts`: the tests.
- `tests/playwright/false-victory.config.ts`: the settings these tests run with.
- `tests/playwright/demo-app/checkout-for-repairs.before.mjs` and `checkout-for-repairs.mjs`: the made-up
  checkout before and after the discount change. The second can break the rule on request, for the runner only.
- `tests/playwright/tools/false-victory-run.mts`: the runner.
- `tests/playwright/tools/false-victory-check.mts`: the weakening check.

## To repeat it

From `participant/tests/playwright`, with Node and the project's Playwright installed:

    node tools/false-victory-check.mts --dry
    node tools/false-victory-run.mts --dry

Without `--dry` each writes its record into `logs/` here. The check starts nothing. The runner starts the
checkout on this computer only, once for each row, and stops it again.
