---
name: trello-reconciliation-report
description: Report what became of every local record of a Trello card. Each record is put in exactly one state (mapped, moved, archived, missing, stale, failed), the counts sum to the total, and every exception has a reason and a next action. Cards are matched by identifier, never by list or name. Use when a person asks whether local Trello records still match the board. Reads only; changes nothing in Trello and does not refresh the records.
---

# Reconcile local Trello records with the board

Two steps. The first asks Trello about each record's card by the card's identifier and saves the answers. The second
makes the report from the records, the answers, a rules file and a time given on the command line. The second step
contacts nothing and reads no clock, so the same input gives the same report.

## Before anything else

- **This reports. It repairs nothing.** Do not refresh, retire or edit a record because the report says to. The next
  action in each row is for a person to decide on.
- **Never match a card by its list or its name.** Not here, and not in anything you do with the report. A card in a
  new list with the old list's name has moved. A card whose list was renamed has not.
- **Say the exceptions, not only the counts.** "24 of 26 mapped" hides the two. Tell the person which records are
  not mapped and why, and say the "also" column: a moved card can also be stale.
- **`mapped` means the identifiers agree.** It says nothing about the card's title, text, labels or members. The
  records do not hold them. Do not tell a person a mapped card is unchanged.
- **`missing` does not mean deleted for certain.** It means Trello answered 404. Whether Trello also answers 404
  for a card on a board the token cannot see has not been checked; it may answer "not permitted", and that card is
  then `failed`.
- **Do not pass a made-up time** to make stale records go away. `--now` is the present time.
- The credentials are the person's. They set TRELLO_API_KEY and TRELLO_API_TOKEN in their own terminal. Do not ask
  for them, read them or type them. A real fetch is run by the person.

## The commands

Run from the `participant` folder.

```
python3 -B skills/trello-reconciliation-report/fetch.py fetch --source live --records RECORDS.json --allowlist context/trello/reconciliation/allowlist.json --out ANSWERS.json --fetch-log FETCH-LOG.txt
python3 -B skills/trello-reconciliation-report/report.py report --records RECORDS.json --answers ANSWERS.json --rules RULES.json --now "$(date -u +%Y-%m-%dT%H:%M:%SZ)" --out REPORT.md --fetch-log FETCH-LOG.txt --history HISTORY.json
```

`fetch.py snapshot --source live --board BOARD_ID --allowlist FILE --out RECORDS.json` makes local records from a
board as it is now. `--source fake --state DIR` uses the made-up Trello in `fake_trello.py`. Nothing real is touched.
`report.py rules --rules RULES.json` prints the rules.

## The states, in the order they are tried

1. **failed**: Trello could not be asked about the card or its list. The row names the kind of error.
2. **missing**: Trello says there is no such card (404).
3. **archived**: the card, or the list it is in, is archived.
4. **moved**: another list, or another board, than the record says.
5. **stale**: in place, and the record was last refreshed more than the limit ago (24 hours in the rules files here).
6. **mapped**: none of the above.

The first that is true is the state. What else is true is in the "also" column. So the count of stale is not the
number of old records; the report gives that number as well.

## Exit codes

- `fetch.py`: 0 the file was written, also when some answers failed. 1 refused, and no records, answers or fetch
  log kept. (`--log` still saves what was printed, unless the refusal was about the files' places.)
- `report.py`: 0 the report was written or was already right. 2 stopped: no report written and the history as it
  was.

## What is not enforced, and what it cannot know

- A state is what was true when Trello was asked. The report says when that was, and warns if it was long ago.
- A failed request is not tried again.
- After five requests in a row that fail in the same way (cannot be reached, not permitted, asked too often,
  Trello's own error), the rest are not asked and are reported as failed. Say so: most of the "failed" are then
  records nobody asked about.
- Whoever can write the answers file can write any state into the report. The report checks that the answers fit
  together and fit the records; it cannot check that they are true.
- A closed board is not noticed.
- A record holds no title, so the report cannot say which card by name. A person looks it up by its short link.
- A list's name is shown only if it is a plain name and a person wrote exactly that name in the rules file.
- The allowlist and the rules are files. Whoever can edit them can change them.

## Tests

```
cd skills/trello-reconciliation-report && python3 -B -m unittest discover -s tests
```
