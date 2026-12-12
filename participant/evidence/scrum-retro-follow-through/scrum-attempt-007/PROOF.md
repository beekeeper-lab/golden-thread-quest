# Proof: Reconcile Retrospective Actions Without Duplication

Quest `scrum-retro-follow-through`. Everything here is made up: the team, its sprints, its three
retrospectives and every action. Nothing was posted to a tracker, a chat channel or an email.

In this proof "I" is the participant, for the participant's own choices and the reflection. The work at the
keyboard was done by an AI assistant, called "the assistant" here, one small step at a time, with each step
shown to the participant and agreed before the next. "By hand" means without the tool.

## Approach

The quest's warning is that a team writes the same action again under new words, and then cannot say how
long it has been waiting. So the work started from one question: what makes two lines at two retrospectives
the same action?

The order of work was:

1. Decide what the key is, who writes which file, and what the tool does when it is not sure.
2. Write three made-up retrospectives, built so that each case appears once: an action reworded, one written
   again as new, one completed, one dropped by a known person, one dropped by nobody known, one not mentioned.
3. Work out by hand what the ledger should say for each of the eight actions.
4. Only then build the tool, and compare its output with the by-hand answer.
5. Change copies of the files on purpose, agreeing by hand what the tool should do before each run.
6. Plant deliberate faults in copies of the tool, to see whether the tests would notice a broken tool.
7. Have fresh readers look for faults, four times, and repair what they found.

## How the key was chosen

I chose a key that a person writes, not one the tool works out. Each action has a short name under its
heading, such as `build-time`, and the tool adds a number in the order actions first appear, such as `A-001`.

I did not let the tool make the key from the words, because the words are exactly what changes. In these
files one action is said three ways: "Improve the build time", then "Make CI faster", then "Make the build
faster". A key made from the words would give three actions. A key a person chose stays `build-time`
whatever is said.

The cost is that a person must write the same name again at the next retrospective. When a person does not,
the tool does not guess. That is the next part.

## One pair judged the same

At retrospective 3 the made-up team wrote "Make the build faster" as a new action under a new name,
`ci-speed`. The tool saw that it shares the word "build" with `build-time` and stopped. It asks; it does not
decide.

I judged the two to be the same action: both are about how long the build takes, and nothing in the new
words asks for different work. The answer is one line under the action, `- Same as: build-time`.

With that line the tool made no new action. It added the new words to `build-time`, and recorded who decided:

```
- "Make the build faster" (written as ci-speed) is the same as build-time. At retrospective 3.
```

The ledger still has eight actions, and `build-time` shows three retrospectives survived, not one.

In the same file I judged one pair different. "Build a dashboard for the support team" also shares the word
"build", and it is other work. That is recorded too: `support-dashboard is not the same as build-time`.

## The choices I made

Before the tool was built:

- **A person writes the retrospective files; the tool writes the ledger and the report.** Neither writes in
  the other's files.
- **A likeness stops the run.** If a new action shares one word of four letters or more with an earlier one,
  common words aside, the tool asks a person. It never links two actions by itself.
- **Silence is not an answer.** An action nobody mentions stays open and is counted, with a note of which
  retrospectives passed it by. It is never read as dropped.
- **Completed needs evidence.** A file that names the action and says what was done. Without it the run is
  refused.
- **Dropped needs a name and a reason.** Either may be the word "unknown", so that not knowing is written
  down and not left empty.
- **"Survived" has one meaning.** An action has survived a retrospective if it existed then and was still
  open when it ended. The retrospective that created it counts.
- **Words are recorded only when they change.** The same words said again are not listed twice.

After the independent reads:

- **The very same words always stop the run**, however short or common they are.
- **Closed work that returns is a new action** that says `Comes back from` and the old key. The old action
  stays closed, with its evidence.
- **One closed action comes back once.** A second return is refused.
- **An action created and closed at one retrospective** is listed under its outcome, with zero survived.
- **An answer needs a word.** A full stop after "Dropped by" is not an answer.
- **People's words stand inside double quotes** in both written files, so that nothing a person wrote can
  pass for the tool's own statement.
- **The ledger shows what the evidence says, and a fingerprint of the evidence file**, so that a change to
  the evidence after the run is noticed.
- **Order in a file does not matter**, also for `Not the same as` between two new actions.
- **Where the page said more than the tool does, the page was corrected**, not the tool stretched.

## By-hand answers, agreed before each run

Before the tool was run on the three retrospectives, the participant and the assistant worked out by hand
what the ledger should say. The tool's ledger gave the same for all eight:

| Key | Status | Survived | Not mentioned at |
|---|---|---|---|
| build-time | open | 3 | none |
| flaky-tests | completed at 3 | 2 | 2 |
| retro-timebox | completed at 2 | 1 | none |
| standup-length | dropped at 3 by the Scrum Master | 2 | none |
| onboarding-notes | dropped at 3 by unknown | 2 | 2 |
| review-wait | open | 2 | 3 |
| support-dashboard | open | 1 | none |
| pair-rota | open | 1 | none |

The report on retrospective 3 was worked out by hand as five groups: 2 carried and still open, 1 completed,
2 dropped, 2 new, 1 closed before. The tool wrote the same.

One by-hand answer was wrong and was said so at the time. By hand, `flaky-tests` had one wording. The
first version of the tool listed its words once for every mention. I chose that only new words are
recorded, the tool was repaired, and the by-hand answer then held.

Then seven copies of the folder were changed, one thing in each, and the answer agreed by hand before each
run: six to be refused with nothing written, and one, a fourth retrospective, to be accepted with given
counts. All seven came out as agreed. They are in `logs/reconcile-run.txt`, part 3, each marked
`AS AGREED BY HAND`.

## What the independent readers changed

Four fresh AI readers, not people, looked for faults in copies of the tool: two on the first version, one
after the first repairs, one on the last round of repairs only. The assistant ran every finding itself before
telling me about it. The full account is in `logs/independent-read.txt`: what each was given, what each
found, what was repaired, what I decided and what was left.

The readers changed the tool most in three ways:

- **Writing.** A run could stop with one file written and the other not. Both are now written whole under
  working names first and only then put in place.
- **Other people's text.** Refusals printed back the refused line, and a person could write a line that read
  as the tool's own statement. A refusal now gives a line number, and people's words stand inside quotes.
- **Dead ends.** The tool sometimes told a person to write an answer that it then refused. Reader 3 found
  one case; the repair of it caused more, which reader 4 found. The tool now names an answer only where it
  will accept it.

No reader has read the version handed in. The changes made after reader 4 rest on the tests and the planted
bugs alone.

## The acceptance criteria, by number

Each quoted line is copied from the named file, where it can be searched for.

**1. Each action has a stable key that does not depend on its wording.**
The key is the name a person wrote, with the tool's number. One key holds three wordings.
From `logs/reconcile-run.txt`:

```
- Said at retrospective 2: "Make CI faster"
```

and, under the same heading `### A-001 · build-time`:

```
- Said at retrospective 3: "Make the build faster" (written as new under 'ci-speed', linked by a person)
```

**2. An action that matches an existing one is linked, not recreated.**
From `logs/reconcile-run.txt`:

```
Linked, not made again: 'ci-speed' at retrospective 3 is build-time (A-001).
```

```
The ledger has an action named ci-speed: no
```

The tool does not find the match by itself. It stops on a likeness and a person answers. The same log shows
the refusal when the answer is taken away.

**3. Each earlier action is reported as completed, open or dropped.**
From `logs/reconcile-run.txt`:

```
Actions in the ledger: 8 (open 4, completed 2, dropped 2). Each key once.
```

In `context/scrum/retro/reconciliation.md` each of the eight stands in exactly one group, with its status.
An action nobody mentioned is still reported:

```
- review-wait (A-006): open. Not mentioned at this retrospective, last at retrospective 2.
```

**4. A completed action cites evidence that it was done.**
From `context/scrum/retro/reconciliation.md`:

```
- flaky-tests (A-002): completed. Evidence: evidence/flaky-tests-done.md.
```

Without evidence the run is refused. From `logs/reconcile-run.txt`, copy 1:

```
REFUSED: retro-03.md: flaky-tests is completed and names no evidence
```

Copy 2 in the same log shows evidence written for another action refused as well.

**5. A dropped action records who dropped it or that this is unknown.**
From `context/scrum/retro/reconciliation.md`:

```
- onboarding-notes (A-005): dropped. Dropped by: "unknown". Reason: "unknown".
```

Leaving the line out is refused. From `logs/reconcile-run.txt`, copy 3:

```
REFUSED: retro-03.md: onboarding-notes is dropped and does not say who dropped it; write 'unknown' if nobody knows
```

**6. Running the reconciliation twice creates no duplicate.**
From `logs/reconcile-run.txt`:

```
Second run made no duplicate action: yes (8 actions after run 1, 8 after run 2)
```

```
Both files after run 2 are the files after run 1, byte for byte: yes
```

**7. The team can see how many retrospectives an action has survived.**
In the ledger each action has a line such as this one, from `logs/reconcile-run.txt`:

```
    - Survived: 3 retrospectives
```

The report says it on every line too. From `context/scrum/retro/reconciliation.md`:

```
Survived 2 retrospectives, not mentioned at 1.
```

Copy 7 in `logs/reconcile-run.txt` adds a fourth retrospective and shows each count by hand beside the
tool's.

## How the tool was tested

- **Tests.** 140 tests, all passing under both Pythons on this computer. From `logs/tests.txt`:
  `Ran 140 tests in (time not kept)`. The run time is replaced so that the log is the same on every run.
- **Test first.** Each repair began with a test that failed, then the change, then all tests again.
- **Planted bugs.** One deliberate fault at a time was put into a copy of the tool, and the tests run. A
  fault no test notices shows a gap in the tests. From `logs/planted-bugs.txt`:
  `Planted: 88. Noticed: 88. Not noticed: 0. Could not be planted: 0.`
  An earlier run found one that was not noticed: the survived count missing from the report. I chose to add
  a test for it.
- **The real folder.** `retro.py check` on `context/scrum/retro` finds no problem, and the two files there
  are, byte for byte, what a fresh run gives. This is in `logs/reconcile-run.txt`, part 1.

Planted bugs show that the tests notice the faults someone thought to plant. They do not show that the tool
has no other fault.

## What could not be done, and the limits

Not done:

- **The stretch goals.** The tool does not flag an action carried again and again without change, beyond
  showing its count. It does not link actions to sprint measures.
- **A read of the final version by anyone but the assistant.**

What the tool cannot know:

- **Whether the evidence is true.** It holds a completed action to a file that names the action and says
  something was done. A false evidence file gives a completed action.
- **Whether "Dropped by" is true**, or whether "unknown" was written to avoid asking.
- **Whether two actions with no shared word are the same.** "Speed up the pipeline" and "Improve the build
  time" share no word, and the tool would let the second in as new. Only a person carrying the key
  prevents that.
- **What an old retrospective file said before it was changed.** The ledger is worked out afresh from the
  files as they are.

Known gaps, also listed in the skill's page under "Limits":

- A carried action reworded into another action's exact words is not stopped.
- An action written `Same as` one action is not asked about others it may look like.
- A file that copies the first three lines of one of the tool's files is taken for the tool's own.
- If the second of the two files cannot be put in place after the first was, the run says so and cannot
  undo the first.
- Some list shapes outside the actions are not noticed, and a sentence starting with one letter and a full
  stop is refused although it is no list.
- The common-word list is English.

Not checkable from these files:

- That the by-hand answers were agreed before the tool was run. The log says so; the order of events is
  not recorded anywhere a reader can verify.
- That each independent reader saw only what `logs/independent-read.txt` says. The fingerprints show which
  files were given, not what a reader did.
- That each test failed before its repair.

## Sensitive values

There are none. The team, sprints, actions and evidence are made up, and people appear by role only, such
as "the Scrum Master". No tracker, chat channel or email was read or written. The tool reads and writes
files in one folder and makes no connection to anything. The logs show temporary folders as `[the copy]`.

## Mistakes made and corrected

These are the assistant's, told to me as they were found.

- The first tool listed an action's words once per mention; the by-hand answer said once. Repaired after my
  choice.
- An example line the assistant showed me for `build-time` in the report was not what the data gives. The
  tool's line was right and the example was wrong.
- Two independent readers were started seconds before their copies were in place, after a safety check
  refused a command. The check was not worked around; the readers were started again.
- A repair of "only plain words" refused my own retrospective files, which have bold words. The rule was
  corrected and my files were left alone.
- A repair that made order in a file not matter caused two of the four dead ends the fourth reader found.
- The skill's page said the tool "offers only answers it will then accept" while four cases were untrue.
- The assistant told me the fourth reader's findings did not touch my three retrospectives. One did, and the
  assistant said so in its next message.

## Reflection

*What would you do about an action that has survived five retrospectives?*

I would find some way to flag it to the person who could help move it off as a repeat offender. Is it not
clear or specific enough? Do we not have the resources? Do we just need more time?
