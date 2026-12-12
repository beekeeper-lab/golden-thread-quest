# Start here: playwright-coverage-report, attempt 001

All data is made up. The application is a made-up customer directory that runs on this computer only.

## 1. What is in this folder

| File | What it is |
| --- | --- |
| `PROOF.md` | The account of the work: approach, choices, the seven criteria, limits, mistakes |
| `README.md` | This page |
| `logs/coverage-run.txt` | Written by the run script: the report made twice, the broken copy, refused data |
| `logs/independent-read.txt` | Written by hand: what an independent reader found, and what was done about it |
| `logs/secret-scan.txt` | The repository's own secret scan over the files of this quest |

## 2. Where the rest is

The scripts, data and report are not copied here, so that there is one of each and no copy to fall out
of step. All paths are inside `participant/`.

| File | What it is |
| --- | --- |
| `context/playwright/coverage-data.md` | The data: requirements, parts, test results, the manual record |
| `context/playwright/coverage-report.md` | The report. Generated: not to be edited |
| `tests/playwright/tools/coverage.ts` | Makes the report from the data |
| `tests/playwright/tools/coverage-logic-check.ts` | 42 checks of its logic, on made-up cases |
| `tests/playwright/tools/coverage-results.ts` | Runs the twelve tests and records pass or fail in the data |
| `tests/playwright/tools/coverage-check.ts` | The run script: writes `logs/coverage-run.txt` |
| `tests/playwright/coverage.config.ts` | The Playwright settings the tests run with |
| `tests/playwright/demo-app/directory-server.broken.mjs` | The application with two faults planted |

Read and run, and not changed by this quest: `tests/playwright/inventoried.spec.ts` (the twelve tests),
`tests/playwright/demo-app/server.mjs` (the application) and
`context/playwright/directory-requirements.md` (the requirements).

## 3. How to run it again

From the top folder of the repository. The checks of the logic, which start no application:

    cd participant/tests/playwright && node --test tools/coverage-logic-check.ts

The report, printed and not saved:

    cd participant/tests/playwright && node tools/coverage.ts --print

Everything, as a trial that writes nothing:

    node participant/tests/playwright/tools/coverage-check.ts --dry

Without `--dry` the last one writes the record over `logs/coverage-run.txt` and the report over
`coverage-report.md`. It starts the application itself, on port 4811, and stops it again.

## 4. What to expect

- 42 checks, all passing.
- A summary of 2 covered, 6 partial, 1 manual and 1 uncovered.
- Twenty rows marked "AS AGREED BY HAND", ten on the working application and ten on the broken copy.
- On the broken copy, DIR-T07 and DIR-T12 fail and no requirement with a failing test is called covered.
- Nine kinds of bad data refused.
- A last line of "RESULT: everything came out as it should", and exit code 0.
- Node prints a warning about module type on the screen. It does not go into the record.
- If the test file or the application is changed after the tests were run, the report is refused until
  the tests are run again with `node tools/coverage-results.ts`.
- How long the run script takes was not measured. It runs the twelve tests twice.

## 5. What is needed

- Node 22.18 or later.
- Playwright and its browser, as already installed under `participant/` for the earlier Playwright quests.
- A computer that allows a program to open a local port. The run script cannot work without that.
