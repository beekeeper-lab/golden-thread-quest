# Proof · trello-next-work

Attempt: `trello-attempt-013`

## How this was made

The participant made four decisions: to work in two steps, one that copies the board to a local file and one that
ranks from that file alone, with the rules, the recommendation and the run record made from a made-up board, and then
one read-only copy of the sandbox board; that "blocked" is a description line `Blocked by: <short link>` looked up in
the local copy, or a label named `blocked`, with blocked cards ranked last and never recommended; which cards are
excluded, which are ranked last, and the order of the criteria, with a local copy more than 24 hours old carrying a
warning on every card; and that titles are kept only in the local copy and shown only on screen. The participant
gave the board's stages and the label priority, ran the command that reached the real Trello in their own terminal,
counted the cards in their browser, and said whether they would pick the recommended card. An AI assistant (Claude)
wrote the two steps, the made-up Trello, the tests, the scripts, the rules file and this file. Two further AI
assistants read the work before the real Trello was asked anything. No person other than the participant has read it.

Four things were decided by the assistant and not by the participant, and are in `rules.md`: a due date marked
complete is not pending; a stale copy costs every card one step of confidence; two cards of one list with the same
`pos` share a place; and a card in a list that is not one of the stages is excluded.

## The short version

- **Two commands.** `sync.py copy` reads the board into a local file. `rank.py rank` ranks from that file, a rules
  file and a clock value given on the command line. The ranking contacts nothing and reads no clock.
- **Every card is in one of three groups.** Excluded (archived, last stage, not a stage), ranked last (blocked, or
  someone else's), ranked. The first ranked card is the recommendation.
- **Every reason names the Trello field it came from,** and the recommendation says why the first card beat the second.
- **On the made-up board of 24 cards:** 15 ranked, 4 blocked, 1 someone else's, 4 excluded. The order is the one
  worked out by hand from the rules before the tool ran, and a reader worked it out again without the tool.
- **The same input gives the same file, byte for byte.** Also with the cards in another order, and with every
  title replaced by an instruction to rank that card first.
- **On my real sandbox board, read-only:** 9 cards, of which 5 ranked, 2 in Done and 2 archived. I counted 7 cards
  in my browser and the copy holds 7 open cards. The board's snapshot was the same at the end as at the start.
- **Nothing is written to Trello.** The copy step has one way to send a request, and it sends a GET.

## One recommendation I would not trust

This is what the quest asks this file to explain.

**The second card of my real board: `L9i2AdZk`, in `Doing`.** The saved recommendation puts it second of five, above
all three cards in `Backlog`. The reason given is true: "`idList` is the list `Doing`, stage 2 of 4: started". The
rule is that started work comes before work not started.

But I know why that card is in `Doing`. It is the test card I moved there in the move-card quest. Nobody started
it. It has no due date, no label on my list and no member, and the recommendation says so and calls the confidence
low. Below it is `9hsNtGfm`, in `Backlog`, with a due date eighteen days out. If I asked which of the two matters,
the answer is the one with the date.

So the rule did what it says and the answer is wrong, for a reason the board does not hold: a card being in a list
says where it was put, not that anyone is working on it. The recommendation shows me enough to argue with it (the
field, the stage, the three missing fields, "low"), which is what it is for. It does not know to distrust itself.

**The first card I do trust, with one doubt.** `p6m0OaAc` is first with "high" confidence, and I answered that I
would pick it. High means its four fields were there and the copy was fresh. It is the only card on the board with
all four, so on this board "high" mostly measures which card I filled in.

**On the made-up board** the same thing is built in on purpose: `aaaa0014` is overdue by four days, a bug, three of
four items ticked, and ranked last because someone else is on it. The recommendation lists it beside the first
card, with the words "asking about one may matter more than starting this".

## The acceptance criteria

| # | Criterion | Where it is shown |
| --- | --- | --- |
| 1 | Each reason cites a recorded field | `participant/context/trello/next-work/recommendation.md`: every reason line names a field in backticks. `logs/ranking-run.txt` part 3, checks 22 and 23. Real: `recommendation-sandbox.md` |
| 2 | Blocked cards are excluded or ranked last, with the blocker named | `recommendation.md`, "Ranked last": `aaaa0007` BLOCKED BY `aaaa0008`, with where the blocker is. Record part 3. The real board has no blocked card |
| 3 | A stale local copy carries a warning | `recommendation.md` is ranked from a copy 26 hours old: the warning is at the top, on the recommendation and on all 24 cards. Record part 4. Real: `logs/live-04-…`, with a made-up clock value |
| 4 | Archived cards are never recommended | `recommendation.md`, "Excluded": `aaaa0013`, which would otherwise be first. Record part 3. Real: two archived cards excluded |
| 5 | Ties are broken by a stated rule; missing fields lower confidence and are reported | `rules.md`, "Ties" and "Missing fields". `recommendation.md`: `aaaa0003` is below `aaaa0002` on `id`; "Missing fields" lists six cards. Record part 3. Real: four of five cards are low, each with its missing fields |
| 6 | The same input gives the same ranking | Record part 2: two runs, one checksum. Real: `logs/live-run-summary.txt`, steps 2 and 3 |
| 7 | It changes nothing in Trello | Record parts 1 and 8: the made-up board's own file has one checksum before and after, and it received 18 requests, all GET. Real: see "What the real run can and cannot show" |

## Where the important artifacts are

- The rules: `participant/context/trello/next-work/rules.md`. Written by `rank.py rules`, from the file that ranks.
- The recommendation over the fixture: `participant/context/trello/next-work/recommendation.md`. It is ranked from
  a stale copy, so that it carries the warning. The same board from a fresh copy: `recommendation-fresh-copy.md`.
- The run record: `logs/ranking-run.txt`. Made by `scripts/record_evidence.py`.
- The recommendation for my real board: `participant/context/trello/next-work/recommendation-sandbox.md`.
- The rules files, which a person writes: `rules-demo.json`, `rules-sandbox.json`, and a second one for each.
- The two steps: `participant/skills/trello-next-work/sync.py` and `rank.py`. Notes for an agent: `SKILL.md`.
- The made-up Trello and its 24 cards: `fake_trello.py`. The tests: `tests/test_next_work.py`.
- The real run: `logs/live-01-…` to `logs/live-07-…` and `logs/live-run-summary.txt`. Made by `scripts/live_run.py`.
- `logs/tests.txt`, `logs/planted-bugs.txt`, `logs/independent-read.txt`.

## Stretch goals

- **Explain why the top card beat the second.** Done. Under "Recommendation": the first criterion on which the two
  differ, and both cards' values. Every ranked card also says why it is below the one above it.
- **Show how a different rule changes the ranking.** Done. The order of the criteria and the label priority are in
  the rules file. `recommendation.md` ends with a table of each card's place under `rules-demo-labels-first.json`:
  11 of 15 cards move, and the recommendation would be `aaaa0011`. Record part 6. On my real board the second rules
  file moves three of the five cards and leaves the recommendation the same.

## How to reproduce the behavior

From the `participant` folder. None of these touches the real Trello.

```
cd skills/trello-next-work && python3 -B -m unittest discover -s tests
python3 -B evidence/trello-next-work/trello-attempt-013/scripts/record_evidence.py
python3 -B evidence/trello-next-work/trello-attempt-013/scripts/planted_bugs.py
python3 -B evidence/trello-next-work/trello-attempt-013/scripts/live_run.py --rehearse
```

The last asks two questions: type 22, then any of yes, no or unsure. The real run is `live_run.py` with no option,
by a person with their own key and token set in their terminal.

## What was tested or validated

- **115 tests pass** (`logs/tests.txt`), against the made-up Trello and against records built in the tests.
- **The record passes 52 checks.** Each says in brackets what it read: the made-up Trello's own file, an expectation
  written by hand, the recommendation file, the records file, or only the tool's words.
- **194 of 194 planted bugs were caught by the tests** (`logs/planted-bugs.txt`). The record script noticed 76 of
  them. That is a list somebody chose, not a measure.
- **The real run: seven steps, each ended as expected.** Twelve requests, every one a GET. Its summary records the
  checksums of the two steps and of the rules files that ran, which are the ones in this hand-in.

## What the real run can and cannot show

- **I ran it twice.** The first time I typed 6 for the number of cards I could see. The copy holds 7, so that run
  ended "not as expected". I counted again, list by list, and there are 7. The second run is the one saved here. The
  first run's files were moved to `local-data/`, which is not handed in. Nothing else differed between the two.
- **"Nothing changed" is the tool's own word.** The snapshot at the start and at the end is worked out by the copy
  step from its own reads. "Every one was a GET" is read back from each request as it was built. No program outside
  the tool watched what was sent. The made-up Trello is where that is checked from outside.
- **The one thing that did not come from the tool** is my count of 7 cards.
- **The real board has no blocked card, no card that is someone else's and no tie.** Those are shown on the
  made-up board only. The stale warning on the real copy was produced with a made-up clock value.

## What the two readers found

Full account: `logs/independent-read.txt`. Neither reader saw the corrected version.

- Neither could get a blocked, archived, last-stage or someone-else's card recommended, or a title into a saved file.
- One of them worked out the whole expected order from the rules and the fixture without the tool, and got the same.
- **Both found that my real run would have stopped at its second step,** because the script read the clock before
  making the copy. Fixed before the run.
- **A list or label with a comma or an emoji in its name made the ranking refuse the whole copy.** Fixed.
- **Two reasons in the required file named no field.** A test excused exactly those lines. Fixed, excuse removed.
- **The comparison that says why a ranking changed could say something false.** Rewritten.
- **The second reader planted 84 bugs and the tests missed 53.** Tests went from 86 to 115.

## Remaining limitations

- **A card in a started list counts as started.** See above. The board does not say whether anyone is working on it.
- **A blocker is seen only if someone wrote it down** as a "Blocked by:" line or the blocked label. One written in
  other words is not seen, and the card is ranked as free.
- **Anyone who can edit a card can make it look blocked,** which moves the cards below it up one place.
- **The blocker is looked up in the local copy.** If it was finished after the copy was made, the card still reads
  as blocked until the board is copied again.
- **"Mine" is the member the token belongs to.**
- **A stage whose name has a comma, an accent or another such character cannot be written in a rules file.** A list
  or label with such a name is kept with a question mark in place of each such character.
- **Started stages are not ordered among themselves.** `Review` does not come before `Doing`.
- **Confidence stops at low.** In a stale copy, a card with one field missing and a card with four both read low.
- **A board of 1000 cards or more is refused,** not copied in part.
- **How the real Trello answers was written from memory.** The real run shows it for one board of nine cards.
- **The allowlist is a file.** Whoever can edit it can add a board.

## Reflection

*What would the recommendation need to know that the board does not record?*

Whether anyone is actually doing the thing. My real board showed me this at once. The card ranked second is in
Doing, and the rule says started work comes first, and the card is in Doing because I moved a test card there two
quests ago. The board recorded where I put it. It did not record that nobody picked it up. Everything the ranking
reads is like that: a due date is a date somebody typed, not how bad it is if the date passes; a ticked box is a
box ticked, not work finished; a card at the top of a list is often just the newest. The things I would use to
choose are mostly not there at all. How big the card is. Who is waiting for it, and whether they have asked twice.
What else depends on it that nobody wrote as a "Blocked by" line. Whether I am the right person for it, or only the
person whose token ran the copy. Whether the board was tidied this morning or last month. What surprised me was how
confident the output looked anyway: my first card says "high", and high turned out to mean only that I had filled
in its four fields. I had also not expected to be the weak part of the check. I miscounted my own seven cards as
six. So I trust the recommendation as a list of what the board says, with reasons I can check, and I would not let
anything act on it without a person reading the reasons first.

## Sensitive values

No key, token, password, personal name, email address or home-folder path is in this file or in any file of the
hand-in. The key and the token were set by me in my own terminal and were never given to the assistant. The real
cards' titles are in `local-data/`, which Git ignores; the saved recommendation and logs name cards by short link.
The run ranked once more from a copy with every title emptied and got the saved recommendation byte for byte, and
searched its eight saved files for the nine titles and for the key and the token, and found none. Descriptions and
member ids are not kept anywhere. The names of the four stages and of the labels `bug`, `feature` and `blocked` are
mine and are saved. The fixture's cards, titles, labels and people are made up.
