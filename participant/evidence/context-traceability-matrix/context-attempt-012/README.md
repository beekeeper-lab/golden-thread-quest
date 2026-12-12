# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `context-attempt-012` and
looks for it there. So the same files are in both folders, with exactly the same contents:

- `PROOF.md`
- `logs/`: the required record `trace-run.txt`, and `tests.txt`, `planted-bugs.txt`, `secret-scan.txt`,
  `independent-read.txt`
- `scripts/`: `record_evidence.py`, `planted_bugs.py`

The scripts were run from the `participant` folder. `record_evidence.py` writes `logs/trace-run.txt`.
`planted-bugs.txt` is what `planted_bugs.py` printed, and `tests.txt` is what the tests printed under two lines
typed by hand, with the time the run took replaced by "(time not kept)": both were saved by sending the output to
a file. `secret-scan.txt` was saved the same way, and `independent-read.txt` was written by hand.

The other two required files are under `participant/context/trace/`:

| File | What it is |
|---|---|
| `data.md` | 24 made-up records of a made-up online shop, linked by identifier, with gaps planted in them |
| `matrix.md` | the matrix the tool built from `data.md`. Nothing in it was typed by hand |

`data.md` was written by the assistant. Where each log's runs took place:

- `trace-run.txt`: on read-only copies of the tool and the data in a temporary folder, removed afterwards.
- `tests.txt`: in the skill's own folder, on the real tool. Some tests read the real `data.md` and `matrix.md`.
  Each test writes only in a temporary folder of its own.
- `planted-bugs.txt`: on copies of the skill and of `context/trace` in temporary folders. Those copies are not
  read-only: the copy of the tool is written over with one bug at a time.

The tool, its page and its tests are in `participant/skills/context-traceability-matrix/`.
