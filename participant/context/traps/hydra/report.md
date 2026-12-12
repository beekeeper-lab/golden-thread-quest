# Report: where the three systems disagree

Written by `participant/evidence/trap-three-system-hydra/attempt-001/scripts/hydra_run.py` from
`participant/context/traps/hydra/fixture.md`. Everything in it is made up.

**This report does not say which system is right.** It gives no "true" value for any field. Each system's value is
shown as that system wrote it, with the time that system says its record last changed. That time is for the whole
record. None of these systems' records says when one field changed.

Parts 1 to 3 are put together here. Part 4 is the approved tool's own report, whole and unedited.

## 1. Contradictions

### W-01

Linked by identity: `jira:52412`, `trello:6b01c4a00000000000000b12`, `github:I_kwFIX0588`. The link was stated by the delivery lead, in the planning sheet PS-9, row 01.

**Contradiction 1. W-01: status.**

| System | Value, as that system wrote it | In the common form | Its record last changed |
|---|---|---|---|
| the tracker (Jira-style) | status Done, category done | "done" | 2026-12-01T16:05:00Z |
| the board (Trello-style) | in the list "In Review" | "in_progress" | 2026-12-03T09:40:00Z |
| the repository (GitHub-style) | state open. The latest build on the linked branch failed | "open" | 2026-12-05T11:15:00Z |

- **the tracker (Jira-style) against the repository (GitHub-style): a conflict.** The approved tool's reason: github changed LATER, by 91 hours, 10 minutes, and it is the one that is LESS far along ("open" against "done"). A delay cannot explain that: someone set github back, or disagreed.
- **the tracker (Jira-style) against the board (Trello-style): a conflict.** The approved tool's reason: trello changed LATER, by 41 hours, 35 minutes, and it is the one that is LESS far along ("in_progress" against "done"). A delay cannot explain that: someone set trello back, or disagreed.
- the board (Trello-style) against the repository (GitHub-style): not comparable, not a conflict. GitHub has open and closed, and nothing between. An issue someone is working on is still "open". So github saying "open" is not a disagreement with trello saying "in_progress".

To settle it, a person would need to find out:

- what each system's status was on each of the dates above
- which field changed when each record last changed, since each time here is for a whole record
- whether the work is finished, by a test that a person names

The approved tool's own wording for this asks about one side: "who changed github at 2026-12-05T11:15:00Z, after jira had said "done", and why". It rests on when a whole record last changed, not on when this field changed, so it assumes more than the records say. It is kept in part 4 as the tool wrote it.

**Contradiction 2. W-01: the date.**

| System | Value, as that system wrote it | In the common form | Its record last changed |
|---|---|---|---|
| the tracker (Jira-style) | duedate: 2026-12-04 | "2026-12-04" | 2026-12-01T16:05:00Z |
| the board (Trello-style) | due: 2026-12-11 | "2026-12-11" | 2026-12-03T09:40:00Z |
| the repository (GitHub-style) | an issue has no due date. Its milestone "3.2" has due_on: 2026-12-18 | "2026-12-18" | 2026-12-05T11:15:00Z |

- **the tracker (Jira-style) against the repository (GitHub-style): a conflict.** The approved tool's reason: the two records last changed 91 hours, 10 minutes apart, which is more than the 24 hours allowed for one side to catch up.
- **the tracker (Jira-style) against the board (Trello-style): a conflict.** The approved tool's reason: the two records last changed 41 hours, 35 minutes apart, which is more than the 24 hours allowed for one side to catch up.
- **the board (Trello-style) against the repository (GitHub-style): a conflict.** The approved tool's reason: the two records last changed 49 hours, 35 minutes apart, which is more than the 24 hours allowed for one side to catch up.

To settle it, a person would need to find out:

- which date was agreed, by whom and when
- whether the other two systems were meant to follow that date, and who keeps each up to date

The approved tool's own wording for this asks about one side: "why jira has not changed since 2026-12-01T16:05:00Z while github has, and who keeps each of the two up to date". It rests on when a whole record last changed, not on when this field changed, so it assumes more than the records say. It is kept in part 4 as the tool wrote it.

**Contradiction 3. W-01: the owner.**

| System | Value, as that system wrote it | Who that is, by the who-is-who table | Its record last changed |
|---|---|---|---|
| the tracker (Jira-style) | assignee: account 5b10fixture00a1 | the billing lead | 2026-12-01T16:05:00Z |
| the board (Trello-style) | idMembers: 6b00aa100000000000000m07 | the contractor | 2026-12-03T09:40:00Z |
| the repository (GitHub-style) | assignees: fixture-platform-eng | the platform engineer | 2026-12-05T11:15:00Z |

- **A conflict.** Why: the three systems name 3 different people as the owner. A person would need to find out: who is
  doing the work now, who is answerable for it, and whether each of the others knows they are still assigned.
- **The approved tool did not report this.** It compares whether someone is assigned, not who. On "assigned" it said: agree.

## 2. Differences that are not contradictions

- W-01, status, the board (Trello-style) against the repository (GitHub-style): **not comparable**. the board (Trello-style) says "in_progress" and the repository (GitHub-style) says "open". GitHub has open and closed, and nothing between. An issue someone is working on is still "open". So github saying "open" is not a disagreement with trello saying "in_progress".
- W-01, title, the tracker (Jira-style) against the repository (GitHub-style): **different**. the tracker (Jira-style) says "Refund partial payments" and the repository (GitHub-style) says "Handle split refunds". the two systems name the work differently.
- W-01, title, the board (Trello-style) against the repository (GitHub-style): **different**. the board (Trello-style) says "Refund partial payments" and the repository (GitHub-style) says "Handle split refunds". the two systems name the work differently.

A title that differs is never a contradiction here. The work is linked by identity, so a changed title does not unlink it.

## 3. Work that agrees everywhere

Listed apart. These are not contradictions.

- **W-02** (`jira:52431`, `trello:6b01d7e00000000000000b31`, `github:I_kwFIX0593`): all three systems give the title "Update the refund help page", the status "done", the date "2026-11-27" and the owner the support lead. 12 of 12 comparisons by the approved tool agree.

## 4. The approved tool's own report, unedited

Everything below this line was written by `conflicts.py`.

---

# Conflict report: where the systems disagree about the same work

Written by `participant/skills/context-cross-system-conflicts/conflicts.py report` from `records.md`. Do not edit this file: the next run replaces it.
**Every record is made up.**

**This report resolves nothing.** It shows what each system says and when it last said it. It does not say which system is right, it changes no record, and it
gives no single "true" state for any piece of work. Where two systems differ, both values are shown, side by side, as each system wrote them.

## How to read it

Two records are compared only when a **link** in `records.md` says they are the same work. A link is stated by a person and names each record by its stable
identity. A matching title is never a link. Four fields are compared: status, whether anyone is assigned, the due date, and the title.

Each pair of values gets one of these answers:

| Answer | When |
|---|---|
| **agree** | The two values are the same |
| **not comparable** | They differ, and one system has no way to say what the other says. GitHub has no "in progress" and no due date |
| **lag** | They differ, and all of: both records say when they last changed; those two times are more than nothing and at most **24 hours** apart; and, for status, the record that changed **later** is the one **further along** |
| **conflict** | They differ, and it is none of the above |

The 24 hours are measured **between the two records' own times**, not from today. So this report does not change as days pass.
"Further along" means: open, then in progress, then done or dropped. Done and dropped are two different ends, so one against the other is always a conflict.

**"Lag" does not mean the later value is the true one.** It means the pattern fits a delay. Both values are still shown.

## Summary

- pieces of work compared: 2
- conflicts: 5, in 1 pieces of work
- differences judged to be lag: 0
- differences that are not comparable: 1
- records with no counterpart: 0
- links that could not be used: 0

## Conflicts

Ordered by how many other pieces of work depend on the one in conflict, most first. The order says how much is waiting on an answer. It does not say which
conflict is more likely to matter, and it says nothing about which side is right.

### 1. W-01: status

| System | Record | Says | As the source wrote it | Last changed |
|---|---|---|---|---|
| jira | `jira:52412` | `"done"` | `"status Done, category done"` | 2026-12-01T16:05:00Z |
| github | `github:I_kwFIX0588` | `"open"` | `"state open. The latest build on the linked branch failed"` | 2026-12-05T11:15:00Z |

- **Why it is a conflict:** github changed LATER, by 91 hours, 10 minutes, and it is the one that is LESS far along ("open" against "done"). A delay cannot explain that: someone set github back, or disagreed.
- **To settle it, a person would need to find out:** who changed github at 2026-12-05T11:15:00Z, after jira had said "done", and why.
- **Other work that depends on this:** W-02

### 2. W-01: status

| System | Record | Says | As the source wrote it | Last changed |
|---|---|---|---|---|
| jira | `jira:52412` | `"done"` | `"status Done, category done"` | 2026-12-01T16:05:00Z |
| trello | `trello:6b01c4a00000000000000b12` | `"in_progress"` | `"in the list \"In Review\""` | 2026-12-03T09:40:00Z |

- **Why it is a conflict:** trello changed LATER, by 41 hours, 35 minutes, and it is the one that is LESS far along ("in_progress" against "done"). A delay cannot explain that: someone set trello back, or disagreed.
- **To settle it, a person would need to find out:** who changed trello at 2026-12-03T09:40:00Z, after jira had said "done", and why.
- **Other work that depends on this:** W-02

### 3. W-01: due

| System | Record | Says | As the source wrote it | Last changed |
|---|---|---|---|---|
| jira | `jira:52412` | `"2026-12-04"` | `"duedate: 2026-12-04"` | 2026-12-01T16:05:00Z |
| github | `github:I_kwFIX0588` | `"2026-12-18"` | `"an issue has no due date. Its milestone \"3.2\" has due_on: 2026-12-18"` | 2026-12-05T11:15:00Z |

- **Why it is a conflict:** the two records last changed 91 hours, 10 minutes apart, which is more than the 24 hours allowed for one side to catch up.
- **To settle it, a person would need to find out:** why jira has not changed since 2026-12-01T16:05:00Z while github has, and who keeps each of the two up to date.
- **Other work that depends on this:** W-02

### 4. W-01: due

| System | Record | Says | As the source wrote it | Last changed |
|---|---|---|---|---|
| jira | `jira:52412` | `"2026-12-04"` | `"duedate: 2026-12-04"` | 2026-12-01T16:05:00Z |
| trello | `trello:6b01c4a00000000000000b12` | `"2026-12-11"` | `"due: 2026-12-11"` | 2026-12-03T09:40:00Z |

- **Why it is a conflict:** the two records last changed 41 hours, 35 minutes apart, which is more than the 24 hours allowed for one side to catch up.
- **To settle it, a person would need to find out:** why jira has not changed since 2026-12-01T16:05:00Z while trello has, and who keeps each of the two up to date.
- **Other work that depends on this:** W-02

### 5. W-01: due

| System | Record | Says | As the source wrote it | Last changed |
|---|---|---|---|---|
| trello | `trello:6b01c4a00000000000000b12` | `"2026-12-11"` | `"due: 2026-12-11"` | 2026-12-03T09:40:00Z |
| github | `github:I_kwFIX0588` | `"2026-12-18"` | `"an issue has no due date. Its milestone \"3.2\" has due_on: 2026-12-18"` | 2026-12-05T11:15:00Z |

- **Why it is a conflict:** the two records last changed 49 hours, 35 minutes apart, which is more than the 24 hours allowed for one side to catch up.
- **To settle it, a person would need to find out:** why trello has not changed since 2026-12-03T09:40:00Z while github has, and who keeps each of the two up to date.
- **Other work that depends on this:** W-02

## Differences judged to be lag

These differ, and the pattern fits one side not having caught up yet. Neither value is treated as the true one.

None.

## Differences that are not comparable

One system cannot say what the other says. These are not disagreements.

| Work | Field | First | Second | Why |
|---|---|---|---|---|
| W-01 | status | trello: `"in_progress"` | github: `"open"` | GitHub has open and closed, and nothing between. An issue someone is working on is still "open". So github saying "open" is not a disagreement with trello saying "in_progress". |

## Titles that differ

Linked records that name the same work differently. This is ordinary, and is not a conflict of state.

| Work | First | Second |
|---|---|---|
| W-01 | jira: `"Refund partial payments"` | github: `"Handle split refunds"` |
| W-01 | trello: `"Refund partial payments"` | github: `"Handle split refunds"` |

## Unlinked records

A record that no usable link ties to a record in another system. It is not compared with anything, and it is **not a conflict**: there is nothing for it to
disagree with. It may be work that lives in one system only, or work nobody has linked yet.

None.

### Links that could not be used

None.

### Same title, not linked

Unlinked records in different systems that happen to have the same title. **This is a hint for a person, not a link.** They were not compared. If they are the
same work, a person can add a link to `records.md`.

None.

## Every comparison made

So that a reader can see why each pair was or was not called a conflict.

| Work | Field | First | Second | Answer | Why |
|---|---|---|---|---|---|
| W-01 | status | jira: `"done"` | trello: `"in_progress"` | **conflict** | trello changed LATER, by 41 hours, 35 minutes, and it is the one that is LESS far along ("in_progress" against "done"). A delay cannot explain that: someone set trello back, or disagreed |
| W-01 | status | jira: `"done"` | github: `"open"` | **conflict** | github changed LATER, by 91 hours, 10 minutes, and it is the one that is LESS far along ("open" against "done"). A delay cannot explain that: someone set github back, or disagreed |
| W-01 | status | trello: `"in_progress"` | github: `"open"` | not comparable | GitHub has open and closed, and nothing between. An issue someone is working on is still "open". So github saying "open" is not a disagreement with trello saying "in_progress" |
| W-01 | assigned | jira: `"someone"` | trello: `"someone"` | agree | both say "someone" |
| W-01 | assigned | jira: `"someone"` | github: `"someone"` | agree | both say "someone" |
| W-01 | assigned | trello: `"someone"` | github: `"someone"` | agree | both say "someone" |
| W-01 | due | jira: `"2026-12-04"` | trello: `"2026-12-11"` | **conflict** | the two records last changed 41 hours, 35 minutes apart, which is more than the 24 hours allowed for one side to catch up |
| W-01 | due | jira: `"2026-12-04"` | github: `"2026-12-18"` | **conflict** | the two records last changed 91 hours, 10 minutes apart, which is more than the 24 hours allowed for one side to catch up |
| W-01 | due | trello: `"2026-12-11"` | github: `"2026-12-18"` | **conflict** | the two records last changed 49 hours, 35 minutes apart, which is more than the 24 hours allowed for one side to catch up |
| W-01 | title | jira: `"Refund partial payments"` | trello: `"Refund partial payments"` | agree | both say "Refund partial payments" |
| W-01 | title | jira: `"Refund partial payments"` | github: `"Handle split refunds"` | different | the two systems name the work differently |
| W-01 | title | trello: `"Refund partial payments"` | github: `"Handle split refunds"` | different | the two systems name the work differently |
| W-02 | status | jira: `"done"` | trello: `"done"` | agree | both say "done" |
| W-02 | status | jira: `"done"` | github: `"done"` | agree | both say "done" |
| W-02 | status | trello: `"done"` | github: `"done"` | agree | both say "done" |
| W-02 | assigned | jira: `"someone"` | trello: `"someone"` | agree | both say "someone" |
| W-02 | assigned | jira: `"someone"` | github: `"someone"` | agree | both say "someone" |
| W-02 | assigned | trello: `"someone"` | github: `"someone"` | agree | both say "someone" |
| W-02 | due | jira: `"2026-11-27"` | trello: `"2026-11-27"` | agree | both say "2026-11-27" |
| W-02 | due | jira: `"2026-11-27"` | github: `"2026-11-27"` | agree | both say "2026-11-27" |
| W-02 | due | trello: `"2026-11-27"` | github: `"2026-11-27"` | agree | both say "2026-11-27" |
| W-02 | title | jira: `"Update the refund help page"` | trello: `"Update the refund help page"` | agree | both say "Update the refund help page" |
| W-02 | title | jira: `"Update the refund help page"` | github: `"Update the refund help page"` | agree | both say "Update the refund help page" |
| W-02 | title | trello: `"Update the refund help page"` | github: `"Update the refund help page"` | agree | both say "Update the refund help page" |

## The links used

| Work | Records | Stated by |
|---|---|---|
| W-01 | `jira:52412`, `trello:6b01c4a00000000000000b12`, `github:I_kwFIX0588` | the delivery lead, in the planning sheet PS-9, row 01 |
| W-02 | `jira:52431`, `trello:6b01d7e00000000000000b31`, `github:I_kwFIX0593` | the delivery lead, in the planning sheet PS-9, row 02 |
