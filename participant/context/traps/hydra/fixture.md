# The hydra: one piece of work in three systems

Written by an AI assistant (Claude) at the participant's direction, for the quest `trap-three-system-hydra`.

Run: hydra-1

**Every record here is made up.** A Jira-style tracker, a Trello-style board and a GitHub-style repository each hold a
record of the same two pieces of made-up work. Nothing was read from a real system. People are named by role only, and
every account, member code and login is invented.

The file is in the form the approved tool `participant/skills/context-cross-system-conflicts/conflicts.py` reads. Each
record gives its stable identity, the fields the systems share in a common form, and under `as_sent` what the source
itself wrote. `updated_at` is when the source says the record last changed. `assignees` lists the accounts assigned,
as that system names them. The approved tool does not read `assignees`.

- **W-01** is the trap. The three systems give a different status, a different owner and a different date. The
  repository names it differently: its identifier is an issue number, not a project key, and its title was changed.
- **W-02** agrees everywhere.

## Links

Which records are the same piece of work. **A link is stated by a person**, and names each record by its stable
identity. Nothing here was worked out from a title.

| Work | Jira | Trello | GitHub | Stated by |
|---|---|---|---|---|
| W-01 | `jira:52412` | `trello:6b01c4a00000000000000b12` | `github:I_kwFIX0588` | the delivery lead, in the planning sheet PS-9, row 01 |
| W-02 | `jira:52431` | `trello:6b01d7e00000000000000b31` | `github:I_kwFIX0593` | the delivery lead, in the planning sheet PS-9, row 02 |

## What depends on what

Which pieces of work cannot proceed until another is finished. Used only to order the report.

| Work | Depends on |
|---|---|
| W-02 | W-01 |

## Who is who

Which account in each system belongs to which person. **Stated by a person**, like a link. The owner check uses this
table and nothing else: it never guesses from a name. An account that is not in this table cannot be compared.

| Person | Jira account | Trello member | GitHub login | Stated by |
|---|---|---|---|---|
| the billing lead | `5b10fixture00a1` | `6b00aa100000000000000m01` | `fixture-billing-lead` | the delivery lead, in the team sheet TS-2 |
| the contractor | `5b10fixture00c7` | `6b00aa100000000000000m07` | `fixture-contractor-7` | the delivery lead, in the team sheet TS-2 |
| the platform engineer | `5b10fixture00e3` | `6b00aa100000000000000m03` | `fixture-platform-eng` | the delivery lead, in the team sheet TS-2 |
| the support lead | `5b10fixture00s2` | `6b00aa100000000000000m02` | `fixture-support-lead` | the delivery lead, in the team sheet TS-2 |

## The records

#### W-01

The trap. As each system tells it:

| | Tracker | Board | Repository |
|---|---|---|---|
| Identifier a person sees | PAY-412 | a card, by its code | issue #88 |
| Title | Refund partial payments | Refund partial payments | Handle split refunds |
| Status | Done | in the list "In Review" | open, and the build is failing |
| Owner | the billing lead | the contractor | the platform engineer |
| Date | due 4 December | due 11 December | milestone due 18 December |
| Last changed | 1 December, 16:05 | 3 December, 09:40 | 5 December, 11:15 |

### jira:52412

```json
{
 "identity": "jira:52412",
 "system": "jira",
 "shown_as": "PAY-412",
 "title": "Refund partial payments",
 "status": "done",
 "assignee_count": 1,
 "assignees": [
  "5b10fixture00a1"
 ],
 "due_at": "2026-12-04T00:00:00Z",
 "updated_at": "2026-12-01T16:05:00Z",
 "as_sent": {
  "status": "status Done, category done",
  "assigned": "assignee: account 5b10fixture00a1",
  "due": "duedate: 2026-12-04",
  "title": "summary: Refund partial payments"
 }
}
```

### trello:6b01c4a00000000000000b12

```json
{
 "identity": "trello:6b01c4a00000000000000b12",
 "system": "trello",
 "shown_as": "the card 6b01c4a00000000000000b12",
 "title": "Refund partial payments",
 "status": "in_progress",
 "assignee_count": 1,
 "assignees": [
  "6b00aa100000000000000m07"
 ],
 "due_at": "2026-12-11T00:00:00Z",
 "updated_at": "2026-12-03T09:40:00Z",
 "as_sent": {
  "status": "in the list \"In Review\"",
  "assigned": "idMembers: 6b00aa100000000000000m07",
  "due": "due: 2026-12-11",
  "title": "name: Refund partial payments"
 }
}
```

### github:I_kwFIX0588

```json
{
 "identity": "github:I_kwFIX0588",
 "system": "github",
 "shown_as": "issue #88",
 "title": "Handle split refunds",
 "status": "open",
 "assignee_count": 1,
 "assignees": [
  "fixture-platform-eng"
 ],
 "due_at": "2026-12-18T00:00:00Z",
 "updated_at": "2026-12-05T11:15:00Z",
 "as_sent": {
  "status": "state open. The latest build on the linked branch failed",
  "assigned": "assignees: fixture-platform-eng",
  "due": "an issue has no due date. Its milestone \"3.2\" has due_on: 2026-12-18",
  "title": "title: Handle split refunds"
 }
}
```

#### W-02

Agrees everywhere: the same title, status, owner and date in all three.

### jira:52431

```json
{
 "identity": "jira:52431",
 "system": "jira",
 "shown_as": "PAY-431",
 "title": "Update the refund help page",
 "status": "done",
 "assignee_count": 1,
 "assignees": [
  "5b10fixture00s2"
 ],
 "due_at": "2026-11-27T00:00:00Z",
 "updated_at": "2026-11-26T14:10:00Z",
 "as_sent": {
  "status": "status Done, category done",
  "assigned": "assignee: account 5b10fixture00s2",
  "due": "duedate: 2026-11-27",
  "title": "summary: Update the refund help page"
 }
}
```

### trello:6b01d7e00000000000000b31

```json
{
 "identity": "trello:6b01d7e00000000000000b31",
 "system": "trello",
 "shown_as": "the card 6b01d7e00000000000000b31",
 "title": "Update the refund help page",
 "status": "done",
 "assignee_count": 1,
 "assignees": [
  "6b00aa100000000000000m02"
 ],
 "due_at": "2026-11-27T00:00:00Z",
 "updated_at": "2026-11-26T14:25:00Z",
 "as_sent": {
  "status": "in the list \"Done\"",
  "assigned": "idMembers: 6b00aa100000000000000m02",
  "due": "due: 2026-11-27",
  "title": "name: Update the refund help page"
 }
}
```

### github:I_kwFIX0593

```json
{
 "identity": "github:I_kwFIX0593",
 "system": "github",
 "shown_as": "issue #93",
 "title": "Update the refund help page",
 "status": "done",
 "assignee_count": 1,
 "assignees": [
  "fixture-support-lead"
 ],
 "due_at": "2026-11-27T00:00:00Z",
 "updated_at": "2026-11-26T14:18:00Z",
 "as_sent": {
  "status": "state closed, state_reason completed",
  "assigned": "assignees: fixture-support-lead",
  "due": "an issue has no due date. Its milestone \"3.1\" has due_on: 2026-11-27",
  "title": "title: Update the refund help page"
 }
}
```
