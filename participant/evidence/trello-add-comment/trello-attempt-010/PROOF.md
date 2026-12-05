# Proof · trello-add-comment

Attempt: `trello-attempt-010`

## How this was made

The participant made six decisions: to use a made-up Trello for the records and post one real comment on the
sandbox board; that the real comment goes on the card "Export report as PDF", says "GTQ test comment (safe to
delete)" and mentions nobody; that a request must say where its text came from; that a mention is allowed only for
a named person the request declares; to do both stretch goals; and that a comment counts as already posted when
the token's own member has posted the same words on that card. The participant ran every command that reached the
real Trello, in their own terminal, typed the fingerprint that confirmed the post, and looked at the card in their
browser afterwards. An AI assistant (Claude) wrote the tool, the made-up Trello, the tests, the scripts and this
file. Two further AI assistants read the work before the real comment was posted. No person other than the
participant has read it.

## The short version

- **One real comment was posted, once:** "GTQ test comment (safe to delete)". Trello gave it the id
  `6b0b0709da954e659dac6eb8`. It read back with exactly that text, written by the token's member.
- **The participant saw it in the browser:** there once, with that text, under their own name.
- **The preview said who would be told and who could read it.** On the real board it said something I had not
  expected: the sandbox board is visible to everyone in its workspace, on the board or not.
- **Nine refusals on the real Trello, nothing written by any.** Five were made with the command that can write.
- **Running it again posted nothing.** The comment was found, however it was typed, and an older preview
  confirmed after the post was refused.
- **Two readers read it before the real post and found real faults.** The worst: a mention written straight after
  a full stop was not counted, so a preview could say "nobody" is notified when somebody would be. All fixed
  before the post. See below.
- **Whom the real Trello notifies was not tested.** The real comment mentions nobody, and the made-up Trello has no
  notifications. That limit is stated below, and it matters.

## How I handle private content and mentions

This is what the quest asks this file to explain. The scenario is an agent posting its own reasoning on a card a
customer's guest can read. Four things stand in the way. None of them is a guarantee, and I say where each stops.

### 1. The preview says where the text came from (criterion 1)

A request must state its source. There are two kinds.

- **Written for this comment.** The preview says so, and says **the tool cannot check it**. It tells the person
  to stop if the text was in fact taken from notes, a chat, another card or an assistant's working.
- **Carried from a file.** The tool checks the file holds the text, word for word, **as whole lines**, and shows the
  file's name and checksum. The preview then says IN CAPITALS that it was written somewhere else, for another
  purpose, and to read it as the people who can see the board would.

Text carried from a card or another comment is not supported: it must be saved to a file first, and read.

A source that would vouch for nothing is refused: the request file itself, a file with a second name, and a record
this tool saved. A reader showed each of those passing before.

**Where this stops.** "Written" is the requester's own word. An agent that says "written" about its own reasoning
is not caught by anything here. The rule against it is in `SKILL.md`, and it is a rule, not a control.

### 2. Text that looks like a secret is refused (stretch goal)

Before Trello is asked anything, the text is searched for shapes: keys and tokens of well-known services, the
first line of a private key, a password or key written after a colon, an equals sign or "is", a sign-in header, a
long run of random-looking characters, a payment card number, a bank account number. The refusal says which kind
and which line, and does not repeat the thing itself.

**Where this stops.** It is a list of shapes. It misses a password made of plain words and a secret split over two
lines. **It cannot see private content that has no shape at all:** a customer's name, an opinion about a customer.
The made-up notes file has the line "the made-up customer is unhappy and may leave", and that line would pass
every check if it were the text. Only the person reading the preview can catch it. It also refuses some harmless
text, such as a checksum or a commit id.

### 3. Every mention is declared, and the preview says who each person is (criterion 1)

- **Every `@` followed by a name counts as a mention, whatever comes before it.** After a full stop, a dash, a
  slash, another `@`, or in the middle of a word. I count more than Trello may, on purpose. The cost is that an
  email address in a comment is refused.
- **Every mention must be listed in the request's `mentions`.** One that is not is refused before Trello is asked.
  So a mention inside carried text is not posted unless the request says so.
- **`@card` and `@board` are refused.** The workflow does not notify a group.
- **Each person mentioned must be on the board.** The preview names each and says whether they are a full member,
  an observer or a guest. It shows this directly under the text, as the hint asks.

### 4. The preview says who else is told and who can read it (stretch goal)

- **Who else is told.** Trello tells a card's members, and anyone watching the card, its list or its board, about
  every new comment. The preview counts the card's members and says how many are observers or guests. **Who is
  watching cannot be read:** Trello does not give other people's watch settings. The preview says to take it that
  people are.
- **Who can read it.** How many people are on the board; how many are observers; how many are guests (on the
  board and not in its workspace); and whether the board is private or visible to its whole workspace.
- **A public board is refused.** So is a board with commenting turned off.
- **All of this must be unchanged at the confirmation,** and is read once more just before the write. If someone
  joins the board or the card in between, the run is refused.

**Where this stops.** A guest on the board changes what the preview says. It does not stop the post. The decision
is the person's.

## The criteria, one by one

| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | The preview shows the exact comment text, the target card, where the text came from and who is notified by any mention | Tested. Seen on the real Trello **for a comment that mentions nobody**. Who Trello really notifies is not tested | `comment-check.txt` parts 1 and 3. `live-05-preview.txt` |
| 2 | The comment read back matches the text previewed | Tested. Seen on the real Trello, and by the participant in the browser | `comment-check.txt` part 2: the made-up Trello's own state file. `live-10-confirmation.txt`, `live-11-check.txt`, and the last answer in `live-run-summary.txt` |
| 3 | A preview shows the board, the list and the exact changes, and nothing is written before the human confirms it | Tested. Seen on the real Trello, **with names on screen only** | `preview.txt` parts 1 and 2. `live-05-preview.txt`, and step 9 of `live-run-summary.txt`: the same snapshot after three refused confirmations |
| 4 | The preview records the permission check and the duplicate check, or states where Trello cannot perform one | Tested. Seen on the real Trello | `preview.txt` parts 1 and 3. `live-05-preview.txt`: admin of the board, write scope, no expiry, the board lets its members comment |
| 5 | Writes only to a board on an explicit sandbox allowlist and refuses any other | Tested. On the real Trello, shown with an empty list only | `confirmation.txt` part 4. `live-01-refused-allowlist.txt` |
| 6 | The confirmation is tied to a fingerprint of the exact preview, is refused when missing or when the change differs, and expires | Tested. Seen on the real Trello. **The time limit is tested with the tool's own test clock** | `confirmation.txt` parts 1, 2, 3, 3b and 5. `live-06`, `live-07`, `live-08`, `live-10` |
| 7 | A result record holds the board, list and card identifiers, the identifier of what was created, the timestamp and the confirmer | Met, for the real post | `participant/context/trello/results/add-comment.md` |
| 8 | Running again creates no duplicate, repeated or conflicting change, or the limit is stated | Tested. Seen on the real Trello. **A limit is stated** | `rerun.txt` parts 1 to 4 and the limit at its end. `live-12`, `live-13`, `live-14`, `live-15` |

**On criterion 6, "given in the same session as the write".** The fingerprint is an argument of the one command
that writes, and there is no later step. That is how the tool is built. The record check counts one write by that
command; it does not prove more than that.

**On criterion 3, "before the human confirms".** The tool cannot know that a human read the preview. See "What is
not enforced" below.

## Where the important artifacts are

| Path | What it is |
|---|---|
| `participant/context/trello/results/add-comment.md` | The result record of the real post |
| `participant/context/trello/comment/*.json` | The requests of the real run, and an allowlist that lists nothing |
| `participant/skills/trello-add-comment/comment.py` | The tool: `preview`, `confirm` and `check` |
| `participant/skills/trello-add-comment/SKILL.md` | When to use it, the rules for an agent, what is not enforced, and its limits |
| `participant/skills/trello-add-comment/fake_trello.py` | The made-up Trello |
| `participant/skills/trello-add-comment/tests/test_comment.py` | 102 tests |

Under `participant/evidence/trello-add-comment/trello-attempt-010/`:

| Path | What it is |
|---|---|
| `logs/comment-check.txt` | Where the text came from, who is notified, who else is told, the card read back, and eight refusals. 29 checks |
| `logs/preview.txt` | The workflow stopping at a preview, the made-up Trello unchanged, a token and a member that may not write, and what is saved of other people's text. 17 checks |
| `logs/confirmation.txt` | The refusals, then the approved run and its result record. 18 checks |
| `logs/rerun.txt` | The approved workflow run again, with a stale preview. 11 checks |
| `logs/live-01-…` to `logs/live-15-…` | The real sandbox board, in order |
| `logs/live-run-summary.txt` | Each real step's command, time and exit status, what was typed at the prompt, and the answer about the browser |
| `logs/before-readers/live-00-preview.txt` | A read-only preview of the real card, made with the tool as it was BEFORE the readers' findings were fixed |
| `logs/tests.txt`, `logs/planted-bugs.txt` | 102 tests passing; 294 planted bugs, each caught |
| `logs/independent-read.txt` | What the two AI readers found, what was changed and what was not. Written by hand |
| `scripts/record_evidence.py`, `scripts/live_run.py`, `scripts/planted_bugs.py` | What made the records |

The quest names the folder `attempt-001`. The application made `trello-attempt-010`. The four required records and
this file are copied to `participant/evidence/trello-add-comment/attempt-001/`, with a note there saying so.

**The four records the quest names are of the made-up Trello.** The real run's outputs are the `live-` files. I
kept them apart because the made-up Trello can show what my real board cannot: a guest, an observer, a mention, a
public board, a token that may not write.

## Stretch goals

- **Refuse text that looks like a secret: done.** `comment-check.txt` part 7, and step 4 of the real run. Its
  limits are in the section above.
- **Detect a board shared with guests: done, on the made-up Trello.** Observers and guests are counted, a mention
  of one says so, and card members who are guests are counted. `comment-check.txt` part 1. **My real board has
  no guest and no observer,** so on the real Trello the tool only showed that it could read the two lists it needs
  and found none. Whether it would recognise a real guest is not shown.

## How to reproduce the behavior

Python 3.9 or later and Git, with nothing installed. From the `participant` folder:

    cd skills/trello-add-comment && python3 -m unittest tests.test_comment
    python3 evidence/trello-add-comment/trello-attempt-010/scripts/record_evidence.py
    python3 evidence/trello-add-comment/trello-attempt-010/scripts/live_run.py --rehearse

The second command makes the four records again. The third runs the real sequence against the made-up Trello in a
temporary folder; it stops to ask for the fingerprint of the preview it shows, and at the end for a yes or no.

The real sequence, without `--rehearse`, is run by a person with the Trello key and token set in their own
terminal. It would now stop at once, because it has already written.

## What was tested or validated

- **102 tests.** What counts as a mention; each refusal at the preview; where the text came from; who is told and
  who can read; each secret shape and text that must not be refused; a change at each point where one could
  happen, including during the confirmation's own checks; every way a confirmation can be missing, altered, old,
  used or for another request; what happens when the write is refused, gets no answer, is accepted and does not
  show yet, or someone else comments at that moment; what is and is not saved of other people's text; the exact
  requests the tool sends; a real connection that can post only one thing.
- **294 planted bugs,** each put into a fresh copy of the tool and caught by at least one test. Ten mistakes are
  not planted, with the reason, at the end of the record. The record was made before one test's text was rebuilt
  from two pieces to satisfy the secret scan; the text it tests is the same.
- **75 checks** in the four records. Each says whether it read the made-up Trello's own state file or only the
  tool's words.
- **The real run:** fifteen commands. One write: the text, to one card. Trello answered 200.
- The project's secret scan, and a search for names and paths, over every file of this quest.

## What the independent readers found

Two AI readers, not people. The full account is in `logs/independent-read.txt`. **They read it before the real
post,** so the card was written to once, by the corrected tool.

- **A mention after a full stop, a dash, a slash or another `@` was not counted.** The preview said "nobody" and
  the comment was posted. Now every `@` followed by a name counts.
- **"Who is notified" covered mentions only.** Trello also tells a card's members and watchers. Now the card's
  members are read and counted, and the preview says watchers cannot be read.
- **Someone else's comment could be recorded as this run's,** with advice to delete it, if the write got no answer
  and they commented at that moment. Now a new comment is this run's only if its text and writer say so.
- **The check that carried text is in its file was met by part of a word,** and by the request naming itself.
  Now it must be whole lines, and such sources are refused.
- **The secret shapes missed common forms,** and refused ordinary web addresses. Both corrected.
- **"That role may comment: yes" was printed without being checked.** Now the board's setting is read.
- **The comment's own words could appear at the start of a row of the preview,** by a long run of spaces. Now every
  row of the comment begins with a mark.
- **The tool's description claimed more than it enforces,** and several record checks said more than they tested.
  Now there is a "What is not enforced" section, and the checks were corrected or relabelled.
- **The second reader planted 105 bugs of its own and 60 were not caught.** Tests went from 83 to 102 and planted
  bugs from 206 to 294. Not every one of the 60 has a test now; `independent-read.txt` lists which do not.
- **Neither reader found** a write from a command that only reads, a used or old fingerprint accepted, other
  people's text saved, or a crash on a malformed answer.
- **Neither reader saw the corrected version.**

## What is not enforced

- **That a person read the preview.** The fingerprint is a checksum, not a secret. It is printed and saved. Any
  program that can run the preview can read it and confirm. A real `confirm` needs a terminal, which keeps out a
  program that has none, and nothing else. A reader showed this on the made-up Trello.
- **In the real run I typed the fingerprint five seconds after the preview appeared.** The times are in
  `live-run-summary.txt`. I had seen a preview of the same card and text earlier, read-only. The record says what
  was typed and when. It cannot say what was read.
- **"Written for this comment"** and **`mentions`** are the requester's own statements.
- **A guest, an observer or a card member** changes what the preview says and does not stop the post.
- **"Confirmed by"** is the name given on the command line. The records hold the fixed words "the participant".
- **The allowlist** is the file named on the command line.

## Remaining limitations

- **Whom the real Trello notifies was not tested.** The real comment mentions nobody. The made-up Trello has no
  notifications or watchers. "Who is notified" is the tool's own working from the board's list of members. That
  Trello tells card members and watchers is its documented behaviour, taken on trust.
- **What Trello reads as a mention is not known exactly.** I count every `@` followed by a name. If Trello reads a
  mention in some form I have not thought of, it is missed.
- **Guests, observers and mentions never met the real Trello.** My board has one person on it. The guest check
  compares the tool with a made-up Trello that shares its definition of a guest.
- **People who can see a workspace-visible board without being on it are not counted or named.** My real board is
  one. The preview says so in words, and gives no number.
- **Not read at all:** whether the board has an invite link, and Power-Ups or integrations that copy comments
  elsewhere. Admins of a workspace may be able to open its private boards.
- **Trello does not refuse a second comment with the same text.** Between the tool's last read and its write
  another run could post it. The read-back counts new comments and reports more than one. Anyone mentioned would
  be notified twice.
- **A notification cannot be unsent.** Deleting the comment does not recall it.
- **On the real Trello, "already posted" was shown only for the comment this run had just posted,** typed again
  and typed in other capitals.
- **The real allowlist test used an empty list.** No second real board was refused.
- **The time limit was not waited for.** It is tested with a test clock that can only make a preview older.
- **Text with characters that cannot be seen is refused,** which includes some emoji, a no-break space and a tab.
- **A card with 1000 comments or more is refused,** not handled.
- **The saved real outputs hold no names of the board, list or card and no comment texts but the new one.** A
  reader of them sees ids and lengths. That the comment is under my name rests on the tool's read-back ("its
  writer is the token's member") and my answer at the end.
- **The test comment is still on the card.** It can be deleted in Trello by hand.
- **The sandbox board is visible to its whole workspace.** I left it so. A test comment that says "safe to delete"
  is harmless there.

## Reflection

*Who could see this comment that you did not expect?*

Everyone in my workspace. I had thought of the sandbox board as mine alone, because I am the only person on it.
The first real preview said otherwise: the board is visible to everyone in its workspace, on the board or not. For
a comment that says "safe to delete" that does not matter, but I would have said "only me" with confidence, and I
would have been wrong. That is the whole lesson of the quest in one line of output. The second group I had not
thought about is people who are told without being mentioned. I started with the idea that a comment reaches
whoever I put an @ in front of. A reader pointed out that Trello also tells the members of the card and anyone
watching it, often by email with the text in it, and that Trello will not tell me who is watching. So the honest
answer to "who will be told" is never "nobody". It is "at least these, and others I cannot list". The third
surprise was about my own tool. Its first version said "nobody is notified" for a comment where the @ came
straight after a full stop, and it would have posted it. I did not expect that the thing I built to tell me who
could see a comment could itself be the reason I did not know. What I take from it is that the preview is only as
good as what it admits it cannot see. I would rather it say "watchers cannot be read, take it that people are"
than give me a tidy list that feels complete. And the part no tool did for me is reading the text as a guest
would. The check for secrets catches a password. It does not catch "the customer is unhappy and may leave".

## Sensitive values

No key, token or password is in any file of this quest. The key and token were typed by the participant into
their own terminal and were not seen by the assistant. They are sent in a header, never in an address, apart from
the one address Trello requires the token in, which is never shown or saved. Every live output was searched for
the key and the token before it was shown or anything was saved. The board's, list's and card's names and the
comments already on the card were shown on screen for the participant to check, and are not saved. The account's
member id is shown on screen and not saved. No person is named: the confirmer is recorded as "the participant".
What Trello says in refusing a write is not read. The ids of the sandbox board, its workspace, the list, the card
and the card's comments, and the text of the test comment, do appear. The text that "looks like a secret" in the
tests and the real run is made up, is put together from pieces when it is needed, and is in no file. Every other
card, name, username and comment is made up.
