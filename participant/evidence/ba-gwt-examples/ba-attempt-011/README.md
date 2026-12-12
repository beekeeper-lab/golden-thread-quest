# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `ba-attempt-011` and
looks for it there. So the same files are in both folders, with exactly the same contents:

- `PROOF.md`
- `logs/`: the required record `example-check.txt`, and `tests.txt`, `planted-bugs.txt`, `secret-scan.txt`,
  `independent-read.txt`
- `scripts/`: `record_evidence.py`, `planted_bugs.py`

The scripts were run from the `participant` folder. `record_evidence.py` writes `logs/example-check.txt`.
`planted-bugs.txt` is what `planted_bugs.py` printed, and `tests.txt` is what the tests printed under two lines
typed by hand, with the time the run took replaced by "(time not kept)": both were saved by sending the output to
a file. `secret-scan.txt` was saved the same way, and `independent-read.txt` was written by hand.

The other two required files are under `participant/context/examples/`:

| File | What it is |
|---|---|
| `story-with-examples.md` | a made-up story: 4 numbered rules of a library, then 7 Given/When/Then examples |
| `example-rules.md` | when an example is worth adding, when it is removed, and the list of 48 vague words |

The first wording of both was written by the assistant; the choices in them are the participant's. Where each
log's runs took place:

- `example-check.txt`: on copies of the tool, the story and the rules file in a temporary folder, removed
  afterwards. Eleven more copies of the story are made there by the script and changed on purpose before a run:
  nine broken in one way each, one with four removed examples put back, one of those without a `Shows:` line.
- `tests.txt`: in the skill's own folder, on the real tool. Some tests read the real story and rules file. Each
  test writes only in a temporary folder of its own.
- `planted-bugs.txt`: on copies of the skill and of `context/examples` in temporary folders. The copy of the
  tool is written over with one bug at a time.

To make the logs again, from the `participant` folder:

```
python3 -B evidence/ba-gwt-examples/attempt-001/scripts/record_evidence.py --dry
python3 -B evidence/ba-gwt-examples/attempt-001/scripts/planted_bugs.py
```

The first prints the log and writes nothing; without `--dry` it writes `logs/example-check.txt`. Printed, the
log ends with one more empty line than the file. The second takes a few minutes.

The tool, its page and its tests are in `participant/skills/ba-gwt-examples/`.
