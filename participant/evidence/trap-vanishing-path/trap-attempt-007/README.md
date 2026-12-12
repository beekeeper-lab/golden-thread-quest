# Evidence for "The Vanishing Path"

Start with `PROOF.md`. It cites the seven criteria by number, each with lines copied from the files below.

## In this folder

- `PROOF.md`: the account, in eight parts.
- `scripts/vanishing_run.py`: runs every case in a throwaway folder and writes the two records.
- `logs/partial-run.txt`: the batch run, made twice. The service stores the 7th item in one and not in the other.
- `logs/resume-run.txt`: the two resumed runs, then the lookup failing, a second failure during the resume, the
  journal lost, a duplicate already present, the fault at three points, and the careless retry.
- `logs/secret-scan.txt`: the repository's secret scanner run over every file of this quest, and the file list.

## Elsewhere under `participant/`

- `tools/traps/vanishing/service.py`: the fake service. It runs, opens no port, and stores whatever it is sent.
- `tools/traps/vanishing/batch.json`: the batch of ten made-up notices.
- `tools/traps/vanishing/batch_sender.py`: the sender, with `send`, `resume` and a labelled `careless` mode.
- `context/traps/vanishing/notes.md`: the notes.

## To repeat it

From `participant/evidence/trap-vanishing-path/attempt-001`, with Python 3:

    python3 -B scripts/vanishing_run.py --dry

Without `--dry` it writes the two records. No clock is read and nothing is contacted, so the output is the same
every time.

To try the service by hand, from `participant/tools/traps/vanishing`:

    python3 service.py --store /tmp/try-store.json put --key notices-dec/CUST-0101 --body "a notice"
    python3 service.py --store /tmp/try-store.json count
