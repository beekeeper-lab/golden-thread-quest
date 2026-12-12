# Proof · github-reconciliation-report

Attempt: `github-attempt-018`. The quest names its files under `attempt-001`, and the application keeps the work
under `github-attempt-018`. The two folders hold the same files. In this file, `logs/...` and `scripts/...` are
inside either of them, and a path that begins `participant/` starts at the repository's top. "I" in this file is
the participant. The AI assistant wrote the words, and the participant read and approved the parts in their voice.

## How this was made

The participant made five decisions: to make the fixture, the report and the run record from a made-up GitHub that
holds every awkward case, with one read-only run against the real sandbox; to use seven states in a fixed order,
the first that fits; that "stale" means the item's last check is more than 14 days before the report's time of
asking, with the limit kept as one number in a rules file; that a transferred issue is reported as "moved" and its
redirect is read and not followed; and to do both stretch goals in a small form. The participant ran the one
command that reached the real GitHub in their own terminal, and answered two questions from their browser.

An AI assistant (Claude) wrote the program, the made-up GitHub, the tests, the scripts, the work files and this
file. One further AI session read the tool before the real GitHub was asked anything. Its findings changed the
tool, and are told below and in `logs/independent-read.txt`. A second AI session then read the finished hand-in as
a strict reviewer. What it found changed words in this file and the notes, and no program. No person other than
the participant has read it.

## The short version

- **One command.** `reconcile.py report` reads a list of local work, asks GitHub about each item that records an
  allowlisted repository and a number, and writes a report, a fetch log and a history. It reads no clock.
- **It only reads.** Each request is built as a GET with no body. No redirect is followed. The work file is never
  rewritten.
- **Every item gets exactly one of seven states,** the first that fits: unmapped, failed to fetch, missing, moved,
  closed, stale, mapped.
- **On the made-up GitHub, 24 items gave** 3 + 6 + 2 + 3 + 2 + 2 + 6 = 24. Each item's state is the one written by
  hand before the tool ran.
- **On my real sandbox, 11 items gave** 1 + 1 + 1 + 0 + 3 + 2 + 3 = 11, each as written by hand before the run.
- **Made twice, the same three files,** byte for byte, on the made-up GitHub and on the real one. "The same input"
  includes the history file beside the report: see criterion 7 below.
- **A transferred issue was shown on the made-up GitHub only.** My sandbox has none, and making one would have
  been a change to GitHub.

## The seven states, and why seven

The quest names five kinds of local work: mapped, unmapped, mapped to an issue that moved or closed, stale, and
failed to fetch. I use seven states because two of those five each hide two different next actions.

| | State | When | Next action is to |
|---|---|---|---|
| 1 | unmapped | no repository and number recorded, or one that cannot be read | record or correct the mapping |
| 2 | failed to fetch | GitHub could not be asked, or did not give the issue | run again, or check access |
| 3 | missing | GitHub answered 404 or 410 | check the number |
| 4 | moved | GitHub answered with a redirect | find where it lives now |
| 5 | closed | the issue is there and closed | finish the work, or reopen |
| 6 | stale | open, and last checked more than 14 days before | look at the issue again |
| 7 | mapped | none of the above | nothing |

The order is my choice. An item given an earlier state whose last check is also over the limit says so on its
line. No other overlap is reported. Exactly 14 days is not stale. A number that is a pull request is given a state
like an issue. The report says it is a pull request when the item is mapped or closed. **It does not say so when
the item is stale:** the second reader found that, and it is not corrected (see "What the second reader found").
An item whose repository is not on the allowlist is "failed to fetch": GitHub is not asked, and the repository is
not named in the report.

## How a transferred issue was handled

The tool does not follow the redirect. It reads where the redirect points, and stops.

- **The new repository is on the allowlist** (item W-18): the report names it as `[owner]/tools` and gives the new
  number, 7. That repository is not asked anything about the issue.
- **The new repository is not on the allowlist** (W-19): the report says so and names nothing.
- **The redirect gives the repository as a number, not a name** (W-20): the report says so, and gives the issue's
  new number. Finding the name would take a request to the new place, and that is not made.

In all three the item is an exception, "moved", and stays one until a person corrects the work file. The tool
never rewrites a mapping. The made-up GitHub holds the issues the three were moved to, and its own list of
requests shows that none was asked for (`logs/reconciliation-run.txt`, part 7).

Against the criteria, by number. Criterion 1: a transferred issue has one state, "moved", and no other. Criterion
4: each of the three has a reason and a next action, and the next action is a person's. Criterion 6 asks that a
failed item hold no private content, and I held a moved item to the same: a repository that is not on the
allowlist is not named, and the redirect's address is not written out. Criterion 7: the three come out the same
each time. Criteria 2, 3 and 5 are not about a moved item, except that it is counted once in the sum.

Why not follow it: following would send the token to wherever the redirect points, and would read a repository
nobody put on the allowlist. GitHub's own guidance says a client should follow redirects. I chose not to, and the
cost is that a person has to look.

**What is assumed and was not observed.** I have never seen the real GitHub answer for a transferred issue. A
summary of GitHub's documentation for this request lists status 301 for a transferred issue, 404 for one moved to
a place the caller cannot read, and 410 for a deleted one. It does not say what the redirect's address looks like.
The tool reads two forms, by name and by number, and reports any other as "moved, address not read". If the real
GitHub only ever uses the number form, the "named" case would never happen for real. The assistant read that
documentation through a summary, not word for word.

Any redirect for an issue is reported as "moved", including a temporary one (302 or 307), where the report adds
that it may not be a transfer. A transferred issue the token cannot see answers 404 and is reported "missing".

## The acceptance criteria

| | Criterion | Where it is shown |
|---|---|---|
| 1 | Every item is in exactly one state | `reconciliation-run.txt` part 5: each of 24 identifiers is under one state in the report, and it is the hand-written one |
| 2 | Counts sum to the total considered | part 4: the script reads the report's table, adds it up, and counts the work file's items itself: 24 and 24 |
| 3 | Each mapped item shows repository and issue number | part 6: the 6 mapped items, against repository and number written by hand |
| 4 | Each exception has a reason and next action | part 6: each of the 18 exceptions has both lines, with words in them |
| 5 | A stale item names its age and the limit | part 6: W-23 "21 days 0 hours", limit "14 days". W-24 has no time: age "unknown" |
| 6 | A failed item names the error class without private content | parts 6 and 8: six classes in the tool's own words; a marker in every made-up refusal is in no file |
| 7 | The same input produces the same report | part 3: three files the same both times, and again from nothing in another folder. The input includes the history file: see below |

The required files: `participant/context/github/reconciliation/fixture.md`, `.../reconciliation/report.md`,
`logs/reconciliation-run.txt` and this file.

**Criterion 7 has a condition.** The report shows a trend, so it is made from the history file beside it as well
as from the work file, the rules, GitHub's answers and the time of asking. The same five things give the same
report. The same four with an empty history give a report that differs in its trend section. The record's two runs
share one history. Asking again for an earlier time than the newest row writes the earlier report over the later
one, with no warning.

**The check that comes first** (the quest's hint). It is the first section of the report, and the tool prints it
second, after the line that gives the time of asking. Before any file is written it checks that the items given a
state are the work file's items, each once; that the counts sum; and that each state is the one the item's kept
facts give when a separate piece of the tool works it out a second time. If it fails, nothing is written. It
checks the tool against itself. The line about the sum cannot fail once the line before it has passed: it restates
it. The kept facts are taken as they are: if the tool misread an answer, or worked out "over the limit" wrongly,
the check would pass. It cannot tell whether GitHub's answer was true or whether a mapping is right. For criterion
2 the record does not rely on it: the record script does its own adding up.

## The real run

I ran `scripts/live_run.py` in my own terminal on 2026-12-03. Its record is `logs/live-run-summary.txt`.

- The work file is `participant/context/github/reconciliation/work-sandbox.json`: 11 items the assistant wrote
  from what earlier quests' records say my sandbox holds. The expected state of each was written in the script
  before the run. All 11 came out as expected.
- Counts: unmapped 1, failed to fetch 1, missing 1, moved 0, closed 3, stale 2, mapped 3. Sum 11.
- GitHub was asked 10 things: the repository once, and nine requests for an issue (eight different numbers, #4
  twice). The fetch log lists them.
- The times of last check in that work file were made up by the assistant, so "stale 2" shows the rule working
  on those times. It says nothing about when I last looked at those issues.
- The only real answer that was not an issue or a pull request was one 404. No real refusal (403, 429, a server
  error) and no real redirect was met. Criterion 6 is shown for real only by an item GitHub was not asked about.
- Asked twice with the same time of asking, GitHub gave the same three files, byte for byte.
- A work file with one identifier twice was refused and wrote nothing. That it sent no request is the tool's own
  word on the real path.
- I counted 4 open issues on the sandbox's Issues tab. The report found 4 different open issues. I confirmed
  issue 2 is in the closed list, and the report gives it as closed.
- Two of the "closed" items are pull requests, one merged and one not. The report says so for each.

The real report is `participant/context/github/reconciliation/report-sandbox.md`, with its log and history. It
holds numbers and states, and no title or text.

## What the first reader found

The reader was given the rules and the 24 items without their expected states, and asked to work out each state
by hand first. It matched the tool on 23. It put the pull request (W-04) under "failed to fetch", because the
rules then said "did not answer with an issue" and never mentioned pull requests. The rules now say.

It found nothing blocking, three things it called high, and a list of smaller ones. The three:

1. **The check could not see a wrong state.** A mapped item relabelled "closed" passed it. Now each item keeps
   the bare facts, and the check works the state out again from them. A test relabels items nine ways.
2. **The search for the token and the owner's name ran after the files were written.** Now it runs before, and
   nothing is written if either is found.
3. **The owner search could miss a name followed by a hyphen, and stopped every run for some owners.** Now an
   owner's name in an identifier or a file's name is refused before GitHub is asked.

Also corrected: a work file's name with markup went into the report; a repository off the allowlist was named
when the work file named it; a failed write could leave one new file behind; an age a few minutes over the limit
read "14 days 0 hours"; wording that claimed more than was known about a move or a failure; one future time
refused the run only after requests were sent. The full list is in `logs/independent-read.txt`.

The reader also listed what a person would want that the report did not give. One was added: the report now
names each item whose state changed since the row before. The others were not: see below.

## What the second reader found

It was given the finished hand-in and asked to act as a strict reviewer. It ran the tests, the record, the planted
bugs and the rehearsal again, made every saved file again from the saved inputs, and checked every checksum. All
matched. It said it would pass the hand-in, with corrections owed, and found nothing blocking. Its main points:

1. **A stale pull request is not said to be one.** True, and not corrected. The tool was not changed after the
   real run. No test covers it.
2. **Criterion 7 depends on the history file,** and this file did not say so. It does now, above.
3. **The section on a transferred issue cited no criterion by number.** It does now.
4. **The real run's script searched its saved files for the owner's name with the weaker pattern** that the first
   reader had faulted in the tool: a name next to a hyphen would be missed. True. The script was not changed, and
   the real run was not made again. The tool's own search, made before it writes, uses the stronger pattern.
5. **Claims that cannot be checked from the files,** such as "written by hand before the run". See the limits.
6. **Checks in the record whose label says more than they test.** See the limits.

The rest were wording, and are in `logs/independent-read.txt`.

## What this does not show, and what is not enforced

- **Whether a mapping is right.** "Mapped" means the issue exists, is open and was checked within the limit.
- **Anything real about transfers.** See above.
- **That the times are true.** Ages run from each item's recorded time to the time given on the command line.
  Neither is checked against a clock. A last check later than the time of asking is refused. Nothing else is.
- **403 is read as "not permitted".** GitHub also uses it when too much is asked in a short time. The next
  action says both.
- **Issues nobody's work points to** are not listed.
- **The sandbox's expected states came from the assistant's earlier knowledge of it.** They agreed with GitHub.
  Had they not, I could not have told a changed sandbox from a wrong tool without looking.
- **The report is ordered by state.** It does not sort by what to do first, or by age.
- **The trend belongs to the report's file name.** A row made from another work file is marked by a code, and is
  not compared item by item.
- **An owner whose name is also a word of the report's text** (such as "report") cannot be reported on.
- **"Each was built as a GET"** is the tool reading back the request it built itself. The real protection is that
  the program has no other kind of request in it.
- **Not tried:** very large answers, 500 items, two runs writing one report at once.
- **Not checkable from these files:** that the expected states were written before the tool ran (they are fixed
  values in the scripts, and nothing shows when they were typed); my two answers from the browser; that I approved
  the parts in my voice; what the first reader itself wrote, since `independent-read.txt` is the assistant's account.
- **Checks in the record that are weaker than their labels.** Check 1 compares two fixed lists and cannot fail.
  Check 13 looks for the check's line anywhere in the output, not first. Check 18 tests one phrase. Check 28 tests
  that the repository's name is absent, not the new number. Check 33 tests the total over five runs. In check 24
  the error classes are the tool's own words copied by hand: what is by hand is which item gets which. The record
  script was not changed after the real run, so these stand as they are.
- **Wording in the tool that is off.** A closed pull request is told "the issue was closed without it: reopen it",
  also for a merged one. A limit of 1 would read "1 days". An issue's whole answer is downloaded and read as data:
  only its number, state, reason for closing, repository and pull-request mark are used, and nothing else is kept.
- **Wording kept after the real run.** Two mapped items on one issue are each told of the other, so the sandbox
  report says it twice (S-01 and S-11). The tool was not changed after the real run to tidy a sentence.

## Sensitive values

No token, password or key is in these files: the token was set by me in my own terminal, and the run's script
searched the six files it saved for it. No person's name, login, email address or home-folder path is here, and the
repository's owner is written `[owner]`. No title or text of an issue is kept anywhere: the tool does not store
them. The owner's name is read from a file under `local-data/`, which Git ignores. The repository's secret scanner
was run over every file of the hand-in and reported nothing: its output is `logs/secret-scan.txt`.

## Stretch goals

- **Link each exception to a log entry.** Each exception GitHub was asked about cites a numbered line of the fetch
  log beside the report. The four items GitHub was not asked about say so.
- **Trend over several syncs.** The history keeps one row of counts, and each item's state, for each time of
  asking. The report shows the last five rows and names the items that changed state since the row before. Part
  10 of the record shows it: a day later W-05 passes 14 days, stale goes from 2 to 3 and mapped from 6 to 5.

## Reflection

*Which state is easiest to hide a problem in?*

Mapped. It is what is left when nothing else fits, so anything the tool does not test for lands there, and nobody
reads the rows that look fine. A record pointing at the wrong open issue is "mapped", and stays mapped for as long
as that issue is open. I thought the answer would be one of the error states. The reader's point changed my mind:
the good state is the one with the weakest check.

Failed to fetch is second. On a bad day a big failed count hides what those items would have been. So I would
sooner have the report say what "mapped" does not mean than show a big number that looks like good news.

## To reproduce

From the `participant` folder:

```
cd skills/github-reconciliation-report && python3 -B -m unittest discover -s tests
```

```
python3 -B evidence/github-reconciliation-report/attempt-001/scripts/record_evidence.py --dry
```

```
python3 -B evidence/github-reconciliation-report/attempt-001/scripts/planted_bugs.py
```

The real run needs a token and the sandbox, and is run by a person: `scripts/live_run.py`. With `--rehearse` it
runs the same steps against the made-up GitHub.
