---
name: scrum-retro-follow-through
description: Carry retrospective actions from one retrospective to the next without making a second copy of any, give each a stable key a person chose, hold completed actions to evidence and dropped actions to who dropped them, count how many retrospectives each has survived, and stop to ask a person when a new action looks like an old one.
---

# Retrospective actions carried forward, each one once

Use this when a team has held more than one retrospective and wants to know what became of the actions it
agreed. Without a record, the same improvement is agreed again in new words, and nobody sees that it is the
third time. This tool keeps one ledger of every action and one report on the latest retrospective.

Use made-up data for practice. Everything it writes is a file on this computer.

## What the tool never does

- It never decides that two actions are the same. A person says so, in one line. When a new action looks
  like an old one and nobody has said, the tool stops and asks.
- It never marks an action completed without a file of evidence that names that action and says what was
  done.
- It never reads silence as an ending. An action nobody mentioned stays open, and the silence is counted.
- It never posts to a tracker, a chat channel or an email, and it contacts nothing.
- It never reads around a line it does not expect. A file it cannot read in full is refused, and nothing
  is written.
- It never prints back a line it refuses, because the line is other people's text. A refusal names the
  file, and the number of the line or the key of the action. It does name keys and evidence file names,
  which can hold only letters, digits, hyphens, dots and underscores, and a shared word of at most 20
  letters.

## What a person writes

One file for each retrospective, in one folder: `retro-01.md`, `retro-02.md` and so on, numbered from 01
with none missing. The tool reads these and never changes them.

```
# Retrospective 3: the shop team

- Team: the shop team
- Retrospective: 3
- Sprint: 14

## Actions

### flaky-tests

- Said: Quarantine the tests that fail at random
- Kind: carried
- Status: completed
- Evidence: evidence/flaky-tests-done.md

### standup-length

- Said: Keep the daily standup under 15 minutes
- Kind: carried
- Status: dropped
- Dropped by: the Scrum Master
- Reason: The team now meets as two smaller groups, and neither standup runs long.

### pair-rota

- Said: Rotate pairs every week
- Kind: new
- Status: open
```

The three lines at the top are all needed, and the number must agree with the file's name. Every file in
the folder must be of the same team. The first line may be a title starting `# `; the tool does not compare
it with anything.

Each action starts with `### ` and its **key**. The key is the action's name for as long as it lives. A
person chooses it once, and it does not depend on how the action is worded: the words may change at every
retrospective and the key stays. A key is 2 to 40 characters: small letters, digits and hyphens, starting
with a letter. In the ledger the tool also gives each action a number, such as `A-001`, in the order the
actions first appeared.

Under the key, three lines are always needed. The lines of one action may stand in any order.

| Line | What it holds |
|---|---|
| `- Said:` | The action in the team's words at this retrospective, in plain characters, at most 200 |
| `- Kind:` | `new` the first time, `carried` every time after |
| `- Status:` | `open`, `completed` or `dropped` |

Some lines are needed only in some cases:

| When | Lines needed |
|---|---|
| Status is `completed` | `- Evidence:` naming a file in the `evidence` folder, such as `evidence/flaky-tests-done.md` |
| Status is `dropped` | `- Dropped by:` and `- Reason:`. Write `unknown` when nobody knows. A missing line is refused |
| Kind is `new`, and it is an open action in new words | `- Same as:` and the key of that action |
| Kind is `new`, and it is a closed action come back | `- Comes back from:` and the key of the closed action |
| Kind is `new`, and it only looks like an old action | `- Not the same as:` and the key, or several keys with `, ` between |

`Evidence` is refused on an action that is not completed, and `Dropped by` and `Reason` on one that is not
dropped. `Same as`, `Comes back from` and `Not the same as` are refused on a carried action. `Same as`
stands alone: it is refused beside either of the other two.

Every answer must hold at least one word, which here means two letters together. `Dropped by: .` or
`Reason: -` is refused, and so is a `Said` or a `Done` of that kind. So is a single letter or a bare number:
write `unknown`, or a word more.

An evidence file is short. It names the action it is evidence for, and says what was done:

```
# Evidence

- Action: flaky-tests
- Done: The 14 tests that failed at random were moved to a quarantine job on 3 March.
```

The evidence must name the action as the ledger knows it. For an action written under a new name with
`Same as: review-wait`, the evidence says `- Action: review-wait`. Evidence that names another action is
refused. So is an action spoken of twice in one retrospective, a `carried` action that no earlier
retrospective has, and a `new` action under a key that exists.

### What may stand in a file, and what is refused

The tool is strict so that nothing is passed over in silence. These are the refusals a first-time writer is
most likely to meet:

- **Plain characters only** in everything a person writes: the letters a to z in either case, digits,
  spaces, and these marks: `, ' - ( ) : ; / % . ! ?` and nothing else. So a double quote, `&`, `+`, `@`,
  `_` and any accented letter are refused.
- **Outside the actions, only plain words.** Above the first action and among the top lines, a line may be
  empty, or plain words that start at the left edge. Words may be made bold with `**`. A numbered or lettered
  list written like `1.` or `a)`, a list with `-`, an indented line, a second heading or a quotation there
  is refused. Other list shapes, such as `(1)`, are not noticed, and a sentence that starts with one letter
  and a full stop is refused although it is no list. So is a line that starts like one of the tool's own
  lines without its `- `, such as `Sprint: 14`. Under an action, only its lines may stand.
- **No comment and no code fence** anywhere in a file, because what is inside one cannot be told from what
  shows.
- **No space or unseen character** at the start or end of a value.
- **In an evidence file**, besides the two lines, only plain words without a colon.
- **File names.** Any file or folder in the folder whose name starts with `retro`, in small letters or
  capitals, must be a retrospective
  named like `retro-04.md`. A template or a photo folder with such a name is refused; give it another name.
- **Windows line endings** are refused.
- **Sizes.** A team's name is at most 60 characters, a sprint is a number of at most 4 digits, and each of
  `Said`, `Dropped by`, `Reason` and `Done` is at most 200 characters.

## How to run it

From this folder, with the folder that holds the retrospective files:

```
python3 -B retro.py reconcile --folder ../../context/scrum/retro
python3 -B retro.py check     --folder ../../context/scrum/retro
python3 -B retro.py --help
```

`reconcile` reads every retrospective in order and writes two files into the same folder:

| File | What it holds |
|---|---|
| `action-ledger.md` | Every action once, across all the retrospectives: its key and number, its status, when it was first seen and last mentioned, how many retrospectives it has survived, each different wording, the evidence with what it says was done and a fingerprint of the evidence file if completed, who dropped it and why if dropped, and the closed action it came back from if it did |
| `reconciliation.md` | Where each action stands at the latest retrospective, each in exactly one of five groups: carried over and still open, completed, dropped, newly created, closed before. Each line gives the reason and the count survived |

An action that was created and closed at the same retrospective is listed under its outcome, completed or
dropped, and its line says it was also created there.

In both files, the words a person wrote stand inside double quotes: `- Reason: "unknown"`. That covers
what was said, who dropped an action and why, what the evidence says, and the team's name. Whatever is
outside the quotes is the tool's own statement. A person cannot write a double quote, so nothing inside can
end the quotation and pass for the tool. Keys and evidence file names are not quoted: they are names a
person chose, and can hold only letters, digits, hyphens, dots and underscores.

The fingerprint is a short code worked out from the whole evidence file. Change one letter anywhere in the
file and the code changes, so `check` notices evidence that was altered after the run.

The ledger ends with everything a person decided, at every retrospective. The report ends with what was
decided at the latest one.

The two files are worked out afresh from the retrospective files on every run. Nothing is added to what was
there. So running it twice gives the same two files, byte for byte, and the second run says `unchanged`.
For the same reason, do not edit the two files by hand: change a retrospective file and run it again.

`check` only reads. It says whether the two files are still what the retrospective files and their
evidence give, and whether any key stands twice in the ledger. Use it after someone may have edited a file
by hand, changed an evidence file, or added a retrospective without running `reconcile`.

What the exit code means:

| Code | Meaning |
|---|---|
| 0 | Done, or the check found no problem |
| 2 | The check found a problem. Each is printed on a line starting `PROBLEM:` |
| 1 | Refused. A line starting `REFUSED:` says why. When the tool was called in a way it does not know, the ways to call it follow. `check` also ends this way, and not with 2, when a file cannot be read at all: an evidence file that is gone or that no longer names the action, or a written file with Windows line endings |

A refused run writes nothing, with one exception the tool cannot rule out. Both files are first written
whole under working names (`.action-ledger.md.part` and `.reconciliation.md.part`) and only then put in
place. If the computer lets the first be put in place and not the second, the tool says exactly that and
asks for another run, which repairs it.

The tool writes the two files, and only where it finds nothing or a file that starts as its own files
start. A file of that name that someone else wrote, or a link, is refused and left alone. So is a file that
already has one of the two working names: the tool did not make it and does not remove it.

## When it stops and asks

Two actions can be one action in different words. "Improve the build time" and "Make the build faster" are.
"Improve the build time" and "Build a dashboard for the support team" are not, though both say "build". A
tool cannot tell these apart, so this one does not try. It notices a likeness and leaves the judgement to a
person.

The rule for noticing is simple on purpose. A new action looks like an action of an earlier retrospective
when either of these holds, capitals ignored:

- the two share **one word** of four letters or more that is not a common word; or
- the two say **the very same words**, however short or common the words are. This also holds between two
  new actions of the same retrospective.

Every wording the old action has had counts, and so does a new wording given to it at this retrospective,
wherever in the file it stands. The common words are a short list in the tool: `make`,
`keep`, `team`, `every`, `with` and others like them.

When that happens and nobody has answered, the run is refused. Most often the tool names two answers. It
prints this on one line; it is broken in two here to fit the page:

```
REFUSED: retro-04.md: quick-standup looks like standup-length (both say 'standup'). A person decides:
write 'Comes back from: standup-length' or 'Not the same as: standup-length' under it
```

The person adds one line under the new action and runs it again. The tool names only an answer it will
then accept, so what it names depends on the old action:

| The old action | What the tool names |
|---|---|
| Open, and not written at this retrospective | `Same as` or `Not the same as` |
| Open, and already written at this retrospective | `Not the same as`, or take one out |
| Closed at an earlier retrospective, and not come back since | `Comes back from` or `Not the same as` |
| Closed at this retrospective | `Not the same as`, or take it out |
| Closed, and already come back as another action | The same four, about the action it came back as |

The second row is what the real files give. If the answer under `support-dashboard` is taken out of
retrospective 3, `Same as: build-time` is not named, because `ci-speed` already continues `build-time`
in that file and one action is written once:

```
REFUSED: retro-03.md: support-dashboard looks like build-time (both say 'build'), and build-time is
already written at this retrospective. One action is written once: take one out, or write
'Not the same as: build-time' under it
```

| The line | What the tool then does |
|---|---|
| `- Same as: build-time` | Makes no new action. The new words are added to `build-time` in the ledger, with a note that a person linked them. The name the words were written under is kept aside and may not be used as a key later. Only for an open action |
| `- Comes back from: retro-timebox` | Makes a new action under its own key, with its own count from 1, and records which closed action it is. The closed action stays as it was, with its evidence. Only for an action closed at an earlier retrospective, and only once: a second one is refused. It is pointed to `Same as` while the action that came back is open and not written at this retrospective, to `Comes back from` that action once it was closed at an earlier retrospective, and otherwise told to take one out |
| `- Not the same as: build-time` | Makes the new action under its own key, and records that a person judged the two different |

The answer is written into the ledger and into the report of that retrospective, under "Decided by a
person", so the judgement can be seen and questioned later. `Not the same as` may also be written where
the tool saw no likeness; it is recorded all the same. Between two new actions of one retrospective, the
line may stand under either of them, whichever is written first.

What the rule does not do:

- For a shared word, it does not compare two new actions of the same retrospective with each other. Only
  the very same words stop those.
- It asks only about new actions. A carried action that is reworded into the exact words of another action
  is not stopped: its key already says which action it is.
- It will stop sometimes when the two are plainly different. That is the price of one shared word, and the
  answer costs one line.
- It matches whole words only. "pair" and "pairs", or "test" and "tests", are different words to it.
- It will miss two actions that mean the same and share no word, such as "Make CI faster" and "Speed up the
  pipeline". Nothing here catches that. A person reading the ledger has to.

## What "survived" means

An action has survived a retrospective if it existed at that retrospective and was still open when the
retrospective ended. The retrospective that created it counts, if the action was still open at its end.

| What happened | Survived |
|---|---|
| Created at retrospective 1, still open after retrospective 3 | 3 |
| Created at retrospective 1, completed at retrospective 2 | 1 |
| Created at retrospective 1, not mentioned at 2, dropped at 3 | 2 |
| Created at retrospective 3, still open | 1 |
| Created and completed at retrospective 3 | 0 |

The count stops when an action is completed or dropped, and a closed action stays closed. If the same work
comes back later, it is a new action that says `Comes back from` and the old key.

A retrospective at which nobody mentioned an open action still counts, because the action was still there
and still not done. The ledger lists those retrospectives under `Not mentioned at`, and the report gives
their number beside the count: `Survived 2 retrospectives, not mentioned at 1.`

The two numbers are meant to be read together. A high count with no silence is an action the team keeps
choosing and not finishing. A high count that is mostly silence is an action the team has forgotten. They
need different conversations, and the tool starts neither: it only makes the numbers visible.

## Limits

What the tool cannot know:

- **Whether the evidence is true.** It checks that the file exists, names the action and says something was
  done, and it copies that sentence into the ledger for people to read. It cannot check that the thing was
  done. A person who writes a false evidence file gets a completed action.
- **Whether "Dropped by" is true**, or whether "unknown" was written to avoid asking.
- **Whether two actions with no shared word are the same.** See "When it stops and asks".
- **Whether a key was used for the right action.** If someone carries an action under another action's key,
  the tool takes their word.
- **What the retrospective files said before.** The ledger is worked out from the files as they are now. If
  someone changes an old retrospective file, the ledger changes with it and keeps no trace. Version control
  keeps that history; the tool does not.

What the tool does not do:

- An action written `Same as` one action is not also asked about other actions it may look like.
- Wordings are compared letter for letter, so the same words with a capital changed count as a new wording.
- A key cannot be renamed, and a closed action cannot be opened again. Work that returns is a new action.
- It does not flag an action that is carried again and again with no change, beyond showing its count.
- It does not link actions to sprint measures such as velocity.
- It does not check that sprint numbers go upward, or that a title agrees with the lines under it.
- A file in the folder whose name does not start with `retro`, such as `sprint-retro-04.md`, is not read
  and not mentioned.
- A file that copies the first three lines of one of the tool's own files is taken for the tool's own, and
  is written over.
- Stopping the tool with Ctrl-C, or cutting off what it prints, ends it with Python's own error text and
  not with a `REFUSED:` line. Its working files are still removed.
- The likeness check compares every new action with every earlier one, so a folder with several thousand
  actions takes many seconds.
- On a computer that does not tell capitals apart in file names, `evidence/FLAKY-tests-done.md` finds
  `evidence/flaky-tests-done.md`, and the ledger cites the name as it was written.
- One folder holds one team, at most 99 retrospectives, each file a person writes at most 200,000 bytes,
  and each file the tool writes at most 2,000,000 bytes. A ledger that would be larger is refused before
  anything is written.
- The list of common words is English.

The tests are in `tests/test_retro.py`. Run them from this folder:

```
python3 -B -m unittest tests.test_retro
```
