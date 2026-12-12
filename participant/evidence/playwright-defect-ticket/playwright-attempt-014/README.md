# Start here: playwright-defect-ticket, attempt 001

All data is made up. The application is a made-up order desk that runs on this computer only. The tracker
is simulated: a file of invented reports, connected to nothing.

## 1. What is in this folder

| File | What it is |
| --- | --- |
| `PROOF.md` | The account of the work: approach, choices, the seven criteria, limits, mistakes |
| `README.md` | This page |
| `logs/fresh-run.txt` | Written by a script: the defect seen again on the day, and all six orders |
| `logs/draft-scan.txt` | Written by the run script: two scans of the draft |
| `logs/duplicate-search.txt` | Written by the run script: a search that finds a report, and one that finds none |
| `logs/preview.txt` | Written by the run script: the stop at the preview, and three refused approvals |
| `logs/approved-run.txt` | Written by the run script: the approved write, and no duplicate after |
| `logs/workflow-checks.txt` | Written by the run script: the 90 checks of the workflow |
| `logs/planted-faults.txt` | Written by a script: 75 faults planted in a copy, each caught by a check |
| `logs/independent-read.txt` | Written by hand: what an independent reader found, and what was done about it |
| `logs/secret-scan.txt` | The repository's own secret scan over the files of this quest |

## 2. Where the rest is

The draft, the scripts and the tracker are not copied here, so that there is one of each and no copy to
fall out of step. All paths are inside `participant/`.

| File | What it is |
| --- | --- |
| `context/playwright/defect-draft.md` | The defect draft. What was filed is this file as it is |
| `context/playwright/defect-draft-ord-2005-demo.md` | A short second draft, used only to show a search that finds a report |
| `tests/playwright/demo-tracker/tracker.start.json` | The simulated tracker's three starting reports |
| `tests/playwright/demo-tracker/tracker.json` | The simulated tracker. Holds four reports after the run |
| `tests/playwright/tools/defect-workflow.mjs` | The logic: facts, key, scan, search, preview, approval |
| `tests/playwright/tools/defect-paths.mjs` | Where the files are, and the reading of them |
| `tests/playwright/tools/defect-preview.mjs` | The preview command. It does not write |
| `tests/playwright/tools/defect-approve.mjs` | The approval command. The only one that files a report |
| `tests/playwright/tools/defect-reset.mjs` | Puts the tracker back to its starting reports |
| `tests/playwright/tools/defect-workflow-check.mjs` | 83 checks of the logic, on made-up cases |
| `tests/playwright/tools/defect-check-no-write.mjs` | 7 checks that the preview command's files hold no known way to write |
| `tests/playwright/tools/defect-planted-faults.mjs` | Plants faults in a copy of the logic and runs the checks |
| `tests/playwright/tools/defect-fresh-run.mjs` | Runs the failing test and reads the six orders |
| `tests/playwright/tools/defect-evidence.mjs` | The run script: writes five of the logs |

Read and run, and not changed by this quest: `tests/playwright/triage.spec.ts` (the test),
`tests/playwright/triage.config.ts` (its settings), `tests/playwright/demo-app/triage-server.mjs` (the
order desk), and the bundle under `evidence/playwright-failure-triage/playwright-attempt-004/`.

## 3. How to run it again

From `participant/tests/playwright`. The checks, which start no application and write nothing:

    node --test tools/defect-workflow-check.mjs tools/defect-check-no-write.mjs

The preview, which does not write:

    node tools/defect-preview.mjs

The planted faults, as a trial that saves nothing:

    node tools/defect-planted-faults.mjs --dry

Everything, as a trial on a scratch tracker that saves nothing:

    node tools/defect-evidence.mjs --dry

The fresh run, as a trial that saves nothing. It starts the order desk itself and stops it again:

    node tools/defect-fresh-run.mjs --dry

Without `--dry`, each of the last three writes its records over the files in `logs`. The run script also
resets the simulated tracker first, and files DEF-0004 again once the code is entered.

## 4. What to expect

- 90 checks, all passing.
- The preview ends with a code of sixteen characters in four groups, and the line "Changed by this
  command: no".
- 75 planted faults, each caught, and a last line beginning "RESULT: every planted fault was caught".
- The run script shows the preview part-way through and waits for its code at a terminal. Entering
  nothing stops it without filing. It does not go on if it is not run at a terminal.
- The run script's last line is "RESULT: everything came out as agreed by hand".
- The fresh run shows the test failing twice, and one order of six whose total disagrees with its lines.
- How long any of these takes was not measured.

## 5. What is needed

- Node. The runs here used v22.23.5. No earlier version was tried.
- For the fresh run only: Playwright and its browser, as installed under `participant/`, and a computer
  that allows a program to open a local port. It uses ports 4813 and 4814.
- Nothing else. The workflow and its checks use only what comes with Node.
