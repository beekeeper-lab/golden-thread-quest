# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `scrum-attempt-009`
and looks for it there. So the same files are in both folders, with exactly the same contents:

- `PROOF.md`
- `logs/`: the required record `label-check.txt`, and `tests.txt`, `planted-bugs.txt`,
  `independent-read.txt`, `secret-scan.txt`
- `scripts/`: `record_evidence.py`, `record_tests.py`, `planted_bugs.py`

The other two required files are in `participant/context/scrum/stakeholder/`:

| File | What it is |
|---|---|
| `sources.md` | two made-up team reports, 11 named lines |
| `summary.md` | the stakeholder summary, 9 statements, each with its label, written by a person |

The tool, its page and its tests are in `participant/skills/scrum-stakeholder-summary/`.

## How each log was made

All from the `participant` folder.

| Log | Made by | What ran |
|---|---|---|
| `label-check.txt` | `record_evidence.py` | the check on the real files, beside the script's own reading of them; then eight changed copies beside the answer agreed by hand. Copies are in temporary folders, shown as `[the copy]` |
| `tests.txt` | `record_tests.py` | the tool's tests under each Python found, 124 runs of 104 different tests; the time each run took is replaced by "(time not kept)" |
| `planted-bugs.txt` | `planted_bugs.py` | 290 deliberate faults, one at a time, each in a copy of the tool in a temporary folder; the real tool is not changed |
| `independent-read.txt` | written by hand | an account of three AI readers' reports and what was done about each |
| `secret-scan.txt` | sending the scan's output to a file | the repository's own scan, on every file of this work, with the list of files |

Nothing is contacted by any of them. No time of day is recorded.

## To make the logs again

```
python3 -B evidence/scrum-stakeholder-summary/attempt-001/scripts/record_evidence.py --dry
python3 -B evidence/scrum-stakeholder-summary/attempt-001/scripts/record_tests.py --dry
python3 -B evidence/scrum-stakeholder-summary/attempt-001/scripts/planted_bugs.py --dry
```

With `--dry` the log is printed and no file is written, so it can be compared with the saved one. Without
`--dry` the saved log is written over. `planted_bugs.py` takes a few minutes.

`record_tests.py` runs the tests under `python3` and under the project's own Python in `.venv`.

The check log compares the sha256 of each data file before and after the check: a fingerprint of a
file's bytes, which changes if one byte changes.

## To use the tool

From `participant/skills/scrum-stakeholder-summary/`:

```
python3 -B labels.py check --folder ../../context/scrum/stakeholder
```

The check reads `sources.md` and `summary.md` in that folder and writes nothing. It ends with exit code 0
when it finds no problem, 2 when it finds a problem, and 1 when it refuses to read the files.
