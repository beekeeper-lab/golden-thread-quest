# Centralize Selectors and Reusable Page Behavior: how to repeat it

Everything here runs against a made-up customer directory on the computer it is run on. No login is
needed and nothing outside that computer is touched.

## What is here

| File | What it is |
|---|---|
| `PROOF.md` | The write-up: what belongs in the model, the change, the criteria by number |
| `logs/change-record.txt` | A label changed on purpose, the tests before and after, and the diff |
| `logs/secret-scan.txt` | The scan of these files and of the files this quest added |

Elsewhere, under `participant/tests/playwright`:

| File | What it is |
|---|---|
| `pages/models.ts` | The page model: where things are, and how a user does things. No checks |
| `model-usage.spec.ts` | Four tests that use the model and find nothing on the page themselves |
| `support/directory.ts` | Hands the model to each test, and cleans up the customers a test made |
| `model.config.ts` | Playwright's settings for this quest |
| `demo-app/directory-for-model.mjs` | This quest's own copy of the made-up directory |
| `tools/page-model-change.ts` | Makes the change and writes the record |
| `tools/page-model-logic.ts` | Reads the tests and the model, and says what is in the wrong place |
| `tools/page-model-logic-check.ts` | The 16 checks of that reading |

## The state the files are in

The change has been made. The button in this quest's copy of the directory is labelled "Add", and the
model looks for "Add". The four tests pass as they are.

## To repeat it

From `participant/tests/playwright`, with Node 22.18 or later:

    node --test tools/page-model-logic-check.ts                              the 16 checks of the reading
    node ../../node_modules/@playwright/test/cli.js test -c model.config.ts  the four tests, as they are now
    node tools/page-model-change.ts --reset                                  puts the label back as it was
    node tools/page-model-change.ts --dry                                    the change, then puts it back

Without `--dry`, the change stays and the record is written into `logs/`. The change can be made only
from the state before it, so run `--reset` first.

## What to expect

Before the change, 4 tests pass. With the button relabelled and nothing else changed, tests 1 and 4 fail
and tests 2 and 3 pass. After one line of the model is edited, 4 pass. No tests file changes.
