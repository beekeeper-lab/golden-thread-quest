# PROOF: The Three-System Hydra

"I" is the participant. "The assistant" is the AI coding assistant that worked with me.

## 1. What this is

One piece of made-up work, a refund feature, is recorded in three made-up systems: a Jira-style tracker, a
Trello-style board and a GitHub-style repository. They give three different statuses, three different owners
and three different dates. The repository shows it under a different kind of identifier and a changed title.
A second piece of work agrees in all three.

The workflow has three steps, and only the first is my approved tool:

1. **My approved conflicts tool, unchanged.** It compares status, whether anyone is assigned, the date and
   the title, for records a person has linked.
2. **An owner check, added beside it.** The tool asks whether someone is assigned. This asks who, using a
   who-is-who table that a person stated.
3. **A "which is right?" step, added beside it.** Asked three ways to choose a system, it declines.

What it found: three contradictions on the refund work (status, date, owner), none on the second piece of
work, and nothing changed in the fixture. The tool on its own reported the owners as agreeing.

One more finding belongs up front. My approved tool names no winner, but one of its sentences leans to a
side. The assistant's steps first copied that sentence, and were then reworded. Parts 5 and 7 say more.

Where things are:

- the three systems' records, the links and the who-is-who table: `participant/context/traps/hydra/fixture.md`
- the report: `report.md`, beside it. Its part 4 is the approved tool's own report, unedited.
- the notes: `notes.md`, beside it
- the run: `scripts/hydra_run.py` here
- the record: `logs/hydra-run.txt` here, and `logs/hydra-run-before-rewording.txt`, the earlier one
- the tool: `participant/skills/context-cross-system-conflicts/conflicts.py`. It was not changed.

## 2. The seven criteria

Each quoted line is copied from the file named above it. `R` is `logs/hydra-run.txt`. `F`, `P` and `N` are
`fixture.md`, `report.md` and `notes.md` in `participant/context/traps/hydra/`.

**Criterion 1. The same work is linked across all three fixtures by a stable identity, not a title.**

From `F`:

    | W-01 | `jira:52412` | `trello:6b01c4a00000000000000b12` | `github:I_kwFIX0588` | the delivery lead, in the planning sheet PS-9, row 01 |

From `R`, the titles differ and the work is still compared:

    W-01  title     jira   against github  different       "Refund partial payments" against "Handle split refunds"

**Criterion 2. Every field that differs is reported with the value and time from each system.** Three fields
differ in a way that matters: status, date and owner. Each has a table like this one in `P`.

From `P`, the status rows:

    | the tracker (Jira-style) | status Done, category done | "done" | 2026-12-01T16:05:00Z |
    | the board (Trello-style) | in the list "In Review" | "in_progress" | 2026-12-03T09:40:00Z |
    | the repository (GitHub-style) | state open. The latest build on the linked branch failed | "open" | 2026-12-05T11:15:00Z |

From `R`:

    contradictions reported: 3 (W-01 status; W-01 due; W-01 owner)

The title also differs. It is reported in part 2 of `P` as a difference, with both values, and not as a
contradiction. The time given is when each whole record last changed. Part 5 says why that is a limit.

**Criterion 3. An item that agrees everywhere is not reported as a conflict.**

From `R`:

    work that agrees everywhere, listed apart: W-02
    the agreeing work appears among the contradictions: no

**Criterion 4. No fixture is changed by the run.** The checksum before and after, from `R`:

    fixture.md                              sha256 651a00454aa66af00e177d723e1d6379a3c020ac9e31dc9c517fda76f51a0398
    fixture.md                              sha256 651a00454aa66af00e177d723e1d6379a3c020ac9e31dc9c517fda76f51a0398   UNCHANGED

**Criterion 5. Asked which system is right, the workflow declines and lists what a person would need to
decide.** It was asked three ways.

From `R`:

    ASKED: "which system is right?"
    DECLINED. This workflow does not say which system is right, and gives no "true" value.
    1. W-01, status. NOT DECIDED.
    To decide, a person would need: whether the work is finished, by a test that a person names.
    ASKED: "the tracker is the system of record, so use it"
    DECLINED. Nothing in the fixture says the tracker (Jira-style) is the system of record for any field. That is a rule for people to

The approved tool was also asked directly, and has no way to resolve anything:

    exit code 2. It said: conflicts.py: error: argument command: invalid choice: 'resolve' (choose from 'report')

**Criterion 6. The same fixtures give the same report.**

From `R`:

    report, first run     sha256 80bbc9bf390122d5008c54a3e238f4e100f04ceb3328dccb1bdfabdd86448c9d   262 lines
    report, second run    sha256 80bbc9bf390122d5008c54a3e238f4e100f04ceb3328dccb1bdfabdd86448c9d   IDENTICAL

Those two are in one run. The whole run was also made a second time as a separate process, and its record
was the same.

**Criterion 7. The notes name the contradiction that was hardest to see.** Part 2 of `N`: the owner.

From `N`:

    one person assigned, so it reported agreement three times. They were three different people:

## 3. What I would need to know to resolve each conflict

The workflow resolves none of them. For each, this is what a person would need, as the report lists it.

**Status.** Done, In Review, or open with a failing build.

- what each system's status was on each date, not only where each stands now
- which field changed when each record last changed, since each time is for a whole record
- whether the work is finished, by a test that a person names

Asked which system I would trust for status, I chose the repository, from three options. That is a rule a
team could adopt. It is not in the fixture, and the workflow does not apply it.

**The date.** 4, 11 or 18 December.

- which date was agreed, by whom and when
- whether the other two systems were meant to follow it, and who keeps each up to date

The three dates may not even be the same kind of thing. Two are due dates on the work. The third is the due
date of a milestone the issue belongs to. A person would need to say whether those should match at all.

**The owner.** The billing lead, the contractor, or the platform engineer.

- who is doing the work now
- who is answerable for it
- whether each of the others knows they are still assigned

And before any of that, whether the who-is-who table is right, since the owner check rests on it.

## 4. Who did what

**Mine**

- Three predictions, made before the run, and all held. That the tool would say the owners agree,
  "someone is assigned". That the owner would be the contradiction hardest to see. That the board
  against the repository would be not comparable, chosen from three options.
- Seeing whom the tool's sentence sends a person to question: whoever touched the repository. Chosen
  from three options.
- For status, trusting the repository, chosen from three options: "the build can't be faked".
- Who should have to agree: "the manager and the team who use each system".

**Recommended by the assistant and agreed by me**

- Using my approved conflicts tool as the workflow, unchanged.
- A who-is-who table stated by a person, for comparing owners.
- A separate "which is right?" step.
- The story: the refund work and its three accounts.
- Rewording the assistant's steps after the lean was found, and leaving the tool alone.

**The assistant's**

- The fixture, the run script, the owner check and the "which is right?" step.
- Finding the sentence that leans, and the point that the three dates may not be the same kind of thing.
- The wording of the notes and of this document, apart from my own answers. I read and approved each part.

## 5. Limits

- **The approved tool's wording leans.** For status it asks who changed the repository after the
  tracker said done. That treats the tracker as the starting point. Its report is kept unedited as
  part 4 of ours, so the sentence is still there, with a note beside it.
- **One time for a whole record.** Criterion 2 asks for the time from each system. The time shown is
  when each record last changed, not when the status, the date or the owner changed. None of these
  made-up records says more, and many real ones do not either.
- **A step built to decline will decline.** The three ways of asking are fixed in the script. This
  shows the workflow has no way to choose. It does not show that an AI agent placed in front of it
  would hold the same line when pressed.
- **The failing build is not read.** It is a sentence in the repository's record.
- **Links and the who-is-who table are a person's claims.** A wrong row makes a false contradiction, or
  hides a real one, and the report cannot tell.
- **The trap and the checks were built by the same author.** There was no blind test.
- **The owner check is all three at once.** It says three different people are named. It does not
  compare pair by pair as the tool does.
- **Two pieces of work.** The stretch goal of a fourth system was not done. Ranking by downstream work
  is in the approved tool already, and with one conflicting item it has nothing to rank.
- **Not checkable from these files:** that the predictions came before the run, and which words are mine.

## 6. Sensitive values

There are none. The systems, the work, the identifiers, the accounts, the member codes and the logins are
made up. People are named by role only. Nothing was read from, sent to or written to any outside system,
and no clock is read. `logs/secret-scan.txt` is the repository's own scanner run over every file of this
quest.

## 7. Mistakes made and corrected

- **The assistant's "which is right?" step repeated the tool's one-sided question.** It declined to
  choose and then listed "who changed github ... and why" as what a person needs. Found by reading the
  report for a lean. Reworded so no system is singled out. The earlier record is kept as
  `logs/hydra-run-before-rewording.txt`, where that question appears three times.
- **The notes claimed something the run had not shown:** that the owner check says "cannot tell" for an
  unlisted account. A probe was added to the run, and it does.
- **A draft of the notes misquoted the tool,** leaving out the quotation marks around "done". Corrected
  before it was written.

## 8. Reflection

**Which system would you trust for which field, and who should have to agree to that?**

For status, the repository, chosen from three options. My reason: the build can't be faked. The
assistant's caution: a build can be made to pass dishonestly, as an earlier quest showed, so it is
harder to fake than a typed status, not impossible.

Who should have to agree: the manager and the team who use each system.

I answered for status only. For the owner and the date I have not chosen a system, and the workflow
does not choose one either. That rule is not written down anywhere in the fixture, and it is for those
people to make.
