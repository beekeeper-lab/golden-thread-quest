---
name: scrum-review-agenda
description: Build a sprint review agenda from a list of work items, putting on it only work that is marked done, has every acceptance criterion met and has an evidence file that names it, in the order of a rank a person gave, within a stated time box, and listing apart the finished work that has no evidence and the work that is not finished.
---

# A sprint review agenda built from finished work that can be shown

Use this before a sprint review, when a team wants an agenda of what it can really demonstrate. Without one,
a review shows a feature that was not finished and skips one that was, because nobody could show it. This
tool writes the agenda from the list of work items and the evidence beside it, and says what it left off
and why.

Use made-up data for practice. Everything it writes is one file on this computer.

## What the tool never does

- It never decides that work is finished. A person marks the status and each criterion. The tool holds
  the agenda to that: marked done with one criterion not met is not finished.
- It never puts an item on the agenda without an evidence file that is there, names that item and says
  what can be shown.
- It never decides what matters most. A person gives each item a rank and its minutes.
- It never lets a small item jump ahead of a larger one to fill the time.
- It never hides finished work that cannot be shown. That work has a section of its own.
- It never posts to a tracker, a chat channel or an email, and it contacts nothing.
- It never reads around a line of the list it does not expect. A list it cannot read in full is refused,
  and nothing is written.
- It never prints back a line it refuses, because the line is other people's text. A refusal names the
  item, and often the number of the line. It does name keys and evidence file names. A file name can hold
  only small letters, digits and hyphens, 30 at most, so there is no room in one for a sentence.

## What a person writes

One file, `completed.md`, with every work item of the sprint in it, finished or not, and an `evidence`
folder beside it.

```
# Work items for the sprint review: the shop team

- Team: the shop team
- Sprint: 15
- Time box: 30

## Work items

### WRK-401

- Title: Customers can pay by bank transfer
- Status: done
- Criterion 1: A customer can choose bank transfer at checkout | met
- Criterion 2: The order waits until the payment arrives | met
- Stakeholder rank: 1
- Minutes: 10
- Evidence: evidence/wrk-401-demo.md
```

| Line | What it must be |
|---|---|
| `Team`, `Sprint`, `Time box` | At the top, once each. The time box is a whole number of minutes from 1 to 480 |
| `### WRK-401` | The key: 2 to 6 capital letters, a hyphen, 1 to 6 digits. Each key once |
| `Title` | Plain words, at most 120 characters |
| `Status` | `done`, `in progress` or `not started` |
| `Criterion 1`, `Criterion 2`, ... | At least one, numbered from 1 in order. Each ends in ` \| met` or ` \| not met` |
| `Stakeholder rank` | A whole number from 1 to 999. Lowest comes first. No two items may share one |
| `Minutes` | A whole number from 1 to 480: how long the demonstration takes. An item that is finished and has evidence may not need more than the whole time box |
| `Evidence` | A file in the evidence folder, such as `evidence/wrk-401-demo.md`. The name is small letters, digits and hyphens, at most 30 and not starting with a hyphen, then `.md`. May be left out |

An item marked `done` must have a rank and minutes. Other items may leave them out.

An evidence file is short. It names the item it is evidence for, and says what can be shown:

```
# Evidence

- Item: WRK-401
- Can be shown: An order placed with bank transfer, waiting, then marked paid when the payment is entered.
```

### What may stand in a file, and what is refused

- **Plain characters only** in a title, a criterion, the team and what can be shown: letters without
  accents, digits, spaces, and these marks: `, ' - ( ) : ; / % . ! ?` and nothing else. So a double quote,
  `&`, `+`, `@`, `<`, `_` and any accented letter are refused. Each must hold at least one word. Two
  apostrophes in a row are refused as well, because side by side they look like a double quote.
- **No web address** in a title, the team or what can be shown: anything with `://` in it, or a word that
  starts `www.`. The agenda links nothing but its own evidence files. A bare name such as `corp.example/x`
  is not noticed, because the tool cannot tell it from words with a full stop.
- **Outside the items, only plain words.** A line may be empty, or plain words that start at the left edge.
  Words may be made bold with `**`. A numbered or lettered list written like `1.` or `a)`, a list with
  `-`, an indented line, a second heading or a quotation there is refused. Other list shapes, such as
  `(1)`, are not noticed. Under an item, only its lines may stand.
- **No comment and no code fence** anywhere, because what is inside one cannot be told from what shows.
- **No line twice** under one item, no name the tool does not know, and no space at the end of a value.

In the list, any of these refuses the run. In an evidence file it does not: the item goes to "Done, with no
evidence to show", with a reason. The reason is not always exact: for characters that are not plain, or two
apostrophes, it says the file does not say what can be shown.

## How it decides

Each item goes to exactly one of four groups. The questions are asked in this order:

| Question | If not |
|---|---|
| 1. Is the status `done`? | **Not finished.** The agenda says "In progress" or "Not started" |
| 2. Is every criterion met? | **Not finished.** The agenda says "Marked done, and criterion 3 is not met" |
| 3. Is there an evidence file that is there, names this item and says what can be shown? | **Done, with no evidence to show.** The agenda gives the reason |
| 4. Does it fit the time that is left, in the order of the rank? | **Left out for time** |

What passes all four is on the agenda.

**Partly finished work.** An item marked done with a criterion not met stays off the agenda, whatever its
evidence, rank or minutes. It is named under "Not finished", with the numbers of the criteria not met. An
item in progress is named there the same way. An item not started is named with "Not started" and no more.

**The time box.** Items that passed the first three questions are taken in the order of their rank. Each is
added while it fits. At the first one that does not fit, the agenda stops: that item and every one ranked
after it are left out for time, also one that would have fitted. An item that fits exactly is on. The
unused minutes are written on the agenda, so a person can change a figure and build again. An item that is
finished and has evidence, and needs more minutes than the whole time box, refuses the run: it could never
fit, and every item after it would be left out with it. An item that could not reach the agenda anyway is
not refused for its minutes.

**Evidence that falls short** does not refuse the run. It is a finding about that one item, with one of
these reasons: it links no evidence; the file is not there; the file is not an ordinary text file that can
be read; the file is not in the shape of an evidence file; the file names another item; the file does not
say what can be shown; the file holds a web address.

An evidence folder that is a link, or that the computer will not let the tool open, is another matter, and
so is something named `evidence` that is not a folder: each refuses the run, because nothing true could be
said about any file in it. With no evidence folder at all the run is not refused: every evidence file is
then truly not there.

## How to run it

From this folder, with the folder that holds `completed.md`:

```
python3 -B agenda.py build --folder ../../context/scrum/review
python3 -B agenda.py check --folder ../../context/scrum/review
python3 -B agenda.py --help
```

`build` writes `agenda.md` into the same folder. It opens with a one-line summary, then the time box, the
minutes planned and unused, and the rule of order. Then four sections: the agenda, left out for time, done
with no evidence to show, and not finished. Each agenda item has its minutes, its rank, a link to its
evidence and what can be shown.

In the agenda, the words a person wrote stand inside double quotes: titles, what can be shown, and the
team's name. A person cannot write a double quote, or two apostrophes side by side, so nothing inside can
end the quotation and pass for the tool. Three things a person wrote stand outside the quotes: an item's
key, the sprint number and the name of an evidence file. Each is held to a short, plain shape. Everything
else outside the quotes is the tool's own statement.

The agenda is worked out afresh from the list on every run. So building twice gives the same file, byte for
byte, and the second run says `unchanged`. For the same reason, do not edit `agenda.md` by hand: change the
list or the evidence and build again.

`check` only reads. It looks at the agenda file as it stands, item by item, and prints a line for each:

- whether the item is in the list, marked done, with every criterion met;
- whether its evidence link leads to a file in the evidence folder that is there, names it and says what
  can be shown;
- whether its rank and minutes are the ones in the list.

It then reports a problem if the key of an unfinished item, in capitals or small letters, stands on any
line that is not one of the tool's own lines, if the minutes are more than the time box, if the order does
not follow the rank, if an item jumped ahead of one left out, or if the file does not open with its
summary. When none of these is so, it says nothing about
them. One thing it does say in so many words: that no unfinished item is on the agenda. It says that only
of a file that is exactly as the tool writes it. Last, it compares the whole file with what the list and
the evidence give, which finds any other change made by hand. Other ways of pointing at an unfinished item
are found by that last comparison only: its title, its key with a space for the hyphen, or one of the
tool's own lines moved to another place. Use the check after someone may have edited the agenda, the list
or an evidence file.

| Code | Meaning |
|---|---|
| 0 | Done, or the check found no problem |
| 2 | The check found a problem. Each is printed on a line starting `PROBLEM:` |
| 1 | Refused. A line starting `REFUSED:` says why. When the tool was called in a way it does not know, the ways to call it follow. `check` also ends this way when the list itself is refused, or when the agenda file cannot be read as text |

A refused build writes nothing. The agenda is first written whole under a working name
(`.agenda.md.part`) and only then put in place in one step.

The tool writes `agenda.md` only where it finds nothing, or a file that starts as its own file starts. A
file of that name that someone else wrote, or a link, is refused and left alone. So is a file that already
has the working name: the tool did not make it and does not remove it.

## Limits

What the tool cannot know:

- **Whether the work is really finished.** It takes a person's word for the status and for each criterion.
- **Whether the evidence is true.** It checks that the file is there, names the item and says something
  can be shown. It cannot check that the thing works, or that it can be shown on the day.
- **Whether the rank is what stakeholders care about**, or whether the minutes are enough.
- **What the list said before it was changed.** The agenda is worked out from the files as they are now.

What the tool does not do:

- It does not suggest who should demonstrate an item, and it writes no script of what to show.
- It does not fill unused minutes. With a 30 minute box it can plan 18 and leave 12, when the next item
  by rank needs more than is left.
- It does not check that two evidence files are different, or that an evidence file is recent.
- The check's finding that an item jumped ahead of one left out uses the same sorting as the build. If
  that sorting were wrong about which items have good evidence, this one finding would be wrong with it.
- A file that copies the first three lines of the tool's agenda is taken for the tool's own, and is
  written over.
- Stopping the tool with Ctrl-C ends it with Python's own error text and not with a `REFUSED:` line.
- The summary is always one line. With very many items on the agenda it is a very long line.
- Only the last name in the folder's path is checked for being a link. A folder that sits inside a linked
  folder is used.
- An evidence file that is a second name for a file kept somewhere else (a hard link) is read as an
  ordinary file. The tool cannot tell.
- An evidence file larger than 200,000 bytes, or one saved with Windows line endings, gets the reason "is
  not an ordinary text file that can be read". The reason is not more exact than that.
- For an evidence file that falls short, the check's words can differ from the build's. For a file that is
  a link, the check says "is not there" and the build says "is not an ordinary text file that can be read".
  Both report it; neither is exact.
- `check` changes nothing in any file. It does change the time the computer records for when each file was
  last opened.
- Building again replaces `agenda.md` even when someone has marked that file read-only.
- If the program reading the tool's output stops early, the tool can end with Python's own error text and
  a code that is not in the table above.
- The tests start from the real `completed.md` in `context/scrum/review`. If that file is changed, many
  tests fail although the tool is sound.
- One folder holds one sprint's list. The list and each evidence file may hold at most 200,000 bytes.

The tests are in `tests/test_agenda.py`. Run them from this folder:

```
python3 -B -m unittest tests.test_agenda
```
