# Proof · trello-reconciliation-report

Attempt: `trello-attempt-015`

## How this was made

The participant made four decisions: that the fixture, the report and the run record come from a made-up Trello,
with one read-only run on their own sandbox board during which they move one card by hand; that the first state
that is true wins, in the order failed, missing, archived, moved, stale, mapped, with anything else that is true
written beside the record as "also", a limit of 24 hours, and the time given on the command line; that each record's
card is asked for by its identifier, one request for each, in a step of its own, with the report made in a second
step that contacts nothing; and that nothing of a card but its identifiers is kept, with both stretch goals done.
The participant ran the command that reached the real Trello in their own terminal, counted the cards in their
browser, moved a card by hand, and said which one. An AI assistant (Claude) wrote the two steps, the made-up Trello,
the fixture, the tests, the scripts and this file. Two further AI assistants read the work before the real Trello
was asked anything. No person other than the participant has read it.

Things decided by the assistant and not by the participant: the kinds of error and their wording; that a card that
answered and whose list did not is failed; that five requests in a row failing the same way stop the fetch; that a
list's name is kept only if it is a plain name as it stands; and that a record archived already when it was
recorded is counted as archived, with nothing to do.

**The expected states in the fixture were typed by the assistant, not worked out by a person.** They are literals in
`fake_trello.py`; the tool does not read them. One of the two readers worked all 26 out again without the tool and
got the same.

## The short version

- **Every record lands in exactly one of six states,** and the six counts are added up and compared with the number
  of records. If they differ, no report is written.
- **A card is found by its identifier and by nothing else.** One request for each record: `GET /cards/{id}`. No
  board is listed and searched. A list is compared by its identifier, never by its name.
- **On the made-up board of 26 records:** 7 mapped, 5 moved, 4 archived, 2 missing, 2 stale, 6 failed. 26.
- **The report was made three times from the same input,** the third time from nothing, with one checksum.
- **On my real board, read-only:** 9 records. Before I moved anything: 7 mapped, 2 archived. I moved one card to
  another list. After: 6 mapped, 1 moved, 2 archived, and the moved record is the card I named.
- **Nothing is written to Trello.** The fetch step has one way to send a request, and it sends a GET.

## How a moved card is recognised

This is what the quest asks this file to explain.

**By asking for the card itself (criterion 4).** A local record holds the card's identifier, and the board and the
list it was in. The fetch step asks Trello for that card by that identifier. It does not list the record's board
and look for the card there, and it does not look in the record's list. Trello's answer says which board and which
list the card is in **now**. The report step compares those two identifiers with the two in the record. If the
board differs, the card has moved to another board. If the list differs, it has moved to another list. Either way
it is the same card, and the row says so, with both identifiers on each side of an arrow.

**Never by name.** The records hold no name at all, so there is nothing to match one on. Two records of the fixture
are there for this (criterion 4):

- Record 25's card was moved to a **new list that has the old list's name**. Both lists are called Doing. A report
  that went by the list's name would call the card unchanged. This one reports it moved, because the identifiers
  differ.
- Record 26's card was not touched, and **its list was renamed**, from Done to Shipped. A report that went by name
  would lose it. This one reports it mapped, because the identifiers agree.

The run record, part 9, works out what going by name would have said: three of the 26 records wrong.

**A card moved to a board that is not on my allowlist** is still found, because the card answers for itself. The
report gives that board's identifier, says it is not on the allowlist, and asks nothing more about it (record 10).

**What can hide a move.** The first true state wins (criterion 1), and three states come before moved. A card that
was moved and then archived is counted as archived, "also moved" (record 13). A card Trello gives no usable answer
about is failed, and whether it moved is not known. And a moved card whose record is also old is counted as moved,
"also stale" (record 8), so the count of stale is lower than the number of old records. The report gives that
number too.

## The acceptance criteria

| # | Criterion | Where it is shown |
| --- | --- | --- |
| 1 | Every record is in exactly one state | `participant/context/trello/reconciliation/report.md`: 26 rows, each under one state's heading. `logs/reconciliation-run.txt` part 5: a row for each record and none with two; each under the state typed for it |
| 2 | The counts sum to the total | `report.md`, "Counts": 7 + 5 + 4 + 2 + 2 + 6 = 26. Run record part 5: the script counts the rows under each heading itself and compares them with the report's table and the number of records. Part 8: a record with no answer is counted as failed, not dropped |
| 3 | Each mapped record shows its board, list and card identifiers | `report.md`, "Mapped": 7 rows. Run record part 5: each compared with the made-up Trello's own file |
| 4 | A moved card is matched by identifier and reported as moved | `report.md`, "moved": 5 rows, two of them on another board. Run record part 4 (asked for by identifier, in the records' order, no board listed) and part 5 (records 25 and 26). Real: `logs/live-run-summary.txt`, step 5 |
| 5 | Each exception has a reason and a next action | `report.md`, "Exceptions": 19 rows. Run record part 5: each reason and each next action compared with words typed in the script |
| 6 | A stale record names its age and the limit; a failed one names the error class without private content | `report.md`: records 16 and 17 ("30h 00m 00s; the limit is 24h", "24h 00m 01s; the limit is 24h"), and 18 to 23 (five kinds of error). Run record part 5: the words the made-up Trello sends with a refusal, and the cards' titles, are shown to be in the made-up Trello and in no saved file |
| 7 | The same input gives the same report | Run record parts 6 and 7: made a second time, and a third time with the report deleted first; one checksum, taken by the script |

## Where the important artifacts are

- The fixture: `participant/context/trello/reconciliation/fixture.md`. Made by `fake_trello.py describe`.
- The report: `participant/context/trello/reconciliation/report.md`. Beside it, what it is made from:
  `records-demo.json`, `answers-demo.json`, `fetch-log.txt`, `history.json`, `rules-demo.json`.
- The run record: `logs/reconciliation-run.txt`. Made by `scripts/record_evidence.py`.
- The two steps: `participant/skills/trello-reconciliation-report/fetch.py` and `report.py`. Notes for an agent:
  `SKILL.md`. The made-up Trello: `fake_trello.py`. The tests: `tests/test_reconciliation.py`.
- My real board's report: `participant/context/trello/reconciliation/report-sandbox.md`, with
  `history-sandbox.json`, `fetch-log-sandbox.txt` and `rules-sandbox.json`.
- The real run: `logs/live-01-…` to `logs/live-06-…` and `logs/live-run-summary.txt`. Made by `scripts/live_run.py`.
- `logs/tests.txt`, `logs/planted-bugs.txt`, `logs/independent-read.txt`.
- Copies of this file and of the run record are in `participant/evidence/trello-reconciliation-report/attempt-001/`,
  which is where the quest names them.

## Stretch goals

- **Show the trend over several syncs.** Done. Each report adds its counts, once, to a history file, and shows the
  last runs as a table. `report.md` ends with three lines: 25 mapped and 1 archived before anything was done; then
  21, 1, 2, 1, 0, 1; then the fixture's 7, 5, 4, 2, 2, 6. My real board's report has two: before my move and after.
- **Link each exception to a log entry.** Done. The fetch step writes one numbered line for each request. Each
  exception quotes the line for its card and, where there is one, the line for its list. A line is quoted only if
  it reads exactly as the answer says the request went. The log and the quotes are both the tool's own: the record
  shows that they agree and are about the right card, not that either is true of Trello.

## How to reproduce the behavior

From the `participant` folder. None of these touches the real Trello.

```
cd skills/trello-reconciliation-report && python3 -B -m unittest discover -s tests
python3 -B evidence/trello-reconciliation-report/trello-attempt-015/scripts/record_evidence.py
python3 -B evidence/trello-reconciliation-report/trello-attempt-015/scripts/planted_bugs.py
python3 -B evidence/trello-reconciliation-report/trello-attempt-015/scripts/live_run.py --rehearse
```

The last asks two questions: type 25, then recon007. The record script runs only inside the repository. The real
run is `live_run.py` with no option, by a person with their own key and token set in their terminal.

## What was tested or validated

- **127 tests pass** (`logs/tests.txt`), against the made-up Trello and a stand-in for the network.
- **The run record passes 32 checks.** Each says in brackets what it read: a typed expectation, the report read
  back, the made-up Trello's own file, its list of requests, a watcher for network connections, the disk, or only
  the tool's words.
- **187 of 187 planted bugs were caught by the tests** (`logs/planted-bugs.txt`). That is a list somebody chose, not
  a measure.
- **The real run: six steps, each ended as expected.** Its summary records the checksums of the two steps that ran,
  which are the ones handed in.

## What the real run can and cannot show

- **It shows two states changing for a real reason.** I moved one card from Backlog to Doing by hand. The records
  were not refreshed in between. The second report has one moved record, and it is the card I named.
- **My count and the card I named are the only things in it that did not come from the tool.** I counted 7 cards
  that are not archived, and the records hold 7.
- **Every request being a GET is, for the real run, the tool's own account.** No program outside the tool watched
  the network while it ran.
- **My real board had nothing missing, stale or failed, and no card on another board.** Those are shown on the
  made-up board only. So is every kind of error.
- **It showed what nobody had checked:** Trello accepts a request for a card by its identifier with only four things
  asked for, and answers with the card's board and list as they are now.

## What the two readers found

Full account: `logs/independent-read.txt`. Neither reader saw the corrected version.

- **The report step could write over a file it should not touch,** even one of its own inputs, on a run that was
  refusing. Fixed: it writes only to a new file or to one of its own outputs, and nowhere when it refuses a place.
- **A bad token or a rate limit meant every record was still asked for.** Fixed: five requests in a row that fail
  the same way stop the fetch.
- **A hand-edited log could put anyone's words into the report.** Fixed: a line is quoted only if it reads exactly
  as the answer says.
- **The fixture said the expected states were "worked out by a person". The assistant typed them.** Corrected.
- **Every failed row said "Trello could not be asked", when for five of six it had answered.** Corrected.
- **The second reader planted 87 bugs and the tests missed 32.** Tests went from 86 to 127.
- Neither could get a record into the wrong state from input the tool itself made.

## Remaining limitations

- **"Mapped" says only that three identifiers agree.** The records hold no title, text, labels or members, so a card
  that was rewritten from top to bottom and left in its list is mapped.
- **"Missing" means Trello answered 404.** Whether a real Trello also answers 404 for a card on a board my token
  cannot see was not checked. If it answers "not permitted", that card is failed.
- **A state is what was true when Trello was asked.** The report says when that was, and warns if it was more than
  the limit ago.
- **Whoever can write the answers file can write any state into the report.** The report step checks that the
  answers fit together and fit the records. It cannot check that they are true.
- **Record 24 is counted as archived with nothing to do.** It was archived when it was recorded and still is. It
  could as well be called mapped. The rule as written says archived, and the row says the record already says so.
- **A failed request is not tried again.** After five in a row that fail the same way the rest are not asked, and
  most of the "failed" are then records nobody asked about. The report says which.
- **A closed board is not noticed.** Trello is asked about cards and lists, never about the board.
- **One request for each record,** with a pause between real ones. A large set of records is slow, and more than
  2000 are refused.
- **A list is named only if its name is plain and I wrote it in the rules file.** Any other list is an identifier.
- **The corrected tool has been read by no independent reader.**

## Reflection

*Which state hides problems best?*

Mapped. It is the one nobody reads. My real board came back seven mapped and two archived, and I felt done. Then I
looked at what mapped had actually checked: the card is on the board and in the list my record says. That is all.
One of my seven is the test card I attached a spreadsheet and a link to in the last quest. It is mapped. So would it
be if someone had rewritten its title, taken me off it and changed its due date. Nothing about that card that I
would care about is in the record, so nothing about it can be wrong. The other states at least say something
happened. Moved says where from and where to. Stale gives an age. Failed names its error. Mapped gives a row of
identifiers and no reason, because there is nothing to explain, and that is exactly why a problem can sit in it.
The second answer is archived, in the one case where the record already said archived. My two real ones read
"nothing to do", and I believe it, but I had to decide that the tool should say so, and a reader could take
"nothing to do" for a row somebody forgot to fill in. What surprised me was the order of the states doing the same
thing in a smaller way. A card that was moved and then archived is counted as archived. The move is still there,
in the column called "also", but the count of moved is one lower than the number of cards that moved. I chose that
order, and I would choose it again, but a count is a thing people read without the column beside it.

## Sensitive values

No key, token, password, personal name, email address or home-folder path is in this file or in any file of the
hand-in. The key and the token were set by me in my own terminal and were never given to the assistant. The records
and the answers of my real board are in `local-data/`, which Git ignores. The report of my real board, its history
and its fetch log are handed in: they hold Trello's identifiers and short links for my own sandbox board's cards and
lists, and the four list names I gave (Backlog, Doing, Review, Done), and no title, description or person. The run
searched them for the key and the token and found neither. The fixture's cards, lists, boards and titles are made
up. The allowlist holds the identifier of my own sandbox board, which is not a secret.
