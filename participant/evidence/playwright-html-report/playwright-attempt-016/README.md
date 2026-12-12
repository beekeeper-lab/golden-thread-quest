# Produce a Useful Execution Report: what is in this folder

Start with `PROOF.md`. It says what was done, who did what, how each of the seven criteria is met, and what is
not shown.

| File | What it is |
|---|---|
| `PROOF.md` | The account of the work, in seven parts. |
| `report/index.html` | The report: one file that needs no other. Open it in a browser. |
| `logs/report-check.txt` | What the check said about that report, and the 41 spoiled copies it had to catch. |
| `logs/reader-spoiled-pages.txt` | An independent reader's 52 attempts to get a misleading page past the check. |
| `logs/secret-scan.txt` | The repository's secret scan of every file handed in, with the list of files. |

Outside this folder:

| File | What it is |
|---|---|
| `participant/tests/playwright/report.config.ts` | The settings that make the report's run. |
| `participant/tests/playwright/reported.spec.ts` | The ten tests, a copy with two arranged changes. |
| `participant/tests/playwright/tools/html-report-logic.ts` | Sorts the tests and writes the page. |
| `participant/tests/playwright/tools/html-report-logic-check.ts` | 46 checks of that logic. |
| `participant/tests/playwright/tools/html-report-build.ts` | Runs the tests and builds the report. |
| `participant/tests/playwright/tools/html-report-check.ts` | The check of the finished report. |
| `participant/context/playwright/report-readers.md` | Where each reader should start. |

## To run the check again

From `participant/tests/playwright`:

    node tools/html-report-check.ts --dry

It runs no test and opens no port. It prints its findings and writes nothing.

## To make the report again

From `participant/tests/playwright`:

    node tools/html-report-build.ts --only @fast --dry

This runs the tests against the made-up application on this computer. Without `--dry` it writes the report.
Each run makes new made-up customers, so the page's fingerprint differs from run to run.

The run's own output, with its trace, stays in the ignored `local-data/` folder and is not handed in.
