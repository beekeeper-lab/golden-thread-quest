# Open questions: sample-meeting

Derived from the transcript record `sample-meeting.md`. This file is an interpretation. The record is what was said, and it
was not changed to make this file.

- source_record: `sample-meeting.md`
- transcript_id: `tr-2026-10-21-checkout-refinement`
- source_sha256: `449ff64385bd96358693d9492b6c270e37d45c4235fdce1c9863e709c8ea9882`

Written by `participant/skills/ba-open-questions/questions.py build`. Which lines are questions, and whether each
was answered, was judged by an AI assistant (Claude) by reading, under the rules in
`participant/context/open-question-rules.md`. Every speaker and every quotation of a line below is copied from the
record by the program. The few words given for an owner, a person to be asked or a due point are the judge's, and the
program checked that they stand in the line cited. The meeting is made up.

**This is a list of questions the meeting raised and did not answer. It answers none of them, and suggests no
answer.** Where the meeting itself gave an answer and then took it back, doubted it or offered it as a guess,
that line is quoted, because it is what shows the question is open. The program that wrote this contacts nobody.

**How to check an item.** Each line cited is `U-` and four digits. Open `sample-meeting.md` and find the heading with that
number. The words quoted here are the words under it. In full, a line is cited as `tr-2026-10-21-checkout-refinement#U-0001`.

Every other line with a question in it, and why it is not on this list, is in `sample-meeting.question-sorting.md`.
Decisions and work items are not in this file. Where a question names an item such as `D-05`, that is its number in `sample-meeting.decisions.md`.

## Counts

| | Count |
|---|---|
| Open questions | 2 |
| with an owner stated in the meeting | 1 |
| with a due point stated in the meeting | 0 |
| Lines of the record | 24 |
| Lines with a question mark | 7 |

## The open questions, grouped by the first item of the decisions file that waits on each

### Waiting on this: `O-01`

#### Q-01 · open · put off

**Asked:** Whether the offer to link an order should time out if the customer never answers it.

- Raised by: Unattributed, identity uncertain in U-0011: "Should it time out? If they never answer the link offer?"
- Why it is open: put off. What shows it:
  - Marcus Oyelaran, Developer in U-0012: "Let's park that. I don't know the answer and I'd rather not guess."
- Why this reading: U-0012 is the only reply, and it sets the question aside: its speaker says the answer is not known. No later line comes back to it. Nobody is asked to find out, so no owner.
- Owner: not stated
- To be asked: not stated
- Due: not stated
- Status: open: put off; nobody was asked to find out
- Waiting on it: `O-01` (the same matter, listed there as undecided); `D-05` (its note says what happens if the customer never answers is not settled)

### Waiting on this: `O-02`

#### Q-02 · open · answer taken back

**Asked:** Whether account linking is offered once for each order or once ever.

- Raised by: Dana Whitfield, Tester in U-0020: "Once per order, or once ever?"
- Why it is open: answer taken back. What shows it:
  - Priya Natarajan, Product owner in U-0021: "Per order. No, wait. Let me check with Jordan and get back to you."
- Why this reading: U-0021 gives an answer and takes it back in the same line. Its speaker then says they will check with someone and come back, which makes that speaker the owner. No line says by when.
- Owner: Priya Natarajan. Stated in U-0021: "Let me check with Jordan and get back to you"
- To be asked: Jordan. Stated in U-0021: "check with Jordan"
- Due: not stated
- Status: open: answer taken back; an owner is stated
- Waiting on it: `O-02` (the same matter, listed there as undecided); `O-03` (in U-0023 the developer says the story will be sized once this is settled)

## What this list is not

- It is not the decisions (`*.decisions.md`) or the work items (`*.work-items.md`). Something the meeting left unsettled that nobody asked about is there, not here.
- It does not say what any answer is, or might be. An answer the meeting gave and withdrew is quoted as the reason the question is open, not as its answer.
- An owner, a person to be asked or a due point is given only where a line of the record states it. `not stated` means no line does.
- Whether a question was answered is a reading. `participant/context/open-question-rules.md` says how it was read.
