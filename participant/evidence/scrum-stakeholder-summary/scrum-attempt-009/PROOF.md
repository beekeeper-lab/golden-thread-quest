# Proof: Separate Facts, Risks, Forecasts, and Decision Requests for Stakeholders

Quest: `scrum-stakeholder-summary`. Attempt 001.

## 1. What this is

A short summary for stakeholders was written from two made-up team reports. Every statement in the summary
carries one of four labels: decision request, fact, risk or forecast. A small tool then checks that each
label keeps its promise: a fact names the report lines it rests on, a forecast gives its assumptions and a
range, a risk gives its trigger and its effect, and a decision request gives the options and a deadline.

All the data is made up. The names, dates, numbers and work items were invented for this exercise.
Nothing was sent to anyone, and the tool cannot send anything: it reads two files and prints a result.

The files:

| File | What it holds |
| --- | --- |
| `participant/context/scrum/stakeholder/sources.md` | The two made-up reports, 11 named lines |
| `participant/context/scrum/stakeholder/summary.md` | The labeled summary, 9 statements |
| `participant/skills/scrum-stakeholder-summary/labels.py` | The tool that checks the summary |
| `participant/skills/scrum-stakeholder-summary/SKILL.md` | Instructions for using the tool |
| `participant/skills/scrum-stakeholder-summary/tests/test_labels.py` | The tool's tests |
| `logs/label-check.txt` | The tool's output on the real files and on eight changed copies |
| `logs/tests.txt` | The test run |
| `logs/planted-bugs.txt` | Faults put into the tool on purpose, to see whether the tests notice |
| `logs/independent-read.txt` | What three independent AI readers found, written by hand |

## 2. Approach

The work was done by the participant together with an AI assistant. In this file "I" is the participant,
and it is used only for the participant's own choices and reflection. Work the assistant did is described
as the assistant's.

The labels are a person's judgement. The tool does not write the summary and does not choose a label. It
only checks what can be checked from the two files, and its last line says so:

    RESULT: no problem found. Whether each label is the right one stays a person's judgement.

Each step went the same way:

1. One decision at a time, each with a small worked example, and the participant chose.
2. Before the tool was run on anything, the expected answer was agreed by hand. "By hand" here means
   without the tool: reading the files and working out what the tool should say.
3. Each test was written first and seen to fail, and only then was the tool made to pass it.
4. Faults were put into the tool on purpose, to see whether the tests would notice each one.
5. Three AI readers that had not seen the conversation read copies of the work. The assistant ran every
   finding again before anything was done about it.

Where an answer agreed by hand, a test or a claim turned out wrong, it is listed in part 9 and was not
quietly changed.

## 3. Choices I made

- A person writes and labels the summary. The tool only checks it.
- A fact names its source lines, like `[H-3]`, and every number in the fact must be in a line it names.
- A sentence that holds both a fact and a risk is split into two statements.
- A forecast needs an `Assumes:` line and a `Range:` line, and no promise word such as "will".
- No free prose: every line is a title, a heading, a labeled statement, a detail line or empty.
- Four sections in a fixed order, with Decisions requested first.
- A decision request needs at least two options and a deadline with a day and a month.
- After the readers' findings: the tool reports line numbers only and never repeats the text of a line.
- A number counts only when it stands alone. A number glued to a word is a problem.
- A range has two shapes: two whole numbers, or two dates.
- A summary with no decision request is allowed. The tool says so as information, not as a problem.

## 4. A statement that could be a fact or a risk

The statement was about refunds. A first wording could have been one sentence: the refunds item is
blocked and may miss this release. That sentence is half fact and half risk.

I chose the label with one question: **has it already happened, or is it so right now?**

- "The refunds item has been blocked for 4 days" has already happened. The report says so in line
  `[H-6]`. That part is a fact.
- "Refunds may miss this release" has not happened. No report line can say it. That part is a risk,
  so it needs a trigger and an effect.

So the sentence was split into two statements in `summary.md`:

    - Fact: The refunds item has been blocked for 4 days, waiting for the payment supplier. [H-6]

    - Risk: Refunds may miss this release.
      Trigger: no answer from the payment supplier by 10 March.
      Effect: the refunds item moves to sprint 17.

The tool cannot make this choice. It checks only that the fact names a real source line and that the
risk has its trigger and effect.

## 5. The seven criteria

Every quoted line below is copied word for word from `logs/label-check.txt`. For each criterion there are
two lines: one from the run on the real files, and one from a changed copy where the tool caught the fault.
The second line matters because a check that never says "problem" proves nothing.

**1. Every statement is labeled as fact, risk, forecast or decision request.**

    List lines in the summary: 9. Carrying one of the four labels: 9

That count was made by the evidence script itself, with none of the tool's code. In copy 1, where one
statement lost its label, the tool said:

    line 15: a statement with no label

**2. Every fact cites a source in the reports provided.**

    Facts: 5. Each cites at least one source, and every cited name is a source line in sources.md: yes

In copy 3, where a fact named a line that is not in the reports, the tool said:

    line 16: a fact cites [S-9], which is not a source line

**3. A forecast states its assumptions and a range, not a single date.**

    line 30: forecast, assumptions stated, range has two different ends, no promise word

In copy 4, where the forecast became a promise with one number, the tool said:

    line 32: a forecast's range is not two ends such as '15 to 18' or '12 March to 14 March'

**4. A risk states what would trigger it and the effect.**

    line 21: risk, trigger and effect stated

In copy 5, where a risk lost its trigger, the tool said:

    line 21: a risk states no trigger

**5. A decision request states the decision, the options and when it is needed.**

    line 7: decision request, 3 options, deadline is a day and a month

In copy 6, where the deadline became "soon", the tool said:

    line 9: a decision request's deadline is not a day and a month such as '9 March'

**6. No fact appears that the sources do not support.**

    line 15: fact, cites [H-6], every number found there (4)

In copy 2, where a fact said 5 days and its source says 4, the tool said:

    line 15: the number 5 in a fact is not in the lines it cites

This criterion is only partly checkable by a tool. The tool checks names and numbers. It cannot tell
whether the words of a fact mean what the source line means. That reading is a person's, and part 7 says so.

**7. A Decisions requested section appears first in the summary.**

    The first section heading in the summary: Decisions requested

In copy 7, where that section was moved to the end, the tool said:

    the section headings are not exactly Decisions requested, Facts, Risks, Forecasts, in that order

## 6. How the tool was checked

A check is only worth something if the checker itself can be trusted. Four things stand behind the tool.

**Eight changed copies.** The two real files were copied eight times, with one thing changed in each. For
each copy the answer was agreed by hand before the tool was run. From `logs/label-check.txt`:

    2. All eight changed copies came out as agreed by hand: yes

**The tests.** The tests were run under both versions of Python found on this computer. From
`logs/tests.txt`:

    RESULT: every Python ran the same 124 tests and all passed.

The number 124 needs a note. There are 104 different tests. One group of tests is built on top of another
group of 20, so Python runs those 20 a second time: 104 + 20 = 124. No test is counted that did not run.

**Planted bugs.** A test that can never fail proves nothing. So the assistant damaged a copy of the tool
on purpose, one fault at a time, and ran the tests against each damaged copy. A fault is "noticed" when at
least one test fails. From `logs/planted-bugs.txt`:

    Planted: 290. Noticed: 290. Not noticed: 0. Could not be planted: 0.

That was not so on the first run. Part 9 says what was missed then.

**Three independent readers.** Three AI readers that had not seen the conversation each worked on a copy.
One tried to get bad files past the check, one followed the instructions as a newcomer, and one read the
code and the tests. The assistant ran every finding again before acting on it, and each change to what
the tool does was the participant's choice. The whole account is in `logs/independent-read.txt`, which
was written by hand and says so in its first lines.

The real files were not changed by any of this. From `logs/label-check.txt`:

    Both files have the same fingerprint after the check as before it, and no file was added: yes

A fingerprint (sha256) is a short code worked out from a file: change one letter and the code changes.

## 7. What could not be done, and limits

**What the tool cannot judge**

- Whether a label is the right one. The tool checks that a label is there and keeps its promise, not that
  a risk is truly a risk.
- Whether the words of a fact mean what its source line means. The tool checks source names and numbers
  only. A fact with the right numbers and the wrong meaning would pass.
- Whether an assumption is reasonable, a range is honest, or an option is a real option.

**Limits of the tool, known and left as they are**

- Promise words are searched for in a forecast's statement, not in its `Assumes:` line. This was the
  assistant's choice. An assumption such as "the supplier will answer" is a condition, not a promise.
- A range written backwards, such as 18 to 15 items, passes.
- A web address with no `www.` and no `://` passes.
- The title on line 1 is free words and is not checked.
- Only the folder itself is checked for being a link, not the folders above it.
- A report heading written once plain and once in bold counts as two reports.
- A file swapped for another while the tool is reading was not tested, and one size check has no test
  because only such a swap could reach it.

**Limits of the evidence**

- The data is made up and small: 11 source lines and 9 statements. The tool has not been run on a real
  report.
- The three readers are the same kind of AI as the assistant and may share its blind spots. They read
  the tool before the repairs. No one independent has read it since.
- No person other than the participant has read the tool or the summary.
- The quest's stretch goals were not attempted.

**Not checkable from these files**

- That the participant made the choices in part 3. The conversation where they were made is not in
  the evidence.
- That each by-hand answer was agreed before the tool was run. The log says so, but a log cannot prove
  the order in which things happened.
- That nothing was sent to anyone. The tool has no code that sends, and that can be read in `labels.py`,
  but what else happened on the computer cannot be shown from these files.

## 8. Sensitive values

There are none in this work. The reports, the team, the dates, the numbers and the work items are all
made up. No real person, company, account, address or password appears in any file.

Three things were done to check that:

- The repository's own scan for secrets was run on every file of this work. Its output and the list of
  files are in `logs/secret-scan.txt`.
- The files were searched for names, email addresses, web addresses and the home-folder path of this
  computer. None was found.
- The tool itself was changed, after the readers' findings, so that it never prints a full folder path and
  never prints back words from the files it reads. It reports line numbers only.

## 9. Mistakes made and corrected

All of these were the assistant's. Each was told to the participant when it was found.

**Tests that expected the wrong thing.** Eight times a new test failed because the test was wrong and the
tool was right. Examples: the test expected a problem at line 5 where it is at line 6; it expected two
problems for one stray sentence where there is one; it expected a different line number for a heading
used twice. Each test was corrected. The tool was not changed to suit a wrong test.

**Tests that tested nothing.** Three tests written to close gaps the readers found could not fail, because
the input they used did not reach the code they were meant to test. The planted bugs showed this, and the
three were rewritten.

**Gaps the first planted-bugs run showed.** On the first run 12 of 153 planted faults were not noticed.
Tests were added for them. One planted fault had been badly made and was remade.

**A real fault in the tool.** While writing those tests the assistant found that the word "committee" was
taken for the promise word "commit". The tool was repaired.

**Faults the readers found.** The tool could stop with a Python error that showed a full folder path. It
could print back words from the files. It read 1,400 as 400, and passed "15 to 15.0" as a range. These and
the rest are listed in `logs/independent-read.txt` with what was done about each.

**A log that held a private path.** The first test log held the home-folder path, printed by Python in
warnings because some tests left files open. The tests were fixed to close their files. The log was not
edited by hand.

**A planted fault that stopped being a fault.** After the rule about years was added, one planted fault
changed nothing the tool does. It was removed and is not counted in the 290.

**Two answers by hand that were incomplete.** For copy 3 the assistant had not said beforehand that S-4
would join the list of lines not cited. For copy 4 the wording of one message changed after the range
decision; the answer, a problem on line 32, stayed the same.

**A result claimed before it was seen.** Once the assistant told the participant that the tests passed
before reading the result. One test was failing. The assistant said so, fixed it and reported again.

**A script that failed on a typing mistake.** One editing script failed because of a quoting mistake. It
stopped before changing anything and was run again correctly.

## 10. Reflection

*Which sentence in a real update you have read would fail this standard?*

"I think we should be done by tomorrow."

It fails because there is no discussion of what might prevent that from happening. In the terms of the
standard, it is a forecast given as a single date with no assumptions.
