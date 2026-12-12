# Evidence for "The Flaky Phantom"

Start with `PROOF.md`. It cites the seven criteria by number, each with lines copied from the files below.

## In this folder

- `PROOF.md`: the account, in eight parts.
- `fix.diff`: the fix to the application, and the checksums showing the test and its settings did not change.
- `logs/failure-rate-run.txt`: before the fix. 200 runs with the order of arrival for every run, then two
  demonstrations (three retries, a longer wait), then the order forced each way.
- `logs/fixed-run.txt`: after the fix. 150 runs, 10 runs with the failing order forced, and 60 runs with the
  fix undone.
- `logs/secret-scan.txt`: the repository's secret scanner run over every file of this quest, and the file list.

## Elsewhere under `participant/`

- `context/traps/phantom/diagnosis.md`: the diagnosis.
- `tests/playwright/phantom.spec.ts`: the test.
- `tests/playwright/phantom.config.ts`: the settings it runs with.
- `tests/playwright/demo-app/phantom-checkout.before.mjs` and `phantom-checkout.mjs`: the made-up checkout
  before and after the fix.
- `tests/playwright/tools/phantom-run.mts`: the runner.

## To repeat it

From `participant/tests/playwright`, with Node and the project's Playwright installed:

    node tools/phantom-run.mts trial
    node tools/phantom-run.mts measure --dry
    node tools/phantom-run.mts fixed --dry

Without `--dry`, `measure` and `fixed` write their records into `logs/` here. The runner starts the checkout on
this computer only and stops it again. The counts will differ from run to run: the order of arrival is random.
