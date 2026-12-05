# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `ba-attempt-010` and
looks for it there. So the same files are in both folders, with exactly the same contents:

- `PROOF.md`
- `logs/`: the required record `trace-run.txt`, and `tests.txt`, `planted-bugs.txt`, `secret-scan.txt`,
  `independent-read.txt`
- `scripts/`: `record_evidence.py`, `planted_bugs.py`

The scripts were run from the `participant` folder. `record_evidence.py` writes `logs/trace-run.txt`.
`planted-bugs.txt` is what `planted_bugs.py` printed, and `tests.txt` is what the tests printed under two lines
typed by hand, with the time the run took replaced by "(time not kept)": both were saved by sending the output to
a file. `secret-scan.txt` was saved the same way, and `independent-read.txt` was written by hand.

The other two required files are under `participant/context/impact/`:

| File | What it is |
|---|---|
| `sample-repo/` | a made-up repository of 21 files: 19 in five areas, one proposed change, a README |
| `impact-report.md` | the report the tool wrote from `sample-repo`. Nothing in it was typed by hand |

`sample-repo` was written by the assistant. The report was written by the tool into a temporary folder and
copied to its place; check 36 of `trace-run.txt` compares it, byte for byte, with what the tool writes. Where each
log's runs took place:

- `trace-run.txt`: on copies of the tool and of `sample-repo` in a temporary folder, removed afterwards. The copy
  of the tool is read-only. The main copy of the repository can be written to, so that "nothing was changed" is a
  finding and not a consequence; one further copy is locked. Two more copies are changed on purpose by the
  script before a run: one loses its old words, one gets a hidden file and loses its pages.
- `tests.txt`: in the skill's own folder, on the real tool. Some tests read the real `sample-repo` and
  `impact-report.md`. Each test writes only in a temporary folder of its own.
- `planted-bugs.txt`: on copies of the skill and of `context/impact` in temporary folders. Those copies are not
  read-only: the copy of the tool is written over with one bug at a time.

To make the logs again, from the `participant` folder:

```
python3 -B evidence/ba-change-impact/attempt-001/scripts/record_evidence.py --dry
python3 -B evidence/ba-change-impact/attempt-001/scripts/planted_bugs.py
```

The first prints the log and writes nothing; without `--dry` it writes `logs/trace-run.txt`. The second takes a
few minutes.

The tool, its page and its tests are in `participant/skills/ba-change-impact/`.
