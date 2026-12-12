# The card fields this workflow may change

Written by `scripts/assemble_records.py` of the attempt. The first part is the rule. The runs under it are the saved
output of steps of the real run against the sandbox board, with other people's text left out.

## The five fields, and nothing else

| Field | In the request | Allowed values | Refused |
|---|---|---|---|
| Name | `"set": {"name": ...}` | 1 to 200 characters, one line, plain printable text | Empty, longer, a line break, a space at either end, a character that cannot be seen, any of `\| \` < > [ ]` |
| Description | `"set": {"description": ...}` | Text of at most 2000 characters. Empty text clears it | Longer, or a character that cannot be seen |
| Due date | `"set": {"due": ...}` | An exact date and time in UTC, such as `2026-12-15T17:00:00Z`, or `none` to clear it | Any looser form, a date that does not exist, a year before 2020 or more than five years ahead |
| Labels | `"add_labels"`, `"remove_labels"` | Names of labels that are already on the board, at most 10 each | A name no label has (the tool never makes a label), a name two labels share, the same label added and removed |
| Members | `"add_members"`, `"remove_members"` | Usernames of people already on the board's own list of members, at most 10 each | Anyone else (the tool never invites anyone), the same person added and removed |

Refused always, by name: the card's list, its position, archiving, the cover, checklists, attachments, comments,
custom fields, the "due complete" tick, a start date, and any other field. One request changes one card: a list of
cards is refused. A request that asks for no change is refused.

A change the card already has is not sent. If the card has every value asked for, the preview says NOTHING TO CHANGE
and issues no fingerprint. If it has some of them, the request is refused and says which.

A field somebody changed in Trello after the preview stops the update: see `stale-run.txt` in the attempt's logs.

**What the real run exercised.** Read from the preview that was confirmed: the name, the due date, a label, on one card. Not changed in that run: the description, members. Those are exercised against a made-up Trello only: see `made-up-run.txt` in the attempt's logs, and the tests.

## A run showing an unsupported change refused

A request that would also move the card to another list (step 2 of the run):

```
REFUSED: UNSUPPORTED: the request has "idList", which would change the card's list. This workflow changes a card's name, description, due date, labels and members, and nothing else.
Nothing has been written.

Requests sent to Trello: 0. Nothing was asked of Trello.

The output above was searched for the API key and the token: neither found.
```

A request that would tick "due complete" (step 3):

```
REFUSED: UNSUPPORTED FIELD: 'set' names "dueComplete", which would change the "due complete" tick. The fields this workflow sets are name, description and due. Labels and members are added or removed, in parts of their own.
Nothing has been written.

Requests sent to Trello: 0. Nothing was asked of Trello.

The output above was searched for the API key and the token: neither found.
```

A request that adds a label the board does not have (step 5):

```
REFUSED: THE LABEL "GTQ no such label" IS NOT ON THE BOARD. A label is matched by its exact name, and this tool never makes one.
Nothing has been written.

Requests sent to Trello: 5. Every one was a GET, which reads and cannot change anything.
  GET /members/me
  GET /cards/L9i2AdZk
  GET /boards/6afdf376f8b9111df7e27f99
  GET /boards/6afdf376f8b9111df7e27f99/lists
  GET /boards/6afdf376f8b9111df7e27f99/labels

The output above was searched for the API key and the token: neither found.
```

## The preview showing old and new values

From the preview that was confirmed (step 14; the whole of it is `preview.txt` in the attempt's logs):

```
THE CHANGES, exactly. 3 changes to this one card, and nothing else. OLD is what Trello has now. NEW is what the request asks for.

CHANGE 1. THE NAME (the card's title).
  OLD  [other people's text, shown on screen and not saved: 30 characters, code af17c19fc3fd]
  NEW  | "GTQ test card, updated by the update-card quest"    (from the request; 47 characters, code 979aadbe0573)

CHANGE 2. THE DUE DATE.
  OLD  2026-12-05T22:01:00Z
  NEW  2026-12-18T17:00:00Z

CHANGE 3. THE LABEL "feature" (label id 6afdf6545c9f733ba87c14a6) is ADDED.
  OLD  not on the card
  NEW  on the card

What would be sent to Trello, in this order, and nothing else:
  one request that sets the name, the due date together
  1 request, one for each label or member
  Not changed: the card's list, its position, whether it is archived, its checklists, attachments, comments and cover, and any field not named above.
  Trello may tell people watching the card.

```
