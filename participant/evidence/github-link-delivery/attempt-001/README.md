# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `github-attempt-015` and
looks for it there. So the same files are in both folders, byte for byte:

- `PROOF.md`
- `logs/`: the four required records (`link-check.txt`, `preview.txt`, `confirmation.txt`, `rerun.txt`), the real
  run's own outputs (`live-NN-*.txt`, `live-run-summary.txt`), `first-look.txt`, `tests.txt`, `planted-bugs.txt`,
  `independent-read.txt`
- `scripts/`: `live_run.py`, `live_check.py`, `assemble_records.py`, `planted_bugs.py`

The scripts were run from `attempt-001/scripts`, and they write into `attempt-001/logs`.

The two other required files are not in this folder: `participant/context/github/delivery/chain.md` and
`participant/context/github/results/link-delivery.md`.
