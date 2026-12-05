<!-- Written by trace.py. Do not edit: the next build replaces this file. -->

# Traceability matrix

Built from `data.md` (sha256 `d81c25fcc5440f4657c8d155473a386e3cda1ccd9e6f1ba76b724fa7eb84531f`): 24 records: 4 intents, 3 decisions, 4 work items, 5 implementations, 5 tests, 3 outcomes.

**1 link in the data names a record that is not there.** It is listed under "Broken links" and links nothing here.

A cell lists the records of that stage the intent reaches by identifier. **GAP** means it reaches none.
A record that serves two intents is in both rows.

| Intent | Decisions | Work items | Implementations | Tests | Outcomes |
|---|---|---|---|---|---|
| INT-01 | DEC-01 | WRK-01, WRK-02 | IMP-01, IMP-02, IMP-04 | TST-01, TST-04 | OUT-01 |
| INT-02 | **GAP** | WRK-03 | IMP-03, IMP-04 | TST-03, TST-04 | **GAP** |
| INT-03 | DEC-03 | **GAP** | **GAP** | **GAP** | OUT-03 |
| INT-04 | **GAP** | **GAP** | **GAP** | **GAP** | **GAP** |

## Gaps: a stage with no link

- INT-02: no decision
- INT-02: no outcome
- INT-03: no work item
- INT-03: no implementation
- INT-03: no test
- INT-04: no decision
- INT-04: no work item
- INT-04: no implementation
- INT-04: no test
- INT-04: no outcome

## Intents with no test

- INT-03: no test is linked to it, directly or through anything built for it
- INT-04: no test is linked to it, directly or through anything built for it

## Tests with no intent

- TST-08: no intent is behind it
- TST-09: no intent is behind it

## Orphans: records no intent reaches

- Decisions: DEC-07
- Work items: WRK-07
- Implementations: IMP-08
- Tests: TST-08, TST-09
- Outcomes: OUT-07

## Broken links

- IMP-08 names WRK-08, which is not in the data

## Dead ends: where a thread stops before a test

- DEC-03 (under INT-03): no work item or implementation or test after it
- WRK-07 (orphan: no intent reaches it): no implementation or test after it
- IMP-02 (under INT-01): no test after it

## Links that skip a stage

- WRK-03 comes straight from INT-02: no decision between them
- OUT-03 comes straight from INT-03: no decision or work item or implementation between them
- OUT-07 comes straight from WRK-07: no implementation between them

## Outcomes that rest on untested work, or on nothing built

- OUT-01 (under INT-01): rests on IMP-02, which has no test
- OUT-03 (under INT-03): no implementation is behind it
- OUT-07 (orphan: no intent reaches it): no implementation is behind it

## Tests with nothing built behind them

- TST-09 (orphan: no intent reaches it): no implementation is behind it

## The records

| Identifier | Stage | Comes from | Title |
|---|---|---|---|
| INT-01 | intent | nothing | `Customers can pay with a card they saved earlier` |
| INT-02 | intent | nothing | `A refund reaches the customer within five days` |
| INT-03 | intent | nothing | `Accounting can get each day's orders as a file` |
| INT-04 | intent | nothing | `The checkout can be used with a keyboard alone` |
| DEC-01 | decision | INT-01 | `Keep card tokens with the payment provider, not in our database` |
| DEC-03 | decision | INT-03 | `Export orders as a CSV file once a night` |
| DEC-07 | decision | nothing | `Move the order service to a new queue` |
| WRK-01 | work item | DEC-01 | `Save a card at checkout` |
| WRK-02 | work item | DEC-01 | `Pay with a card saved earlier` |
| WRK-03 | work item | INT-02 | `Refund button for support staff` |
| WRK-07 | work item | DEC-07 | `Set up the new queue` |
| IMP-01 | implementation | WRK-01 | `Card-saving form and the call that fetches a token` |
| IMP-02 | implementation | WRK-02 | `One-click pay with a saved card` |
| IMP-03 | implementation | WRK-03 | `Refund screen and the call that sends a refund` |
| IMP-04 | implementation | WRK-01, WRK-03 | `Audit log of every payment and refund` |
| IMP-08 | implementation | WRK-08 | `Retry of emails that failed to send` |
| TST-01 | test | IMP-01 | `Saving a card stores a token and no card number` |
| TST-03 | test | IMP-03 | `A refund is sent to the provider exactly once` |
| TST-04 | test | IMP-04 | `Every payment and refund writes one audit line` |
| TST-08 | test | IMP-08 | `A failed email is retried three times` |
| TST-09 | test | nothing | `Prices are shown with two decimal places` |
| OUT-01 | outcome | IMP-01, IMP-02 | `Returning customers pay in under ten seconds` |
| OUT-03 | outcome | INT-03 | `Accounting receives the export every morning` |
| OUT-07 | outcome | WRK-07 | `The order queue handles ten times the load` |
