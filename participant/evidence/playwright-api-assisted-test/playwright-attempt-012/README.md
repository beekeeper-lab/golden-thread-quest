# Start here: playwright-api-assisted-test, attempt 001

All data is made up. The application tested is a made-up order desk that runs on this computer only.

## 1. What is in this folder

| File | What it is |
| --- | --- |
| `PROOF.md` | The account of the work: approach, choices, the seven criteria, limits, mistakes |
| `README.md` | This page |
| `logs/timing-run.txt` | Written by the run script: timings, counts, the four faults, the credential scan |
| `logs/independent-read.txt` | Written by hand: what an independent reader found, and what was done about it |
| `logs/secret-scan.txt` | The repository's own secret scan over the files of this quest |

## 2. Where the rest is

The tests and scripts are not copied here, so that there is one of each and no copy to fall out of step.
All paths are inside `participant/`.

| File | What it is |
| --- | --- |
| `tests/playwright/api-assisted.spec.ts` | The fast test: back door around the screen step |
| `tests/playwright/ui-only.spec.ts` | The slow test: everything on the screen |
| `tests/playwright/api-assisted.config.ts` | The settings both run with |
| `tests/playwright/demo-app/desk-server.mjs` | The made-up order desk, with its four fault switches |
| `tests/playwright/tools/api-assisted-check.mjs` | The run script |
| `tests/playwright/tools/try-desk-api.mjs` | A try-out of the back door on its own: 13 requests |
| `tests/playwright/tools/try-playwright-error.mjs` | The one-off experiment behind finding 10 of the read |
| `context/playwright/api-boundary.md` | The note: what the back door is and is not trusted for |

## 3. How to run it again

From the top folder of the repository:

    node participant/tests/playwright/tools/api-assisted-check.mjs --dry

With `--dry` the script prints the record and writes nothing. Without `--dry` it writes the record over
`logs/timing-run.txt`.

The script starts the application itself, on port 4807, and stops it again. It makes a fresh key for the
back door each time. Nothing needs to be set beforehand and no key needs to be supplied.

## 4. What to expect

- Twelve runs against the working application (one untimed and five timed of each test), then eight runs
  with a fault switched on. How long the whole script takes was not measured.
- Eight of eight fault runs "AS AGREED BY HAND".
- A timing near half. The saved run gave 49%. Another run will differ by a few points either way, and may
  come out a little over half.
- "RESULT of the scan: no credential found". If the scan does find something, the script prints only
  counts, writes nothing, and ends with exit code 1.
- Exit code 0 when everything came out as it should, and 2 when something did not.

## 5. What is needed

- Node.
- Playwright and its browser, as already installed under `participant/` for the earlier Playwright quests.
- A computer that allows a program to open a local port. The run script cannot work without that.
