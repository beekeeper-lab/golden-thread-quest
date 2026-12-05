# Review of pull request #14 against the acceptance criteria of issue #12, repository `[owner]/shop`

Written by `participant/skills/github-pr-acceptance-review/review.py report` from a local records file and a findings file. Do not edit it: run it again.

**This is advice for a human reviewer. It is not a review on GitHub and it gives no verdict.** Nothing here was posted, commented, labelled or changed, and GitHub was not contacted to write this. No line of the pull request was run: the changed lines were read as text.

- The local copy was taken at `2026-12-01T08:00:00Z`. The pull request was open, not merged, at commit `494a9c7068fbfc90151494c236eebacccfc6481b`.
- Its title or text contains "#12": yes. That is the number being written there, not proof that the pull request is for the issue.
- Review events on it when it was copied: 1, of which approving: 1, asking for changes: 0. These count every review ever left, also one that a later review by the same person replaced, one that was dismissed, and one of an earlier commit. **An approval is not evidence that a criterion is met.** It is a person's decision, and this report is not one.
- Criteria: 5, from the list under the heading "Acceptance criteria" on line 7 of the issue's text.
- Findings file: `findings-demo.json`, sha256 `b3d9689f21132079`. Reviewer: the AI assistant, at the participant's direction. **The findings are a reviewer's judgement.** This program checked that every criterion has one, and that every line cited is a line this pull request changes. It cannot check that a cited line does what the criterion asks.
- The findings say which commit and which text of the issue they were written against, and both are the ones in the local copy.
- **The status is worked out by a rule, and the rule works on what the reviewer cites and says.** The first that applies: *cannot tell*, the reviewer says the change cannot settle it; *not addressed*, no changed line of code is cited; *partly*, a changed line is cited and no test line that checks something is, or the reviewer names something left out; *addressed*, a changed line and a checking test line are both cited and nothing is named as left out. **"Addressed" means that, and no more.** It does not mean the code is right or that a test passes.
- Only a test that this pull request changes can be cited: the copy holds changed lines only. A criterion covered by a test that was there already reads as *partly* here.
- The words of the issue and of the cited lines are quoted, because this report was made with `--quote`.

## Summary

**1 addressed**, **2 partly**, **1 not addressed**, **1 cannot tell**.

| # | Where in issue #12 | Status | Changed lines cited | Tests cited |
|---|---|---|---|---|
| 1 | line 9 | **addressed** | `shop/refunds.py` lines 5-7, 15 | `tests/test_refunds.py` lines 10-11 |
| 2 | line 10 | **not addressed** | none | none |
| 3 | line 11 | **partly** | `shop/emails.py` line 10; `shop/refunds.py` line 18 | none |
| 4 | line 12 | **partly** | `shop/refunds.py` lines 13-14, 17 | `tests/test_refunds.py` lines 17-22 |
| 5 | line 13 | **cannot tell** | none | none |

**Criteria with a gap, nothing cited, or that the change cannot settle: 2, 3, 4, 5.** A reviewer who approves this pull request approves it with those open. The others have a changed line and a checking test cited, which is what the findings say, and is not proof.

## Criterion 1: addressed

- From: issue #12, line 9 of its text. In the issue's words: `A cancelled order is refunded in full, including the shipping cost.`
- The issue's own box for it is not ticked.
- Status: **addressed**, because a changed line and a test line that checks something are both cited, and nothing is given as missing.
- Changed lines cited: `shop/refunds.py` lines 5-7, 15.
    - `shop/refunds.py` 5: `def refund_amount(order):`
    - `shop/refunds.py` 6: `    """What a cancelled order gets back: everything paid, shipping included."""`
    - `shop/refunds.py` 7: `    return order["items_total"] + order["shipping"]`
    - `shop/refunds.py` 15: `    amount = refund_amount(order)`
- Tests cited: `tests/test_refunds.py` lines 10-11.
    - `tests/test_refunds.py` 10: `    def test_refund_is_items_and_shipping(self):`
    - `tests/test_refunds.py` 11: `        self.assertEqual(refunds.refund_amount(ORDER), 135)`
- Of the lines cited, 1 is a comment, an import or brackets alone, going by how the line begins. Such a line shows nothing by itself.
- The reviewer's reason: refund_amount adds the items' total and the shipping, refund records that amount for the order, and the test checks 120 plus 15 gives 135.

## Criterion 2: not addressed

- From: issue #12, line 10 of its text. In the issue's words: `A refund of more than 500 needs a manager's approval before it is paid.`
- The issue's own box for it is not ticked.
- Status: **not addressed**, because no changed line of code is cited for it.
- Changed lines cited: none.
- Tests cited: none.
- The reviewer's reason: No line of the change mentions a manager, a limit or the number 500. refund records any amount at once.
- A test that would close the gap, suggested by the reviewer: A refund of 501 is not paid, and no email is sent, until a manager has said yes. A refund of 500 is paid at once.

## Criterion 3: partly

- From: issue #12, line 11 of its text. In the issue's words: `The customer is sent an email when the refund is paid.`
- The issue's own box for it is not ticked.
- Status: **partly**, because a changed line is cited, and no test that this pull request changes is cited for it.
- Changed lines cited: `shop/emails.py` line 10; `shop/refunds.py` line 18.
    - `shop/emails.py` 10: `    "refund_paid": "Your refund of {amount} has been paid.",`
    - `shop/refunds.py` 18: `    emails.send(order["customer"], "refund_paid", amount=amount)`
- Tests cited: none.
- The reviewer's reason: refund calls emails.send with the new refund_paid template after it records the refund. No test checks the call: the one test that reaches it replaces emails with a mock and looks at nothing on it.
- A test that would close the gap, suggested by the reviewer: After a refund, emails.send was called once, for that customer, with the template refund_paid and the amount.

## Criterion 4: partly

- From: issue #12, line 12 of its text. In the issue's words: `An order cannot be refunded twice.`
- The issue's own box for it is TICKED. That is somebody's tick, and it is not evidence.
- Status: **partly**, because a changed line and a test line that checks something are cited, and the reviewer names something the change leaves out.
- Changed lines cited: `shop/refunds.py` lines 13-14, 17.
    - `shop/refunds.py` 13: `    if order["id"] in paid_refunds:`
    - `shop/refunds.py` 14: `        raise ValueError("this order was refunded already")`
    - `shop/refunds.py` 17: `    paid_refunds[order["id"]] = amount`
- Tests cited: `tests/test_refunds.py` lines 17-22.
    - `tests/test_refunds.py` 17: `    @mock.patch("shop.refunds.emails")`
    - `tests/test_refunds.py` 18: `    def test_a_second_refund_is_refused(self, _emails):`
    - `tests/test_refunds.py` 19: `        paid = {}`
    - `tests/test_refunds.py` 20: `        refunds.refund(ORDER, paid)`
    - `tests/test_refunds.py` 21: `        with self.assertRaises(ValueError):`
    - `tests/test_refunds.py` 22: `            refunds.refund(ORDER, paid)`
- What the change leaves out, in the reviewer's words: The record of what was refunded is a dictionary the caller hands in. Nothing in the change keeps it between two requests, so two requests at the same moment could both pay.
- The reviewer's reason: A second call with the same record is refused, and a test shows it. That is two calls one after the other in one process, which is less than the criterion's cannot.
- A test that would close the gap, suggested by the reviewer: Two refunds of one order, each starting from the stored record and not from a dictionary shared in the test: the second is refused.

## Criterion 5: cannot tell

- From: issue #12, line 13 of its text. In the issue's words: `A refund is paid within 5 working days.`
- The issue's own box for it is not ticked.
- Status: **cannot tell**, because the reviewer says the change cannot settle this criterion, and says what would. No changed line is cited for it either.
- Changed lines cited: none.
- Tests cited: none.
- Why the change cannot settle it, and what would, in the reviewer's words: The change records a refund at once and hands no date to anything. When the money reaches the customer is decided by the payment provider and by operations. Their payout schedule, or a measurement of real refunds, would settle it.
- The reviewer's reason: Nothing in the changed lines is about time.
- No test is suggested for this gap.

## Changes that no criterion cites

Lines the pull request adds or takes out that no finding cites. The change may do more than the issue asked, or these may be the plain parts around what was cited. A reviewer looks.

- `README.md` (modified): adds line 3 and takes out line 3 of the old file. Cited by a finding: 0 of the 1 lines it adds.
- `shop/logo.png` (added): **NOT READ.** GitHub gave no lines for it, or lines that are not the whole change: a binary file, one too large to show, a file only renamed, or a file whose name is not written down here. Nothing is known here about what it changes.
- `shop/refunds.py` (added): adds lines 1-4, 8-12, 16, 19. Cited by a finding: 8 of the 19 lines it adds.
- `tests/test_refunds.py` (added, a test file): adds lines 1-9, 12-16. Cited by a finding: 8 of the 22 lines it adds.

## What this report cannot tell

- Whether a cited line does what the criterion asks. A reviewer said so, and the program checked only that the line is part of the change, is not blank, and is not a comment alone.
- Whether the reviewer was misled. The change and the issue are other people's text. A reviewer who believed a comment in the code would cite as told, and this report would carry it.
- Whether a cited test checks the right thing. It holds a word such as assert. What it asserts was not judged.
- Whether the tests pass. Nothing was run. A test cited here is a test that was written, not a test that was seen to pass.
- Anything about a test that was already there and that this pull request does not change.
- What a criterion means where the issue's words leave room. The criteria are the issue's lines, as written.
- Anything that changed on GitHub after the copy was taken: a new commit, a new review.
