# Proof · trello-idempotent-write

Attempt: `trello-attempt-011`

## How this was made

The participant made six decisions: to use a made-up Trello for the records and make one real card on the sandbox
board, in two runs; that the key is stored on the card as a line of its description, sent in the same call that
creates the card; that the person who writes the request chooses the key; that when the tool cannot tell what
happened it stops and writes nothing; what the real card is; and to do both stretch goals, with one hand edit on
the real card. The participant ran every command that reached the real Trello, in their own terminal, typed the two
fingerprints that confirmed the two writes, edited the card by hand in their browser between them, and looked at
the board afterwards. An AI assistant (Claude) wrote the tool, the made-up Trello, the tests, the scripts, the
design and this file. Two further AI assistants read the work before anything was written to the real Trello. No
person other than the participant has read it.

## The short version

- **One real card was made, in two runs, with a planned interruption between them.** Card id
  `6b0b7d61a62bff2c5bc785ef`. The first run created the bare card and stopped. The second found it by its key and
  added the checklist, two items and two labels. Seven calls were never needed: six were sent, each once.
- **The key survived a real hand edit.** Between the two runs I typed a sentence into the card's description in my
  browser. The rerun found the card, said the description had been edited, and left my sentence alone.
- **I saw it in the browser:** one card, the checklist of two items, two labels, my sentence still there.
- **When the tool cannot tell what happened, it stops.** It writes nothing and tells a person what to look at.
  There is no switch to go on anyway.
- **A reader made the first version create a second card.** It waited two minutes after a create that got no
  answer and then believed an empty search. That rule is gone. The tool no longer decides for itself that a call
  did not happen. See below.
- **Running it again changed nothing,** on the real board and on the made-up one.
- **Trello itself does not refuse a second card.** Only the tool stands in the way, and there are moments it
  cannot cover. Those limits are stated below.

## What the rerun does when it cannot tell which steps happened

This is what the quest asks this file to explain. The short answer: **it stops, writes nothing, and says what a
person should look at** (criteria 2 and 3). It ends with the words CANNOT TELL and exit code 2, and issues no
fingerprint, so there is nothing that could be confirmed.

**It looks first (criterion 2).** Every preview and every confirmation asks Trello, and reads no saved copy:

- every card of the board, open and archived, is read and searched for the key line;
- the found card's checklists and items are read;
- the card's labels are read.

A step counts as done only if Trello shows it, exactly once. Only the missing steps are offered (criterion 3).

**It cannot tell in these cases, and stops in each:**

| What it found | Why it cannot tell |
|---|---|
| The search could not be completed: Trello did not answer, the answer could not be read, or the board has 1000 cards or more | A card with the key may be there unseen |
| The found card's checklists could not be read | Which steps are done is not known |
| Two or more cards carry the key | Which is this write's? |
| A card mentions the key, and not as the whole key line | It may or may not be this write's |
| This computer noted a card, and no card on the board carries the key | Deleted, moved to another board, or the key line edited out. The tool reads the card by its id and says which |
| **This computer noted a call, and it is not known whether Trello acted on it,** and Trello does not show the thing | No answer came, or an answer that does not say, or the program died first. It may still arrive |
| The write was begun on another board | A card with the key may be there |
| The card answers by its id and is not among the board's cards yet | It has not shown in the list yet |
| The card is found and disagrees with the request | A person may have changed it on purpose. The tool does not repair a card |
| This computer's note of the key cannot be read | It may record a card that was created |

**Only a search that was completed and found no card with the key allows a card to be created.**

**The hardest case is the sixth one, and I got it wrong first.** A call is sent and no answer comes. Did it happen?
The tool reads Trello. If the thing is there, it goes on. If it is not there, it stops, because it may still
arrive. My first version then waited two minutes and, if a search still found nothing, offered to create the card
again. A reader showed what that does when Trello has made the card and is slow to show it: a second card, and the
tool saying ALL DONE.

So now the tool **never decides for itself that a call did not happen.** However long ago the call was sent, every
later preview says CANNOT TELL and tells a person to look in Trello. If the thing shows, the next preview finds it.
If it does not, and the person is sure, they remove this computer's note of the key by hand, and the next preview
offers what is missing. That decision is a person's. This holds for every step, not only the card.

**When the trouble comes in the middle of a confirmation,** after at least one call has been sent, the words are A
PERSON NEEDS TO LOOK and exit code 2, with a result record that says which steps were done. The way forward is the
same: preview again with the same request.

**What a person does next** is different for each case. The table is in the design,
`participant/context/trello/idempotent/design.md`.

## The criteria, one by one

| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | Each write carries a stable key stored on the card | Tested. Seen on the real Trello | `partial-run.txt` part 2: the made-up Trello's own record of the call. `live-08-write-1-interrupted.txt`, `live-09-rerun-preview.txt`: the card was found by it |
| 2 | After an interruption the rerun looks for the key and for each step's result before acting | Tested, from the made-up Trello's own ordered list of requests. On the real Trello, the tool's own list of its requests | `partial-run.txt` parts 4 and 5. `live-09-rerun-preview.txt`, `live-11-write-2-completed.txt` |
| 3 | Only the missing steps are performed and no second card is created | Tested. Seen on the real Trello, and by the participant in the browser | `partial-run.txt` part 5. `live-11-write-2-completed.txt`, step 12 of `live-run-summary.txt` (8 cards before, 9 after), and the last answer there |
| 4 | A preview shows the board, the list and the exact changes, and nothing is written before the human confirms it | Tested. Seen on the real Trello, **with names on screen only** | `preview.txt` parts 1 and 2. `live-03-preview.txt`, and step 7 of `live-run-summary.txt`: the same snapshot after three refused confirmations |
| 5 | The preview records the permission check and the duplicate check, or states where Trello cannot perform one | Tested. Seen on the real Trello | `preview.txt` parts 1 and 3. `live-03-preview.txt`: admin of the board, write scope, no expiry |
| 6 | Writes only to a board on an explicit sandbox allowlist | Tested. On the real Trello, shown with an empty list only | `confirmation.txt` part 4. `live-01-refused-allowlist.txt` |
| 7 | The confirmation is tied to a fingerprint of the exact preview, is refused when missing or when the change differs, and expires | Tested. Seen on the real Trello. **The time limit is tested with the tool's own test clock** | `confirmation.txt` parts 1, 2, 3, 3b and 5. `live-04`, `live-05`, `live-06`, `live-08`, `live-11` |
| 8 | A result record holds the board, list and card identifiers, the identifier of what was created, the timestamp and the confirmer | Met, for the real write. Two records, one for each run | `participant/context/trello/results/idempotent-write.md` and `idempotent-write-first-run.md` |
| 9 | Running again creates no duplicate, repeated or conflicting change, or the limit is stated | Tested. Seen on the real Trello. **A limit is stated** | `rerun.txt` parts 1 to 5 and the limit at its end. `live-10`, `live-12`, `live-13` |

**On criterion 2, "before acting".** The made-up Trello keeps one list, in order, of every request it receives.
The record reads that list and shows the card, its checklists and the board's cards being read before each write.
On the real Trello there is no such independent list. What shows it there is the tool's own list of its requests,
which is the tool's word.

**On criterion 8.** The final record shows the card as "there before this run", because the second run did not
create it. The first run's record, which has the card's creation time, is kept beside it.

**On criterion 4, "before the human confirms".** The tool cannot know that a human read the preview. See "What is
not enforced".

## Where the important artifacts are

| Path | What it is |
|---|---|
| `participant/context/trello/idempotent/design.md` | The design: the key, where it is stored, the steps, how each step's state is found, what happens when the search fails |
| `participant/context/trello/results/idempotent-write.md` | The result record of the real write, as completed by the second run |
| `participant/context/trello/results/idempotent-write-first-run.md` | The result record of the first, interrupted run |
| `participant/context/trello/idempotent/write-request.json` | The request of the real run |
| `participant/skills/trello-idempotent-write/write.py` | The tool: `preview` and `confirm` |
| `participant/skills/trello-idempotent-write/SKILL.md` | When to use it, the rules for an agent, and its limits |
| `participant/skills/trello-idempotent-write/fake_trello.py` | The made-up Trello |
| `participant/skills/trello-idempotent-write/tests/test_write.py` | 88 tests |

Under `participant/evidence/trello-idempotent-write/trello-attempt-011/`:

| Path | What it is |
|---|---|
| `logs/partial-run.txt` | A write interrupted after the card, and the rerun. Then the same with the program really killed, and two cases where it cannot tell. 29 checks |
| `logs/preview.txt` | The workflow stopping at a preview, the made-up Trello unchanged, a token and a member that may not write, and what is saved of other people's text. 19 checks |
| `logs/confirmation.txt` | The refusals, then the approved run and its result record. 19 checks |
| `logs/rerun.txt` | The approved workflow run again, a stale preview, and two cards with one key. 13 checks |
| `logs/every-step.txt` | A stretch goal: interrupted at every step, four ways. 22 checks |
| `logs/manual-edit.txt` | A stretch goal: the key surviving an edit of the card, and where it does not. 14 checks |
| `logs/live-01-…` to `logs/live-13-…` | The real sandbox board, in order |
| `logs/live-run-summary.txt` | Each real step's command, time and exit status, what was typed at each prompt and how long it took, and the answer about the browser |
| `logs/tests.txt`, `logs/planted-bugs.txt` | 88 tests passing; 174 planted bugs, each caught |
| `logs/independent-read.txt` | What the two AI readers found, what was changed and what was not. Written by hand |
| `scripts/record_evidence.py`, `scripts/live_run.py`, `scripts/planted_bugs.py` | What made the records |

The quest names the folder `attempt-001`. The application made `trello-attempt-011`. The four required records and
this file are copied to `participant/evidence/trello-idempotent-write/attempt-001/`, with a note there saying so.

**The four records the quest names are of the made-up Trello.** The real run's outputs are the `live-` files. I
kept them apart because the made-up Trello can show what my real board cannot safely show: a program killed part
way, a call that gets no answer, two cards with one key, a token that may not write.

## Stretch goals

- **Interrupt at every step and show each recovers: done, on the made-up Trello.** `logs/every-step.txt`. Four
  kinds of interruption, at each call:
  - a planned stop after the call;
  - **the program really killed** after the call (ended by the system, so it tidies nothing up);
  - the call done and no answer coming back, where the tool must find it by reading;
  - the call getting no answer and not done, where the tool cannot know, stops, and offers nothing until a person
    has looked.

  Each ends with one card, the same card, complete. The real run has one planned stop, after the first call.
- **Show the key surviving a manual edit of the card: done, on both.** `logs/manual-edit.txt`: a sentence written
  above the key line, an item ticked, a title changed (found, and the tool stops), the key line deleted (caught by
  this computer's note), and the key line deleted with the note lost too (the limit: a second card would be made).
  On the real card I wrote a sentence into the description between the two runs. `live-09-rerun-preview.txt` says
  the description was edited and that the card was found.

## How to reproduce the behavior

Python 3.9 or later and Git, with nothing installed. From the `participant` folder:

    cd skills/trello-idempotent-write && python3 -m unittest tests.test_write
    python3 evidence/trello-idempotent-write/trello-attempt-011/scripts/record_evidence.py
    python3 evidence/trello-idempotent-write/trello-attempt-011/scripts/live_run.py --rehearse

The second command makes the six records again. The third runs the real sequence against the made-up Trello in a
temporary folder. It asks for a fingerprint twice, for "done" or "skip" at the hand edit, and for a yes or no.

The real sequence, without `--rehearse`, is run by a person with the Trello key and token set in their own
terminal. It would now stop at once, because it has already written.

## What was tested or validated

- **88 tests.** The key and where it goes; the search and everything that makes it incomplete; each way the note
  on this computer and the board can disagree; each way a card can disagree with the request; a change at each
  point where one could happen, before the create, between two steps and after the last; a stop, an interruption,
  a real kill, a call that gets no answer and one that Trello refuses, at each step; a claim left by a dead
  program; every way a confirmation can be missing, altered, old, used or for another request; what is and is not
  saved of other people's text; a real connection that can send only the four calls.
- **174 planted bugs,** each put into a fresh copy of the tool and caught by at least one test. Twelve mistakes are
  not planted, with the reason, at the end of the record.
- **116 checks** in the six records. Each says whether it read the made-up Trello's own state file or only the
  tool's words.
- **The real run:** thirteen commands. Six calls that write, each once: the card in the first run, and the
  checklist, two items and two labels in the second. Seven refusals, five of them with the command that can write,
  and the board unchanged after them.
- A read-only preview on the real board before any of this refused the first request: the board has two green
  labels, and the tool will not guess between two of a colour. The request was changed to yellow and blue.
- The project's secret scan, and a search for names and paths, over every file of this quest.

## What the independent readers found

Two AI readers, not people. The full account is in `logs/independent-read.txt`. **They read it before anything was
written to the real Trello.**

- **A second card after a create that got no answer.** The two-minute rule, described above. Now the tool never
  decides for itself that a call did not happen.
- **A second card on another board** with the same key. Now the note records the board, and the tool stops.
- **A paused run could lose its claim to another and both would write.** Now a run checks and renews its claim
  before every call.
- **My "killed" was not a real kill.** A program really killed left its claim behind, and the rerun was refused
  for ten minutes, with nothing saying so. Now the next run sees that the program is no longer running, says so,
  and takes the claim over. One interruption in the records is now a real kill.
- **Keys that begin alike blocked each other.** Fixed. A key must now hold a digit.
- **A card that was only slow to show was said to have lost its key line,** with advice that would have given it
  two. Fixed.
- **The one independent check of "looks before acting" counted the wrong reads.** Now it reads an ordered list the
  made-up Trello keeps.
- **The real-run script could strand me** after the first write. Now it re-asks for a mistyped fingerprint and has
  a way to resume.
- **The second reader planted 107 bugs of its own and 61 were not caught.** Tests went from 71 to 88 and planted
  bugs from 134 to 174. Not every one of the 61 has a test now; `independent-read.txt` lists which do not.
- **Neither reader found,** in 700 random sequences of failures without the slow-to-show setting, a second card,
  checklist, item or label, or a false record.
- **Neither reader saw the corrected version.**

## What is not enforced

- **That a person read the preview.** The fingerprint is a checksum, not a secret. A program that can run the
  preview can read it and confirm. A real `confirm` needs a terminal, and that is all.
- **I typed the two fingerprints 10 and 6 seconds after each preview appeared.** The times are in
  `live-run-summary.txt`. I had seen a read-only preview of the same request a few minutes earlier. The record
  says what was typed and when. It cannot say what was read.
- **That the key is new.** A reused key is caught only because the old card disagrees with the new request.
- **That the note on this computer is kept.** Removing it is how a person says "I have looked". Nothing stops a
  program doing the same.
- **"Confirmed by"** is the fixed words "the participant". The allowlist is the file named on the command line.

## Remaining limitations

- **Trello has no rule against a second card, checklist or item with the same name.** Between the last search and
  the create, another run on another computer with the same key could create the same card. Every later run would
  then stop and name both.
- **The note on this computer is what remembers a call that may have happened.** If it is removed, or the rerun is
  made from another computer or state folder, while a created card has not yet shown among the board's cards, a
  second card is made.
- **If the key line is deleted from the card and the note is lost too,** a second card is made. So too for a card
  moved to another board with the note lost.
- **Whether the real Trello shows a new card among a board's cards at once is not known.** In the real run it did,
  within three seconds, once. The tool no longer depends on it.
- **The real interruption was a planned stop.** No real network failure and no real kill happened on the real
  Trello.
- **The paths where the tool cannot tell never met the real Trello.** They are shown on the made-up one.
- **A board with 1000 cards or more cannot be used.** Archived cards count. Mine has nine.
- **That Trello returns every card of a smaller board** is its documented behaviour, taken on trust.
- **The real allowlist test used an empty list.** No second real board was refused.
- **The time limit was not waited for.** It is tested with a test clock that can only make a preview older.
- **Copying a card in Trello copies its key line.** Every later run then stops because two cards carry the key.
- **The order of items is not kept or checked.** An item a person deleted is added back at the bottom.
- **Automation on a board** that changes a new card would make every run stop after the create.
- **The saved real outputs hold no names of the board or list,** and not the sentence I wrote on the card. A
  reader of them sees ids and the request's own text.
- **The test card is still on the board.** It can be archived in Trello by hand.
- **The first plan for the labels was wrong.** I chose green and yellow without looking. The board has two greens.

## Reflection

*What is the safest action when you do not know whether a write happened?*

Look, and if looking does not settle it, stop and ask a person. Not retry. I thought I had built that, and a
reader showed me I had built something slightly different, which was "look, wait a bit, and then assume it did not
happen". That felt safe when I wrote it. Two minutes seemed generous. But the whole problem is that I do not know
how long Trello takes to show a card it has just made, and a rule that says "after two minutes, believe the empty
search" is a guess about someone else's system dressed up as a safety check. The reader made the made-up Trello
slow, and the tool made a second card and reported that all was well. What I learned is that waiting is not the
same as knowing. Time passing tells me nothing about whether the write happened. Only seeing it, or a person
saying they have looked and it is not there, does. So the tool now never makes that call on its own, however long
it has been. The cost is real: after a timeout, a person has to open Trello, and if nothing is there, delete a
small file by hand before the tool will go on. That is slower and a little annoying. I think it is right, because
the two mistakes are not equal. A person looking when they did not need to costs a minute. A second card that
nobody notices gets worked on, commented on and assigned, and then someone has to work out which one is real. The
other thing I learned is where the knowledge has to live. The key on the card answers "is my card there". It
cannot answer "did I send something that has not arrived yet". Only the note on my own computer knows that, and
only if it was written before the call went, not after. I had the order right by habit from the earlier quests,
and this is the first time I understood why it matters.

## Sensitive values

No key, token or password is in any file of this quest. The key and token were typed by the participant into
their own terminal and were not seen by the assistant. They are sent in a header, never in an address, apart from
the one address Trello requires the token in, which is never shown or saved. Every live output was searched for
the key and the token before it was shown or anything was saved. The board's and list's names were shown on screen
for the participant to check, and are not saved. The other cards of the board were read to search them for the
key; nothing of them is shown or saved. The sentence the participant wrote on the card is not shown or saved by
the tool. The account's member id is shown on screen and not saved; the saved preview holds a checksum of it. No
person is named: the confirmer is recorded as "the participant". What Trello says in refusing a write is not read.
The ids of the sandbox board, the list, the card, its checklist, its items and the two labels, and the title and
texts the participant put in the request, do appear. The text that "looks like a secret" in the tests and the real
run is made up, is put together from pieces when it is needed, and is in no file. Every other board, card, label
and member is made up.
