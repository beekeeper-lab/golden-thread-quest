# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `context-attempt-009` and
looks for it there. So the same files are in both folders, byte for byte:

- `PROOF.md`
- `logs/`: the required record `duplicate-run.txt`, and `tests.txt`, `planted-bugs.txt`, `secret-scan.txt`,
  `independent-read.txt`
- `scripts/`: `record_evidence.py`, `planted_bugs.py`

The scripts were run from `attempt-001/scripts`. `record_evidence.py` writes `logs/duplicate-run.txt`.
`planted-bugs.txt` is what `planted_bugs.py` printed, and `tests.txt` is what the tests printed under two lines
typed by hand: both were saved by sending the output to a file. `secret-scan.txt` was saved the same way, and
`independent-read.txt` was written by hand.

The three other required files are in `participant/context/duplicates/`: `scoring.md`, `records.md` and
`report.md`. Beside them:

| File | What it is |
|---|---|
| `answers.json` | what each planted pair of `records.md` is, written by the assistant without the tool |
| `tuning-records.md`, `tuning-answers.json`, `tuning.md` | the records the thresholds were first chosen on, their answers, and what each threshold would have done |
| `reader-records.md`, `reader-report.md` | 30 records the first independent reader wrote, and what the tool says of them now. The rules were changed after them |

The tool, its rules file and its tests are in `participant/skills/context-cross-system-duplicates/`.
