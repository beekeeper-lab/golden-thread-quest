# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `scrum-attempt-006`
and looks for it there. So the same files are in both folders, with exactly the same contents:

- `PROOF.md`
- `logs/`: the required record `notes-check.txt`, and `tests.txt`, `planted-bugs.txt`,
  `independent-read.txt`, `secret-scan.txt`
- `scripts/`: `record_evidence.py`, `record_tests.py`, `planted_bugs.py`

The other two required files are in `participant/context/scrum/release/`:

| File | What it is |
|---|---|
| `release-data.md` | the made-up release: the product, the build, ten work items and two known issues |
| `release-notes.md` | the notes the tool wrote: 3 entries with their evidence links, 2 known issues, 5 flagged |
| `evidence/` | the release record and seven test result files that the links lead to |

The tool, its page and its tests are in `participant/skills/scrum-release-notes/`.

## How each log was made

All from the `participant` folder.

| Log | Made by | What ran |
|---|---|---|
| `notes-check.txt` | `record_evidence.py` | the tool's check on the real files, which it only reads; the script's own reading of them, one line for each criterion; then 19 broken copies in a temporary folder, removed afterwards |
| `tests.txt` | `record_tests.py` | the tool's 98 tests under each Python found; the time each run took is replaced by "(time not kept)" |
| `planted-bugs.txt` | `planted_bugs.py` | 79 deliberate faults, one at a time, each in a copy of the tool in a temporary folder; the real tool is not changed |
| `independent-read.txt` | written by hand | a summary of three AI readers' reports |
| `secret-scan.txt` | sending the scan's output to a file | the repository's own scan, on every file of this work, with the list of files |

Nothing is contacted by any of them. No time of day is recorded.

## To make the logs again

```
python3 -B evidence/scrum-release-notes/attempt-001/scripts/record_evidence.py --dry
python3 -B evidence/scrum-release-notes/attempt-001/scripts/record_tests.py --dry
python3 -B evidence/scrum-release-notes/attempt-001/scripts/planted_bugs.py --dry
```

With `--dry` the log is printed and no file is written, so it can be compared with the saved one. Without
`--dry` the saved log is written over. `planted_bugs.py` takes about a minute and a half.

`record_tests.py` runs the tests under `python3` and under the project's own Python in `.venv`. Where there
is no `.venv`, it says so in the log and its last line says that not every Python ran.

The check log names the sha256 of the notes: a fingerprint of a file's bytes, which changes if one byte
changes.

## To use the tool

From `participant/context/scrum/release/`:

```
python3 -B ../../../skills/scrum-release-notes/notes.py generate --data release-data.md --out release-notes.md
python3 -B ../../../skills/scrum-release-notes/notes.py check --data release-data.md --notes release-notes.md
```

`generate` writes only `release-notes.md`, with the same text as is there now. `check` writes nothing.
