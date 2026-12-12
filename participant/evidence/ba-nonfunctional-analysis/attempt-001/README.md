# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `ba-attempt-013` and
looks for it there. So the same files are in both folders, with exactly the same contents:

- `PROOF.md`
- `logs/`: the required record `nfr-check.txt`, and `tests.txt`, `planted-bugs.txt`, `independent-read.txt`,
  `secret-scan.txt`
- `scripts/`: `record_evidence.py`, `planted_bugs.py`

The other three required files are in `participant/context/nfr/`:

| File | What it is |
|---|---|
| `story.md` | the made-up story, with its 8 numbered criteria |
| `checklist.md` | the seven areas, the three kinds of entry, and the list of vague words |
| `analysis.md` | the analysis: 31 entries, and three closing tables made from them |

The check tool, its page and its tests are in `participant/skills/ba-nonfunctional-analysis/`.

## How each log was made

All from the `participant` folder.

| Log | Made by | What ran |
|---|---|---|
| `nfr-check.txt` | `record_evidence.py` | the check on the three real files, which it only reads; then nine changed copies of the analysis in a temporary folder, removed afterwards |
| `tests.txt` | sending the tests' output to a file | under two lines typed by hand, with the time the run took replaced by "(time not kept)" |
| `planted-bugs.txt` | sending the output of `planted_bugs.py` to a file | on copies in temporary folders; the copy of the tool is written over with one bug at a time |
| `independent-read.txt` | written by hand | a summary of two AI readers' reports |
| `secret-scan.txt` | sending the scan's output to a file | the repository's own scan, on every file of this work |

Nothing is contacted by any of them. No time of day is recorded.

## To make the logs again

```
python3 -B evidence/ba-nonfunctional-analysis/attempt-001/scripts/record_evidence.py --dry
python3 -B evidence/ba-nonfunctional-analysis/attempt-001/scripts/planted_bugs.py
```

With `--dry` the log is printed and no file is written. `planted_bugs.py` only prints; it takes about a
minute. Both logs name the sha256 of the files they ran on: a fingerprint of a file's bytes, which changes if
one byte changes.

The logs say `ba-attempt-013`. That is the application's number for this attempt, not a second attempt.
