# Design: a card written in several steps, that can be resumed

This is the design of `participant/skills/trello-idempotent-write/write.py`. It makes one Trello card with a
checklist and labels. That takes several calls. If the run is interrupted part way, running it again finishes the
same card. It never makes a second one.

## How a write is keyed

**The person who writes the request chooses the key.** It is a short name for this one write: 6 to 40 characters,
words of small letters and digits joined by single dashes, with a digit somewhere. Example: `gtq-idempotent-test-1`.

The key is not worked out from the request's content. That is on purpose. If it were, correcting a typo in the
request after an interruption would change the key. The rerun would then look for a card that does not exist and
make a second one. With a key the person chose, a corrected request still finds its card.

A key is used for one write. Using it again for a different card is not possible: the rerun finds the first card,
sees that it disagrees with the new request, and stops.

## Where the key is stored

**On the card.** As the last line of the card's description:

    gtq-write-key: gtq-idempotent-test-1

It is sent **in the same call that creates the card**. So there is never a card of this workflow's without its key,
not even for a moment. A key added in a second call would leave a gap: a card with no key, which a rerun could not
find.

**On this computer.** In the state folder, in `keys/KEY.json`. It holds:

- the board the write was begun on;
- the card's id, once Trello has given it;
- one line for each call: which step, when it was sent, what came back.

The line for a call is written **before** the call is sent, and filled in after.

**The note on this computer is a note, not the truth.** What Trello holds is the truth. The note is used to notice
trouble: a card that was created and has since lost its key, a write begun on another board, or **a call that may
have happened**. Where the note and Trello disagree, the run stops.

## The steps of the write

Each step is one call to Trello. They are done in this order.

| # | Step | Call |
|---|---|---|
| 1 | Create the card, in the list named, with its title and its description ending in the key line | `POST /cards` |
| 2 | Add the checklist to the card | `POST /checklists` |
| 3 | Add each item to the checklist, one call each | `POST /checklists/{id}/checkItems` |
| 4 | Attach each label to the card, one call each | `POST /cards/{id}/idLabels` |

A card with two items and two labels is six calls.

A label is named by its colour. It must already be on the board, exactly once. The workflow never creates a label.

## How the state of each step is found after an interruption

Every preview and every confirmation asks Trello. No saved copy of a card is read.

| Step | How it is found | It counts as done when |
|---|---|---|
| The card | Every card of the board, open and archived, is read. Each description is searched for the key line | Exactly one card has the key line |
| The checklist | The found card's checklists are read | Exactly one has the name asked for |
| Each item | The same read | That checklist has exactly one item with exactly that text. Ticked or not |
| Each label | The card's labels, from the search | The label's id is among them |

**Only the missing steps are done.** If the card is found, no card is created.

A rerun is a **new preview and a new confirmation**. The preview lists every step as ALREADY THERE or TO DO. A
fingerprint is used once, so the first run's cannot be used again.

During a confirmation, Trello is read again **before each call**. Before the card is created, the board is
searched for the key once more. Before every other step, the card is read again. It must hold what the preview saw
and what this run has added so far, and nothing else. After each call Trello is read back, and the new thing must be
the one Trello answered with.

**A call that gets no answer is never sent again.** Trello is read instead. If the thing is there, once, the run
goes on with it. If it is not there, the run stops, because it is not known whether it will still arrive.

**And no later run sends it either, until a person has looked.** See the next section. This is the centre of the
design. My first version waited two minutes and then believed a search that found nothing. A reader showed that a
card which was created, got no answer, and was slow to show would then get a twin. Now the workflow never decides
for itself that a call did not happen.

## What happens if the search fails

**The workflow stops and writes nothing.** It ends with the words CANNOT TELL and exit code 2, and says what is
and is not known. There is no switch to go on anyway.

It cannot tell when:

- **The search could not be completed.** Trello did not answer, the answer could not be read, or the board has
  1000 cards or more, which is as many as are read at once, so some may be unread.
- **Two or more cards carry the key.**
- **A card mentions the key, and not as the whole key line.** For example the line has had words added to it. The
  key must stand as a whole word to count: `write-1` is not "mentioned" by `write-10`.
- **This computer's note says a card was created, and no card on the board carries the key.** The tool reads that
  card by its id and says which it is: deleted, moved to another board, or its key line edited out.
- **This computer's note says a call was sent, and it is not known whether Trello acted on it,** and Trello does
  not show the thing now. That covers a call that got no answer, an answer that does not say (a 500, a 429), and a
  run that died before the answer. It may still arrive. **However long ago it was sent, nothing is offered.** A
  person looks at the board or the card in Trello. If the thing shows, the next preview finds it. If it does not,
  and the person is sure, they remove the note of the key by hand, and the next preview offers what is missing.
  That is the person's decision. The workflow does not make it.
- **This computer's note says the write was begun on another board.** A key names one write.
- **The card answers by its id and is not yet among the board's cards.** It was created and has not shown in the
  list yet. The person is told to preview again in a minute, and not to change the card.
- **The card is found and disagrees with the request:** another title, another list, archived, a checklist or an
  item or a label the request does not have, the checklist or an item there twice, a text that differs only in
  capitals or spacing, or a key line for another key as well. **The workflow does not repair a card.** A person may have changed it on purpose.

**Only a search that was completed and found no card with the key allows a card to be created.**

"The search" here means every read the answer depends on: the board's cards, the found card, its checklists, and
this computer's note. If any of them fails or cannot be read, the result is the same: stop.

### What a person does next

| It stopped because | What to do |
|---|---|
| The search could not be completed | Preview again later. If the board has 1000 cards or more, this workflow cannot be used on it |
| Two cards carry the key | Look at both in Trello. Take the key line out of the one that is not wanted |
| A card mentions the key, not as the key line | Put the key line right if the card is this write's. Take the key out of it if not |
| A noted card no longer carries the key | Put the key line back at the end of its description, on this board. Or give the request a new key to start afresh |
| It is not known whether Trello acted on a call | Look in Trello. If the thing shows, preview again. If you are sure it is not there, remove the note of the key by hand and preview again |
| The write was begun on another board | Give this request a key of its own |
| The card has not shown among the board's cards yet | Preview again in a minute. Do not change the card |
| The card disagrees with the request | Decide which is right. Change the card back, or change the request, and preview again |
| This computer's note cannot be read | Look on the board for a card with the key line. If there is none, remove the note by hand |

In every case the last step is the same: **preview again**. Nothing is ever resumed without a new preview and a new
confirmation.

### When a run stops after it has begun writing

The words are then different. A confirmation that has sent at least one call and cannot go on ends with **A PERSON
NEEDS TO LOOK**, exit code 2, and a result record that says which steps were done. That covers a read that fails
between two steps, something on the card changing between two steps, a call that gets no answer, and a planned
stop. The write is part done. The way forward is the same: preview again with the same request.

A program that is killed outright says nothing at all. It leaves a preview marked as being written, a note that the
call was sent, and its claim on the key. The next run sees that the program is no longer running, says so, and
takes the claim over.

Exit codes: 0 done, or nothing to do. 1 refused, and nothing was written by this run. 2 a person needs to look.

A preview is good for 15 minutes and is used once.

## What a person may change on the card without stopping a rerun

- **The description,** so long as the key line stays a line of its own. The preview says the description was
  edited. The tool leaves it as the person wrote it.
- **Ticking an item.** A ticked item counts as there, and stays ticked.

## What is true of the made-up Trello and not checked against the real one

The tests and most of the records use a made-up Trello. These are assumptions it shares with the tool:

- a description comes back exactly as it was sent;
- a list of fewer than 1000 cards is the whole board;
- only a new card can be slow to show, and only in the board's list; checklists, items and labels show at once;
- a call that worked answers 200;
- attaching a label answers with the card's labels, not with a new id.

The real run checks the first, fourth and fifth once, on one card. Where the real Trello differs, the tool stops:
it would see a card that disagrees with the request, or a step it cannot read back.

## What this design cannot do

- **Trello has no rule against a second card, checklist or item with the same name,** and its calls have no "only
  if there is none like it" condition. Between the last search and the create, another run on another computer
  with the same key could create the same card. Two cards would then carry the key. Every later run would stop and
  name both.
- **If the key line is deleted from the card and this computer's note is also lost,** nothing connects the card to
  the write. A rerun would make a second card. The key must survive in at least one of its two places.
- **The note is what remembers a call that may have happened.** If the note is deleted, or the rerun is made from
  another computer or another state folder, while a card that was created has not yet shown among the board's
  cards, the search finds nothing and a second card is made. Deleting the note is a deliberate act for a person who
  has looked at the board.
- **A card moved to another board is not found by the search.** The note on this computer catches it. Without the
  note, a second card would be made.
- **That Trello returns every card of a board when it has fewer than 1000** is its documented behaviour, taken on
  trust.
- **A board with 1000 cards or more cannot be used.** Archived cards count.
- **One run at a time may confirm a key,** in one state folder. A run that makes no call for ten minutes is taken
  to have been killed, and its claim may be taken. A run checks its claim before every call.
- **Copying a card in Trello copies its key line.** Every later run then stops because two cards carry the key.
- **The order of items is not kept.** An item a person deleted is added back at the bottom.
- **Automation on the board** (a rule that adds a label or moves a new card) would make every run stop after the
  create, because the card would then disagree with the request.
- **The key is visible** to everyone who can read the card.
