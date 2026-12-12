# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `scrum-attempt-008`
and looks for it there. So the same files are in both folders, with exactly the same contents:

- `PROOF.md`
- `logs/`: the required record `agenda-check.txt`, and `tests.txt`, `planted-bugs.txt`,
  `independent-read.txt`, `secret-scan.txt`
- `scripts/`: `record_evidence.py`, `record_tests.py`, `planted_bugs.py`

The other two required files are in `participant/context/scrum/review/`:

| File | What it is |
|---|---|
| `completed.md` | the made-up list of ten work items, finished and not, written by a person |
| `evidence/` | six short made-up files, each meant as evidence for one work item |
| `agenda.md` | written by the tool: the summary, the time box, the agenda, and what was left off and why |

The tool, its page and its tests are in `participant/skills/scrum-review-agenda/`.

## How each log was made

All from the `participant` folder.

| Log | Made by | What ran |
|---|---|---|
| `agenda-check.txt` | `record_evidence.py` | the check on the real files, beside the script's own reading of them; the build twice on a fresh copy; then seven changed copies beside the answer agreed by hand. Copies are in temporary folders, shown as `[the copy]` |
| `tests.txt` | `record_tests.py` | the tool's 105 tests under each Python found; the time each run took is replaced by "(time not kept)" |
| `planted-bugs.txt` | `planted_bugs.py` | 146 deliberate faults, one at a time, each in a copy of the tool in a temporary folder; the real tool is not changed |
| `independent-read.txt` | written by hand | an account of three AI readers' reports and what was done about each |
| `secret-scan.txt` | sending the scan's output to a file | the repository's own scan, on every file of this work, with the list of files |

Nothing is contacted by any of them. No time of day is recorded.

## To make the logs again

```
python3 -B evidence/scrum-review-agenda/attempt-001/scripts/record_evidence.py --dry
python3 -B evidence/scrum-review-agenda/attempt-001/scripts/record_tests.py --dry
python3 -B evidence/scrum-review-agenda/attempt-001/scripts/planted_bugs.py --dry
```

With `--dry` the log is printed and no file is written, so it can be compared with the saved one. Without
`--dry` the saved log is written over. `planted_bugs.py` takes about a minute.

`record_tests.py` runs the tests under `python3` and under the project's own Python in `.venv`.

The check log names the sha256 of the written file: a fingerprint of a file's bytes, which changes if one
byte changes.

## To use the tool

From `participant/skills/scrum-review-agenda/`:

```
python3 -B agenda.py build --folder ../../context/scrum/review
python3 -B agenda.py check --folder ../../context/scrum/review
```

`build` writes only `agenda.md`, and says `unchanged`, because it already holds what the list and the
evidence give. `check` writes nothing.
