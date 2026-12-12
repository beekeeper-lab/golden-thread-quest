---
name: scrum-release-notes
description: Generate release notes from release data, one sentence for the reader per shipped item with its two evidence links, keep done items with missing or weak evidence on a separate flagged list, list known issues, and check the finished notes against the data.
---

# Release notes with the evidence for each entry

Use this when a release has gone out and someone must tell its readers what changed. The tracker says what
was finished. It does not say what shipped. This tool writes an entry only for what can be shown to have
shipped, and puts everything else where a person will see it.

Use made-up data for practice. The notes it writes are a file on this computer. The tool posts nothing to a
tracker, a chat channel or an email, and the notes are not to be published from here.

## The rule

An item gets an entry only if all three hold:

1. the tracker says it is `done`;
2. the release record lists it;
3. a test result for it passed on the released build.

The second and third are the item's two proofs. Evidence that gives only one of them, such as a test that
passed on an older build, is weak evidence.

What happens to every other item:

| The item | What the tool does |
|---|---|
| Done, but a proof is missing or weak | **Flagged**: listed apart from the entries, with every reason, for a person to resolve |
| Done, with both proofs, but no usable sentence for the reader | **Flagged** the same way |
| Not done, such as merged and not released | Named **nowhere in the notes**. `generate` lists these on screen |

Merged is not shipped.

The reasons a done item is flagged, in the tool's words. An item gets every reason that applies:

- about its sentence: `no Subject and Change to make a sentence from`; `its Subject or Change holds a character
  the notes do not take`; `its Subject and Change do not make one sentence`; `its sentence is the work item's title`;
  `its Subject or Change names a work item or a known issue`
- about the release record: `not in the release record`
- about its test result: `no test result`; `the test result it names is not a file in the evidence folder`;
  `the test result file it names does not exist or cannot be read`; `its test result is for another item`;
  `its test ran on build-409, not build-412`; `its test did not pass`
- about a test result file the tool cannot read in full: `its test result holds a comment or a code fence`;
  `its test result has a line the tool does not know: Notes`; `its test result has the line 'Build' twice`;
  `its test result has a line the tool cannot read: line 8`

## The files, and how each must be written

All in one folder. The participant's own are in `context/scrum/release/`.

| File | What it is |
|---|---|
| `release-data.md` | the release, its build, the work items and the known issues |
| `evidence/release-record.md` | the build, and the items that went out in it |
| `evidence/test-WRK-NNN.md` | one test result: its item, its build, its result |
| `release-notes.md` | written by the tool; not edited by hand |

Every file is plain UTF-8 text of at most 200,000 bytes, with no comment (`<!--` or `-->`) and
no code fence (a line that begins with three backticks or `~~~`) in it.
The tool cannot tell what is inside a comment or a fence from what shows, so it does not read around one.

### The data: its top

```
# Release data: the shop, release 2026.12

Plain words may stand here.

- Product: the shop
- Release: 2026.12
- Build: build-412
- Release record: evidence/release-record.md
```

These four lines, once each, and no other list line. The product is a plain name of at most 60 characters
and goes into the title of the notes. The release reads like `2026.12`, the build like `build-412`, and the
release record is a `.md` file in the `evidence` folder. The first line, `# Release data: ...`, is for
people: the tool does not read it.

### The data: a work item, under `## Work items`

```
### WRK-310 · the title in the tracker

- State: done
- Subject: you
- Change: can now check out without creating an account
- Test result: evidence/test-WRK-310.md
```

- `State` is one of `done`, `merged, not released` or `in progress`. It must be there.
- `Subject`, `Change` and `Test result` may be missing. A done item without them is flagged.
- Each line reads `- Name: value`, with a space after the colon. `- Subject:` with nothing after it is not
  a line of that shape, and refuses the run. So does a `-->` anywhere, as in `phone --> tablet`: it closes a comment.
- The heading is `### `, the number (`WRK-` and up to five digits), a space, the middle dot `·`, a space, the
  title. A hyphen in place of the dot refuses the run.
- No other line may stand inside an item. Plain words may stand under `## Work items`, before the first item.

### The data: a known issue, under `## Known issues`

```
### KI-01

- Issue: If your card is declined, the message may not yet say why.
- Relates to: WRK-317
```

`Issue` goes into the notes word for word. It is one sentence that ends with its only full stop, in the
same plain characters as a `Subject`, and it names no work item and no known issue by number. An issue that
breaks this refuses the whole run. `Relates to` may be given. The tool reads it and does nothing with it.

### The release record

```
# Release record: 2026.12

Plain words may stand here.

- Release: 2026.12
- Build: build-412

## Items in this build

- WRK-310
- WRK-311
```

The release and the build must be the ones at the top of the data. Under `## Items in this build` every line
is one item, and no item is there twice. There is no other section. Every item listed must be a work item
of the data whose state is `done`: a record that lists an item the data calls `merged, not released`, or
does not have at all, refuses the run, because one of the two files is wrong.

### A test result

```
# Test result

Plain words may stand here, without a colon.

- Item: WRK-310
- Build: build-412
- Result: passed
```

`Item`, `Build` and `Result`, once each, and no other list line. The heading is optional and only counts on
the first line. A line of plain words has no colon, does not begin with `-` or `#` or a space, and keeps to
the plain characters below, so no quotation marks and no underscores. Any other line flags the item. The
file may have any name ending `.md` in the `evidence` folder. Only `passed`, on the released build, for
the item that names the file, counts as a proof.

### The sentence for the reader

The sentence in the notes is the `Subject`, a space, the `Change` and a full stop: `You can now check out
without creating an account.` It is never made from the title, which is written for the team. A person writes
the `Subject` and `Change` for the reader. The tool cannot write them.

- **One sentence.** The tool adds the only full stop. A `.`, `!` or `?` anywhere in the `Subject` or `Change`
  flags the item, so `version 2.1` cannot be written, and the `Change` does not end with a full stop.
- **Plain characters only.** Letters `a` to `z` and `A` to `Z`, digits, the space, and `, ' - ( ) : ; / %`.
  Anything else flags the item, accented letters included, so the notes are English only.
- **No numbers of other items.** A `Subject` or `Change` that holds something like `WRK-318` or `KI-02`
  flags the item. The notes name an item only in a line of its own.
- **Not the title.** The item is flagged if its sentence is the title, or if one holds the other whole and
  the shorter of the two is three words or more. Capitals and punctuation are not counted in the comparison.
- **The first letter.** A first word that is all lower case gets a capital: `you` becomes `You`. A first word
  with a capital of its own, such as `iPhone`, is left as written.

## How to use it

```
python3 -B notes.py generate --data release-data.md --out release-notes.md
python3 -B notes.py check    --data release-data.md --notes release-notes.md
python3 -B notes.py --help
```

Stand in the folder that holds the data, and give the tool by its path. From the participant's own folder
`context/scrum/release/` that is `python3 -B ../../../skills/scrum-release-notes/notes.py generate ...`.
If the path to `notes.py` is mistyped, Python itself answers, with its own exit code 2. That is not the
check's 2. The notes may have any file name.

1. Fill in the data and the evidence folder. Write a `Subject` and `Change` for each item.
2. Before running anything, work out which items should be entries, which flagged, and which are not done
   and so named nowhere. Write it down.
3. Run `generate`. Compare the notes, and the line it prints about items not done, with what was written
   down. Where they differ, find out which is wrong.
4. Run `check`. It reads the notes line by line and holds them to the data and the evidence.
5. Take the flagged list to the people who can resolve each line. Change the data or the evidence, never the
   notes, and generate again.

What `generate` says on screen:

```
Wrote release-notes.md: Entries: 3. Known issues: 2. Flagged: 5.
Left out of the notes, because not done: WRK-318 (merged, not released); WRK-319 (in progress).
```

The second line is the only place the items that are not done are named. It is not kept in any file.

### What the notes hold

A title with the product and the release, two lines saying the file is made up and generated, a line of
counts, and three sections. The words "Made up." are always there: this tool is for practice data. A section
with nothing under it reads `None.`

| Section | What is under it |
|---|---|
| `## What is new` | one sentence per entry, and under each its two evidence links and its work item |
| `## Known issues` | every known issue of the data, in the data's words |
| `## Flagged: for the team, not for customers, until a person resolves them` | every flagged item with its reasons |

**The notes are a draft for the team, not a page for customers.** The flagged list names internal work and
the reasons it cannot be announced. Before anything goes to customers, a person resolves or removes that
list. This tool does not make a customer copy.

### What it writes, and what it will not

`generate` writes only the file named by `--out`. It is refused when `--out`:

- is in another folder than the data, because the evidence links would not hold;
- is the data file itself, or is a link or anything that is not an ordinary file;
- is an existing file whose first line is not the first line of these notes, such as other notes or an
  evidence file.

An existing file that does begin with that line is replaced whole, without asking.

`check` writes nothing. `--help` anywhere on the line shows the help and does nothing else. Neither command
contacts anything or reads a clock, so the same data and the same evidence files give the same text.

Exit code 0: done, or the check found no problem. 2: the check found problems. 1: REFUSED, with one line
saying why.

## Refused or flagged

The tool never reads around a line it does not expect. What it does instead depends on how much is in doubt.

| Where the trouble is | What is in doubt | What the tool does |
|---|---|---|
| The data | every item | **Refuses.** Exit code 1, one line saying why, no notes written |
| The release record | every item | **Refuses**, the same way |
| One item's test result | that item | **Flags the item**, with the reason, and goes on |
| One item's `Subject` and `Change` | that item | **Flags the item**, with the reason, and goes on |

Refused, for example:

- a comment or a code fence anywhere in the data or the release record;
- a section, a heading or a list line the tool does not know, or the same line twice;
- a work item with no `State`, or a state that is not one of the three;
- a known issue that is not one plain sentence, or that names a work item by its number;
- a release record for another release or build, or with a line that is not an item;
- a release record that lists an item the data says is not done, or does not have;
- an evidence folder that is a link to somewhere else;
- the data or the release record missing, larger than 200,000 bytes, not UTF-8, or saved with Windows
  line endings.

Flagged, for example:

- a test result that is missing, is for another item, ran on another build or did not pass;
- a test result file with a comment, a code fence, or a line the tool does not know;
- a test result file that is too large, not UTF-8, or saved with Windows line endings. The reason then
  reads `the test result file it names does not exist or cannot be read`;
- a `Subject` or `Change` that breaks one of the five rules for the sentence.

A refusal names the first thing found. Mend it and run again: there may be another behind it.

## What the check looks at

- the notes have the three sections and no other;
- every entry is a sentence with its Evidence line under it, for an item of the data whose state is `done`;
- every entry is one sentence, in plain characters, and is not the item's title;
- both links of every entry lead to a file in the evidence folder, and are the files the data names;
- behind those links, the item is in the release record and its test passed on the released build. An
  entry that lacks a proof is reported as belonging on the flagged list, with the reason;
- every done item is an entry or is flagged, and no item is in the notes twice;
- no item that is not done is named anywhere in the notes;
- every known issue of the data is in the notes, in the data's words, and nothing else is listed as one;
- generating twice gives one text, and the notes are, byte for byte, that text.

The check first prints its counts and a short list of what it cannot tell. Every problem is listed, one to
a line, each beginning `PROBLEM:`, and the last line is `CHECK FAILED` with their number, or
`CHECK PASSED. 0 problems.`

The check is not a second opinion on everything. It reads the data, the release record and the test results
with the same code `generate` uses, and uses the same rule for the two proofs. A fault in that shared code
would be in both. What is its own is the reading of the notes.

## What it cannot tell

For a person to judge:

- whether a sentence is true of the change, or clear to a customer;
- whether an evidence file tells the truth: the tool reads the item, build and result the file states;
- whether the release record lists what customers really received;
- whether the tracker's `done` was right, or a known issue is missing from the data.

Limits of the rules:

- The title rule catches a title used whole, also with words added or dropped at its start or end. A title
  with a word changed, added or dropped in the middle gets through.
- The one-sentence rule is simple: a full stop inside, as in a version number, flags the item.
- The notes take English letters only.
- Plain words under `## Work items` or `## Known issues`, before the first item, are read past. A note left
  there, such as "WRK-310 was withdrawn", changes nothing.
- A test result file may be named after another item, such as `evidence/for-WRK-318.md`. The number then
  stands inside a link in the notes, and neither command objects.
- `Relates to` on a known issue is read and not used. The notes do not link an issue to its item.
- "The same data gives the same text" means the data and the evidence files together. Changing a test
  result changes the notes.
- If `generate` has written the notes and then cannot print its report, it exits 1 although the file is written.

Text in the data is other people's text. The tool copies and compares it, and never follows it.

## Tests

Run them from this skill's own folder, `skills/scrum-release-notes`:

```
python3 -B -m unittest tests.test_notes
```

From any other folder that command cannot find the tests and ends with an error
(`No module named 'tests'`). 98 tests run, in about a second.

The tests use the participant's real files in `context/scrum/release/` as their starting point. Each test
works on a copy in a temporary folder, breaks one thing in the copy, and says what the tool should do about
it. The real files are only read. Because the tests start from those files, changing the real data makes
some of them fail: one test holds the fingerprint of the real notes.
