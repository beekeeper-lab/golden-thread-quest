# Proof: Build a Demonstration Agenda from Completed, Evidenced Outcomes

Quest `scrum-review-agenda`. Everything here is made up: the team, its sprint, its ten work items and their
evidence files. Nothing was posted to a tracker, a chat channel or an email, and no real system is linked.

In this proof "I" is the participant, for the participant's own choices and the reflection. The work at the
keyboard was done by an AI assistant, called "the assistant" here, one small step at a time, with each step
shown to the participant and agreed before the next. "By hand" means without the tool.

## Approach

The quest's mission is that only finished work with evidence is on the agenda, and that finished work with
no evidence is listed apart and not hidden. So the work started from four questions: what does "finished"
mean, what counts as evidence, who gives the order, and what happens when the time runs out?

The order of work was:

1. Decide the answers to those four questions, and who writes which file.
2. Write a made-up list of ten work items, built so that each case appears once: finished with evidence,
   finished and too long for the time left, finished with no evidence in three different ways, marked done
   with a criterion not met, in progress, and not started.
3. Work out by hand what the agenda should say for each of the ten items.
4. Only then build the tool, in four parts, and compare what it writes with the by-hand answer.
5. Build a check that reads the agenda file as it stands, item by item.
6. Change copies of the files on purpose, agreeing by hand what should happen before each run.
7. Plant deliberate faults in copies of the tool, to see whether the tests would notice a broken tool.
8. Have three fresh readers look for faults, and repair what they found.

The tool is `participant/skills/scrum-review-agenda/agenda.py`. A person writes
`participant/context/scrum/review/completed.md` and the files in the `evidence` folder beside it. The tool
writes `participant/context/scrum/review/agenda.md` and nothing else.

## How a partly finished item was treated

I chose that "finished" means two things together: the status says done, and every acceptance criterion is
met. One without the other is not finished.

WRK-408, "Customers can track a delivery", is the partly finished item in this list. It is marked done, and
its third criterion is not met. I treat it as not finished.

It stays off the agenda, whatever its evidence, its rank or its minutes. It even has an evidence file, and
that makes no difference.

It is not hidden either. The agenda names it under "Not finished, so not on the agenda", with the reason, so
nobody at the review has to wonder where it went.

The line for it in `participant/context/scrum/review/agenda.md`:

```
- WRK-408 "Customers can track a delivery". Marked done, and criterion 3 is not met.
```

In one of the changed copies WRK-408 was typed onto the agenda by hand, as a third item, to see whether the
check would notice. From `logs/agenda-check.txt`, copy 1:

```
PROBLEM: WRK-408 is on the agenda and is not finished: marked done, and criterion 3 is not met
```

WRK-409 is partly finished in another sense: it is in progress, with one criterion of three met. It is
treated the same way, and its line reads "In progress. Criteria 2 and 3 are not met."

## The choices I made

**What counts as evidence.** I chose that an evidence file counts only if it is there, names its item, and
says what can be shown. A link to a file that is missing, or that was written for another item, is not
evidence. Such an item is not dropped: it goes to its own section, "Done, with no evidence to show", with the
reason. Done with no evidence is a finding, and I wanted it in plain sight.

**Who gives the order.** I chose that a person gives each item a stakeholder rank, and that no two items may
share one. The tool does not decide what matters most. If a rank is missing from a done item, the tool
refuses the list and does not guess.

**When the time runs out.** I chose that the agenda stops at the first item that does not fit the time left.
A smaller item further down does not jump ahead to fill the gap, because that would quietly change the order
a person gave. The unused minutes are written on the agenda, so a person can see them and decide.

**Who writes what.** I chose that a person writes the list and the evidence, and the tool writes the agenda.
The check only reads. So the agenda is never edited by hand: to change it, a person changes the list and
builds again.

**Choices I made after the independent reads.** A web address in a title, the team's name or what can be
shown is refused, because this quest says not to link real systems. An evidence file's name is kept short
and plain, so there is no room in it for a sentence. A finished item with evidence that needs more minutes
than the whole review refuses the run, because it could never fit and would leave out everything after it.
An evidence folder that cannot be opened refuses the run, because the tool should not call files missing
when it could not look.

**What I did not choose.** I did not take the two stretch goals: suggesting who should demonstrate an item,
and writing a script of what to show.

## By-hand answers, agreed before each run

The participant agreed each answer below before the tool was run on it. The script
`scripts/record_evidence.py` holds the by-hand answers and compares the tool's output with them.

**The agenda.** For the ten items in `completed.md`, with a time box of 30 minutes:

| Group | Items | Why |
|---|---|---|
| On the agenda | WRK-401 (10 minutes), WRK-402 (8 minutes) | Finished, with evidence, 18 of 30 minutes |
| Left out for time | WRK-403, WRK-404 | WRK-403 needs 15 and 12 were left. WRK-404 stands after it |
| Done, with no evidence to show | WRK-405, WRK-406, WRK-407 | No link; file not there; file names WRK-401 |
| Not finished | WRK-408, WRK-409, WRK-410 | Criterion 3 not met; in progress; not started |

From `logs/agenda-check.txt`, part 2:

```
By hand:  agenda WRK-401, WRK-402, 18 of 30 minutes, left out for time 2, done with no evidence 3, not finished 3
The tool: agenda WRK-401, WRK-402, 18 of 30 minutes, left out for time 2, done with no evidence 3, not finished 3   AS AGREED BY HAND
```

The whole text of the agenda was also written out by hand first, with the full titles in the summary as I
asked. The tests hold that text, and the agenda the tool wrote is the same, letter for letter.

**Seven changed copies.** Each copy starts as the real folder, with one thing changed:

| Copy | What was changed | By hand |
|---|---|---|
| 1 | WRK-408, partly finished, typed onto the agenda | The check finds it |
| 2 | WRK-404 typed onto the agenda ahead of WRK-403 | The check finds that it jumped ahead |
| 3 | The evidence file for WRK-402 deleted | The check finds it. Built again: WRK-401, 403, 404 in 30 of 30 |
| 4 | WRK-401's criterion 3 made "not met" | Built: WRK-402, 403, 404 in 28 of 30. Not finished: 4 |
| 5 | WRK-405 given good evidence | Agenda unchanged at 18 of 30. Left out for time: 3 |
| 6 | The time box made 45 minutes | Built: all four in 38 of 45 |
| 7 | WRK-403 loses its rank | Refused, nothing written |

From `logs/agenda-check.txt`, the summary:

```
3. All seven changed copies came out as agreed by hand: yes
```

Copy 5 is the one I find most telling. Giving WRK-405 its evidence does not put it on the agenda: it only
moves it from "no evidence" to "left out for time", because it stands after the place where the agenda
stopped.

## What the independent readers changed

Three fresh AI readers, with no part in building the tool, each read a copy and looked for faults. Two read
the first full version at the same time, apart from each other. The third read only the changes made after
the first two. The assistant ran every finding itself before bringing it to the participant.

They found thirteen things that were repaired. The ones that mattered most:

- The check could print "No unfinished item is on the agenda" for a file in which someone had typed one.
- A web address in a title went straight onto the agenda.
- Two apostrophes side by side could make a person's words look like the tool's own.
- An evidence folder the tool could not open made every item look as if its evidence was missing.
- A very long number typed onto the agenda made the check stop with an error on the newer Python.

They also damaged copies of the tool on purpose and showed that 35 of those faults went unnoticed by the
tests. A test was added for each.

The full record, with each finding, what the participant chose and the test that now guards it, is in
`logs/independent-read.txt`. It also says what was not repaired, and that no reader has seen the last
version: the last four repairs were checked by the assistant, the tests and the planted bugs only.

## The acceptance criteria, by number

Each line in a box below is copied word for word from the file named above it.

**1. Every agenda item is a completed work item.**

The check looks up each item on the agenda in the list and says what it finds. From `logs/agenda-check.txt`,
part 1:

```
WRK-401: finished (done, 3 of 3 criteria met). Evidence evidence/wrk-401-demo.md is there and names it.
WRK-402: finished (done, 2 of 2 criteria met). Evidence evidence/wrk-402-demo.md is there and names it.
```

**2. Every agenda item links evidence that exists.**

The script reads the two files itself, with none of the tool's code, so this does not rest on the tool's
own word. From `logs/agenda-check.txt`, part 1:

```
WRK-401: its evidence link evidence/wrk-401-demo.md leads to a file that exists: yes. The file names WRK-401: yes. Finished in the list: yes
WRK-402: its evidence link evidence/wrk-402-demo.md leads to a file that exists: yes. The file names WRK-402: yes. Finished in the list: yes
Agenda items in the file: 2. Each with one evidence link: yes
```

**3. Done items without evidence appear in a separate gap section.**

From `participant/context/scrum/review/agenda.md`, which has this section of its own:

```
## Done, with no evidence to show

Finished by the list, and nobody can show it yet. Each is a gap to fix, not a failure to hide.

- WRK-405 "Order emails use the new shop name". It links no evidence.
- WRK-406 "Staff can refund part of an order". Its evidence file evidence/wrk-406-demo.md is not there.
- WRK-407 "Customers can pay by gift card". Its evidence file names WRK-401, not this item.
```

**4. Unfinished or partly finished items do not appear on the agenda.**

From `logs/agenda-check.txt`, part 1, first the tool's check and then the script's own reading:

```
No unfinished item is on the agenda: WRK-408, WRK-409 and WRK-410 are not on it.
Unfinished or partly finished in the list: WRK-408, WRK-409, WRK-410. On the agenda: none
```

And when one is put there by hand, from copy 1 in the same file:

```
PROBLEM: WRK-408 is on the agenda and is not finished: marked done, and criterion 3 is not met
```

**5. The agenda fits a stated time box and says what was left out.**

From `participant/context/scrum/review/agenda.md`:

```
- Time box: 30 minutes
- Planned: 18 minutes
- Unused: 12 minutes
```

```
- WRK-403 "Search results show stock levels". Rank 3, 15 minutes. It needs 15 minutes and 12 were left.
- WRK-404 "The help page lists delivery times". Rank 4, 5 minutes. It stands after WRK-403, where the agenda stopped.
```

**6. Items are ordered by a stated rule.**

The rule is written on the agenda. From `participant/context/scrum/review/agenda.md`:

```
- Order: by the stakeholder rank a person gave each item, lowest first
- When time runs out: the agenda stops at the first item that does not fit
```

And the check holds the agenda to it. From `logs/agenda-check.txt`, copy 2:

```
PROBLEM: WRK-404 (rank 4) is on the agenda, and WRK-403 (rank 3) is finished with evidence and is not. The agenda stops at the first item that does not fit
```

**7. The agenda opens with a one-line summary of the outcomes it covers.**

From `participant/context/scrum/review/agenda.md`, the first line after the title and the tool's mark:

```
Summary: 2 finished outcomes to demonstrate in 18 of 30 minutes: "Customers can pay by bank transfer"; "Customers can save a basket for later".
```

## How the tool was tested

**Tests.** 105 tests, run on two versions of Python. From `logs/tests.txt`:

```
RESULT: every Python ran the same 105 tests and all passed.
```

**Planted bugs.** A passing test shows little if it would also pass against a broken tool. So one deliberate
fault at a time was planted in a copy of the tool, and the tests were run against the copy. From
`logs/planted-bugs.txt`:

```
Planted: 146. Noticed: 146. Not noticed: 0. Could not be planted: 0.
```

It did not start that way. On the first run of the first 80, one was not noticed, and a test was added. When
the readers' 58 faults were added, 35 were not noticed, and a test was added for each.

**Built twice.** From `logs/agenda-check.txt`, part 2:

```
The second build changed nothing, byte for byte: yes
```

**The check does not write.** A fingerprint (sha256) is a short code worked out from a file: change one
letter and the code changes. From `logs/agenda-check.txt`, part 1:

```
Every file in the folder has the same fingerprint after the check as before it: yes
```

## What could not be done, and the limits

Not done:

- The two stretch goals were not attempted: no demonstrator is suggested, and no script of what to show is
  written.
- No person besides the participant has read the tool. The three readers were AI readers.
- No reader has seen the last version. See `logs/independent-read.txt`, part 7.

What the tool cannot know:

- Whether the work is really finished. It takes a person's word for the status and for each criterion.
- Whether the evidence is true. It checks that the file is there, names the item and says something can be
  shown. It cannot check that the thing works, or that it can be shown on the day.
- Whether the rank is what stakeholders care about, or whether the minutes are enough.

Limits of the tool, each also written in `participant/skills/scrum-review-agenda/SKILL.md`:

- It does not fill unused minutes. Here it plans 18 of 30 and leaves 12, because the next item by rank
  needs 15.
- The check's finding that an item jumped ahead uses the same sorting as the build.
- A file that copies the first three lines of the tool's agenda is taken for the tool's own and written over.
- A web address written as a bare name, such as `corp.example/x`, is not noticed.
- An evidence file's name can still hold a few words, though not a sentence.
- An unfinished item pointed at by its title alone, typed onto the agenda by hand, is found only by the
  comparison of the whole file, which does not name the item.
- The tests start from the real `completed.md`. If that file is changed, many tests fail although the tool
  is sound.

Not checkable from these files:

- That each by-hand answer was agreed before the tool was run. The script holds the answers and the log
  shows they match, but the order in which things happened is the participant's and the assistant's word.
- What the readers reported. Their reports are not in this folder; `logs/independent-read.txt` is the
  assistant's account of them.
- That each test was seen to fail before its repair. The planted bugs show that the tests fail against a
  broken tool, which is the nearest thing these files can show.

## Sensitive values

There are none. The team, the sprint, the work items and the evidence files are invented. No file here holds
a person's name, an email address, an account, a site address, a password or a key. Paths are written from
the top of the project, and a temporary folder is shown as `[the copy]`. A scan for secrets was run over
every file handed in, twice, and its output is in `logs/secret-scan.txt`.

## Mistakes made and corrected

Each of these was told to the participant at the time it happened.

While building the tool:

- Two test expectations were wrong from a miscount by the assistant: it took 8 + 15 + 5 minutes as not
  fitting in 30. The tool was right, and the tests were corrected.
- Two tests named line 22 of the agenda where line 21 was right. The tool was right again.
- The evidence script stopped with an error of its own on its first run. It was repaired before any log was
  saved.
- One of the first 80 planted bugs was not noticed by the tests. A test was added.
- Two of the assistant's 22 checks of the skill page were themselves faulty. They were redone, and both
  sentences held.

While repairing what the readers found:

- The assistant said the check would look for an unfinished key "anywhere in the file". That could not work,
  because the agenda's own section for unfinished work names those keys.
- Three new tests named the wrong line number, one the wrong count of items, and one was set up wrongly.
  Each time the tool was right and the test was corrected.
- Two repairs were themselves found wanting by the third reader. The refusal for an item too long for the
  time box was too wide, and was narrowed. The search for an unfinished key missed small letters and a
  leading hyphen, and was widened.

While checking the files to hand in:

- The scan for secrets flagged one line of the tests: a made-up sentence kept in a variable that the
  assistant had named `secret`. It was not a secret. The variable was renamed, the scan itself was left as
  it is, and it then found nothing.

While writing this proof:

- Two sentences in the participant's voice were written into the file before the participant had seen them.
  The assistant said so, showed them, and the participant let them stand.

## Reflection

The quest asks: which outcome would be hardest to demonstrate, and what does that tell you about how it was
built?

Probably "Customers can track a delivery", because we would have to fake the tracking service to show it.
That tells me it depends on an outside service we don't control.
