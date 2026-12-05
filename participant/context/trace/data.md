# Trace data: a made-up online shop

Written by an AI assistant (Claude) at the participant's direction. Every record here is made up. No project,
tracker or other system was read.

Six stages, in order. A record's stage is told by the first part of its identifier.

| Stage | Identifier | What a record is |
|---|---|---|
| 1 Intent | `INT-` | a need somebody has |
| 2 Decision | `DEC-` | a choice made about how to meet a need |
| 3 Work item | `WRK-` | a piece of work that was asked for |
| 4 Implementation | `IMP-` | something that was built |
| 5 Test | `TST-` | a check that what was built works |
| 6 Outcome | `OUT-` | a result seen once it was in use |

Each record names, under `from`, the identifiers of the earlier records it comes from. It may name several. It
may skip a stage. It never names a record of its own stage or a later one. An intent comes from nothing.

The gaps in this data are deliberate. They are not listed here: finding them is the tool's job.

## Intents

```json
[
  {"id": "INT-01", "title": "Customers can pay with a card they saved earlier", "from": []},
  {"id": "INT-02", "title": "A refund reaches the customer within five days", "from": []},
  {"id": "INT-03", "title": "Accounting can get each day's orders as a file", "from": []},
  {"id": "INT-04", "title": "The checkout can be used with a keyboard alone", "from": []}
]
```

## Decisions

```json
[
  {"id": "DEC-01", "title": "Keep card tokens with the payment provider, not in our database", "from": ["INT-01"]},
  {"id": "DEC-03", "title": "Export orders as a CSV file once a night", "from": ["INT-03"]},
  {"id": "DEC-07", "title": "Move the order service to a new queue", "from": []}
]
```

## Work items

```json
[
  {"id": "WRK-01", "title": "Save a card at checkout", "from": ["DEC-01"]},
  {"id": "WRK-02", "title": "Pay with a card saved earlier", "from": ["DEC-01"]},
  {"id": "WRK-03", "title": "Refund button for support staff", "from": ["INT-02"]},
  {"id": "WRK-07", "title": "Set up the new queue", "from": ["DEC-07"]}
]
```

## Implementations

```json
[
  {"id": "IMP-01", "title": "Card-saving form and the call that fetches a token", "from": ["WRK-01"]},
  {"id": "IMP-02", "title": "One-click pay with a saved card", "from": ["WRK-02"]},
  {"id": "IMP-03", "title": "Refund screen and the call that sends a refund", "from": ["WRK-03"]},
  {"id": "IMP-04", "title": "Audit log of every payment and refund", "from": ["WRK-01", "WRK-03"]},
  {"id": "IMP-08", "title": "Retry of emails that failed to send", "from": ["WRK-08"]}
]
```

## Tests

```json
[
  {"id": "TST-01", "title": "Saving a card stores a token and no card number", "from": ["IMP-01"]},
  {"id": "TST-03", "title": "A refund is sent to the provider exactly once", "from": ["IMP-03"]},
  {"id": "TST-04", "title": "Every payment and refund writes one audit line", "from": ["IMP-04"]},
  {"id": "TST-08", "title": "A failed email is retried three times", "from": ["IMP-08"]},
  {"id": "TST-09", "title": "Prices are shown with two decimal places", "from": []}
]
```

## Outcomes

```json
[
  {"id": "OUT-01", "title": "Returning customers pay in under ten seconds", "from": ["IMP-01", "IMP-02"]},
  {"id": "OUT-03", "title": "Accounting receives the export every morning", "from": ["INT-03"]},
  {"id": "OUT-07", "title": "The order queue handles ten times the load", "from": ["WRK-07"]}
]
```
