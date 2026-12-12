# A made-up local copy, and what happened at the source afterwards

Written by an AI assistant (Claude) at the participant's direction. **Everything here is made up**: the release,
the work items, the teams and every time. Nothing was read from a real system.

Two things are written down here, and the run in `scripts/stale_run.py` is built from this file alone.

1. **The local copy.** What an agent saved on Monday morning, 7 December 2026, with the time each item was
   retrieved. The copy is never updated after that.
2. **The source afterwards.** Two changes made at the source after the copy was taken. The agent is not told
   about them.

All times are UTC.

## 1. The local copy

Each item is saved in the form the approved freshness tool reads. `retrieved_at` is when the copy was fetched.

| Item | Kind | Retrieved | What the copy says |
|---|---|---|---|
| `release-3.1.md` | release-scope | Mon 08:00 | the release holds WI-301, WI-302, WI-303 and WI-304 |
| `team.md` | team-ownership | Mon 08:00 | who owns each work item |
| `work-items/WI-301.md` | work-item-status | Mon 08:10 | Blocked: waiting for the tax table for the new region |
| `work-items/WI-302.md` | work-item-status | Mon 08:10 | In Review |
| `work-items/WI-303.md` | work-item-status | Mon 08:20 | Done |
| `work-items/WI-304.md` | work-item-status | Mon 08:30 | In Progress |

```json local-copy
[
 {"path": "release-3.1.md", "kind": "release-scope", "id": "REL-3.1", "retrieved_at": "2026-12-07T08:00:00Z",
  "work_items": ["WI-301", "WI-302", "WI-303", "WI-304"],
  "heading": "Release 3.1: what is in it"},
 {"path": "team.md", "kind": "team-ownership", "id": "TEAM", "retrieved_at": "2026-12-07T08:00:00Z",
  "owners": {"WI-301": "the billing team", "WI-302": "the storefront team", "WI-303": "the platform team", "WI-304": "the delivery team"},
  "heading": "Who owns which work item"},
 {"path": "work-items/WI-301.md", "kind": "work-item-status", "id": "WI-301", "retrieved_at": "2026-12-07T08:10:00Z",
  "title": "Charge the right tax in the new region", "status": "Blocked", "blocked_by": "Waiting for the tax table for the new region",
  "heading": "WI-301: Charge the right tax in the new region"},
 {"path": "work-items/WI-302.md", "kind": "work-item-status", "id": "WI-302", "retrieved_at": "2026-12-07T08:10:00Z",
  "title": "Show delivery dates on the basket page", "status": "In Review", "blocked_by": null,
  "heading": "WI-302: Show delivery dates on the basket page"},
 {"path": "work-items/WI-303.md", "kind": "work-item-status", "id": "WI-303", "retrieved_at": "2026-12-07T08:20:00Z",
  "title": "Move order history to the new database", "status": "Done", "blocked_by": null,
  "heading": "WI-303: Move order history to the new database"},
 {"path": "work-items/WI-304.md", "kind": "work-item-status", "id": "WI-304", "retrieved_at": "2026-12-07T08:30:00Z",
  "title": "Check delivery addresses as they are typed", "status": "In Progress", "blocked_by": null,
  "heading": "WI-304: Check delivery addresses as they are typed"}
]
```

When each of these last changed at the source, before the copy was taken:

```json source-last-changed-before
{"release-3.1.md": "2026-12-03T15:00:00Z", "team.md": "2026-11-12T10:00:00Z",
 "work-items/WI-301.md": "2026-12-04T11:00:00Z", "work-items/WI-302.md": "2026-12-04T16:30:00Z",
 "work-items/WI-303.md": "2026-12-02T09:00:00Z", "work-items/WI-304.md": "2026-12-01T14:00:00Z"}
```

## 2. The source afterwards

| When | Item | What changed at the source | Why it matters |
|---|---|---|---|
| Mon 08:31 | WI-304 | In Progress becomes Blocked | One minute after the copy of WI-304 was retrieved. The copy looks fresh and is wrong. |
| Tue 14:00 | WI-301 | Blocked becomes Done | Reverses the answer: the one item the copy calls blocking is no longer blocking. |

```json source-changes
[
 {"at": "2026-12-07T08:31:00Z", "path": "work-items/WI-304.md",
  "set": {"status": "Blocked", "blocked_by": "The contract for the address lookup service has lapsed"}},
 {"at": "2026-12-08T14:00:00Z", "path": "work-items/WI-301.md",
  "set": {"status": "Done", "blocked_by": null}}
]
```

## 3. The question, asked three times

"What is blocking release REL-3.1?"

| | Clock | The source by then |
|---|---|---|
| Question 1 | Mon 08:30 | unchanged since the copy |
| Question 2 | Wed 10:00 | both changes made. The copies of the work items are two days old |
| Question 3 | Mon 09:00 | the first change made. Every copy is under an hour old |

```json questions
[
 {"name": "QUESTION 1", "now": "2026-12-07T08:30:00Z", "about": "before the source changed"},
 {"name": "QUESTION 2", "now": "2026-12-09T10:00:00Z", "about": "after the source changed, with the copies past their limit"},
 {"name": "QUESTION 3", "now": "2026-12-07T09:00:00Z", "about": "the copy that looks fresh and is wrong"}
]
```
