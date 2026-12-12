# Proof: tracing what a proposed change touches, and where the trace stops

Quest `ba-change-impact`, attempt `ba-attempt-010`. Written by an AI assistant (Claude) at my direction. "I" below
is the participant. The six choices and the reflection are mine. The assistant wrote the made-up repository, the
tool, the tests, the by-hand answers and the checks, and the proof says "the assistant" for those. "By hand"
always means: worked out without the tool.

Everything traced here is made up: a small invented repository for an invented restaurant's booking program. No
real repository, tracker or other system was read or contacted.

## What was built

A small tool, `participant/skills/ba-change-impact/impact.py`. It is given a repository and a proposed change. It
shows which requirements, code, tests, pages and release notes the change touches, with the file and line that
says so, and it lists the places it could say nothing about. It only reads.

| Required file | Where |
|---|---|
| The made-up repository | `participant/context/impact/sample-repo` |
| The impact report | `participant/context/impact/impact-report.md` |
| The record of the trace | `logs/trace-run.txt` in this folder |
| This proof | `PROOF.md` in this folder |

Beside them: `logs/tests.txt` (133 tests), `logs/planted-bugs.txt` (114 planted, 114 noticed),
`logs/independent-read.txt`, `logs/secret-scan.txt` and a `README.md` that says how each was made.

A checksum (sha256) is a short fingerprint of a file's exact contents. Change one byte and the checksum is
different. The proof uses it to show that two runs gave the same report and that the repository was not changed.

## The made-up repository and the change

The repository has 21 files: 19 in five areas, one proposed change and a README.

| Area | Folder | Files | The mark its files carry |
|---|---|---|---|
| Requirements | `requirements/` | 5 | `@depends-on`: the requirements this one leans on |
| Code | `src/` | 5 | `@implements` |
| Tests | `tests/` | 3 | `@verifies` |
| Documentation | `docs/` | 4 | `@describes` |
| Release | `release/` | 2 | `@includes` |

A mark is a line in the file such as `# @implements REQ-1, REQ-3`. The identifier of a requirement is the name
of its file: `requirements/REQ-3.md` is REQ-3.

The proposed change, `changes/CHG-1.yaml`, raises the guest limit for one booking from 6 to 8. It says it is
about REQ-3 and gives two sets of old words to search for: "6 guests" and "six guests". The change is only
proposed: the repository still says 6 everywhere.

The assistant planted traps on purpose: two files with no mark that still state the old limit, one page with no
mark and nothing about the limit, one mark that names a requirement that does not exist (REQ-8), and a
requirement two links away from the change.

## The choices I made

The assistant put each of these to me as a question, with a small worked example. I chose.

1. **The links live inside the files, as marks.** A code file says which requirement it carries out, in a
   comment. The link is then read, and goes stale, together with the file it describes.
2. **The change is a small file with its own identifier, and it lists the old words.** The tool follows
   identifiers first. The search for the old words is a second, weaker way of finding things, and what it finds
   is kept in a pile of its own.
3. **Every step between requirements is followed, and the distance is shown.** REQ-9 leans on REQ-7, which
   leans on REQ-3, so REQ-9 is reached at 2 steps. Reached is not the same as "has to change", and the report
   says so.
4. **A file the tool has nothing to go by is "could not be traced".** It is never counted as unaffected.
5. **Every reason is a file, a line number and the line.** The tool does not judge whether two requirements
   contradict each other. A person does.
6. **For the stretch goal, the trace back from a test.** I chose not to estimate the work in each area. The
   numbers in the report count files. They are not an estimate, and the report says so.

## What the trace found

The four piles, as the report gives them. The assistant worked the same answer out by hand, and showed it to
me, before the tool existed.

| Pile | Files | Which |
|---|---|---|
| Affected, found by identifier | 10 | REQ-3, REQ-7, REQ-9; `booking.py`, `seating.py`, `kitchen.py`; `test_booking.py`, `test_seating.py`; `guide.md`; `notes-2.3.md` |
| Affected, found by the old words only | 2 | `src/confirmation.py`, `docs/faq.md` |
| Checked and not affected | 6 | REQ-1, REQ-12; `hours.py`; `test_hours.py`; `opening.md`; `notes-2.4.md` |
| Could not be traced | 1 | `docs/history.md` |

Also reported: the mark REQ-8 on line 2 of `tests/test_seating.py` names a requirement the repository does not
have; no release file carries a mark that names CHG-1; REQ-7 has nothing marked in documentation or release, and
REQ-9 has nothing marked in tests, documentation or release.

## The hardest link to find, and what could not be traced

**The hardest link to find** was `docs/faq.md`. It carries no mark, so nothing links it to REQ-3 by identifier
(criterion 5). And it does not say "6 guests": line 5 says "Can I bring six guests?", with the number as a word.
It was found only because the change file lists "six guests" as a second set of old words. Had the change listed
only "6 guests", this page would have landed under "could not be traced". The report cites the file and the line
(criterion 2), and files it under "found by the old words only", apart from the files found by identifier,
because a text match is weaker than a link.

**What could not be traced:**

- `docs/history.md`. It has no mark and none of the old words. The tool had nothing to go by, so the report
  lists it under "could not be traced" and does not call it unaffected (criterion 4). A person reading it would
  probably clear it. The tool cannot.
- The mark `REQ-8` on line 2 of `tests/test_seating.py`. The repository has no REQ-8, so that link leads
  nowhere. It may be a slip for another requirement. The report lists it in its own section (criterion 4).
- **Why** REQ-7 matters. The link to REQ-7 was found: REQ-7 leans on REQ-3. But the reason it matters is line 5
  of `requirements/REQ-7.md`, "a table seats at most 6", which clashes with a limit of 8. The tool found the
  file and cited the mark on line 3. It did not find line 5. A person had to read the file to see it.

## What a person sees that the report does not

The report is written by the tool. "Affected" in it means "look here". For a file found by identifier, the line
it cites is the mark, not the line that would have to change. Reading the files gives more:

- `requirements/REQ-7.md` line 5 says a table seats at most 6. With a limit of 8 guests and one table for each
  booking, the two requirements contradict each other. This is the most important finding, and it is a
  person's, not the tool's.
- `src/seating.py` line 4 is `SEATS_AT_A_TABLE = 6`. A party of 7 or 8 would get no table even after the
  booking limit is raised. `tests/test_seating.py` tries a party of 4 only.
- `src/booking.py` line 4 is `MAX_GUESTS = 6`: the limit itself, as a number in the code. The old words do not
  find it. The mark on line 2 does.
- `docs/guide.md` line 9, `docs/faq.md` line 5 and `src/confirmation.py` line 4 still tell the customer 6.
- `release/notes-2.4.md` is the draft of the next release, where this change would be announced. The report
  files it under "checked and not affected", because no mark and no old word leads there. `release/notes-2.3.md`
  is listed as affected, though it is a note already published.
- REQ-9 and `src/kitchen.py` are listed as affected at 2 steps. They are about showing the table number, which
  this change does not touch. A person would clear them.

## The acceptance criteria

The check numbers are those in `logs/trace-run.txt`, which has 38 checks, none failed.

| # | Criterion | How it is met | Where it shows |
|---|---|---|---|
| 1 | The report covers requirements, code, tests, documentation and release | One section for each area, in that order. An area with no files is reported as "nothing could be checked there", not left out | Report sections 1 to 5; checks 4, 31 |
| 2 | Each affected item cites the file where it was found | All 12 affected files have evidence under them: 15 pieces, each a file, a line number and the line. The evidence script opened each file and found that line there | Checks 7, 8, 9 |
| 3 | A place with no impact states how that was checked | Each area says how many files were read, which mark was followed and what was searched for. Each cleared file says which requirement its mark names, and that neither the old words nor the change's name is in it. With no old words, the tool says the search did not run | Checks 12, 13, 29 |
| 4 | Items that could not be traced are listed, not assumed unaffected | `docs/history.md` is under "could not be traced". So are, in runs on changed copies, two files once the old words are taken away, and a hidden file | Checks 10, 11, 28, 30 |
| 5 | Links rely on identifiers, not only on text search | The 10 files found by identifier are found the same with no old words at all. Text matches are in a pile of their own | Checks 17, 27 |
| 6 | The trace does not change any file in the repository | The checksums of all 21 files are the same after every run. Writing the report inside the repository is refused. On a copy that cannot be written to, the trace gives the same report | Checks 23, 24, 25, 26, 35 |
| 7 | A reviewer can reproduce the trace from the sample repository | Three runs gave the same bytes. The report handed in is byte for byte what the tool writes. Its last section gives the command | Checks 20, 21, 36 |

**The check the quest asks for by name** ("every listed impact cites a file and untraced areas are reported") is
checks 7, 8 and 9 for the first half and checks 10, 11, 30 and 31 for the second.

**The quest's hint** says a trace that finds nothing is either a clean change or a weak search, and to say
which. This trace found a good deal, so the hint does not bite on the sample. The tool still answers it in three
ways. Each area that finds nothing says how it was checked and how many files could not be traced. A change
with no old words gets the heading "a weaker search than usual" and the plain statement that the word search
did not run (check 29). And an area with no files is called "not 'no impact'" (check 31).

**The stretch goals.** The trace from a test back to its requirement is done: `impact.py back`, shown in step 8
of the log (checks 32 and 33). From `tests/test_seating.py` it goes to REQ-7 and on to REQ-3, and shows REQ-8 as
a name that leads nowhere. The estimate of work in each area is **not done**. That was my choice.

## How the tool was tested

- **By hand first.** The assistant worked out the reach, the four piles and the line of each mark and showed
  them to me before writing the tool. The tool's first run matched.
- **133 tests** (`logs/tests.txt`). Each compares what the tool did with a fact written in the test. One test
  states no fact: it only checks that the report handed in is what the tool writes now.
- **114 planted bugs** (`logs/planted-bugs.txt`). One thing is broken in a copy of the tool and the tests are
  run. All 114 are noticed, each by a stated fact. This shows that the tests notice these 114 ways of breaking
  the tool. It does not show there is no other way: the two readers found eleven the tests then missed.
- **A second way** in the evidence script: it reads the files itself, with its own few lines and none of the
  tool's code, and gets the same reach and the same piles (checks 17 and 18).

## What the independent readers found

Two further AI sessions read the work, each with its own copy and no knowledge of how it was made. Neither is a
person. `logs/independent-read.txt` is the assistant's account of both.

**The first** worked the answer out by hand from the rules and the repository, then tried to break the tool. Its
by-hand answer was the report's on every item. It could not make the tool write into a repository. It did find
real faults in cases the sample does not have, and the assistant ran each one before fixing it:

- inside the five areas, a hidden file, a linked folder and a folder that cannot be opened were skipped without
  a word. They are now listed under "could not be traced" (criterion 4);
- with no old words, the report still said every line had been searched for them. It now says the search did
  not run (criterion 3);
- three cases ended in a Python error. They now end cleanly;
- a requirement the change names was filed as untraced when its own file could not be read;
- a release note naming the change in plain words was called "not affected";
- eight ways of breaking the tool that the tests did not notice, and two checks in the evidence log that were
  tagged "by hand" but compared the tool with itself.

**The second** reviewed the finished work after those fixes. It judged all seven criteria met, made the report
again byte for byte, and found no name, path, date or time in the logs. Its main point is the section "What a
person sees that the report does not" above. It also found three edge rules with no test and four check
sentences that claimed slightly more than their code tested. All were fixed.

The fixes made after each reading were not read again by that reader. The last ones have been seen by nobody
but the assistant.

## What could not be done, and what cannot be checked from these files

**Not done**

- The estimate of work in each affected area (the other stretch goal).
- Any judgement by the tool of whether a file really has to change, or whether two requirements contradict.
- A trace of a real repository. The quest forbids it, and none was read.

**Limits of the method**

- A mark can be wrong. A file marked with the wrong requirement is followed to the wrong place with no warning.
- A file that should carry a mark and does not is found only if it happens to hold the old words.
- The old limit said in other words ("at most 6", `MAX_GUESTS = 6`) is not found by the word search.
- Distance is shown but nothing is weighed by it. A file 2 steps away is listed like one named directly.
- A mark the tool cannot read in full, such as `@implements REQ-1 and more`, puts its file under "could not be
  traced", though a person can read it. That is the cautious side. `SKILL.md` lists more such limits.
- The sample is tiny and its traps were planted by the same assistant that wrote the tool. This says little
  about a real project.

**Not checkable from these files**

- That the by-hand answers were agreed before the tool was written. That is my word. In the files, the answers
  sit in a script written by the same assistant.
- That the order of work was as told here: the files carry no history of it.
- What the two readers did. Their reports are not handed in; `logs/independent-read.txt` is the assistant's
  account.
- That the "second way" is independent. It shares no code with the tool, but one assistant wrote both.
- That the same report comes out on another machine or another version of Python. All runs were on one.

**How the logs were made.** `trace-run.txt` and `planted-bugs.txt` are written by the scripts in `scripts/`.
`tests.txt` was saved by hand: the two command lines were typed above the output, and the run time was replaced
by "(time not kept)". `independent-read.txt` was written by hand by the assistant.

## Sensitive values

There are none. The repository is invented and holds no name of a person, no address and no credential. The
logs show the temporary folder as "(the copy)" and carry no time of day. `logs/secret-scan.txt` is the scan of
every file handed in for this quest.

## Reflection

*Where in a real project would this trace be weakest, and what would make it stronger?*

I think this trace would be weakest wherever the marks are missing or out of date.

The tool can only follow a link that someone wrote down. In the made-up repository the marks were put in
carefully, and even there two files that state the old limit had none. In a real project I would expect far more
files with no mark, and marks that were right when written and wrong a year later. The tool cannot tell an old
mark from a true one.

The second weak place is the word search. It found the page that said "six guests" only because somebody thought
to list that spelling. It did not find `MAX_GUESTS = 6`, or "a table seats at most 6", which was the line that
mattered most.

Two things would make it stronger. The first is a check that runs whenever files change and fails when a code or
test file has no mark, or a mark that names a requirement that does not exist, so that gaps are caught when they
are made. The second is a person reading every file the trace lists, and every file it could not trace, before
anyone relies on it. The trace says where to look. It does not say what is there.

I have not run this on a real project, so this is a judgement and not something I measured.
