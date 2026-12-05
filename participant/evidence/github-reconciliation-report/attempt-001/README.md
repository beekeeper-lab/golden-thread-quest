# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `github-attempt-018` and
looks for it there. So the same files are in both folders, byte for byte:

- `PROOF.md`
- `logs/`: the required record `reconciliation-run.txt`, the real run's own outputs (`live-NN-*.txt`,
  `live-run-summary.txt`), `tests.txt`, `planted-bugs.txt`, `secret-scan.txt`, `independent-read.txt`
- `scripts/`: `record_evidence.py`, `live_run.py`, `planted_bugs.py`

The scripts were run from `attempt-001/scripts`. `record_evidence.py` and `live_run.py` write into
`attempt-001/logs`. `planted-bugs.txt` is what `planted_bugs.py` printed, and `tests.txt` is what the tests printed
under two lines typed by hand: both were saved by sending the output to a file. `secret-scan.txt` was saved the
same way, and `independent-read.txt` was written by hand.

The two other required files are not in this folder: `participant/context/github/reconciliation/fixture.md` and
`participant/context/github/reconciliation/report.md`. Beside them are the made-up work file, allowlist and rules
they were made from, the report's fetch log and history, and the real sandbox's work file, report, log and history,
which hold numbers and states and no title or text.
