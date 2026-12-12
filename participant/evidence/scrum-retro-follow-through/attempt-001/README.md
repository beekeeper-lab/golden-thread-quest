# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `scrum-attempt-007`
and looks for it there. So the same files are in both folders, with exactly the same contents:

- `PROOF.md`
- `logs/`: the required record `reconcile-run.txt`, and `tests.txt`, `planted-bugs.txt`,
  `independent-read.txt`, `secret-scan.txt`
- `scripts/`: `record_evidence.py`, `record_tests.py`, `planted_bugs.py`

The other two required files are in `participant/context/scrum/retro/`:

| File | What it is |
|---|---|
| `retro-01.md`, `retro-02.md`, `retro-03.md` | the made-up retrospectives, written by a person |
| `evidence/` | two short files, each evidence for one completed action |
| `action-ledger.md` | written by the tool: every action once, with its key, status, wordings and count survived |
| `reconciliation.md` | written by the tool: where each action stands at retrospective 3, in five groups |

The tool, its page and its tests are in `participant/skills/scrum-retro-follow-through/`.

## How each log was made

All from the `participant` folder.

| Log | Made by | What ran |
|---|---|---|
| `reconcile-run.txt` | `record_evidence.py` | the tool twice on a fresh copy of the three retrospectives; the repeated theme with and without its answer; then seven changed copies beside the answer agreed by hand. All in temporary folders, shown as `[the copy]` |
| `tests.txt` | `record_tests.py` | the tool's 140 tests under each Python found; the time each run took is replaced by "(time not kept)" |
| `planted-bugs.txt` | `planted_bugs.py` | 88 deliberate faults, one at a time, each in a copy of the tool in a temporary folder; the real tool is not changed |
| `independent-read.txt` | written by hand | an account of four AI readers' reports and what was done about each |
| `secret-scan.txt` | sending the scan's output to a file | the repository's own scan, on every file of this work, with the list of files |

Nothing is contacted by any of them. No time of day is recorded.

## To make the logs again

```
python3 -B evidence/scrum-retro-follow-through/attempt-001/scripts/record_evidence.py --dry
python3 -B evidence/scrum-retro-follow-through/attempt-001/scripts/record_tests.py --dry
python3 -B evidence/scrum-retro-follow-through/attempt-001/scripts/planted_bugs.py --dry
```

With `--dry` the log is printed and no file is written, so it can be compared with the saved one. Without
`--dry` the saved log is written over. `planted_bugs.py` takes several minutes.

`record_tests.py` runs the tests under `python3` and under the project's own Python in `.venv`.

The run log names the sha256 of each written file: a fingerprint of a file's bytes, which changes if one
byte changes.

## To use the tool

From `participant/context/scrum/retro/`:

```
python3 -B ../../../skills/scrum-retro-follow-through/retro.py reconcile --folder .
python3 -B ../../../skills/scrum-retro-follow-through/retro.py check --folder .
```

`reconcile` writes only `action-ledger.md` and `reconciliation.md`, and says `unchanged` for both, because
they already hold what the retrospective files give. `check` writes nothing.
