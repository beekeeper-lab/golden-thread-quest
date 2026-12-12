# Proof · trello-add-checklist-item

Attempt: `trello-attempt-009`

## How this was made

The participant made five decisions: to use a made-up Trello for the records and add one real item to the sandbox
board; that the real item goes at the bottom of the "Done when" checklist on the card "Export report as PDF"; that
an item counts as already there if it has the same words however they are typed, ticked or not; to do the batch
stretch goal and not the conversion; and that a checklist is named by its name and the position is "top" or
"bottom". The participant ran every command that reached the real Trello, in their own terminal, typed the
fingerprint that confirmed the add, and looked at the card in their browser afterwards. An AI assistant (Claude)
wrote the tool, the made-up Trello, the tests, the scripts and this file. Two further AI assistants read the work
before the real add was made. No person other than the participant has read it.

## The short version

- **The tool reads the card's live checklist every time, and adds nothing that is already there.**
- **One real item was added, once:** "GTQ test item (safe to delete)", last in "Done when". Trello gave it the id
  `6b0ae0f5d3311fe927b49288`. It read back with the same text, unchecked, at place 4 of 4.
- **The participant saw it in the browser:** there once, at the bottom, not ticked.
- **The quest's scenario was played out on the real Trello.** A second preview was made before the add and
  confirmed after it. It was refused: the checklist had changed, and the item was there.
- **Six other refusals on the real Trello, nothing written by any.** Five of the seven were made with the command
  that can write.
- **Trello itself does not refuse a second item with the same text.** Only the tool stands in the way, and there
  is a moment it cannot cover. That limit is stated below.
- **The readers read it before the real add.** One found that a card moved off the sandbox board mid-run would
  still have been written to. That and the rest are fixed. See below.

## How I detect an existing item (criterion 3)

**The item's text is compared with every item of that checklist on the live card, ticked or not, after both are
tidied. A match means it is reported and not added.**

Tidying, in order:

1. Look-alike forms of a character are made one (Unicode NFKC): a full-width "Ｄ" is a "D", "ﬁ" is "fi".
2. Capitals are ignored (case-folding), and step 1 is done again, because folding can undo it.
3. Characters that cannot be seen are dropped: zero-width spaces, variation selectors, fillers.
4. Curly quotes and apostrophes are made straight, and every kind of dash a hyphen.
5. Runs of spaces are made one, and spaces at the ends removed.

So "Check  Error messages " and "check error messages" are one item. So are "Don’t forget" and "Don't forget".

**Why ticked items count.** A ticked item is a step someone finished. If it did not count, the tool would put the
step back.

**Where the comparison is made.** Against what Trello returns at that moment, never a saved copy. It is made three
times: at the preview; again when the confirmation works the request out afresh; and the checklist is read once
more just before each write. **At the confirmation the checklist must be exactly what the preview saw:** the same
items, texts, ticks and order. If anyone has changed it at all, the run is refused, and it says if the item asked
for is there now (criteria 3 and 9).

**What does not count as the same item**, and is added:

- the same words in **another** checklist of the card. The preview says so in capitals, for a person to judge;
- an item that is only **part** of another: "Update the doc" beside "Update the docs";
- letters of another alphabet that only look alike, and a full stop at the end;
- **two items that mean the same in different words.** Nothing here can tell. The preview shows the checklist's
  present items on screen so that the person confirming can.

**What the rule gets wrong the other way.** It makes "Step ²" and "Step 2" one item, and "Maße" and "Masse". One of
such a pair could not be added with this tool.

A reader showed that my first version, steps 1, 2 and 5 only, let through an item that differed by an invisible
character or a curly apostrophe. Steps 3 and 4, and the repeat in step 2, came from that.

## The criteria, one by one

| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | The preview shows the exact item text, the card, the checklist and the position | Tested. Seen on the real Trello | `checklist-check.txt` part 1. `live-03-preview.txt` |
| 2 | The item read back matches the text previewed and is unchecked | Tested. Seen on the real Trello, and by the participant in the browser | `checklist-check.txt` part 2: the made-up Trello's own state file. `live-08-confirmation.txt`, `live-09-check.txt`, and the last answer in `live-run-summary.txt` |
| 3 | An item already present in the checklist is detected and not added again | Tested. Seen on the real Trello, for the item this run added | `checklist-check.txt` parts 4 and 4b. `live-10`, `live-12`, `live-13` |
| 4 | A preview shows the board, the list and the exact changes, and nothing is written before the human confirms it | Tested. Seen on the real Trello, **with names on screen only** | `preview.txt` parts 1 and 2. `live-03-preview.txt`, and step 7 of `live-run-summary.txt`: the same snapshot after three refused confirmations |
| 5 | The preview records the permission check and the duplicate check, or states where Trello cannot perform one | Tested. Seen on the real Trello | `preview.txt` parts 1 and 3. `live-03-preview.txt`: admin of the board, write scope, no expiry |
| 6 | Writes only to a board on an explicit sandbox allowlist | Tested. On the real Trello, shown with an empty list only | `confirmation.txt` part 4. `live-01-refused-allowlist.txt` |
| 7 | The confirmation is tied to a fingerprint of the exact preview, is refused when missing or when the change differs, and expires | Tested. Seen on the real Trello. **The time limit is tested with the tool's own test clock** | `confirmation.txt` parts 1, 2, 3, 3b and 5. `live-04`, `live-05`, `live-06`, `live-08` |
| 8 | A result record holds the board, list and card identifiers, the identifier of what was created, the timestamp and the confirmer | Met, for the real add | `participant/context/trello/results/add-checklist-item.md` |
| 9 | Running again creates no duplicate, repeated or conflicting change, or the limit is stated | Tested. Seen on the real Trello. **A limit is stated** | `rerun.txt` parts 1 to 4 and the limit at its end. `live-10`, `live-11`, `live-12` |

## Where the important artifacts are

| Path | What it is |
|---|---|
| `participant/context/trello/results/add-checklist-item.md` | The result record of the real add |
| `participant/context/trello/checklist/*.json` | The requests of the real run, and an allowlist that lists nothing |
| `participant/skills/trello-add-checklist-item/checklist.py` | The tool: `preview`, `confirm` and `check` |
| `participant/skills/trello-add-checklist-item/SKILL.md` | When to use it, the rules for an agent, and its limits |
| `participant/skills/trello-add-checklist-item/fake_trello.py` | The made-up Trello |
| `participant/skills/trello-add-checklist-item/tests/test_checklist.py` | 91 tests |

Under `participant/evidence/trello-add-checklist-item/trello-attempt-009/`:

| Path | What it is |
|---|---|
| `logs/checklist-check.txt` | The preview, the card read back, a checklist that does not exist, an item already there. 17 checks |
| `logs/preview.txt` | The workflow stopping at a preview, the made-up Trello unchanged, a token and a member that may not write, and what is saved of other people's text. 16 checks |
| `logs/confirmation.txt` | The refusals, then the approved run and its result record. 17 checks |
| `logs/rerun.txt` | The approved workflow run again, with a stale preview. 9 checks |
| `logs/batch.txt` | Several items in one confirmed batch, and one that fails part way. 7 checks |
| `logs/live-01-…` to `logs/live-13-…` | The real sandbox board, in order |
| `logs/live-run-summary.txt` | Each real step's command, time and exit status, what was typed at the prompt, and the answer about the browser |
| `logs/tests.txt`, `logs/planted-bugs.txt` | 91 tests passing; 177 planted bugs, each caught |
| `logs/independent-read.txt` | What the two AI readers found, and what was changed. Written by hand |
| `scripts/record_evidence.py`, `scripts/live_run.py`, `scripts/planted_bugs.py` | What made the records |

The quest names the folder `attempt-001`. The application made `trello-attempt-009`. The four required records and
this file are copied to `participant/evidence/trello-add-checklist-item/attempt-001/`, with a note there saying so.

**The four records the quest names are of the made-up Trello.** The real run's outputs are the `live-` files. I
kept them apart because the made-up Trello can show what the real board cannot safely show: another board, a token
that may not write, a batch that fails half way.

## Stretch goals

- **Several items in one confirmed batch: done,** on the made-up Trello. One request holds up to five items. One
  preview and one fingerprint cover them. Each is checked against the live checklist and against the others in the
  request. They are added one at a time; the card and checklist are read before each, and the card is read back
  after each. If one fails, the run stops, says which were added and which were not, writes its result record, and
  ends with the code that means a person must look. `logs/batch.txt`. The real run added one item, not a batch.
- **Convert an item into a card: not done,** by decision. It needs a card created and an item removed or ticked,
  and I did not want a delete in a tool whose job is one small addition.

## How to reproduce the behavior

Python 3.9 or later and Git, with nothing installed. From the `participant` folder:

    cd skills/trello-add-checklist-item && python3 -m unittest tests.test_checklist
    python3 evidence/trello-add-checklist-item/trello-attempt-009/scripts/record_evidence.py
    python3 evidence/trello-add-checklist-item/trello-attempt-009/scripts/live_run.py --rehearse

The second command makes the five records again. The third runs the real sequence against the made-up Trello in a
temporary folder; it stops to ask for the fingerprint of the preview it shows, and at the end for a yes or no.

The real sequence, without `--rehearse`, is run by a person with the Trello key and token set in their own
terminal. It would now stop at once, because it has already written.

## What was tested or validated

- **91 tests.** What counts as the same item and what does not; each refusal at the preview; a card moved, archived
  or changed at each point where that could happen; every way a confirmation can be missing, altered, old, used or
  for another request; what happens when the write is refused, gets no answer, is accepted and does not show yet,
  or the run is interrupted; batches, in order and failing part way; what is and is not saved of other people's
  text; the exact requests the tool sends; a real connection that can post only one thing.
- **177 planted bugs,** each put into a fresh copy of the tool and caught by at least one test. Nine mistakes are
  not planted, with the reason, at the end of the record.
- **66 checks** in the five records. Each says whether it read the made-up Trello's own state file or only the
  tool's words.
- **The real run:** thirteen commands. One write: the text, "bottom", unticked, to one checklist. Trello answered
  200.
- The project's secret scan, and a search for names and paths, over every file of this quest.

## What the independent readers found

Two AI readers, not people. The full account is in `logs/independent-read.txt`. **They read it before the real
add,** so the card was changed once, by the corrected tool.

- **A card moved off the sandbox board during a run would still have been written to,** because a checklist
  travels with its card. Now the card is read again before every write, and once more after the last.
- **Some duplicates got through:** an invisible character, a curly apostrophe, a different dash. Now they count as
  the same item.
- **A batch that stopped part way ended with the code that means "nothing written"** and left no record. Now it
  ends with "a person needs to look" and writes the record.
- **Other people's checklist names, and the account's member id, were saved in the output file.** Now they are
  shown on screen only.
- **Someone else's new item could be announced as this run's.** Now the new item must be the one Trello answered
  with.
- **The made-up Trello ignored what it was asked for,** so a wrong request passed every test. Now it gives only
  what is asked.
- **Several record checks claimed more than they tested,** and 46 mistakes the tests would not have noticed. Each
  that can be told from outside now has a test.
- **Neither reader found** a write from a command that only reads, a write with other text or position than
  previewed, a used fingerprint used again, or the key or token in any output.
- **Neither reader saw the corrected version.**

## Remaining limitations

- **Trello does not refuse a second item with the same text.** Between the tool's last read and its write another
  person or program could add the same item, and two would be there. The read-back counts new items and reports
  more than one for a person to look at, and a person would see two on the card.
- **In the same moment the card could be moved to another board.** The write would follow it. The card is read
  again after the last write and a move is reported, after the fact.
- **On the real Trello, "already there" was shown only for the item this run had just added,** typed again and
  typed in other capitals. An item someone else added was shown on the made-up Trello only.
- **The batch was not run on the real Trello.**
- **The real allowlist test used an empty list.** No second real board was refused.
- **The time limit was not waited for.** It is tested with a test clock that can only make a preview older.
- **The tool cannot tell two differently worded items that mean the same thing.**
- **The fingerprint is a checksum, not a secret,** and the saved preview is a file. Someone or something with
  write access to the state folder can make a preview that was never shown. A confirmed add is still worked out
  again against Trello.
- **The allowlist is the file named on the command line.**
- **"A person at a terminal" is a test for a terminal.** The record says what was typed, not who typed it.
- **An older unused preview adds an item again if a person deleted it meanwhile,** within its 15 minutes, because
  the checklist is then exactly what that preview saw.
- **The saved real outputs hold no names of the board, list or card and no item texts but the new one.** A reader
  of them sees ids and lengths.
- **The account's member id is not in this quest's files,** but it is in the records of an earlier, approved quest.
- **The test item is still on the card.** It can be deleted in Trello by hand.
- **Two names inside the tool were changed after the real run.** The project's secret scan took two variable names
  that hold the word "token" for secrets. They hold fixed words, not a token. They were renamed, which is the rule
  here, and the tests, the planted bugs and the five records were all run again and pass. Nothing the tool does was
  changed, but the tool handed in differs from the one that made the real add by those two names.

## Reflection

*What should happen when two people add the same item at once?*

One of them should win and the other should be told. Not both silently succeeding, which is what Trello does: I
checked, on the made-up Trello and in what the real one accepted, that nothing in Trello refuses a second item
with the same words. So the answer cannot come from Trello, and what I built is the next best thing, which is to
make each person's tool look immediately before it writes and stop if the checklist is not what that person was
shown. In this quest that worked on the real board: an older preview, confirmed after the item had gone in, was
refused, and it said why. But I should be honest that this narrows the gap and does not close it. If two people
confirm in the same second, both tools look, both see nothing, and both write. What I can do then is notice
afterwards, which is why the tool counts the new items after its write and says "a person needs to look" if there
are two. I think that is the right behaviour: when you cannot prevent a duplicate, you must not hide it. What I
would not want is for the tool to tidy up by deleting one. It cannot know which person's item has since been
ticked or commented on, and a tool that deletes other people's work to keep a list neat is worse than a list with
one line too many. The thing I learned building it is that "the same item" is itself a decision. My first version
thought a curly apostrophe made a new item. Two people rarely type a step the same way, so the question is not
only what happens at the same moment, but whether the tool can even see that it is the same.

## Sensitive values

No key, token or password is in any file of this quest. The key and token were typed by the participant into
their own terminal and were not seen by the assistant. They are sent in a header, never in an address, apart from
the one address Trello requires the token in, which is never shown or saved. Every live output was searched for
the key and the token before it was shown or anything was saved. The board's, list's and card's names and the
checklist's existing items were shown on screen for the participant to check, and are not saved. The account's
member id is shown on screen and not saved. No person is named: the confirmer is recorded as "the participant".
What Trello says in refusing a write is not read. The ids of the sandbox board, list, card, checklist and items,
the checklist's name "Done when", which the participant put in the request, and the text of the test item do
appear. Every other card, name and item is made up.
