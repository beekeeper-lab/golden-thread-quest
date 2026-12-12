# Proof: Generate Release Notes and Flag Evidence Gaps

Quest `scrum-release-notes`. Everything here is made up: the shop, its release, the work items, the builds
and the test results. Nothing was posted to a tracker, a chat channel or an email, and the notes were not
published anywhere. They are a file in this repository.

In this proof "I" is the participant, for the participant's own choices and the reflection. The work at the
keyboard was done by an AI assistant, called "the assistant" here, one small step at a time, with each step
shown to the participant and agreed before the next. "By hand" means without the tool.

## Approach

The quest's warning is that merged is not shipped. A tracker says what was finished. It does not say what
went out. So the work started from one question: what would have to be true before a line may appear in
release notes that customers read?

The order of work was:

1. Choose the rule for an entry, and what counts as weak evidence.
2. Write made-up release data with ten work items, built so that each way of falling short appears once.
3. Work out by hand which items should be entries, which flagged and which left out.
4. Only then build the tool, and compare its first output with the by-hand answer.
5. Break copies of the notes on purpose, agreeing by hand what the check should say before each run.
6. Plant deliberate faults in copies of the tool, to see whether the tests would notice a broken tool.

## The choices I made

**The setting.** A made-up shop that is adding guest checkout. I chose it from the settings the assistant
offered.

**The rule for an entry: two proofs.** An item gets an entry only when it is done in the tracker and has both
of these:

- the release record lists it, which shows it went out;
- a test result for it passed on the released build, which shows it works in what went out.

Anything less is flagged and kept out of the entries.

**How a sentence is made.** I first preferred that the tool write each sentence from the work item's title.
The assistant set out the drawbacks: a title is written for the team, criterion 3 forbids reusing it, and a
tool cannot reliably turn team words into a customer's words. I chose a third way instead. A person writes
two short fields for each item, a `Subject` and a `Change`, and the tool joins them into one sentence. The
tool never reads the title to make a sentence. It reads it only to refuse a sentence that repeats it.

**The ten work items.** I agreed the cast before any tool existed: three sound items, five done items each
falling short in a different way, one merged and not released, and one still in progress.

## What counted as weak evidence

An entry needs two proofs: the item went out, and it works in what went out. **Weak evidence is evidence that
shows only one of the two, or shows it about something other than the released build.** It is real evidence.
It is just not evidence for the claim the notes would make.

In the data the plain case is WRK-316. The tracker says done. The release record lists it. Its test passed.
But the test ran on build-398, and the build that was released is build-412. The pass is about an older build.

Missing evidence is the simpler case: the proof is not there at all. The data holds three of those.

| Item | What it has | What it lacks | Kind |
|---|---|---|---|
| WRK-314 | done; a test that passed, on build-409 | the release record does not list it; no test on build-412 | missing and weak |
| WRK-315 | done; in the release record | no test result at all | missing |
| WRK-316 | done; in the release record; a test that passed, on build-398 | a test on build-412 | weak |
| WRK-317 | done; in the release record; names a test result file | the file it names is not there | missing |
| WRK-320 | done; in the release record; a test that passed on build-412 | no `Subject` and `Change`, so no sentence for the reader | not about evidence |

WRK-320 is on the flagged list for a different reason. Its evidence is sound. Nobody has written what changed
for the reader, and the tool will not make a sentence from the title, so a person has to.

## One entry moved to the flagged list: WRK-314

WRK-314 is "Fix null phone crash in ReceiptMailer". On the tracker's word alone it would be in the notes: its
state is done, a customer's sentence was written for it ("Your receipt now arrives even if you gave no phone
number."), and it has a test result that says passed.

It was moved to the flagged list for two reasons, and the notes give both:

```
- WRK-314: not in the release record; its test ran on build-409, not build-412
```

- **It is not in the release record.** The record of build-412 lists seven items, and WRK-314 is not one of
  them. Done in the tracker, it did not go out in this release.
- **Its test is about another build.** The pass is on build-409, not the released build-412.

This is the quest's own case. Telling customers their receipt now arrives, when the fix is not in what they
have, would be worse than saying nothing. On the flagged list a person sees it and can find out which is
wrong: the tracker, the release record, or the release.

## By-hand answers, agreed before each run

Before the tool existed, the participant and the assistant worked out by hand where each of the ten items
belonged. The tool's first output was then held against it.

| | By hand | The tool's first output |
|---|---|---|
| Entries | 3 (WRK-310, WRK-311, WRK-312) | 3, the same items |
| Flagged | 5 (WRK-314, WRK-315, WRK-316, WRK-317, WRK-320) | 5, the same items |
| Not done, so not announced | 2 (WRK-318 merged, not released; WRK-319 in progress) | 2, the same items |
| Known issues | 2 (KI-01, KI-02) | 2, the same |

At that time the notes named the two items that were not done at their end, under a heading "Left out". That
section was later taken out, so that those items are named nowhere in the notes. The reason is under "What the
independent readers changed" below. The four counts above are the same today.

The same was done for the check. A check that passes on good notes shows little, so copies of the notes, the
data and the evidence were broken on purpose. For each copy the number of problems the check should report
was agreed by hand first, and only then was the check run.

| What was done to the copy | Agreed by hand | First run | What followed | In the log today |
|---|---|---|---|---|
| an entry added for WRK-318, merged, not released | 3 problems | 3 | nothing to repair | Copy 1: 2 |
| an evidence file removed | 2 | 2 | nothing to repair | Copy 3: 2 |
| WRK-316, weak evidence, moved into the entries | 2 | **1** | the check was repaired | Copy 5: 2 |
| a known issue deleted from the notes | 2 | **3** | the check was tidied | Copy 9: 2 |
| an entry replaced by its title | 2 | 2 | nothing to repair | Copy 11: 2 |
| a second sentence added to an entry | 2 | 2 | nothing to repair | Copy 12: 2 |

The first row gives 2 problems today where 3 were agreed and found at the time. The third problem was that
WRK-318 stood both in an entry and under "Left out". With that section gone from the notes, that problem cannot
arise, and the 2 that remain are the ones the log prints.

Twice the tool and the by-hand answer differed, and both times the by-hand answer stood and the tool changed.

- **The third row.** The check noticed the notes had been changed but did not say that WRK-316's test was on an older
  build. It followed each link to a file and was content that the file was there. For criterion 4 that is
  the case that matters most. A test was written that expected the named problem and was seen to fail. Then
  the check was changed to open the evidence behind each entry and hold it to both proofs.
- **The fourth row.** The check caught the deleted known issue but reported it twice, in two wordings, so its count of
  problems was higher than the number of real problems. Two tests were written and seen to fail. Then the
  check was changed to name a missing issue once and to quote a line that matches no issue of the data.

All six, and thirteen more, are run afresh each time `logs/notes-check.txt` is made. Part 3 of that log prints,
for each of the 19, the exit code and every line the tool gave, and says whether they are the ones expected.
The log cannot show that an answer was agreed before a run. That rests on my word and the assistant's.

## What the independent readers changed

Three separate AI readers read the work, each on its own copy, with no knowledge of how it was made. None was
a person. The first tried to break the tool. The second read the evidence as a reviewer would. The third used
the tool from the skill page alone. The assistant ran each finding again before telling me about it. What each
found, and what was done, is in `logs/independent-read.txt`.

The findings that needed a decision were put to me one at a time, with a small example of each road. These are
the choices I made.

| The question | What I chose | What it means |
|---|---|---|
| A test result file holds something the tool does not expect. Stop the run, or flag the item? | Flag the item | One doubtful file costs one entry, not the whole release |
| Which characters may a sentence hold? | Only a list of plain ones | Look-alike letters and hidden marks cannot pass. The cost: the notes are English only |
| The notes named the two items that were not done, under "Left out". Keep that? | Take it out | The quest asks that no such item appears. They are now named nowhere in the notes, and listed on screen |
| The notes always said "the shop". Where should the product name come from? | From the data | The data has a `Product` line |
| A known issue names a work item by its number. Copy it into the notes? | Refuse | The notes name an item only in a line of its own |
| The release record lists an item the data says is not done. Go on? | Refuse | One of the two files is wrong, and a person finds out which |

One principle came out of the first reader's findings and was kept through the rest: the tool does not read
around a line it does not expect. Where the doubt touches every item (the data, the release record), it
refuses. Where it touches one item (a test result, a sentence), it flags that item.

## The acceptance criteria, by number

Each criterion is followed by a line copied from `logs/notes-check.txt`, part 2. That part is the script's own
reading of the files, not the tool's. What it shares with the tool is said at its head.

**1. Every entry is a completed work item.** Met. The three entries are WRK-310, WRK-311 and WRK-312, and the
data gives each the state `done`.

```
Criterion 1. Every entry is a completed work item: 3 entries, 3 of them 'done' in the data (WRK-310, WRK-311, WRK-312). Holds.
```

**2. Every entry links evidence that exists.** Met. Each entry links the release record and its own test result.
The log follows all six links to a file.

```
Criterion 2. Every entry links evidence that exists: 6 links; 3 of 3 entries link the release record and their own test result, both files in the evidence folder. Holds.
```

**3. No entry reuses its internal title; each is worded for the reader.** Met. The log prints each title beside
its sentence, so the two can be compared by eye.

```
Criterion 3. No entry reuses its work item's title: 3 entries, 0 the same as the title. Holds.
```

"Worded for the reader" is a person's judgement. The log shows the sentence is not the title. It cannot show the
sentence is clear. A title with a word changed in the middle would also pass this line.

**4. Entries with missing or weak evidence are flagged and kept out of the main notes.** Met. Four done items
lack a proof. All four are on the flagged list and none is an entry. WRK-320 is flagged too, for want of a
sentence.

```
Criterion 4. Missing or weak evidence is flagged and kept out of the main notes: 4 done items lack a proof, 4 of them are on the flagged list, 0 of them are entries. Holds.
```

**5. Known issues are listed separately and not omitted.** Met. Both known issues of the data are under their
own heading, in the data's words, and nothing else is.

```
Criterion 5. Known issues are listed separately and not omitted: 2 in the data, 2 of them under the notes' own 'Known issues' heading in the data's words (KI-01, KI-02), 0 other lines there. Holds.
```

**6. Generating twice from the same data gives the same text.** Met. The log generates twice and prints three
fingerprints: both runs and the real notes. A fingerprint (sha256) is a short code worked out from a file's
every byte, so equal fingerprints mean equal text.

```
Criterion 6. Generating twice from the same data gives the same text: 2 fresh runs of the generator, both the same text, and the same as the real notes. Holds.
```

**7. Each entry says what changed for the reader in one sentence.** Met. Each of the three entries is exactly
one sentence.

```
Criterion 7. Each entry says what changed in one sentence: 3 entries, 3 of exactly one sentence. Holds.
```

"What changed for the reader" is again a person's judgement. The log counts sentences. The sentences are in
`release-notes.md` to be read.

The quest also asks the check log to show four things. Two are criteria 2 and 6 above. The other two are that
no unfinished or merged-but-unreleased item appears, and that flagged entries are listed apart:

```
Merged is not shipped. 2 items are not done (WRK-318, merged, not released; WRK-319, in progress): 0 of them are named anywhere in the notes. Holds.
Flagged entries are listed apart: 5 flagged, under their own heading, 0 of them also an entry. Holds.
```

## How the tool was tested

| What | Result | Where |
|---|---|---|
| The tool's tests, on Python 3.9.6 and on Python 3.15.2 | 98 tests ran on each, and all passed | `logs/tests.txt` |
| Deliberate faults planted in a copy of the tool, one at a time | 79 planted, 79 noticed by at least one test | `logs/planted-bugs.txt` |
| Broken copies of the notes, the data and the evidence | 19 copies, each answered as expected | `logs/notes-check.txt`, part 3 |
| Three independent AI readers | 12 findings, 16 findings, and 3 faults with about ten loose sentences in the skill page. Each repaired, reworded or stated as a limit | `logs/independent-read.txt` |

Each repair began with a test that was seen to fail first. Each log is written by a script in `scripts/`, and
`--dry` prints the same text without writing, so a log can be made again and compared.

What the planted faults do and do not show:

- 50 of the 79 are noticed by exactly one test. For those rules one test is the only guard.
- The assistant chose the faults, one for each rule it could find in the tool. A rule it did not think of has
  no fault and may have no test.
- Three rules have no fault planted: the limit on a file's size, which the tool checks in two places; the case
  of a title with nothing to compare; and the check's line for two runs that differ.
- The faults were planted under Python 3.9.6 only.

## What could not be done, and the limits

**Not checkable from these files.** Nothing here can show:

- that a sentence in the notes is true of the change, or clear to a customer. The data is made up;
- that an evidence file tells the truth. The tool reads the item, the build and the result a file states;
- that the release record lists what customers received, or that the tracker's `done` was right;
- that the by-hand answers were agreed before each run. The files show the answers, not the order.

**The data is thin in places.** Every real test result says `passed`. A failed result, and a result for another
item, exist only in tests and broken copies. One item is merged and one unfinished. Criteria 3 and 7 are met
by sentences a person wrote: the tool joins a `Subject` and a `Change`, and cannot write either.

**Limits of the rules.**

- A title with a word changed, added or dropped in the middle passes the title rule.
- A full stop inside a sentence, as in a version number, flags the item.
- The notes take plain English letters only.
- Several changes joined into one sentence with ";" or ", and" count as one sentence.
- Plain words under a section heading of the data, before the first item, are read past.
- A test result file may be named after another item, and neither command objects.
- `Relates to` on a known issue is read and not used.
- If the tool has written the notes and then cannot print its report, it exits 1 although the file is written.

**The notes are a draft for the team.** The entries are worded for customers, but the file also holds the
flagged list, with internal numbers and builds, because the quest asks for that list in the file. It is not a
page to send to customers as it stands. The tool makes no customer copy.

**Not tried.** A hard link named as the output file. Swapping the output file at the moment of writing.
Another computer. No person has read the tool or the notes.

**Stretch goals.** Neither was done. The notes are not grouped by audience, and they do not show what changed
since a previous release.

## Sensitive values

There are none. The shop, the release, the work items, the builds and the test results are made up. No
credential was needed or used: the tool reads and writes files in one folder and contacts nothing. The files
of this attempt hold no personal name, email address, login or home-folder path. `logs/secret-scan.txt` is
the scan of every file handed in, with the list of files scanned.

## Mistakes made and corrected

These are the assistant's mistakes. Each was said to me when it was found, and none was changed quietly.

- **The check passed weak evidence.** It followed each link to a file and was content that the file was there.
  Found by a by-hand answer, as told above. This was the mistake that mattered most.
- **The product name was written into the tool.** Every notes file was titled "the shop". No test caught it,
  because every test starts from the shop's data. Found by the third reader.
- **The tool and the script that checks it shared a hole.** Both counted any line of the release record as a
  released item. Found by the first and second readers.
- **Claims of independence that were not wholly true**, in the tool's own comment and in the check log. Both
  now say what they share with the generator.
- **Three planted faults did not do what their labels said, and "20 of 20" read as full cover.** Found by the
  second reader. The list was remade with one fault for each rule.
- **A repair broke the real data.** A rule against stray lines was written too widely and refused the plain
  words under a heading of the data: 37 of 40 tests failed. The rule was narrowed.
- **Wrong numbers told to me.** "Ten broken copies" when the log had twelve. A count of 36 tests that was
  really 32, inflated by the way two test classes were written.
- **A log with the home-folder path in it.** The first tests log held two warning lines from Python with the
  path. It was saved again without them, and is now written by a script that starts Python another way.
- **Tests of mine that were wrong.** One did not guard the rule it was named for. One forbade the word
  "REFUSED" anywhere in the help, which rightly explains that word. One expected "line 7" where the line is 3.
- **Sentences in the skill page that were false.** That any file with Windows line endings refuses the run,
  and that a title with a word added at its end passes the title rule. Each was found by trying it.
- **A reason guessed for me.** A draft of this proof said why I chose the shop. I had given no reason, and
  the words were cut.

## Reflection

*Which kind of evidence would you least want to rely on, and why?*

The evidence I would least want to rely on is a test that passed on an older build. A code change made after
that build could have brought about a new failure, so the pass says nothing certain about the build that was
released.

