# Open questions: questions-fixture

Derived from the transcript record `questions-fixture.md`. This file is an interpretation. The record is what was said, and it
was not changed to make this file.

- source_record: `questions-fixture.md`
- transcript_id: `tr-2026-11-30-returns-form-fixture`
- source_sha256: `f0925ee451f8d489ba764df09481e679b3dc00463af7276b9cbe49b81e56fa58`

Written by `participant/skills/ba-open-questions/questions.py build`. Which lines are questions, and whether each
was answered, was judged by an AI assistant (Claude) by reading, under the rules in
`participant/context/open-question-rules.md`. Every speaker and every quotation of a line below is copied from the
record by the program. The few words given for an owner, a person to be asked or a due point are the judge's, and the
program checked that they stand in the line cited. The meeting is made up.

**This is a list of questions the meeting raised and did not answer. It answers none of them, and suggests no
answer.** Where the meeting itself gave an answer and then took it back, doubted it or offered it as a guess,
that line is quoted, because it is what shows the question is open. The program that wrote this contacts nobody.

**How to check an item.** Each line cited is `U-` and four digits. Open `questions-fixture.md` and find the heading with that
number. The words quoted here are the words under it. In full, a line is cited as `tr-2026-11-30-returns-form-fixture#U-0001`.

Every other line with a question in it, and why it is not on this list, is in `questions-fixture.question-sorting.md`.
Decisions and work items are not in this file.

## Counts

| | Count |
|---|---|
| Open questions | 4 |
| with an owner stated in the meeting | 1 |
| with a due point stated in the meeting | 1 |
| Lines of the record | 26 |
| Lines with a question mark | 11 |

## The open questions

#### Q-01 · open · answer was a guess

**Asked:** How long a customer has to send an item back.

- Raised by: Chidi Example, Designer in U-0007: "How long does a customer have to send the item back?"
- Asked again by: Bram Example, Developer in U-0019: "And how long do they have to send it back? Somebody asked that earlier."
- Why it is open: answer was a guess. What shows it:
  - Ada Example, Product owner in U-0020: "Thirty days, I assume? I'd have to look at the policy."
- Why this reading: The line after it changes the subject without answering. U-0019 asks it again. The only reply, U-0020, is offered as a guess, and its speaker says the policy would have to be looked at. "I'd have to look" names nobody as taking it on, so no owner.
- Owner: not stated
- To be asked: not stated
- Due: not stated
- Status: open: answer was a guess; nobody was asked to find out

#### Q-02 · open · put off

**Asked:** What is done with items that come back damaged.

- Raised by: Dee Example, Tester in U-0016: "What do we do with items that come back damaged?"
- Why it is open: put off. What shows it:
  - Bram Example, Developer in U-0017: "Good question. Chidi, can you find out from the warehouse by Friday?"
- Why this reading: U-0017 does not answer it. It asks a named person to find out, from whom and by when, and in U-0018 that person accepts. So that person is the owner.
- Owner: Chidi Example. Stated in U-0017: "Chidi, can you find out". Confirmed in U-0018: "Will do"
- To be asked: the warehouse. Stated in U-0017: "from the warehouse"
- Due: by Friday. Stated in U-0017: "by Friday"
- Status: open: put off; an owner is stated

#### Q-03 · open · answer taken back

**Asked:** Whether the returns address is the same as the shipping warehouse.

- Raised by: Dee Example, Tester in U-0021: "Is the returns address the same as the shipping warehouse?"
- Why it is open: answer taken back. What shows it:
  - Bram Example, Developer in U-0022: "Yes, same building."
  - Bram Example, Developer in U-0023: "Actually, scratch that. I'm not sure it is, since the move."
- Why this reading: U-0022 answers it. In U-0023 the same speaker takes the answer back and is no longer sure. Nobody is asked to find out.
- Owner: not stated
- To be asked: not stated
- Due: not stated
- Status: open: answer taken back; nobody was asked to find out

#### Q-04 · open · nobody answered

**Asked:** Whether a photo of the damage is needed.

- Raised by: Chidi Example, Designer in U-0024: "I wonder whether we need a photo of the damage."
- Why it is open: nobody answered. No line after U-0024 gives what was asked for.
- Why this reading: It has no question mark, and it plainly asks something. No later line answers it: U-0025 is about something else and U-0026 ends the meeting.
- Owner: not stated
- To be asked: not stated
- Due: not stated
- Status: open: nobody answered; nobody was asked to find out

## What this list is not

- It is not the decisions (`*.decisions.md`) or the work items (`*.work-items.md`). Something the meeting left unsettled that nobody asked about is there, not here.
- It does not say what any answer is, or might be. An answer the meeting gave and withdrew is quoted as the reason the question is open, not as its answer.
- An owner, a person to be asked or a due point is given only where a line of the record states it. `not stated` means no line does.
- Whether a question was answered is a reading. `participant/context/open-question-rules.md` says how it was read.
