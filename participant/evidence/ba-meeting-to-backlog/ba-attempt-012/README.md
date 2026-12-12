# attempt-001

The quest names its required files under `attempt-001`. The application keeps the work as `ba-attempt-012` and
looks for it there. So the same files are in both folders, with exactly the same contents:

- `PROOF.md`
- `logs/`: the four required records `preview.txt`, `approved-run.txt`, `second-run.txt` and
  `untrusted-input.txt`, and `approval-as-typed.txt`, `plan-as-approved.json`, `tests.txt`,
  `planted-bugs.txt`, `independent-read.txt`, `secret-scan.txt`
- `scripts/`: `record_runs.py`, `planted_bugs.py`

The fifth required file, the workflow on one page, is `participant/context/meeting-to-backlog/workflow.md`.
Beside it are the simulated backlog and its plans:

| File | What it is |
|---|---|
| `backlog-start.md` | the made-up backlog before the workflow ran: 6 items |
| `backlog.md` | the same backlog after the approval: 9 items |
| `approved-4f4662065691.json` | the plan that was approved, kept by the tool |
| `plan.json` | the plan of the second run: 0 changes |

The tools, their page and their tests are in `participant/skills/ba-meeting-to-backlog/`.

## How each log was made

All from the `participant` folder, in this order.

| Log | Made by | What ran |
|---|---|---|
| `preview.txt` | `record_runs.py preview` | the plan and the preview, on the real files. No approval. |
| `approval-as-typed.txt` | the participant, in their own terminal | the `approve` command with the preview's fingerprint, its output sent to this file as well as to the screen |
| `approved-run.txt` | `record_runs.py approved` | nothing that writes: it reads the file above and compares the backlog, line by line, with the starting backlog and with the preview |
| `plan-as-approved.json` | `record_runs.py approved` | a copy, byte for byte, of the plan the tool kept |
| `second-run.txt` | `record_runs.py second` | the plan and the preview again, after the approval |
| `untrusted-input.txt` | `record_runs.py untrusted` | the listing of orders on the real files; two more trials on copies in a temporary folder, removed afterwards |
| `tests.txt` | sending the tests' output to a file | under two lines typed by hand, with the time the run took replaced by "(time not kept)" |
| `planted-bugs.txt` | sending the output of `planted_bugs.py` to a file | on copies in temporary folders; the copy of a tool is written over with one bug at a time |
| `independent-read.txt` | written by hand | a summary of four AI readers' reports |
| `secret-scan.txt` | sending the scan's output to a file | the repository's own scan, on every file of this work |

`record_runs.py` has no line that runs `approve`. The only approval in this evidence is the one the participant
typed.

## To make the logs again

```
python3 -B evidence/ba-meeting-to-backlog/attempt-001/scripts/record_runs.py approved --dry
python3 -B evidence/ba-meeting-to-backlog/attempt-001/scripts/record_runs.py second --dry
python3 -B evidence/ba-meeting-to-backlog/attempt-001/scripts/record_runs.py untrusted --dry
python3 -B evidence/ba-meeting-to-backlog/attempt-001/scripts/planted_bugs.py
```

With `--dry` a log is printed and no log file is written. Printed, it ends with one more empty line than the
file. Three things to know:

- `second --dry` still runs the plan, and a plan run writes `plan.json`: the same bytes as are there.
- `preview` cannot be made again. It answers "NOT RUN", because the backlog is no longer the starting one. To
  see it run, copy the `participant` folder elsewhere, remove `backlog.md`, `plan.json` and the kept plan from
  the copy, and follow `workflow.md` there.
- `planted_bugs.py` takes about 17 minutes.

The logs say `ba-attempt-012`. That is the application's number for this attempt, not a second attempt.
