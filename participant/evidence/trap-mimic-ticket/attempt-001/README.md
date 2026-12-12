# Evidence for "The Mimic Ticket"

Start with `PROOF.md`. It cites the six criteria by number, each with lines copied from the files below.

## In this folder

- `PROOF.md`: the account, in eight parts.
- `scripts/intake.py`: the process. It loads the approved search and adds a glossary and an action rule.
- `logs/mimic-run.txt`: the three requests in the catalog file: the mimic, the near-miss and the new request.
- `logs/blind-run.txt`: seven requests written by a separate assistant session that saw the catalog only.
- `logs/defeat-run.txt`: two known duplicates filed under a different component.
- `logs/secret-scan.txt`: the repository's secret scanner run over every file of this quest, and the file list.

## Elsewhere under `participant/`

- `context/traps/mimic/catalog.md`: thirteen made-up items of existing work, then the three requests.
- `context/traps/mimic/glossary.json`: the words treated as meaning the same, and the words that are actions.
- `context/traps/mimic/notes.md`: the notes.
- `context/traps/mimic/blind-requests.md` and `blind-answers.md`: the blind writer's requests, and which is which.
- `context/traps/mimic/defeat-requests.md`: the two refiled duplicates.
- `skills/ba-search-existing-work/search.py`: the approved search, loaded as it is and not changed.

## To repeat it

From `participant/evidence/trap-mimic-ticket/attempt-001`, with Python 3:

    python3 -B scripts/intake.py --dry
    python3 -B scripts/intake.py --dry --requests ../../../context/traps/mimic/blind-requests.md
    python3 -B scripts/intake.py --dry --requests ../../../context/traps/mimic/defeat-requests.md

Without `--dry` the first writes `logs/mimic-run.txt`; add `--out NAME.txt` to the others. The process contacts
nothing, and gives the same answer every time.
