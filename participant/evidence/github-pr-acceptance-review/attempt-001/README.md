# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `github-attempt-017` and
looks for it there. So the same files are in both folders, byte for byte:

- `PROOF.md`
- `logs/`: the required record `review-run.txt`, the real run's own outputs (`live-NN-*.txt`,
  `live-run-summary.txt`), `tests.txt`, `planted-bugs.txt`, `independent-read.txt`
- `scripts/`: `record_evidence.py`, `live_run.py`, `planted_bugs.py`

The scripts were run from `attempt-001/scripts`, and they write into `attempt-001/logs`.

The two other required files are not in this folder: `participant/context/github/pr-review/criteria.md` and
`participant/context/github/pr-review/report.md`. Beside them are the made-up records and findings they were made
from, and the real sandbox's criteria list and report, which hold places and no words.
