# Proof · trello-update-card

Attempt: `trello-attempt-016`

## How this was made

The participant made five decisions: that the one real run changes a name, a due date and one label on one test
card, with the description and members built and tested against a made-up Trello only; that a moved field is caught
by comparing each field to be changed with the old value the preview showed, and that a change to a field the
request does not touch does not stop the update; narrow allowed values for each of the five fields, with every other
field refused; a preview and a confirmation tied to it by a fingerprint, good for 15 minutes, with a second run
writing nothing; and the values of the real request. The participant ran the real sequence in their own terminal,
with their own key and token, changed the card's due date by hand when asked, typed the fingerprint, and answered
what the card showed in their browser.

An AI assistant (Claude) wrote the tool, the made-up Trello, the tests, the scripts and this file. It reused parts
of the tool from the move-card quest. Two further AI sessions read the work before the real board was touched. No
person other than the participant has read it. The assistant never had the key or the token and ran nothing against
the real Trello.

## The short version

- **Five fields can be changed and nothing else:** name, description, due date, labels, members. Anything else in a
  request is refused by name, before Trello is asked anything.
- **The preview shows the old and the new value of each field,** with the board, the list and the card, and issues a
  fingerprint. It writes nothing.
- **A field that moved stops the update.** On the real card I changed the due date by hand after a preview. The
  confirmation of that preview was refused, named both dates, and sent nothing.
- **The real write:** one card, three changes, two requests, each answered 200, and the card read back as asked.
- **Run again, it sends nothing.** The same fingerprint confirmed again made one request, a read. The same request
  previewed again said NOTHING TO CHANGE.
- **I typed the fingerprint 4 seconds after the preview appeared.** The summary records that. See the limitations.
- **Other people's text is not in any saved file.** The card's old title is given as a length and a code.

## How I detect that a field moved

This is what the quest asks this file to explain (criterion 3).

**The preview keeps the old value.** For each field the request would change, the preview saves what Trello has at
that moment: the old name, the old description, the old due date, and for each label or member whether it is on the
card. The fingerprint is a checksum of exactly that, with the new values, the card, its list and its board.

**The confirmation compares, three times.**

1. It works the whole request out again against Trello. If any field to be changed no longer has the old value the
   preview saved, it stops. It says what the preview saw and what is there now. Nothing is sent.
2. Just before the first write it reads the card once more, and compares again.
3. Before each later write (each label or member is a request of its own) it reads the card again.

**What stops it, and what does not.** A change to a field the request would change stops it, even if somebody set
it to the very value asked for. So does a card that was moved to another list, archived or deleted. A change to a
field the request does not touch does not: a teammate's edit of the description does not block a new due date. That
was my choice. If any change at all stopped it, people would learn to run it again without looking.

**On the real card.** The first preview showed the due date as `none`. I set it by hand to 5 December. The
confirmation of the first preview answered: "THE DUE DATE HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw
none, and it is now 2026-12-05T22:01:00Z. NOTHING WAS SENT." The second preview then showed 5 December as the OLD
value, so the date I was replacing was on the screen before I typed the fingerprint.

**Where it cannot see.** Trello has no "change only if it still has the old value" write. Between a read and the
write that follows there is a gap as long as one request takes. A change in that gap is replaced, and nothing says
so. The made-up record shows this happening, part 5. And "still has the old value" means only that: a field changed
and changed back is not noticed.

## The acceptance criteria

| # | Criterion | Where it is shown |
| --- | --- | --- |
| 1 | The preview shows the old and new value of each field | `logs/preview.txt`: CHANGE 1 to 3, each with OLD and NEW. The old name is shown on screen and saved as a length and a code. All five kinds: `logs/made-up-run.txt` part 1 |
| 2 | Only supported fields can be changed | `participant/context/trello/update/supported-fields.md`: the rule, and three real refusals (the card's list, the "due complete" tick, a label the board lacks). The tool's write is limited to five shapes of request, checked again at the last point before the network |
| 3 | A field changed in Trello after the preview stops the update | `logs/stale-run.txt`: the real card, the due date changed by hand, the confirmation refused. Every kind of field: the tests, and `made-up-run.txt` part 2 |
| 4 | The preview shows the board, the list and the exact changes, and nothing is written before the human confirms | `logs/preview.txt`: board id, list id, card id, the three changes, "What would be sent". Its requests are all GETs. `logs/records-check.txt`: of 17 steps only the approved run lists a request that is not a GET |
| 5 | The preview records the permission check and the duplicate check, or states where Trello cannot | `logs/preview.txt`: the token's write scope and expiry, the member's role on the board, whether the card already has a value asked for, earlier writes of the same request, and "Where Trello cannot check" |
| 6 | Only a board on an explicit sandbox allowlist | `logs/confirmation.txt`, refusal 4: the same confirmation with an allowlist that lists no board, refused. The board written to is in the allowlist file: `records-check.txt` |
| 7 | The confirmation is tied to a fingerprint, refused when missing or when the change differs, and expires | `logs/confirmation.txt`: the fingerprint typed, the command that followed, the approved run naming that fingerprint; refusals 1 to 3 (missing, differs, older than 15 minutes) |
| 8 | A result record | `participant/context/trello/results/update-card.md`: board, list and card ids, each change with the value read back, the label's id, when it was written, who confirmed |
| 9 | Running it again makes no duplicate, repeated or conflicting change | `logs/rerun.txt`: confirmed again, one request, a GET; previewed again, NOTHING TO CHANGE. The limit: see "Where it cannot see" |

## Where the important artifacts are

- The supported fields: `participant/context/trello/update/supported-fields.md`.
- The result record: `participant/context/trello/results/update-card.md`.
- The four records: `logs/preview.txt`, `logs/confirmation.txt`, `logs/stale-run.txt`, `logs/rerun.txt`. Put together
  by `scripts/assemble_records.py` from the real run's own files, `logs/live-01-…` to `logs/live-17-…`.
- What that script checked across them: `logs/records-check.txt`. The run's own record: `logs/live-run-summary.txt`.
- The real request: `participant/context/trello/update/update-request.json`.
- The tool: `participant/skills/trello-update-card/update.py`. Notes for an agent: `SKILL.md`. The made-up Trello:
  `fake_trello.py`. The tests: `tests/test_update.py`.
- The run against the made-up Trello: `logs/made-up-run.txt`. Made by `scripts/record_evidence.py`.
- `logs/tests.txt`, `logs/planted-bugs.txt`, `logs/independent-read.txt`.

## Stretch goals

- **Log the old value so the change can be reversed.** Done. The old value of every field is kept in full in the
  record of the write, in the state folder, which Git ignores. The result record says where. It gives the old due
  date outright, and the old name as a code, because the old name is other people's text.
- **Add members only from the board's own member list.** Done, on the made-up Trello only. A username that is not on
  the board's own list is refused, and nobody is invited. No member was changed on the real board.

## How to reproduce the behavior

From the `participant` folder. None of these touches the real Trello.

```
cd skills/trello-update-card && python3 -B -m unittest discover -s tests
python3 -B evidence/trello-update-card/trello-attempt-016/scripts/record_evidence.py
python3 -B evidence/trello-update-card/trello-attempt-016/scripts/planted_bugs.py
python3 -B evidence/trello-update-card/trello-attempt-016/scripts/live_run.py --rehearse
```

The real run is `live_run.py` with no option, by a person with their own key and token set in their terminal.

## What was tested or validated

- **56 tests pass** (`logs/tests.txt`), against the made-up Trello.
- **The made-up record passes 20 checks.** They read the made-up Trello's own file after each run: which requests
  it received, with which bodies, and what its cards hold.
- **The real run: 17 steps, each ended as expected.** One preview-time and four confirm-time refusals, a stale run,
  the write, and two reruns. The checksum of the tool that ran is the one handed in.
- **The assembled records pass 20 checks** (`logs/records-check.txt`) that read the saved files against each other.
- **131 of 131 planted bugs were caught by the tests** (`logs/planted-bugs.txt`). A list somebody chose, not a
  measure.

## What the real run can and cannot show

- **It shows three of the five fields, on one card.** The description and members were never sent to the real
  Trello. Nor was a cleared due date, or a label taken off.
- **"Nothing else changed" is the tool's own word.** The requests listed are the tool's own list. The made-up Trello
  is where requests are counted from outside the tool.
- **The one thing that did not come from the tool** is my yes, that the card in my browser showed the new name, due
  date and label.
- **The expired preview was made with a test clock** put 16 minutes on, not by waiting.

## What the two readers found

Full account: `logs/independent-read.txt`. Neither reader saw the corrected version.

- **Neither could get an unapproved write,** to a board off the allowlist or to a field other than the five.
- **The run's script could raise a false alarm** that a write may have been sent, after a harmless preview. Fixed.
- **Only the first write was guarded by a last read.** Each later one is now.
- **Old text was cut on screen with no mark.** It now says how much is not shown.
- **The result record called the value asked for "the read-back value".** It now gives what was read.
- **The second reader planted 52 bugs and the tests missed 29,** eighteen of them real gaps. Tests went from 45 to 56.

## Remaining limitations

- **I typed the fingerprint 4 seconds after the preview was shown.** That is not long enough to have read it. The
  tool checks that a fingerprint was given. It cannot know that a preview was read.
- **A change in the gap between a read and its write is replaced,** and nothing says so. Stated above.
- **A field changed and changed back is not noticed.**
- **Several writes are not one.** If one fails, the earlier ones stay, and a person finishes or undoes by hand.
- **A write Trello refuses and still makes, showing more than six seconds later, would be reported as not made.**
- **"Safe to run twice" rests partly on the state folder.** With it lost, a new preview still finds nothing to change.
- **The fingerprint is a checksum, not a secret,** and "who confirmed" is the fixed words "the participant".
- **The codes given for other people's text are plain checksums.** A guessed title can be checked against one.
- **The allowlist is a file.** Whoever can edit it can add a board.
- **How the real Trello answers was written from memory** and is shown by one run on one card.
- **The readers are AI sessions of the same make as the assistant.**

## Reflection

*Which field would you never let an agent change?*

Members. Every other field on this list changes what a card says. Adding or removing a member changes who is
answerable for it, and who gets told. If an agent renames a card wrongly, somebody sees an odd title and fixes it.
If it takes me off a card, I stop getting the notifications, and the first I know is that the work was not done. I
built it and tested it on a made-up board, and I chose not to run it on my real one, which says something. The
second field I would hold back is the description, for a different reason: it is where people put the things that
are not anywhere else, and replacing it replaces all of it. The due date surprised me the other way. I expected it
to be the dangerous one, because the quest's story is about a date, and it turned out to be the easiest to make
safe: it is one small value, the old one fits on a line, and when I moved it by hand the tool stopped and showed me
both. What I learned about myself is less comfortable. I typed the fingerprint four seconds after the preview came
up. The tool did everything right and I still approved faster than I could have read. So the field I would never
let an agent change is members, but the thing I would really watch is me, confirming.

## Sensitive values

No key, token, password, personal name, email address or home-folder path is in this file or in any file of the
hand-in. The key and the token were set by me in my own terminal and were never given to the assistant. The card's
old title, the board's name and the list's name are other people's text: they were shown on screen and are saved
only as a length and a code. The account's id is saved nowhere in the hand-in. The old values in full, and account
ids, are in the state folder under `local-data/`, which Git ignores. The new name and the label's name are words I
chose for the request, and are saved. Board, list, card and label ids are saved, as in earlier quests.
