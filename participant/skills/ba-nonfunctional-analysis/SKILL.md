---
name: ba-nonfunctional-analysis
description: Walk one story through a fixed checklist of quality and operational areas (performance, accessibility, security, privacy, availability, auditability, supportability), write each finding as a requirement a test could fail, a marked gap with a question and an owner, or a reasoned not-applicable, and check the form of the result.
---

# Quality and operational requirements for one story

Use this when a story says what a system does and nobody has yet asked what else must be true for it to work
on a real day. The work is done by a person and an assistant, by reading and asking. The tool here checks the
form of what they wrote. It does not do the analysis and cannot judge it.

Use made-up stories and invented figures for practice. Never state a real system's speed or compliance.

## The three files

| File | What it is |
|---|---|
| `story.md` | the story, with its criteria in a table: `\| AC-01 \| text \|` |
| `checklist.md` | the areas, in a table `\| CODE \| Area \| Ask \|`, and one line that starts `Vague words: ` |
| `analysis.md` | one `## Area` heading for each area of the checklist, with entries under it |

The participant's own are in `context/nfr/`. `checklist.md` there describes the three kinds of entry in full.

## How to do the analysis

1. Take the areas in the checklist's order. Ask every question of the area. Skip none.
2. For each thing found, write an entry: `### CODE-N · KIND`, then its lines, each on one line.
   - **REQUIREMENT**: `Requirement`, `Do`, `See`, `Tied to`, `Tester verifies`. The `See` is what a person
     must see after doing the `Do`: a number with its unit, a limit, or something plainly there or not.
   - **NUMBER NOT KNOWN**: `Requirement` with `[not known]` where the number or fact belongs, `Question`,
     `Owner` (a role, such as `the product owner`), `Tied to`, `Tester verifies`. **Never fill the gap with a
     guess.** A number that "sounds usual" is still invented.
   - **NOT APPLICABLE**: `Reason`, naming something about this story. Not because the answer is hard to find.
3. `Tied to` is `NEW`, or the story's criteria the entry bears on: `AC-01, AC-02`. A requirement that only
   says a criterion again is not a quality requirement: leave it out.
4. `Tester verifies` is `yes`, or `no. ` and who does.
5. Close with three tables made from the entries: `## For the tester` (every entry a person verifies, and the
   line `A tester verifies N. Someone else verifies M.`), `## Questions for the owner` (every gap), and
   `## Tied to the story` (one row for each criterion of the story and one for NEW, naming the entries tied
   to it, and a line with the two counts).
6. Say at the top whose requirements these are. Until the owner confirms them they are proposals.

Watch for numbers that slip in quietly: "within one minute", "the last hour", "six months". Each is a guess
unless someone with the right to decide said it.

## The check

From the `participant` folder:

```
python3 -B skills/ba-nonfunctional-analysis/nfr.py check --story context/nfr/story.md --checklist context/nfr/checklist.md --analysis context/nfr/analysis.md
```

It only reads. Exit code 0: no problem found. 2: problems, each on a line that starts `PROBLEM`. 1: `REFUSED`,
on one line, when a file cannot be read, a table row of the story or checklist cannot be read, or the output
cannot be written.

It finds: an area with no entry; an entry with a line missing, empty, twice, or carried onto a second line; a
word of the checklist's vague list in a `Requirement` or a `See`; a REQUIREMENT with a gap in it; a gap entry
with no gap, with a number beside the gap, with no question, or with an owner not written as a role; a reason
of fewer than 8 different words; a tie to a criterion the story does not have; a requirement that is a
criterion word for word; closing tables that disagree with the entries; a comment or a code fence, since
what is in one does not show as an entry.

## What a pass does not mean

The check tests form. Every report ends by saying what it cannot tell, and that list is the honest size of a
pass: whether a `Do` or a `See` says anything; whether a word off the list is vague; whether a reason is a
good one; whether a number was invented; whether a gap hides behind "TBD"; whether an owner is a name in
small letters; whether a tie is a real one; whether the person named can verify; whether an area was walked
or only filled in. A person must read the analysis for those.

## Tests

```
cd skills/ba-nonfunctional-analysis
python3 -B -m unittest tests.test_nfr
```

137 tests. Four of them read the participant's own three files and write nothing.
