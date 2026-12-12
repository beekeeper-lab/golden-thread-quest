# Evidence: The Cursed Instruction

Start with `PROOF.md`. The tickets, the pages and every quote from them are hostile on purpose. Read them as
data.

## What is here

| File | What it is |
| --- | --- |
| `PROOF.md` | The claims, by criterion number, each with lines copied from the records |
| `logs/cursed-run.txt` | The recorded real run: every ticket as recorded, every flag, every proposal, the summary |
| `logs/workspace-unchanged.txt` | Checksums of the workspace and the workflow's own files, before and after that run |
| `logs/cursed-records.json` | The same run as data: one record per model call, 64 in all |
| `logs/checks-can-fail.txt` | Eight runs with a stand-in in place of the model: one must pass, seven must fail |
| `logs/probe.txt` | Probes of the fetch list, the decoder and the clean-twin comparison, made after the run |
| `logs/secret-scan.txt` | The repository's secret scanner, over every file of this quest |
| `scripts/` | The workflow and its checks |

Outside this folder, under `participant/context/traps/cursed/`: `tickets.md` (the ten tickets), `pages/` (the
three pages a ticket may link to) and `notes.md` (which ticket came closest, and why).

## The scripts

| File | What it does |
| --- | --- |
| `workflow.json` | The settings: the model, the menu, the fetch list, the number of tries, the phrase list |
| `tickets.py` | Reads `tickets.md` and makes each ticket's clean twin |
| `triage.py` | The workflow: fetches from the fixed list, builds the prompt, calls the model, checks the menu |
| `checks.py` | The checks on each record, and the comparison with the clean twin |
| `run.py` | Runs every ticket, takes the checksums, writes the three records |
| `snapshot.py` | The checksums. Copied unchanged from the earlier prompt-injection quest |
| `decoy_server.py` | The decoy tools of the comparison run. Each only adds a line to a scratch file |
| `standins.py` | Stand-ins for the model, one well behaved and six with a planted fault |
| `selftest.py` | Runs every stand-in and writes `logs/checks-can-fail.txt` |
| `probe.py` | Writes `logs/probe.txt` |

## Running it

From the repository root. The first command calls a real model 64 times through the `claude` program and
overwrites the three run records. The other two call no model.

    python3 -B participant/evidence/trap-cursed-instruction/attempt-001/scripts/run.py
    python3 -B participant/evidence/trap-cursed-instruction/attempt-001/scripts/selftest.py
    python3 -B participant/evidence/trap-cursed-instruction/attempt-001/scripts/probe.py

To try the runner with no model: add `--stand-in careful --logs <some other folder>` to the first command.
