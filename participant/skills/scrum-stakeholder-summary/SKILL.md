---
name: scrum-stakeholder-summary
description: Check a stakeholder summary that a person wrote, so that every statement carries one of four labels (fact, risk, forecast, decision request), every fact cites source lines that exist and hold its numbers, every risk states a trigger and an effect, every forecast states its assumptions and a range, and every decision request names its options and a deadline, with the decisions requested first.
---

# A stakeholder summary where nothing can pass as something else

Use this before a summary goes to stakeholders. Without it, a hope reads like a fact, a guess reads
like a promise, and the one decision the team needs is buried at the bottom. A person writes and
labels the summary. This tool checks what needs no judgement and says what it found.

Use made-up data for practice. The tool reads two files on this computer and writes nothing.

## What the tool never does

- It never writes or changes the summary. A person writes every statement and chooses every label.
- It never decides whether a label is the right one. A hope labeled as a fact is not caught.
- It never decides whether a sentence should have been split into a fact and a risk.
- It never checks the words of a fact against its source, only its numbers. "Most" and "blocked"
  stay a person's judgement.
- It never sends the summary to anyone, and it contacts nothing.
- It never reads around a line it does not expect. A line that is no known kind is reported as
  a statement with no label.
- It never prints back a line it refuses or reports, because the line is other people's text.
  It gives the line's number. Three short things from the files are printed, because their shape
  leaves no room for a sentence: a source name such as `[S-9]`, a number of at most 12 characters,
  and the names of the six detail lines the tool itself knows.

## What a person writes

Two files in one folder: `sources.md` and `summary.md`.

### sources.md: the reports the summary rests on

```
# Sources for the stakeholder summary: the shop team, sprint 16

## Sprint health report

- H-3: On day 7, 14 of the 21 items now in the sprint are done.
- H-6: The refunds item has been blocked for 4 days, waiting for the payment supplier.
```

- Each report has a heading that begins `## `.
- Each source line is `- NAME: words`. A name is one to three capital letters, a hyphen and
  one to three digits, such as `H-3`. No name may be used twice.
- Every source line stands under a report heading.
- A title may stand on line 1 only. Lines of plain words may stand anywhere. A plain line may
  not begin like a list (`-`, `* `, `1. `) or like a name with no hyphen in front (`H3:`).
- A file with no source line is refused.

### summary.md: the statements, each with its label

```
# Stakeholder summary: the shop team, sprint 16

## Decisions requested

- Decision request: Choose what gives way, now that 2 items were added.
  Options: move the tax label change to sprint 17; keep both.
  Needed by: 9 March.

## Facts

- Fact: The refunds item has been blocked for 4 days. [H-6]

## Risks

- Risk: Refunds may miss this release.
  Trigger: no answer from the payment supplier by 10 March.
  Effect: the refunds item moves to sprint 17.

## Forecasts

- Forecast: The team is likely to finish between 15 and 18 of the 21 items.
  Assumes: the team keeps the pace of its last three sprints.
  Range: 15 to 18 items.
```

- The four headings stand once each, in this order. Decisions requested comes first.
- Every statement begins `- Fact: `, `- Risk: `, `- Forecast: ` or `- Decision request: `,
  and stands under its own heading.
- A detail line begins with two spaces and stands directly under its statement, with no empty
  line between them.
- A fact ends with the names of the source lines it rests on, each in square brackets, with one
  space before each and nothing after the last: `…for 4 days. [H-3] [H-6]`
- A section may be empty. The title on line 1 is optional.
- One line may stand above the headings, and nowhere else:
  `**Made-up data, written by a person. Every statement below carries its label.**`

### What may stand in the files, and what is refused

- Plain letters, digits, spaces and these marks: `, ' - ( ) : ; / % . ! ?`
- The words of a source line, a heading, a title or a plain line: at most 200 characters, not
  counting the `- H-3: ` or `## ` in front. A whole summary line: at most 300.
- Every statement, detail line, option, source line and heading holds at least one word of two
  letters.
- Bold `**pairs**` may stand in a title, a heading or a plain line of the sources, and nowhere else.
- Refused: a hidden comment, a code fence, a web address that begins `www.` or holds `://`,
  two apostrophes in a row, words ending in a space, a tab, any other character, a file that is
  a link, larger than 200000 bytes, not UTF-8 text, or holding Windows line endings.

## How it decides

It reads the sources first, then the summary, then holds each statement to the duty of its label.

**Reading the summary.** Every line must be one of these: the title on line 1, one of the four
headings, a labeled statement, a detail line, an empty line, or this one line above the headings:
`**Made-up data, written by a person. Every statement below carries its label.**`
Anything else is reported as "a statement with no label". The title is the only line of free
words, and nothing in it is checked.

**A fact** has already happened, or is so right now.
- It cites at least one source line at its end, and each cited name is in `sources.md`.
- It says something in words before its sources.
- Every number in it stands in one of the lines it cites. A fact saying "5 days" that cites a
  line saying "4 days" is a problem.
- A number is read only when it stands alone: `1400`, not `1,400`; `4 percent`, not `4%`;
  not `4th`, `3-6` or `-4`. A full stop, comma or bracket beside it is fine. A number glued to
  anything else is a problem, in the fact and in any source line it cites.
- It has no detail line.

**A risk** has not happened and might.
- `Trigger:` says what would set it off. `Effect:` says what follows.

**A forecast** says what is likely.
- `Assumes:` says what it rests on.
- `Range:` is one of two shapes: two whole numbers with an optional unit of small letters
  (`15 to 18 items.`), or two dates (`12 March to 14 March.`). The two ends are compared as
  values, so `15 to 015` and `9 March to 09 March` are the same end twice, and a problem.
  Anything else, such as `15-18`, `between 15 and 18` or a date with a year, is a problem.
- The forecast and its range hold none of these promise words: will, guarantee, commit,
  promise, definitely, certainly, on track. Their common forms count too: guaranteed,
  guaranteeing, commits, committed, commitment, promised, on-track. The `Assumes:` line is not searched, because
  "the supplier will answer" is an honest assumption.

**A decision request** asks someone to choose.
- `Options:` names at least two different options, separated by semicolons. Options are
  compared by their letters and digits only, so `do it` and `Do it!` are one option.
- `Needed by:` is a day and a full month name with a capital, such as `9 March`, and nothing
  else but an optional year from 2000 to 2099. The month must have that day. "Soon",
  "next week", "9 Mar" and "March 9" are problems.
- A summary with no decision request passes, and the tool says so in its output.

**One sentence, two labels.** A sentence that holds both what is so and what might follow is
written as two statements: a fact with its source, and a risk with its trigger and effect.
The tool cannot tell whether a sentence needed splitting. That stays with the person writing.

**Only a fact cites a source.** Square brackets in any other statement are a problem.

**Detail lines.** Each stands once, belongs to its label, and says something. `Effect: 17`
is reported as a detail line that says nothing.

**Sources no fact cites** are listed as information, not as a problem. A summary need not use
every line of a report.

## How to run it

From the folder that holds `labels.py`:

```
python3 -B labels.py check --folder ../../context/scrum/stakeholder
```

The folder holds `sources.md` and `summary.md`. The tool reads both and prints what it found.

**It ends in one of three ways.**

| It prints | It means | Exit code |
|---|---|---|
| `RESULT: no problem found.` | Everything it can check holds | 0 |
| `RESULT: PROBLEM.` | A list of problems, most with a line number, stands above | 2 |
| `REFUSED:` and one reason | A file or the folder could not be read as described above, or the command was written wrongly | 1 |

**When there is no problem** it prints one line for each statement, so a person can read
what was checked:

```
  line 15: fact, cites [H-6], every number found there (4)
  line 21: risk, trigger and effect stated
  line 30: forecast, assumptions stated, range has two different ends, no promise word
```

**When there is a problem** the statement's line says `PROBLEM, see below`, and the list
names each one:

```
PROBLEMS (2):
  line 30: a forecast uses the promise word 'will'
  line 32: a forecast's range is not two ends such as '15 to 18' or '12 March to 14 March'
```

Correct the summary by hand and run the check again. The tool corrects nothing.

**To see the instructions:** `python3 -B labels.py --help`

**To run the tool's tests:** `python3 -B -m unittest tests.test_labels`

## Limits

"No problem found" means the summary has the right shape. It does not mean the summary is true.

- **The label itself is not judged.** "The release is safe" labeled as a fact, with a source
  cited, passes. Only a person can say it is really a hope.
- **A sentence that needed splitting is not caught.** "Refunds are blocked and will miss the
  release", labeled as a fact, passes if its number is in its source.
- **Only the numbers of a fact are held against its source.** "Most items are done" citing a
  line that says 3 of 21 passes, because "most" is a word.
- **A number is matched as written.** A fact saying 4 is satisfied by any 4 in a line it
  cites, even one counting something else. "Four" in words is not matched at all.
- **Risks, forecasts and decision requests are not held against the sources.** Their numbers
  and dates are the writer's.
- **The promise-word list is short.** "We'll have it done", "it is certain" and "ontrack" as
  one word are missed.
  "Will" is also flagged where it is harmless, and the sentence then has to be reworded.
- **A trigger, an effect or an assumption only has to say something.** "Trigger: things go
  badly" passes.
- **A range only has to have two different ends.** "1 to 21 items" passes, and so does
  "18 to 15 items", written backwards.
- **A deadline is not checked against today's date,** and may be in the past.
- **Options only have to differ in their letters.** Two wordings of the same choice count as two.
- **A web address is only known by `www.` or `://`.** `example.com/path` passes.
- **The title is not checked.** A claim written into the title on line 1 passes.
- **Only the folder itself is checked for being a link,** not the folders above it.
- **English only,** and only the plain characters listed above.
