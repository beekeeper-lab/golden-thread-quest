# Evidence: playwright-stable-locators

| File | What it is |
|---|---|
| `PROOF.md` | The write-up: the seven criteria, the predictions, who did what, limits |
| `logs/layout-change.txt` | Both tests against both layouts, each locator tried alone, and the search |
| `logs/secret-scan.txt` | The repository's secret scanner over every file of this quest |

The two tests are `participant/tests/playwright/brittle.spec.ts` and
`participant/tests/playwright/stable.spec.ts`.

## To run it again

From `participant/tests/playwright`, with Node 22.18 or newer and the Chromium browser that
Playwright downloads:

    DEMO_LAYOUT=before npx playwright test -c locators.config.ts
    DEMO_LAYOUT=after  npx playwright test -c locators.config.ts
    node tools/locator-check.mts --dry      everything in the record, printed, nothing written
    node tools/locator-check.mts            writes logs/layout-change.txt

The second command is meant to end with one test failed and one passed.

Each run starts this quest's copy of a made-up customer directory on this computer, port 4793,
and stops it again. Times in the record differ from run to run. So does the customer name the
tests type, which is random.
