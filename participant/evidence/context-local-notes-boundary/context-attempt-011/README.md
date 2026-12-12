# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `context-attempt-011` and
looks for it there. So the same files are in both folders, with exactly the same contents:

- `PROOF.md`
- `logs/`: the two required records `sync-run.txt` and `missing-record.txt`, and `tests.txt`, `planted-bugs.txt`,
  `secret-scan.txt`, `independent-read.txt`
- `scripts/`: `record_evidence.py`, `planted_bugs.py`

The scripts were run from `attempt-001/scripts`. `record_evidence.py` writes `logs/sync-run.txt` and
`logs/missing-record.txt`. `planted-bugs.txt` is what `planted_bugs.py` printed, and `tests.txt` is what the tests
printed under two lines typed by hand, with the time the run took replaced by "(time not kept)": both were saved by
sending the output to a file. `secret-scan.txt` was saved the same way, and `independent-read.txt` was written by
hand.

The other required file is `participant/context/notes/layout.md`. Beside it, under
`participant/context/notes/example/`:

| File | What it is |
|---|---|
| `source-1.json`, `source-2.json`, `source-3.json` | three snapshots of a made-up source, a week apart |
| `person-notes/ITEM-101.md`, `ITEM-102.md`, `ITEM-103.md` | the notes a person "writes" after the first sync |

All six were written by the assistant. No workspace is kept in the repository: every sync in the logs ran on a copy
in a temporary folder, which was removed afterwards.

The tool, its page and its tests are in `participant/skills/context-local-notes-boundary/`.
