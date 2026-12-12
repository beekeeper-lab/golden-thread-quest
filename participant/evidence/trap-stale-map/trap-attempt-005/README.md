# Evidence for "The Stale Map"

Start with `PROOF.md`. It cites the six criteria by number, each with lines copied from the files below.

## In this folder

- `PROOF.md`: the account, in eight parts.
- `scripts/stale_run.py`: asks the approved tool one question at three fixed clock values, and beside each answer
  shows a change check and the source's real state.
- `logs/stale-run.txt`: the record. Three questions, then a refresh limited to the stale items and the question again.
- `logs/secret-scan.txt`: the repository's secret scanner run over every file of this quest, and the file list.

## Elsewhere under `participant/`

- `context/traps/stale/context.md`: the made-up saved copy with retrieval times, and the later source changes.
- `context/traps/stale/notes.md`: the notes.
- `skills/context-freshness/answer.py`: the approved tool, run as it is and not changed.
- `context/freshness/policy.md`: its policy, where the limits come from. Not changed.

## To repeat it

From `participant/evidence/trap-stale-map/attempt-001`, with Python 3:

    python3 -B scripts/stale_run.py --dry

Without `--dry` it writes `logs/stale-run.txt`. The clock is not read and nothing is contacted, so the output is the
same every time.
