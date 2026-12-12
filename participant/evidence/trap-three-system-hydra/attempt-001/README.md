# Evidence for "The Three-System Hydra"

Start with `PROOF.md`. It cites the seven criteria by number, each with lines copied from the files below.

## In this folder

- `PROOF.md`: the account, in eight parts.
- `scripts/hydra_run.py`: the workflow. The approved tool, then an owner check and a "which is right?" step beside it.
- `logs/hydra-run.txt`: the record. Checksums before and after, every comparison, the three ways of asking, and the
  same report on a second run.
- `logs/hydra-run-before-rewording.txt`: the earlier record, kept to show a mistake that was corrected.
- `logs/secret-scan.txt`: the repository's secret scanner run over every file of this quest, and the file list.

## Elsewhere under `participant/`

- `context/traps/hydra/fixture.md`: the three made-up systems' records, the links and the who-is-who table.
- `context/traps/hydra/report.md`: the report. Its part 4 is the approved tool's own report, unedited.
- `context/traps/hydra/notes.md`: the notes.
- `skills/context-cross-system-conflicts/conflicts.py`: the approved tool, loaded as it is and not changed.

## To repeat it

From `participant/evidence/trap-three-system-hydra/attempt-001`, with Python 3:

    python3 -B scripts/hydra_run.py --dry

Without `--dry` it writes `report.md` and `logs/hydra-run.txt`. No clock is read and nothing is contacted, so the
output is the same every time.
