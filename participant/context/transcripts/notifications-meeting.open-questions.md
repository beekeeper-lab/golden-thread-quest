# Open questions: notifications-meeting

Derived from the transcript record `notifications-meeting.md`. This file is an interpretation. The record is what was said, and it
was not changed to make this file.

- source_record: `notifications-meeting.md`
- transcript_id: `tr-2026-11-04-notification-settings`
- source_sha256: `18d81cd0a86165f1067a82aacce4b8d152bd377a46c85ce0e62bad92b1fcbd32`

Written by `participant/skills/ba-open-questions/questions.py build`. Which lines are questions, and whether each
was answered, was judged by an AI assistant (Claude) by reading, under the rules in
`participant/context/open-question-rules.md`. Every speaker and every quotation of a line below is copied from the
record by the program. The few words given for an owner, a person to be asked or a due point are the judge's, and the
program checked that they stand in the line cited. The meeting is made up.

**This is a list of questions the meeting raised and did not answer. It answers none of them, and suggests no
answer.** Where the meeting itself gave an answer and then took it back, doubted it or offered it as a guess,
that line is quoted, because it is what shows the question is open. The program that wrote this contacts nobody.

**How to check an item.** Each line cited is `U-` and four digits. Open `notifications-meeting.md` and find the heading with that
number. The words quoted here are the words under it. In full, a line is cited as `tr-2026-11-04-notification-settings#U-0001`.

Every other line with a question in it, and why it is not on this list, is in `notifications-meeting.question-sorting.md`.
Decisions and work items are not in this file. Where a question names an item such as `D-05`, that is its number in `notifications-meeting.decisions.md`.

## Counts

| | Count |
|---|---|
| Open questions | 3 |
| with an owner stated in the meeting | 1 |
| with a due point stated in the meeting | 1 |
| Lines of the record | 34 |
| Lines with a question mark | 6 |

## The open questions, grouped by the first item of the decisions file that waits on each

### Waiting on this: `D-03`

#### Q-02 · open · answer put in doubt

**Asked:** What is on by default: whether that can include marketing emails.

- Raised by: Noor Example, Product owner in U-0009: "Next thing. What is on by default?"
- Why it is open: answer put in doubt. What shows it:
  - Kofi Example, Designer in U-0010: "Everything on by default. People can turn things off."
  - Noor Example, Product owner in U-0011: "Agreed. Everything on."
  - Kofi Example, Designer in U-0028: "About everything on by default. I'm not sure the legal team will accept that for marketing emails. Can I ask them and bring it back?"
- Why this reading: U-0010 answered it and U-0011 agreed. U-0028 then says the answer may not stand for marketing emails. Its speaker offers to ask and bring the answer back, and U-0029 accepts and says when. So the speaker of U-0028 is the owner, and the due point is the word U-0029 uses.
- Owner: Kofi Example. Stated in U-0028: "Can I ask them and bring it back". Confirmed in U-0029: "Ask them"
- To be asked: the legal team. Stated in U-0028: "the legal team"
- Due: Thursday. Stated in U-0029: "Thursday"
- Status: open: answer put in doubt; an owner is stated
- Waiting on it: `D-03` (the decision this question was answered by, marked there as reopened)

### Waiting on this: `P-02`

#### Q-03 · open · put off

**Asked:** Which time zone the seven o'clock sending time is in.

- Raised by: Ines Example, Tester in U-0026: "Seven in which time zone?"
- Why it is open: put off. What shows it:
  - Tomas Example, Developer in U-0027: "Good point. I don't know."
- Why this reading: U-0027 is the only reply, and its speaker says the answer is not known. No later line comes back to it, and nobody is asked to find out.
- Owner: not stated
- To be asked: not stated
- Due: not stated
- Status: open: put off; nobody was asked to find out
- Waiting on it: `P-02` (the proposal to send held push messages at seven, which did not become a decision)

### Nothing in the decisions file waits on these

#### Q-01 · open · nobody answered

**Asked:** How push messages would be tested on the staging phones.

- Raised by: Ines Example, Tester in U-0007: "How would I test push on the staging phones? Do we have any?"
  - This is the first of two questions in this line. The second, whether there are any staging phones, was answered in U-0008.
- Why it is open: nobody answered. What shows it:
  - Tomas Example, Developer in U-0008: "There are two in the cupboard. So we're agreed, no text messages."
- Why this reading: The line asks how, and then whether there are any phones. U-0008 says there are two. No line says how the testing would be done. THE LEAST SURE JUDGMENT HERE: the speaker narrows the question in the same breath, and three readers took the reply as answering it. It is listed because half an answer leaves a question open.
- Owner: not stated
- To be asked: not stated
- Due: not stated
- Status: open: nobody answered; nobody was asked to find out
- Waiting on it: nothing recorded in the decisions file

## What this list is not

- It is not the decisions (`*.decisions.md`) or the work items (`*.work-items.md`). Something the meeting left unsettled that nobody asked about is there, not here.
- It does not say what any answer is, or might be. An answer the meeting gave and withdrew is quoted as the reason the question is open, not as its answer.
- An owner, a person to be asked or a due point is given only where a line of the record states it. `not stated` means no line does.
- Whether a question was answered is a reading. `participant/context/open-question-rules.md` says how it was read.
