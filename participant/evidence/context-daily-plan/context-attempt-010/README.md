# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `context-attempt-010` and
looks for it there. So the same files are in both folders, with exactly the same contents:

- `PROOF.md`
- `logs/`: the required record `plan-run.txt`, and `tests.txt`, `planted-bugs.txt`, `secret-scan.txt`,
  `independent-read.txt`
- `scripts/`: `record_evidence.py`, `planted_bugs.py`

The scripts were run from `attempt-001/scripts`. `record_evidence.py` writes `logs/plan-run.txt`.
`planted-bugs.txt` is what `planted_bugs.py` printed, and `tests.txt` is what the tests printed under two lines
typed by hand, with the time the run took replaced by "(time not kept)": both were saved by sending the output to a
file. `secret-scan.txt` was saved the same way, and `independent-read.txt` was written by hand.

The other required files are in `participant/context/plan/`: `inputs.md` and `daily-plan.md`. Beside them:

| File | What it is |
|---|---|
| `daily-plan.plan.json` | the small record the tool writes beside a plan: what it scheduled and left out. `replan` reads it |
| `inputs-less-capacity.md` | the same day and work with one more commitment, a customer call |
| `daily-plan-less-capacity.md`, `daily-plan-less-capacity.plan.json` | the first plan cut down to that day, and its record |

The two plans and their records are written by the tool. The two inputs files were written by the assistant.

The tool, its page and its tests are in `participant/skills/context-daily-plan/`.
