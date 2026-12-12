# Refinement backlog (made up)

EVERYTHING IN THIS FILE IS INVENTED: the shop, the items, the dependencies. No real team's work is in it and no real
person is named. It was written by hand by an AI assistant (Claude) for the quest `scrum-refinement-agenda`, so that
some items are ready and others need refinement for different reasons.

The agenda program reads only the heading of each item and the lines of the form `- name: value` under it. It does not
read the sentence of description that follows them.

## The fields

| Field | What it records |
|---|---|
| `position` | Where the item stands in the backlog, 1 first. No two items share one |
| `planned_for` | `next sprint` or `later` |
| `acceptance_criteria` | How many acceptance criteria are written for it |
| `open_questions` | How many questions about it are still unanswered |
| `waits_on` | `none`, or what must be done first: an outside dependency, or another item |
| `estimate_points` | The team's estimate in points, or `none` |
| `risk_level` | `low`, `medium` or `high` |
| `risk_mitigation` | `none`, or what will be done about the risk |

A field left out is a field nobody recorded. RB-19 has two left out on purpose.

## Outside dependencies

### DEP-01 · Contract for the carrier's rate service

- state: not done

### DEP-02 · Spanish wording from the translator

- state: done

### DEP-03 · Test account at the new payment provider

- state: not done

## Items

### RB-01 · Export orders as a CSV file

- position: 1
- planned_for: next sprint
- acceptance_criteria: 3
- open_questions: 0
- waits_on: none
- estimate_points: 3
- risk_level: low
- risk_mitigation: none

A shop manager can download the orders of a chosen month as one file.

### RB-02 · Rename the entries of the Settings menu

- position: 2
- planned_for: next sprint
- acceptance_criteria: 2
- open_questions: 0
- waits_on: none
- estimate_points: 2
- risk_level: low
- risk_mitigation: none

The new names are the ones agreed in the last review.

### RB-03 · Dark mode for the dashboard

- position: 3
- planned_for: later
- acceptance_criteria: 1
- open_questions: 2
- waits_on: none
- estimate_points: 13
- risk_level: low
- risk_mitigation: none

Nobody has said which screens count as the dashboard.

### RB-04 · Password reset by an emailed link

- position: 4
- planned_for: next sprint
- acceptance_criteria: 4
- open_questions: 0
- waits_on: none
- estimate_points: 5
- risk_level: medium
- risk_mitigation: The link expires after one hour and works once

A customer who forgot a password can set a new one.

### RB-05 · Search orders by customer name

- position: 5
- planned_for: next sprint
- acceptance_criteria: 3
- open_questions: 1
- waits_on: none
- estimate_points: 3
- risk_level: low
- risk_mitigation: none

Open: should the search match part of a name.

### RB-06 · Archive orders older than two years

- position: 6
- planned_for: later
- acceptance_criteria: 0
- open_questions: 3
- waits_on: none
- estimate_points: none
- risk_level: high
- risk_mitigation: none

Something should happen to old orders. Nobody has said what.

### RB-07 · Show a delivery estimate at checkout

- position: 7
- planned_for: next sprint
- acceptance_criteria: 3
- open_questions: 0
- waits_on: DEP-01
- estimate_points: 5
- risk_level: low
- risk_mitigation: none

The estimate comes from the carrier's rate service.

### RB-08 · Bulk edit of product prices

- position: 8
- planned_for: later
- acceptance_criteria: 4
- open_questions: 0
- waits_on: none
- estimate_points: 20
- risk_level: low
- risk_mitigation: none

Clear, and far too big for one sprint.

### RB-09 · Receipt email in Spanish

- position: 9
- planned_for: next sprint
- acceptance_criteria: 2
- open_questions: 0
- waits_on: DEP-02
- estimate_points: 3
- risk_level: low
- risk_mitigation: none

The translated wording has arrived.

### RB-10 · Loyalty points on the account page

- position: 10
- planned_for: later
- acceptance_criteria: 2
- open_questions: 0
- waits_on: none
- estimate_points: 8
- risk_level: medium
- risk_mitigation: none

Points are shown, not yet spent.

### RB-11 · Move payments to the new provider

- position: 11
- planned_for: next sprint
- acceptance_criteria: 3
- open_questions: 0
- waits_on: DEP-03
- estimate_points: 8
- risk_level: high
- risk_mitigation: none

The rest of the sprint's checkout work sits on top of this.

### RB-12 · Rate limit the login form

- position: 12
- planned_for: next sprint
- acceptance_criteria: 3
- open_questions: 0
- waits_on: none
- estimate_points: 5
- risk_level: high
- risk_mitigation: none

A wrong limit locks real customers out.

### RB-13 · Guest checkout

- position: 13
- planned_for: next sprint
- acceptance_criteria: 1
- open_questions: 0
- waits_on: none
- estimate_points: 5
- risk_level: low
- risk_mitigation: none

One criterion so far: a guest can pay.

### RB-14 · Print a packing slip

- position: 14
- planned_for: later
- acceptance_criteria: 3
- open_questions: 0
- waits_on: none
- estimate_points: 3
- risk_level: low
- risk_mitigation: none

One page, from the order screen.

### RB-15 · Import products from a spreadsheet

- position: 15
- planned_for: next sprint
- acceptance_criteria: 2
- open_questions: 0
- waits_on: none
- estimate_points: none
- risk_level: low
- risk_mitigation: none

Nobody has estimated it.

### RB-16 · Two-step sign-in

- position: 16
- planned_for: later
- acceptance_criteria: 2
- open_questions: 1
- waits_on: RB-04
- estimate_points: 8
- risk_level: high
- risk_mitigation: Rolled out to staff accounts first, behind a switch

It builds on the password reset work.

### RB-17 · Fix the misaligned footer on small screens

- position: 17
- planned_for: next sprint
- acceptance_criteria: 2
- open_questions: 0
- waits_on: none
- estimate_points: 1
- risk_level: low
- risk_mitigation: none

The footer overlaps the last row on a narrow screen.

### RB-18 · Notify customers when an order ships

- position: 18
- planned_for: next sprint
- acceptance_criteria: 2
- open_questions: 2
- waits_on: DEP-01
- estimate_points: 13
- risk_level: medium
- risk_mitigation: none

Open: email only or text message too, and who writes the wording.

### RB-19 · Gift cards

- position: 19
- planned_for: later
- open_questions: 0
- waits_on: none
- estimate_points: 5

Raised at the last review and written down in a hurry.

### RB-20 · Show the stock level on the product page

- position: 20
- planned_for: later
- acceptance_criteria: 3
- open_questions: 0
- waits_on: none
- estimate_points: 5
- risk_level: low
- risk_mitigation: none

In stock, low, or out.
