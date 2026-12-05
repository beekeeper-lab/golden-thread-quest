# Proof: a traceability matrix that names its gaps

Quest `context-traceability-matrix`, attempt `context-attempt-012`. Written by an AI assistant (Claude) at my
direction. "I" below is the participant. The eight choices and the reflection are mine. The assistant wrote the
made-up data, the tool, the tests and the by-hand answers, and the proof says "the assistant" for those. "By hand"
always means: worked out without the tool.

Every record, title and identifier used here is made up. The "project" is one small file of 24 invented records.
No project, tracker, repository or other system was read or contacted.

## What was built

A small tool, `participant/skills/context-traceability-matrix/trace.py`. It reads records of six kinds, in order:
intent, decision, work item, implementation, test, outcome. Each record names the earlier records it comes from,
by identifier. The tool follows those identifiers and shows, for each intent, what it reaches at every later
stage and where the thread is missing.

| Required file | Where |
|---|---|
| The made-up records | `participant/context/trace/data.md` |
| The generated matrix | `participant/context/trace/matrix.md` |
| The record of the build | `logs/trace-run.txt` in this folder |
| This proof | `PROOF.md` in this folder |

Beside them: `logs/tests.txt` (124 tests), `logs/planted-bugs.txt` (101 planted, 101 noticed),
`logs/independent-read.txt` and `logs/secret-scan.txt`.

A checksum (sha256) is a short fingerprint of a file's exact contents. Change one byte and the checksum is
different. The proof uses it to show that two builds gave the same page.

## The choices I made

The assistant put each of these to me as a question with two options and their costs. I chose.

1. **Each record names what it comes from.** The link lives in the later record and points back: a decision says
   `"from": ["INT-01"]`. The other option was a separate list of links. I wanted a record and its links to be
   read, and to go stale, together.
2. **A record may point to any earlier stage.** A work item may come straight from an intent. The stage that was
   skipped then shows as a gap, and the link is listed as one that skips a stage. The other option was to refuse
   such data, which would hide exactly the gaps the quest asks for.
3. **A record may come from more than one record.** It then appears in the row of each intent it serves. Records
   are counted once; cells may repeat them.
4. **A link to an identifier that is not in the data is a "broken link".** It is reported, it links nothing, and
   the matrix is still built, with a warning at the top. Still refused outright: the same identifier twice, and a
   link to the same stage or a later one.
5. **Dead ends are listed.** A decision that led to no work, a work item with nothing built, an implementation
   with no test. Without this, a row that looks full could hide untested work.
6. **Of the two stretch ideas, one.** The tool shows which outcomes rest on untested work. It does not report
   the age of a link: the records carry no dates.
7. **`INT-1` and `INT-01` in the same data are refused.** The first reader found the tool took them as two
   intents. I chose to refuse the same number written two ways, because it is the likeliest typing mistake.
8. **A test with nothing built behind it gets its own list.** The first reader found that a test linked straight
   to an intent counted as "tested" with no implementation. I chose to keep counting it and to say so in a list.

I also approved, before the tool was written, the made-up story with its planted gaps and the matrix the
assistant worked out from it by hand.

## The made-up data and its gaps

`data.md` is an invented online shop: 4 intents, 3 decisions, 4 work items, 5 implementations, 5 tests and 3
outcomes. The quest's hint is to start from the gaps, so the story was written around them:

| Planted | Where |
|---|---|
| An intent nothing was done for | INT-04 |
| A stage skipped | WRK-03 comes straight from INT-02, with no decision |
| An outcome claimed with nothing built | OUT-03 comes straight from INT-03 |
| Work with no reason behind it | DEC-07, and WRK-07 and OUT-07 after it |
| A link to a record that is not there | IMP-08 names WRK-08 |
| A test of nothing | TST-09 comes from nothing |
| One record serving two intents | IMP-04 comes from WRK-01 and WRK-03 |
| Untested work inside a row that looks full | IMP-02 has no test, and OUT-01 rests on it |

The matrix the tool built, which is the table in `matrix.md`:

| Intent | Decisions | Work items | Implementations | Tests | Outcomes |
|---|---|---|---|---|---|
| INT-01 | DEC-01 | WRK-01, WRK-02 | IMP-01, IMP-02, IMP-04 | TST-01, TST-04 | OUT-01 |
| INT-02 | **GAP** | WRK-03 | IMP-03, IMP-04 | TST-03, TST-04 | **GAP** |
| INT-03 | DEC-03 | **GAP** | **GAP** | **GAP** | OUT-03 |
| INT-04 | **GAP** | **GAP** | **GAP** | **GAP** | **GAP** |

Ten of the twenty cells are gaps. Under the table the page has nine lists: gaps, intents with no test, tests with
no intent, orphans, broken links, dead ends, links that skip a stage, outcomes that rest on untested work or on
nothing built, and tests with nothing built behind them. Then a table of all 24 records.

## How an orphan is detected at each stage

An **orphan** is a record that is not an intent and that no intent reaches. An intent **reaches** a record when
a chain of `from` links leads from the record back to the intent.

The tool works it out the same way at every stage. It takes the records in the order of the stages. For each
record it gathers the records named in its `from`, and everything those records had gathered. Links only go to
an earlier stage, so by the time a record is looked at, all its sources are done. A record is an orphan when
what it gathered holds no intent. Only identifiers are followed. A title is never looked at (criterion 1).

| Stage | A record of this stage is an orphan when | In the made-up data |
|---|---|---|
| Decision | its `from` names no intent that is in the data | DEC-07: its `from` is empty |
| Work item | none of its sources is an intent or a reached decision | WRK-07: comes from the orphan DEC-07 |
| Implementation | none of its sources is an intent or is reached | IMP-08: its only source, WRK-08, is not in the data |
| Test | none of its sources is an intent or is reached | TST-08: comes from the orphan IMP-08. TST-09: from nothing |
| Outcome | none of its sources is an intent or is reached | OUT-07: comes from the orphan WRK-07 |

How this meets the criteria:

- **Criterion 1.** Reach follows identifiers only, so a record cannot be saved from being an orphan by a title
  that matches. Two records with one title are not joined (a test), and with every title made the same the six
  orphans do not change (`trace-run.txt` check 25).
- **Criterion 2.** The orphans section has one line for each of the five stages after intent, and says "none"
  for a stage with no orphan, so all the stages are covered there as well as in the matrix.
- **Criterion 3.** An orphan and a gap are the two sides of one missing link. Seen from the intent, a stage it
  reaches nothing at is marked **GAP**. Seen from the record, a record no intent reaches is listed as an orphan.
  INT-04's row is five gaps; DEC-07 is in no row and is listed.
- **Criterion 4.** A test with no intent behind it is an orphan of the test stage: TST-08 and TST-09 are in
  both lists. The other direction, an intent with no test, is read from the matrix: INT-03 and INT-04 have a gap
  under Tests (check 8).
- **Criterion 5.** A backward trace from an orphan shows where its thread ends and closes with "Intent reached:
  NONE" (check 20, from TST-09). From a record that is not an orphan it names the intent (check 18).
- **Criterion 6.** A forward trace from an intent shows only records that intent reaches, so no orphan can
  appear in it (check 22). A forward trace started at an orphan says that no intent reaches it.
- **Criterion 7.** Orphans are listed in the order of the stages and then of their numbers, whatever the order
  of the records in the file (a test), so the list is the same at every build.

A broken link makes orphans too. IMP-08 names a work item that is not in the data, so nothing joins it to an
intent, and TST-08 after it is an orphan as well. The tool does not guess what WRK-08 might have been.

## The acceptance criteria

"Check" numbers are the numbered lines of `logs/trace-run.txt`. Each says where its answer comes from. The ones
tagged `[by hand]` compare what the tool wrote with facts I approved before the tool existed. They compare
identifiers. The tool's sentences were not predicted and are not compared. A check does lean on a few of the
tool's words to find its way: the headings of the lists, the labels that close a trace ("Intent reached:"), the
stage words in the list of gaps, and the word NONE.

| # | Criterion | Evidence |
|---|---|---|
| 1 | Each link uses stable identifiers, not titles | Check 6: every cell holds identifiers of records in the data. Check 25: with every title the same, the table and all nine lists are unchanged. Check 26: a link written as a title is refused |
| 2 | The matrix covers the six stages | Check 3: one row per intent, five columns for the later stages, the 20 cells as worked out by hand. Check 13: all 24 records listed |
| 3 | A stage with no link is marked as a gap, not left blank | Check 4: the 10 gaps named. Check 5: no cell is blank, 10 say **GAP** |
| 4 | A test with no intent and an intent with no test are both reported | Check 8: TST-08 and TST-09; INT-03 and INT-04 |
| 5 | A backward trace from an outcome reaches its intent | Check 18: OUT-01 reaches INT-01 and no other. Check 19: the records on the way |
| 6 | A forward trace from an intent reaches its tests and outcomes | Check 21: INT-01 reaches TST-01, TST-04 and OUT-01. Check 22: no other record is shown |
| 7 | The matrix is identical across two runs | Check 14: two files, one checksum, taken by `/usr/bin/shasum`. Check 15: it is the one the tool printed |

Three further things support the table.

- **A second way.** The script that wrote the log works the matrix and the orphans out again itself, walking
  forward from each intent, with none of the tool's code. It gets the same 20 cells and six orphans (check 11).
- **Tests.** 124 tests. 121 of them run the tool on small made-up data and compare what it wrote or printed
  with facts written in the test. Two read the tool's source. One checks the names of the modules it loads:
  none is a network or clock module, though `os` is among them. The other checks that its only write makes a
  new file and renames it. One test compares `matrix.md` with a fresh build.
- **Planted bugs.** 101 ways of breaking a copy of the tool, one at a time. The tests noticed all 101: 92
  through a test that states a fact, and 9 only because the broken copy stops with an error before any
  comparison is made. Most of those 9 are bugs whose whole point is such an error. This shows a test fails for
  those 101 ways, not that no other way exists.

The safety rules of the quest: the data is invented and says so at its top; the tool loads no module that can
contact anything; and a link is shown only when an identifier in the data stands behind it. WRK-08, which is named but
is no record, is in no cell (check 6).

## What the independent readers found

Two further AI sessions read the work. They are not people. `logs/independent-read.txt` is the assistant's
account of what they reported.

**The first reader** had the quest's text, the data, the tool and its tests, and not the matrix, the logs or the
by-hand answers. It was asked to work the answer out by hand first, then run the tool, then attack it.

- Its by-hand answer matched the tool on every item: the 20 cells, the 10 gaps, the six orphans, the broken
  link, both one-sided lists, the dead ends, the skipped stages, the outcomes at risk and both traces.
- It reported no blocking finding, and that it could not make the tool link by title or show a link with no
  identifier behind it.
- It rated two findings high, nine medium and eight low, and listed behaviours with no test. All were at the
  edges. The two high ones: the data file could be written over when named in other capitals, and a block could
  be skipped without a word. Both are fixed.
- Two findings became my choices 7 and 8.
- Left as they are, and stated as limits below: only the last record of a dead thread is listed; a file that
  begins with the tool's mark is taken as the tool's own; `--out` may name any folder; a leftover working file
  is named but not removed; the same data under another file name gives a page that differs in one line; a
  forward trace from a test says "Tests reached: NONE"; which characters cannot be shown depends on Python.

The first reader has not seen the changes made after its report. The tests grew from 101 to 123 and the planted
bugs from 73 to 94 while its findings were being fixed.

**The second reader** had the whole hand-in as it then stood: the quest's text, the data, the matrix, the tool,
its tests, the scripts, the logs, the README and this proof. It was asked to assume the proof claims too much and
to check every sentence, count and check number against the files.

- It reported no blocking finding. It judged all seven criteria met and all four required files present.
- It confirmed by its own runs: `matrix.md` is byte for byte a fresh build; the script reproduces
  `trace-run.txt`; the tests and the planted bugs give the logged results; every check number cited in this
  proof shows what is claimed; the second way of working out the matrix shares no code with the tool.
- It rated two findings high. Both were false sentences and both are corrected. The README said every run in
  the logs used read-only copies, which was true of `trace-run.txt` only. This proof cited a test of the order
  of orphans that did not exist. The test has been added, with two planted bugs for it.
- It rated seven medium and six low. Fixed among them: a json block could still be read inside a comment that
  closed and opened again on one line; the proof said the checks "never" use the tool's wording, which was too
  strong; three checks in the log were weaker than their labels; four planted bugs were noticed for a reason
  other than the one written. The planted-bug log now counts apart the bugs noticed only through an error.
- One medium finding was about a sentence of my reflection, which said one gap was "the easiest to plant" though
  the assistant wrote the data. The assistant put a replacement to me and I approved it.
- Left as they are, and stated as limits below: a json block inside other HTML is read; the prose of a data
  file cannot mention the json fence; a matrix saved with Windows line ends is refused.

The second reader has not seen the changes made after its report either. The tests grew to 124 and the planted
bugs to 101.

## What could not be done, and what cannot be checked from these files

**Not done.**

- **The age of a link** (a stretch idea). The records have no dates and the tool reads no clock.
- **Anything on a real project.** The quest asks for invented data, and that is all there is.

**Limits of the tool.**

- It cannot tell whether a link is true. A record that names the wrong source gives a wrong matrix and no gap.
- "Tested" means a test is linked after an implementation. Whether the test really checks it is not known.
- Only the record where a thread stops is listed as a dead end. In the data, WRK-02 is not listed, though its
  only implementation, IMP-02, is.
- A forward trace started at a test says "Tests reached: NONE", meaning none after it.
- Any file whose first line is the tool's mark is replaced by a build. A matrix saved again with Windows line
  ends is refused as not the tool's own.
- `--out` may name any folder that exists. Only the file name is held to a plain name.
- A working file left by a build that was stopped blocks the next build until it is deleted by hand.
- Which characters in a title "cannot be shown" depends on the version of Python. A title made only of a
  blank-looking letter is accepted.
- The same data under another file name gives a page that differs in the one line that names the file.
- Two builds at the same moment to the same file are not guarded against.
- A json block inside HTML other than a comment, such as `<pre>`, is not noticed and is read as data.
- The prose of a data file cannot hold the json fence on a line, even as an example: the file is refused.
- If the output is piped to a program that stops reading, Python prints an error note of its own.
- No test covers line ends that are a lone carriage return, or how long a run takes.

**Not checkable from these files.**

- That the by-hand matrix and lists were agreed before the tool was written. They are in the script
  `record_evidence.py` as plain identifiers, but the files do not show when they were written.
- The facts tagged `[by hand, later]` in the log were worked out by the assistant without the tool, but after
  that agreement, while the rules were being written. They are weaker evidence.
- That I made the eight choices, and that the reflection is mine.
- What the readers did. The account of it is the assistant's.
- History: on the first run of the tests, four failed. Three were mistakes in the tests and one was a real gap
  in the tool (a block opened as "``` json" was skipped). Twice a planted bug was not noticed and turned out
  not to change the result; each was replaced, and the script says which and why. The earlier counts of tests
  and planted bugs given above are from memory of those runs, not from a kept file.
- That the two folders named in the README hold the same files can be checked only where both are present.
- That the same page comes out on another machine. Every run here was on one.

## Sensitive values

There are none. The data is invented, no system was contacted, and no credential was needed or used. The files
handed in hold no personal name, address, account or home-folder path. `logs/secret-scan.txt` is the scan of
them.

## Reflection

*Which link in a real project would be hardest to keep up to date?*

I think the link from an outcome back to what was built would be the hardest to keep up to date.

The earlier links get made while the work is happening. A work item is opened because of a decision, and code is
written because of a work item, so the person making the record has the source in front of them. An outcome is
different. It is noticed weeks or months later, often by someone else and in a different place, and nobody goes
back to say which piece of work it came from.

The made-up data shows what that looks like. OUT-03 claims a result for INT-03 with nothing built in between,
and the row still looks half full.

A close second is the link from an implementation to its test. It exists on the day the test is written, but the
code keeps changing afterwards and the link does not say whether the test still checks it.

I have not run this on a real project, so this is a judgement and not something I measured.
