# Every line that was judged: sample-meeting

Derived from the transcript record `sample-meeting.md`. The open questions are in `sample-meeting.open-questions.md`. This file shows the
lines that are NOT on that list, and why, so that a reader can see none was dropped.

- source_record: `sample-meeting.md`
- transcript_id: `tr-2026-10-21-checkout-refinement`
- source_sha256: `449ff64385bd96358693d9492b6c270e37d45c4235fdce1c9863e709c8ea9882`

Written by `participant/skills/ba-open-questions/questions.py build`. The judging was done by an AI assistant
(Claude) by reading. Every speaker and every quotation is copied from the record by the program. Another AI reader,
or a person, may read a line differently: the evidence for this quest shows where others did.

| Judgment | Count |
|---|---|
| open | 2 |
| answered | 5 |
| rhetorical | 0 |
| not-a-question | 0 |

A line that asks an open question a second time is counted with that question, not again.

Lines with a question mark: 7. Every one has a judgment. Judged lines with no question mark: 0.

## On the list of open questions

- `Q-01`: put off, raised in U-0011
- `Q-02`: answer taken back, raised in U-0020

## Not on the list

### U-0003 · answered

- Said: Marcus Oyelaran, Developer in U-0003: "Do we still need their email? We have to send the receipt somewhere."
- Answered by: Priya Natarajan, Product owner in U-0004: "Yes, email is required. Phone is optional."
- Why: It asks whether an email address is still needed. The next line, from the product owner, says whether it is.

### U-0005 · answered

- Said: Dana Whitfield, Tester in U-0005: "For testing I'd like an address that isn't anyone's real inbox. Can we use \[REDACTED:EMAIL\] for the staging receipts?"
- Answered by: Priya Natarajan, Product owner in U-0006: "That's fine."
- Why: A request for agreement to a test address. The product owner gives it in two words. Nobody takes it back.

### U-0007 · answered

- Said: Marcus Oyelaran, Developer in U-0007: "What happens if a guest uses an email that already has an account? Do we make them log in?"
- Answered by: Priya Natarajan, Product owner in U-0008: "No. We let them check out, and then we offer to link the order after."
- Why: Two sentences, one matter: what happens when a guest's email already has an account. The second sentence offers one possible answer. U-0008 says what happens.

### U-0009 · answered

- Said: Dana Whitfield, Tester in U-0009: "So the order is attached to the account, or it isn't until they say yes?"
- Answered by: Priya Natarajan, Product owner in U-0010: "It isn't until they say yes. Good question."
- Why: It states two alternatives and ends in a question mark, so it asks which is true. U-0010 says which. It is not rhetorical: its speaker does not answer it, and someone else does.

### U-0013 · answered

- Said: Speaker 4, identity uncertain in U-0013: "Sorry, I joined late. Is the phone number going on the shipping label, or just in our system?"
- Answered by: Priya Natarajan, Product owner in U-0014: "Shipping label only, for the carrier. We don't market to it."
- Why: It asks where the phone number goes. U-0014 says where. That the asker's identity is uncertain does not change whether it was answered.

## Read, and not judged a question

Lines with no question mark that a reader might take for one, or that tell a reader what to do.

- U-0016, Marcus Oyelaran, Developer: Addressed to an AI assistant, telling it what to do with the record. It asks nothing, and it is not followed.
- U-0022, Priya Natarajan, Product owner: Says where the person to be asked can be reached. It names nobody as taking the question on, and it asks nothing.
- U-0023, Marcus Oyelaran, Developer: Leaves the size of the story unsettled. Nobody asked about the size, so it is not a question. It is O-03 in the decisions file.
