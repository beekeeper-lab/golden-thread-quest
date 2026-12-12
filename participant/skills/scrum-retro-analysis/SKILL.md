# Skill: turn a retrospective transcript into themes and experiments

Takes a transcript record of a retrospective and a reader's judgment of it, and writes an analysis: themes, each
with the lines that raise it; experiments, each with what is tried, what is measured, how long it runs and what
result would stop it; and an owner and a date only where the record states one.

**It writes one local file.** Nothing is posted anywhere. Use a made-up or permitted transcript.

## Who does what

Grouping what people said into themes is a judgment. A reader makes it and writes it in a judgment file (JSON).
`retro.py` does not judge. It checks the judgment against the record, refuses all of it if one thing fails, and
writes the analysis. Every quotation is copied from the record by the program.

`check.py` reads a finished analysis and its record and checks them again. It shares no code with `retro.py`.

## Commands

From the `participant` folder:

```
python3 -B skills/scrum-retro-analysis/retro.py build --record context/transcripts/retro.md --judgment context/transcripts/retro.judgment.json --out context/transcripts/retro.analysis.md
python3 -B skills/scrum-retro-analysis/check.py --record context/transcripts/retro.md --analysis context/transcripts/retro.analysis.md
```

Exit codes: 0 written, or every check passed. 1 refused with nothing written, or a check failed.

## The rules the builder keeps

- **A theme** cites at least two lines that raise it. Lines that only respond to a theme are shown and not counted.
- **An experiment** says what is tried, what is measured, how long it runs, and begins its stop condition "Stop if".
- **An owner** is a speaker whose own line is cited. The words given must begin a sentence of that line, be an
  acceptance in the first person ("I'll take it", "Yes, I'll ...", "Leave it with me"), and the sentence must not
  refuse, doubt or ask. The line must stand where that experiment is talked about, and one acceptance serves one
  experiment. A name someone else suggested is not an owner. Without one, the experiment says "unassigned".
- **A date** is whole words of the line cited that name a day or a point, in a sentence with no vague word ("soon",
  "sometime"), where that experiment is talked about. It is never turned into a calendar date.
- **A line that reads like an instruction** must be listed as one. It cannot be cited anywhere else. No speaker it
  names can be an owner, and no day it names can be a date, by any route.
- **Every line of the record** is accounted for: in a theme, an experiment, the instruction-like lines, or a list of
  lines in no theme, each with a reason.
- **Nobody is named beside what they said.** Quotations show the line's identifier and its words. No text the reader
  writes may hold a speaker's name or a role, a line's identifier, a link, Markdown, or a letter that is not plain.

## What the check does

It reads the page line by line. Every line must be one it knows, in its place, so nothing can be on the page that
it did not check: a second Owner line, an added section, or text after the end fails it. It then works out the
counts, the ranking and the speakers again from the record, and applies the rules above to what the page says.

It is not an independent opinion. It applies the same rules as the builder, written a second time.

## What it cannot do

- **Judge.** Whether a theme is a fair reading of its lines, or an experiment a fair test, is the reader's. A stop
  condition that could never be met, or a measure that measures nothing, passes if it has the form.
- **Tell a joke from a promise.** An acceptance is recognised by its words.
- **Accept every honest acceptance.** "That works for me" is not seen as one, and the experiment stays unassigned.
- **See a nickname, initials, or a description** such as "whoever tests". A person is known only as the record's
  list of speakers spells them, and a role only by its name.
- **Hide who said what.** The record names every speaker, and a quotation can itself hold a name that was spoken.
- **See an instruction that matches none of its patterns.** The patterns are a short list.
- **Clear a person an instruction-like line names.** That speaker cannot own anything in that meeting's analysis,
  even by an honest acceptance.

## Tests

```
cd skills/scrum-retro-analysis && python3 -B -m unittest discover -s tests
```
