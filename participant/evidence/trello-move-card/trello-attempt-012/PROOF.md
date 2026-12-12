# Proof · trello-move-card

Attempt: `trello-attempt-012`

## How this was made

The participant made five decisions: to use a made-up Trello for the records and make one real move on the sandbox
board, after two readers; that a person writes down the order of the stages and the tool allows forward by one,
back by any number, and nothing past a stage; that a move into the last stage is refused with any checklist item
open and needs a second person named; that the request states the list the person believes the card is in; and,
when the real card turned out to be in the stage before the last, that the real move goes back one stage and the
last-stage rule is tried on the real board as a refusal. The participant gave the names of the board's lists, in
order, and said where the card was. The participant ran every command that reached the real Trello, in their own
terminal, typed the fingerprint that confirmed the write, and looked at the board afterwards. An AI assistant
(Claude) wrote the tool, the made-up Trello, the tests, the scripts, the rules file and this file. Two further AI
assistants read the work before anything was written to the real Trello. No person other than the participant has
read it.

## The short version

- **One real card was moved, once.** Card id `6b0b7d61a62bff2c5bc785ef` went from "Review" to "Doing", to the
  top, on my sandbox board. Trello's own record of it is action id `6b0c8af9668dd816dbe8dc23`.
- **I saw it in the browser:** the card at the top of "Doing", and no longer in "Review".
- **The real move went back, not forward.** The card was in "Review", and the next list forward is "Done", the
  last stage. So the real run shows a move back, which the rules allow with one person. A move forward by one is
  shown on the made-up Trello only.
- **On the real board, the tool refused to move that card into "Done".** It has two checklist items and neither is
  ticked. The refusal said so: "THE CARD HAS 2 CHECKLIST ITEMS NOT TICKED (0 of 2 are ticked)". Nothing was
  written (`logs/live-03-refused-into-the-last-stage.txt`).
- **Running it again changed nothing,** on the real board and on the made-up one.
- **A reader found that a list archived during the confirmation was not seen.** The card went into an archived
  list and the tool said "all done". The lists are now read again just before the write and after it.
- **The "second person" is a written name.** The tool cannot check that the approver exists or agreed. It records
  the words and refuses a confirmer who gives the same words. That is all.

## How I handle a card with an incomplete checklist

This is what the quest asks this file to explain. The rules are in `participant/context/trello/move/rules.md`.

**Into the last stage, it is refused (criterion 3).** If any checklist item on the card is not ticked, the tool
will not move it into the last stage of the written order. The refusal gives the count, and there is no override:
the way forward is to tick the items when the work is done, or to move the card by hand, which is then a person's
own act. This is the quest's scenario, forty cards moved to Done because their checklists looked finished, turned
round: the tool does not judge "looks finished", it counts open items and stops at one. On the made-up Trello:
`logs/move-check.txt` part 4, card 5, 2 of 3 ticked. On the real board: step 3 of the real run, 0 of 2 ticked.

**Any other move is allowed, and the count is shown (criterion 1).** A card that is still being worked on has
open items; that is normal. Every preview says how many are ticked. The real preview said "0 of 2 items ticked,
in 1 checklist. 2 ITEMS ARE OPEN", and the move back to "Doing" went ahead.

**A change after the preview stops the confirmation (criterion 8).** If an item is ticked or unticked between the
preview and the confirmation, the confirmation is refused. That includes the same number of ticks on different
items, which a reader found was not caught at first. The checklists are read once more just before the write.

**A card with no checklist has nothing open.** It may go into the last stage with a second person. The preview
says that nothing says the work was done either.

**What a tick is worth.** A ticked box says a box was ticked. The tool cannot know the work was done. That is why
the last stage also needs a second person named, and why that is still only a name.

## The acceptance criteria

| # | Criterion | Where it is shown |
| --- | --- | --- |
| 1 | The preview shows the source list, the destination list and the position | `logs/move-check.txt` part 1. Real: `logs/live-06-preview.txt` |
| 2 | A destination that does not exist or is archived is refused before the preview | `logs/move-check.txt` part 3: missing and archived, each twice. Real, missing only: `logs/live-02-refused-no-such-list.txt` |
| 3 | Moves not allowed by the rules are refused with the reason | `logs/move-check.txt` part 4: past a stage, a list that is no stage, an open item, no second person, a wrong source, a list of cards. Real: `live-03`, `live-04`, `live-05` |
| 4 | The card is read back in exactly one list at the intended position | `logs/move-check.txt` part 2, with this limit: Trello gives a card one list, so "exactly one" can only show which list. Real: `logs/live-11-confirmation.txt`, `live-12-check.txt` |
| 5 | A preview shows the board, the list and the exact changes, and nothing is written before the human confirms | `logs/preview.txt` part 1. Real: `live-06`, and `live-10` shows the board unchanged after three refused confirmations |
| 6 | The preview records the permission check and the duplicate check, or states where Trello cannot perform one | `logs/preview.txt` parts 1 and 2 |
| 7 | The workflow writes only to a board on an explicit sandbox allowlist | `logs/confirmation.txt` refusal 4. Real: `live-01` |
| 8 | The confirmation is tied to a fingerprint, is refused when missing or when the change differs, and expires | `logs/confirmation.txt` refusals 1 to 3. Real: `live-07`, `live-08`, `live-09` |
| 9 | A result record holds the identifiers, the timestamp and the confirmer | `participant/context/trello/results/move-card.md` (the real one). Made-up: `logs/confirmation.txt` |
| 10 | Running it again makes no duplicate, repeated or conflicting change, or the limit is stated | `logs/rerun.txt`, five parts. Real: `live-13`, `live-14`, `live-15` |

## Where the important artifacts are

- The tool: `participant/skills/trello-move-card/move.py`. Notes for an agent: `SKILL.md` beside it.
- The made-up Trello: `participant/skills/trello-move-card/fake_trello.py`. Fixtures: `fixtures/`.
- The tests: `participant/skills/trello-move-card/tests/test_move.py`.
- The rules: `participant/context/trello/move/rules.md`.
- The real request and the order of stages I wrote: `participant/context/trello/move/move-request.json` and
  `workflow.json`.
- The real result record: `participant/context/trello/results/move-card.md`.
- Records against the made-up Trello: `logs/move-check.txt`, `logs/preview.txt`, `logs/confirmation.txt`,
  `logs/rerun.txt`. Made by `scripts/record_evidence.py`.
- The real run: `logs/live-01-…` to `logs/live-15-…`, and `logs/live-run-summary.txt`. Made by
  `scripts/live_run.py`.
- `logs/tests.txt`, `logs/planted-bugs.txt`, `logs/independent-read.txt`.
- Copies of the four records and this file, at the paths the quest names: `../attempt-001/`.

## Stretch goals

- **Refuse a move that skips a stage.** Done. The refusal names the stages skipped. `logs/move-check.txt` part 4.
  Not tried on the real board: the card's stage had only the last stage after it.
- **Record who approved the move.** Done, as far as a tool can. A move into the last stage needs `approved_by`,
  the confirmer must give another name, and the result record holds both. `logs/move-check.txt` part 5. Not done
  on the real board: no real move went into the last stage.

## How to reproduce the behavior

From the `participant` folder. None of these touches the real Trello.

```
cd skills/trello-move-card && python3 -B -m unittest discover -s tests
python3 -B evidence/trello-move-card/trello-attempt-012/scripts/record_evidence.py
python3 -B evidence/trello-move-card/trello-attempt-012/scripts/planted_bugs.py
python3 -B evidence/trello-move-card/trello-attempt-012/scripts/live_run.py --rehearse --back
```

The last needs the fingerprint typed when it asks. The real run is `live_run.py` with no option, by a person with
their own key and token set in their terminal. It cannot be repeated as it was: the card has been moved.

## What was tested or validated

- **148 tests pass** (`logs/tests.txt`), all against the made-up Trello.
- **The four records pass 156 checks.** Each check says whether it read the made-up Trello's own state file or
  only the tool's printed words.
- **174 of 174 planted bugs were caught** (`logs/planted-bugs.txt`). One bug at a time was put into a copy of the
  tool and the tests run. Nine kinds of mistake were not planted, each with its reason at the end of that record.
- **The real run: 15 steps, each as expected.** Its summary records the checksum of the tool that ran,
  `0818a9bc…0d300`, which is the tool as it is in this hand-in.
- The made-up Trello is a model, and can be wrong about the real one. What the real Trello did is shown by the
  real run only: it accepted the move, showed it at once, and wrote one action into the card's history.

## What the two readers found

Full account: `logs/independent-read.txt`. Neither reader saw the corrected version.

- Neither could make a move the rules forbid through the preview and the confirmation.
- **A list archived or renamed while the confirmation ran was not seen.** Fixed: the lists are read again at the
  last look and after the write.
- **The brake on a loop undercounted.** It counted only writes recorded as done. Fixed: it counts every write
  that was sent.
- **The 15-minute expiry was shown only through the tool's own test clock.** A tool that never expired a real
  preview passed everything. Fixed with a test that moves the clock itself.
- **The second reader planted 63 bugs and the tests missed 38.** Tests went from 114 to 148, and the planted list
  from 128 to 174.
- Both warned that if Trello were slow to show a move in the card's history, a good move would end as "a person
  needs to look". Fixed before the real run. On the real run the history showed the move at the first read.

## What is not enforced

- **That a person read the preview.** The fingerprint is a checksum, not a secret. A program that can run the
  preview can read it and confirm. I typed the real one 24 seconds after the preview appeared.
- **That the approver exists or agreed.** One person giving two names passes.
- **The order of the stages.** It is whatever the workflow file says. Whoever writes that file decides which list
  is the last.
- **The brake on a loop.** Three writes in ten minutes, counted from one state folder's records. Another state
  folder, or a record removed by hand, is not counted.
- **That nobody moves the card in the moment between the last read and the write.** Trello has no "move only if
  it is still there". The read-back shows where the card ended.

## Remaining limitations

- **The real run shows a move back.** Forward by one, a reorder, the bottom position, an archived destination, the
  second person and a refused write are shown on the made-up Trello only.
- **The real records are the tool's words about itself.** There is no independent state file, as the made-up
  Trello has. The one independent input is my "yes" after looking at the board.
- **The real run shows expiry with the test clock.** Nobody waited sixteen minutes with a real preview open.
- **"Exactly one list"** is read from the board's list of all its cards. Trello gives a card one list, so that
  line can only fail if Trello's answers disagree. A copy of a card is another card; the preview counts open
  cards with the same title.
- **Position is top or bottom.** A card already in the destination list is not moved again, wherever in it. The
  tool says in capitals when it is not at the place asked, and still ends with exit code 0.
- **List names** with certain characters, or that only look alike, are not handled: see the tool's first lines.
- **A board of 1000 cards or more is refused.**
- **The confirmer is the fixed words "the participant".** The records hold no person's name.
- The names of my board's lists, Backlog, Doing, Review and Done, are in the evidence, because I stated them.

## Reflection

*Which move would you want a second person to approve?*

The one into the last list. That is the only move on a board that makes a claim to people who are not looking at
the card: Done means nobody needs to think about this again. Every other move is a note to the people doing the
work, and if it is wrong someone notices because the work is still in front of them. I saw the difference on my
own board. The tool would not move my test card into Done, because neither of its two checklist items was ticked,
and it was right: nothing about that card was done. But the same card went back from Review to Doing on my word
alone in twenty-four seconds, and that was fine, because sending work back claims nothing. What I had not thought
about before is how thin "a second person" is once a tool is in the middle. My tool asks for an approver's name
and refuses me if I type the same name twice. That stops one honest mistake, forgetting to ask. It does not stop
me typing "the pilot lead" without asking the pilot lead. So the approval I actually want is not a field in a
request. It is the second person making the move themselves, or at least being the one who types the fingerprint.
I would also want a second person for any move of a card that is not mine, and for anything that looks like a
batch. The hint says a bulk move is a decision for a person, not a loop, and the reader showed me my brake on
loops was counting wrong: four moves that each ended in "a person needs to look" did not count at all. That is the
case that matters most, an agent that reads "needs a person" and goes on to the next card. A second person is
there for exactly the moment the first one, or the first program, has stopped paying attention.

## Sensitive values

No key, token, password, personal name, email address, account id or home-folder path is in this file or in any
file of the hand-in. The key and the token were set by me in my own terminal and were never given to the
assistant. The board's name, the card's title and the account's id were shown on my screen and are left out of
every saved record of the real run; the state folder that holds the account's id is in `local-data/`, which Git
ignores. The ids of the board, the lists, the card and the action are in the records, as the quest asks.
