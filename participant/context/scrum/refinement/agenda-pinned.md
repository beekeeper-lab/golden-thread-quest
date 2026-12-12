# Refinement agenda

Written by `participant/skills/scrum-refinement-agenda/agenda.py build`. Made from `backlog.md` and the pins in `pins.md`.

- backlog_sha256: `e42dddcbc73293fe83a333466bd36988bdc9b4934d9ed6fcccaaa4ba00c979b3`
- pins_sha256: `efb558c741fe56d1d2334d1d0f88b2c5da38164cd4b7e98cc4d48b6d2922f2f0`
- time_box_minutes: 60

The program counted and compared the fields recorded on each item. It did not read any description and it did
not judge how clear an item is. An item with tidy fields and vague wording is ready as far as it can tell.

## Counts

| | Count |
|---|---|
| Items in the backlog | 20 |
| Ready, so left off | 7 |
| Needing refinement | 13 |
| On the agenda | 4 |
| Left out for lack of time | 9 |
| Minutes used, of 60 | 57 |

## The readiness standard

An item is ready, and is left off, only if all five are true. Failing any one puts it among the items needing
refinement, with that failure as a reason. A field that is not recorded fails its condition, and counts under
that condition's kind of reason: a risk level nobody recorded is a `risk` reason. The one exception is
`risk_mitigation`: left out, it counts as none.

1. `acceptance_criteria` is at least 2.
2. `open_questions` is 0.
3. Everything in `waits_on` is done. Another item of this backlog is never done: it is still in the backlog.
4. `estimate_points` is a number, and is 8 or less.
5. `risk_level` is low, or `risk_mitigation` is written down. The program sees that words are there. It does not
   judge whether they would lessen the risk.

## The order and its weighting

There are no points and nothing is added up. The order is these four comparisons, each used only when the one
before it is equal:

1. `planned_for`: items planned for the next sprint come before items planned for later.
2. The worst reason the item has, in this fixed order: `blocked` (waits on something that is not done), then `risk` (a risk with no mitigation written down), then `unclear` (too few acceptance criteria, or open questions), then `size` (too big, or no estimate).
3. The number of reasons, more first. A reason is one condition of the standard that the item fails, so too few
   criteria and open questions are two reasons, though both are `unclear`.
4. `position` in the backlog, lower first. No two items have the same position, so there is never a tie.

So a clear item with a risk nobody has a plan for is discussed before a vague item with a low risk. Medium and
high risk are not told apart. One serious reason outranks several lesser ones. This order was chosen. It is
not a fact about the items, and another team could fairly choose another.

## The time box and the minutes

The time box is 60 minutes. Each item's minutes come from a fixed rule applied to its reasons, not from anyone's
estimate of the discussion: 10 for `blocked`, 10 for `risk`, 5 for `unclear`, 10 for `size`, each counted once; and 2 more for
each open question. No item is given more than 20. These numbers were chosen, not measured. Items are taken in
order until the next one does not fit. Nothing further down is moved up to fill the minutes left over.

## Pinned by the team

A pinned item goes first, in the order of the pins file, whatever its signals say. Each says below where it
would have been without the pin.

- RB-05: "The support desk asked for a decision on the search this week"

## The agenda

| # | Item | Worst reason | Reasons | Minutes | Running total |
|---|---|---|---|---|---|
| 1 | RB-05 (pinned) | unclear | 1 | 7 | 7 |
| 2 | RB-11 | blocked | 2 | 20 | 27 |
| 3 | RB-07 | blocked | 1 | 10 | 37 |
| 4 | RB-18 | risk | 3 | 20 | 57 |

### 1. RB-05 · Search orders by customer name

- Minutes: 7 (unclear 5 + 2 for each of 1 open question). Running total: 7.
- PINNED by the team: "The support desk asked for a decision on the search this week". Without the pin it would be number 5 of the items needing refinement.
- Reasons it is here:
  - Open questions. Signal `open_questions` is 1. Ready needs: 0. (`unclear`)
- The pin put it here. What its signals alone give: `planned_for` is next sprint; its worst reason is `unclear`; it has 1 reason; `position` is 5.
- Every signal recorded for it: `acceptance_criteria` 3; `open_questions` 1; `waits_on` none; `estimate_points` 3; `risk_level` low; `risk_mitigation` none.

### 2. RB-11 · Move payments to the new provider

- Minutes: 20 (blocked 10; risk 10 = 20). Running total: 27.
- Reasons it is here:
  - It waits on something that is not done. Signal `waits_on` is DEP-03 (not done). Ready needs: nothing unfinished. (`blocked`)
  - A high risk with no mitigation written down. Signal `risk_level, risk_mitigation` is high, none. Ready needs: low, or a mitigation written down. (`risk`)
- What put it in this position: `planned_for` is next sprint; its worst reason is `blocked`; it has 2 reasons; `position` is 11.
- Every signal recorded for it: `acceptance_criteria` 3; `open_questions` 0; `waits_on` DEP-03 (not done); `estimate_points` 8; `risk_level` high; `risk_mitigation` none.

### 3. RB-07 · Show a delivery estimate at checkout

- Minutes: 10 (blocked 10). Running total: 37.
- Reasons it is here:
  - It waits on something that is not done. Signal `waits_on` is DEP-01 (not done). Ready needs: nothing unfinished. (`blocked`)
- What put it in this position: `planned_for` is next sprint; its worst reason is `blocked`; it has 1 reason; `position` is 7.
- It is below RB-11 on the number of reasons: RB-11 has 2 and this has 1.
- Every signal recorded for it: `acceptance_criteria` 3; `open_questions` 0; `waits_on` DEP-01 (not done); `estimate_points` 5; `risk_level` low; `risk_mitigation` none.

### 4. RB-18 · Notify customers when an order ships

- Minutes: 20 (risk 10; unclear 5 + 2 for each of 2 open questions; size 10 = 29, held to the most any item is given, 20). Running total: 57.
- Reasons it is here:
  - A medium risk with no mitigation written down. Signal `risk_level, risk_mitigation` is medium, none. Ready needs: low, or a mitigation written down. (`risk`)
  - Open questions. Signal `open_questions` is 2. Ready needs: 0. (`unclear`)
  - The estimate is above the limit. Signal `estimate_points` is 13. Ready needs: 8 or less. (`size`)
- What put it in this position: `planned_for` is next sprint; its worst reason is `risk`; it has 3 reasons; `position` is 18.
- It is below RB-07 on the worst reason: RB-07 has `blocked` and this has `risk`, which comes after it.
- Every signal recorded for it: `acceptance_criteria` 2; `open_questions` 2; `waits_on` none; `estimate_points` 13; `risk_level` medium; `risk_mitigation` none.

## Left out: not enough time

These need refinement and did not fit in 60 minutes. They are in the same order, so the first is next.
3 minutes of the time box are not used: The next item needs 10.

- RB-12 · Rate limit the login form. Number 4 of the items needing refinement. 10 minutes. Worst reason `risk`. Planned for next sprint. Reasons: `risk_level, risk_mitigation` is high, none.
- RB-13 · Guest checkout. Number 6 of the items needing refinement. 5 minutes. Worst reason `unclear`. Planned for next sprint. Reasons: `acceptance_criteria` is 1.
- RB-15 · Import products from a spreadsheet. Number 7 of the items needing refinement. 10 minutes. Worst reason `size`. Planned for next sprint. Reasons: `estimate_points` is none.
- RB-16 · Two-step sign-in. Number 8 of the items needing refinement. 17 minutes. Worst reason `blocked`. Planned for later. Reasons: `waits_on` is RB-04 (still in the backlog); `open_questions` is 1.
- RB-06 · Archive orders older than two years. Number 9 of the items needing refinement. 20 minutes. Worst reason `risk`. Planned for later. Reasons: `risk_level, risk_mitigation` is high, none; `acceptance_criteria` is 0; `open_questions` is 3; `estimate_points` is none.
- RB-19 · Gift cards. Number 10 of the items needing refinement. 15 minutes. Worst reason `risk`. Planned for later. Reasons: `risk_level` is not recorded; `acceptance_criteria` is not recorded.
- RB-10 · Loyalty points on the account page. Number 11 of the items needing refinement. 10 minutes. Worst reason `risk`. Planned for later. Reasons: `risk_level, risk_mitigation` is medium, none.
- RB-03 · Dark mode for the dashboard. Number 12 of the items needing refinement. 19 minutes. Worst reason `unclear`. Planned for later. Reasons: `acceptance_criteria` is 1; `open_questions` is 2; `estimate_points` is 13.
- RB-08 · Bulk edit of product prices. Number 13 of the items needing refinement. 10 minutes. Worst reason `size`. Planned for later. Reasons: `estimate_points` is 20.

## Left off: ready

These meet all five conditions of the readiness standard, so they are not discussed.

- RB-01 · Export orders as a CSV file. `acceptance_criteria` 3; `open_questions` 0; `waits_on` none; `estimate_points` 3; `risk_level` low; `risk_mitigation` none.
- RB-02 · Rename the entries of the Settings menu. `acceptance_criteria` 2; `open_questions` 0; `waits_on` none; `estimate_points` 2; `risk_level` low; `risk_mitigation` none.
- RB-04 · Password reset by an emailed link. `acceptance_criteria` 4; `open_questions` 0; `waits_on` none; `estimate_points` 5; `risk_level` medium; `risk_mitigation` written down.
- RB-09 · Receipt email in Spanish. `acceptance_criteria` 2; `open_questions` 0; `waits_on` DEP-02 (done); `estimate_points` 3; `risk_level` low; `risk_mitigation` none.
- RB-14 · Print a packing slip. `acceptance_criteria` 3; `open_questions` 0; `waits_on` none; `estimate_points` 3; `risk_level` low; `risk_mitigation` none.
- RB-17 · Fix the misaligned footer on small screens. `acceptance_criteria` 2; `open_questions` 0; `waits_on` none; `estimate_points` 1; `risk_level` low; `risk_mitigation` none.
- RB-20 · Show the stock level on the product page. `acceptance_criteria` 3; `open_questions` 0; `waits_on` none; `estimate_points` 5; `risk_level` low; `risk_mitigation` none.

## What the pins changed

- On the agenda without the pins: RB-11, RB-07, RB-18, RB-12.
- On the agenda with them: RB-05, RB-11, RB-07, RB-18.
- Brought on by the pins: RB-05.
- PUSHED OUT of the time box by the pins: RB-12.
- Minutes used without the pins: 60. With them: 57.
