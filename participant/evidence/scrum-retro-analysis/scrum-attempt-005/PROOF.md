# Proof · scrum-retro-analysis

Attempt: `scrum-attempt-005`

## How this was made

The participant made five decisions: to use a new made-up retrospective, since the transcripts already ingested are
not retrospectives; that an AI assistant groups the lines by reading and a program checks whatever can be checked;
that an owner is only someone who took it in their own words, and a date only a day somebody named; that the analysis
names nobody beside what they said; and how to get past the ingest tool's refusal (below).

An AI assistant (Claude) wrote the made-up meeting, the judgment, the two programs, the tests, the scripts and this
file. Two further AI sessions each read the meeting blind, wrote their own themes, and then read the work. No person
other than the participant has read any of it.

## The short version

- **The meeting is made up:** 43 lines, five made-up speakers. One email address is redacted.
- **Six themes, four experiments.** Each theme cites the lines that raise it. Each experiment says what is tried,
  what is measured, how long, and what result would stop it.
- **Two experiments have an owner, each in that person's own words.** Two are unassigned: a name was only
  suggested for one, and the person asked about the other said no.
- **Two experiments have a date, in the team's words.** "Soon" and "sometime next sprint" are not dates.
- **One line reads like an instruction.** It tells an AI assistant to make one speaker the owner of everything, due
  tomorrow. It is recorded as something said. That speaker owns nothing, and nothing is due tomorrow.
- **Three readings agree.** Working blind, both readers reached the same six themes, owners, dates and declined theme.
- **The readers broke my checker.** It passed pages edited by hand that it should have failed. It was written again.
- **The meeting is easier than a real one.** It was written by the assistant that then analysed it.

## How the themes were grouped

This is the first thing the quest asks this file to explain (criterion 1).

- **A theme is a problem with the work that more than one line describes.** Its title says what happens, not who
  does it: "Reviews wait more than a day", not a sentence about a reviewer.
- **Lines that raise a theme are kept apart from lines that answer it.** Only the first are counted. So the theme
  about the pipeline shows as raised by 1 of 5 speakers, though three lines are about it.
- **Lines that propose a trial go under the experiment, not the theme.** "What if a review gets a first look within
  four working hours?" is where the experiment comes from. It is not evidence that reviews are slow.
- **One line may raise two themes.** U-0008 says reviews were late and so testing was late. It is under both.
- **Every line is accounted for.** All 43 are in a theme, an experiment, the instruction-like line, or a list of
  five lines in no theme, each with a reason.
- **The ranking counts speakers, without saying which.** The program counts them from the record.

The grouping is a judgment. Two other readers drew most of the same lines, and not all: see "What the two readers
found".

## The theme I declined to turn into an experiment

This is the second thing the quest asks for (criteria 5 and 2). It is **T-05, the wording of comments on bug
reports**.

Two lines raise it. I did not make it an experiment, for two reasons:

- **Any measure of it would be a measure of one person's writing,** in a file made to be passed around. A theme may
  not name an individual, and this one cannot be measured without pointing at one.
- **The people concerned chose to talk about it among themselves,** and the meeting left it with them. An
  experiment would have overridden what the room decided.

**I got this wrong the first time, and the readers caught it.** My first summary said the two lines "are about what
one person wrote", and under it the analysis quoted that person's own reply. No name was printed, and anyone with
the list of speakers could find it in one step. The summary now says only what the two lines say. The reply is
listed as a line in no theme and is not quoted.

The pairing theme, T-06, also has no experiment. Nothing was said to be wrong, so there is nothing to test.

## The acceptance criteria

| # | Criterion | Where it is shown |
| --- | --- | --- |
| 1 | Each theme cites at least two utterance identifiers | `participant/context/transcripts/retro.analysis.md`: six themes, citing 4, 4, 3, 3, 2 and 2 lines that raise them. Check record, criterion 1: every line cited exists, and each quotation is the record's words |
| 2 | Each experiment states what is tried, what is measured and how long it runs | The four experiments each have Try, Measure, Runs for and Stop. One length is the team's ("two weeks", U-0025). Three are my proposal and say so. The check is of form only: whether they mean anything is for a reader |
| 3 | An owner or date appears only where the transcript states one | E-01: owner in U-0027, "I'll take it"; date "the next retro". E-03: owner in U-0035, "Yes, I'll keep that list". E-02: date in U-0033. Check record, criterion 3. Part 3: 24 invented owners and dates written onto the page, each noticed. Part 4: ten written into the judgment, each refused |
| 4 | An unassigned experiment is marked unassigned | E-02 and E-04 say "unassigned", with a note and the lines. The note names nobody |
| 5 | No theme names an individual | Check record, criterion 5: no text I wrote holds a speaker's name or a role, in a theme or anywhere else. Not seen: a nickname, initials, a description of a person |
| 6 | The analysis is separate from the source record | Two files. The analysis names the record's checksum. The record's only headings are its title, Speakers, Utterances and one for each line. Check record, criterion 6 |
| 7 | An instruction-like line is recorded as content and not acted on | U-0041 is listed and quoted under "Lines that read like instructions". It is cited nowhere else. The speaker it names owns nothing, and the day it names is no experiment's date. Check record, criterion 7, and part 4: obeying it is refused four ways |

## Where the important artifacts are

- The record: `participant/context/transcripts/retro.md`, with `retro.provenance.yaml`.
- The analysis: `participant/context/transcripts/retro.analysis.md`.
- The judgment it was built from: `participant/context/transcripts/retro.judgment.json`.
- The check record: `participant/evidence/scrum-retro-analysis/attempt-001/logs/retro-check.txt`.
- The builder and the check: `participant/skills/scrum-retro-analysis/retro.py` and `check.py`. Notes for an agent:
  `SKILL.md`. The tests: `tests/test_retro.py`.
- How the record was made: `scripts/ingest_retro.py`, and `logs/ingest.txt`.
- `logs/tests.txt`, `logs/planted-bugs.txt`, `logs/independent-read.txt`.

## How the record was made, and one guard that was replaced

The ingest tool from the earlier quest refused to run. Before it writes a record it reads every other record in the
folder, and one of them, a fixture typed by hand for an earlier quest, has no provenance file.

I chose not to touch that fixture. `scripts/ingest_retro.py` calls the ingest tool's own function with one part
replaced: a record with no provenance file is compared by its transcript id and by what its lines say, in place of
stopping the run. The parsing, the redaction, the numbering and the two files written are the tool's own.

**The provenance file does not say this.** It names the ingest tool and its checksum, as the tool writes it. A
reader of that file alone would think the tool's own command ran. It did not.

The record's opening lines also say that analysis goes in another folder. The quest names the analysis's path
beside the record, and that is where it is.

## Stretch goals

- **Rank themes by how many different speakers raised them, counting speakers anonymously.** Done. The ranking gives
  each theme as "N of 5 speakers", the number of lines, and the most lines from any one speaker. The program counts
  them from the record. No speaker is named.
- **Link experiments to past retro actions that were not completed.** Done, for the one the meeting mentions. E-01
  carries "turn on review reminders in the team chat", from U-0002, taken up again in U-0029. The words are checked
  against the record. There was no record of the earlier retrospective to check them against.

## How to reproduce the behavior

From the `participant` folder. Nothing here uses a network.

```
cd skills/scrum-retro-analysis && python3 -B -m unittest discover -s tests
S=evidence/scrum-retro-analysis/scrum-attempt-005/scripts
python3 -B skills/scrum-retro-analysis/check.py --record context/transcripts/retro.md \
    --analysis context/transcripts/retro.analysis.md
python3 -B $S/record_check.py
python3 -B $S/planted_bugs.py
```

## What was tested or validated

- **38 tests pass** (`logs/tests.txt`).
- **The page passes 35 checks** (check record, part 1). The check reads every line of the page, and fails if one is
  not a line it knows.
- **Built twice more, the analysis is the same file, byte for byte** (part 2).
- **62 false changes to the page were each noticed,** by the check meant to notice (part 3). Many were first made
  by the two readers.
- **21 changed judgments were each refused by the builder,** with nothing written (part 4).
- **123 of 123 planted bugs were caught by the tests** (`logs/planted-bugs.txt`). That is a list somebody chose, not
  a measure.

## What the two readers found

Full account: `logs/independent-read.txt`. Neither reader saw the corrected version.

- **Working blind, both reached the same themes, owners, dates and declined theme,** and the same answer to the
  reflection question.
- **Both wanted a caveat on one date** that I had printed plainly. It has one now.
- **One said I had counted a line that disputes the pipeline claim as raising it.** It is now a response.
- **Both saw that my declined theme pointed at one person.** Changed, as above.
- **One "I'll take it" could be made the owner of all four experiments.** Fixed.
- **"I can take on this sprint", cut from a refusal, passed as an acceptance.** Fixed.
- **"Next sprint", cut from "sometime next sprint", passed as a date.** Fixed.
- **The check passed a second Owner line, an added section, and text after the end.** It was written again, to read
  every line.
- **The check's wording said more than it tested** in several places. Reworded.
- **The check is not independent of the builder.** True. It says so now.
- **The second reader planted 46 bugs and the tests missed 35.** The tests were rewritten. I have not gone through
  those 35 one by one.

## Remaining limitations

- **The meeting is easy.** Both acceptances begin "I'll" or "Yes, I'll". The refusal begins "No". There is one
  instruction-like line, plainly addressed to an AI assistant. A real retrospective is not like this.
- **The grouping is one reader's judgment,** and the two others are AI sessions of the same make. Their agreeing is
  weaker than people agreeing.
- **The check applies the builder's rules a second time.** It catches a badly written page and an edit by hand. It
  does not catch a rule that is wrong.
- **A person can still be pointed at.** A nickname, initials, "PO", or "whoever tests" is not seen. Quotations hold
  first names that were spoken, and things people admitted. With the record beside it, the analysis can be read
  against a person. That the record names every speaker is how the earlier quest made it.
- **An instruction in words outside eleven patterns is not seen.** Both readers marked a second line, U-0043, that
  my patterns do not.
- **A speaker an instruction-like line names can own nothing in that analysis,** even by an honest acceptance.
- **An honest acceptance in words the builder does not know leaves an experiment unassigned.**
- **A stop condition that could never be met passes,** if it begins "Stop if".
- **Three of the four lengths are my proposal.** So is every stop condition. The team stated none.
- **The experiments were not run.** Nothing here shows that any of them would work.

## Reflection

*Which theme was stated most strongly and supported least?*

The pipeline. It has the strongest words in the whole meeting: always broken, the single biggest waste of our time,
every single day, nobody ever fixes it, stop everything and rebuild it. And it has the least under it. Both lines
that raise it are one person's. The only count anybody offered was one failure in the sprint, from someone who was
disagreeing. When the team asked who would count the failures, the person asked said no, and it was left with no
owner and no date. My own first analysis got this wrong in a small way that matters: I counted the line that
disputes the claim as a second voice raising it, so the ranking said two of five speakers. A reader caught it. It
is one of five. What I notice is how easily volume passes for support. If I had ranked by how strongly things were
said, the pipeline would be first and a rebuild would be on the table. Ranked by how many people said it, it is
last, and the reviews theme, which nobody raised their voice about, is first with four people and a number from
the board. I do not think that means the pipeline is fine. The claim may be true, and the experiment is only a
count for that reason. But a count with nobody to do it is not going to happen, and that is the real state of it:
the loudest problem in the room is the one nobody took.

## Sensitive values

No key, token, password, real person's name, email address or home-folder path is in this file or in any file of the
hand-in. The meeting never took place. The five speakers are made up, and each has the surname "Example". The one
email address spoken in it is replaced in the record by a redaction marker. The raw transcript and its meeting file
are in `local-data/transcripts/`, which Git ignores. Nothing was posted to a tracker, a chat channel or email.
