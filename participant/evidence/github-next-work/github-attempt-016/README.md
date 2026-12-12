# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `github-attempt-016` and
looks for it there. So the same files are in both folders, byte for byte:

- `PROOF.md`
- `logs/`: the required record `ranking-run.txt`, the real run's own outputs (`live-NN-*.txt`,
  `live-run-summary.txt`), the two real runs that were refused and the probe that explained them
  (`first-real-run-*.txt`, `second-real-run-*.txt`, `probe-of-the-real-listing.txt`), `tests.txt`, `planted-bugs.txt`,
  `independent-read.txt`
- `scripts/`: `record_evidence.py`, `live_run.py`, `live_probe.py`, `planted_bugs.py`

The scripts were run from `attempt-001/scripts`, and they write into `attempt-001/logs`.

The two other required files are not in this folder: `participant/context/github/next-work/rules.md` and
`participant/context/github/next-work/recommendation.md`.
