# Evidence: Create a Documented Playwright Project

Start with `PROOF.md`. It cites the seven criteria by number and says what broke.

| File | What it is |
|---|---|
| `PROOF.md` | The write-up |
| `logs/clean-run.txt` | The setup document followed in a new folder, then broken on purpose seven ways |
| `logs/ignore-check.txt` | Git asked about run leftovers, and the project's files scanned for logins |
| `logs/settings-compare.txt` | The changed settings file compared with the earlier quest's version |
| `logs/package-lock.json.txt` | A copy of `participant/tests/playwright/package-lock.json` |
| `logs/copy-check.txt` | The lock file's copy, and this folder against the numbered one, by fingerprint |
| `logs/secret-scan.txt` | The repository's secret scanner over every file of this quest |

The project itself is in `participant/tests/playwright/`. Its own `README.md` is the setup document.

## Making the records again

From `participant/tests/playwright/`:

    node tools/project-setup-check.ts      writes logs/ignore-check.txt     starts nothing
    node tools/settings-compare.mts        writes logs/settings-compare.txt  lists tests, runs none
    node tools/clean-run.mts               writes logs/clean-run.txt
    node tools/evidence-copy-check.mts     writes logs/copy-check.txt and the lock file's copy

The clean run starts with a `git clone` of this repository, then downloads the packages and about
280 MB of browser into a throwaway folder in the system's temporary area, starts the made-up
customer directory on this computer, and deletes the folder afterwards. Add `--dry` to any of the
three to write nothing. `node tools/clean-run.mts --plan` only shows the commands it read from the
setup document.

Times and process numbers in `logs/clean-run.txt` differ from run to run. Nothing else should.
