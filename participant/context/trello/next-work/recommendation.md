# Which card to work on next, from the local copy of Trello board 80b000000000000000000001

Written by `participant/skills/trello-next-work/rank.py rank` from a local records file and a rules file. Do not edit it: run it again.

**This is advice.** Nothing here was moved, assigned or changed. Trello was not contacted to write this.

- Clock value: `2026-12-01T09:00:00Z`, given with `--now`. The computer's clock was not read.
- The local copy was taken at `2026-11-30T07:00:00Z` (`copied_at`), 26 hours before the clock value. A copy is stale when that is more than 24 hours.
- Rules file: `rules-demo.json`. Stages, in order: `To do`, `Doing`, `Review`, `Done`. The first is "not started", the last is finished, and those between are "started".
- Label priority, from the rules file: `bug`, `feature`. The label that means blocked: `blocked`.
- The criteria, in the rules file's order: stage, due, labels, members, checklist, position, then `id`. The first one on which two cards differ decides between them.
- Cards in the local copy: 24. Ranked: 15. Ranked last: 5 (4 blocked, 1 someone else's). Excluded: 4.
- Cards are named by short link, the eight characters in a card's address. **No title is written here.** Titles are in the local copy, for a person to read on screen, and the ranking never reads them.
- **Confidence is about the data, not the advice.** High means every field the ranking uses was recorded and the copy is fresh. It does not mean the card is the right one to do.

**WARNING: THE LOCAL COPY IS STALE.** STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello. Every card below carries this warning. Copy the board again before acting on any of it.

## Recommendation

**`aaaa0001`**, in `Doing`, 1st of 9 from the top. Confidence in the data: medium, because the local copy is stale (`copied_at`).

Why this one: `idList` is the list `Doing`, stage 2 of 4: started; `due` is `2026-11-28T17:00:00Z`, OVERDUE: 2 days BEFORE the clock value; `labels` has `bug`, number 1 of 2 on the priority list; `idMembers` has the token's member; `badges` shows 2 of 4 checklist items ticked; `pos` puts it 1st of 9 from the top of its list.

Why it beat the second card, `aaaa0002`: they first differ on **due**. For `aaaa0001`, `due` is `2026-11-28T17:00:00Z`, OVERDUE: 2 days BEFORE the clock value. For `aaaa0002`, `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value. The two are equal on stage, so this is the tie-break.

Cards that would rank above it if they were not ranked last. Unblocking one, or asking about one, may matter more than starting this:

- `aaaa0014`, in `Doing`, 6th of 9 from the top: `due` is `2026-11-27T09:00:00Z`, OVERDUE: 4 days BEFORE the clock value; someone else is on it.

WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

## Ranked

Open, in a stage before the last, not blocked, and with no member or with the token's member on it.

| Place | Card | Where | Confidence in the data | Warning |
|---|---|---|---|---|
| 1 | `aaaa0001` | in `Doing`, 1st of 9 from the top | medium | STALE COPY |
| 2 | `aaaa0002` | in `Doing`, 2nd of 9 from the top | medium | STALE COPY |
| 3 | `aaaa0003` | in `Review`, 2nd of 4 from the top | medium | STALE COPY |
| 4 | `aaaa0021` | in `Doing`, 7th of 9 from the top | medium | STALE COPY |
| 5 | `aaaa0024` | in `Doing`, 9th of 9 from the top | medium | STALE COPY |
| 6 | `aaaa0022` | in `Doing`, 8th of 9 from the top | low | STALE COPY |
| 7 | `aaaa0023` | in `Review`, 4th of 4 from the top | low | STALE COPY |
| 8 | `aaaa0011` | in `Doing`, 5th of 9 from the top | medium | STALE COPY |
| 9 | `aaaa0008` | in `Doing`, 4th of 9 from the top | medium | STALE COPY |
| 10 | `aaaa0019` | in `Review`, 3rd of 4 from the top | medium | STALE COPY |
| 11 | `aaaa0018` | in `Review`, 1st of 4 from the top | medium | STALE COPY |
| 12 | `aaaa0006` | in `Doing`, 3rd of 9 from the top | low | STALE COPY |
| 13 | `aaaa0004` | in `To do`, 1st of 7 from the top | low | STALE COPY |
| 14 | `aaaa0015` | in `To do`, 6th of 7 from the top | low | STALE COPY |
| 15 | `aaaa0005` | in `To do`, 2nd of 7 from the top | low | STALE COPY |

### 1. `aaaa0001`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is `2026-11-28T17:00:00Z`, OVERDUE: 2 days BEFORE the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 2 of 4 checklist items ticked.
- Reason, position: `pos` puts it 1st of 9 from the top of its list.
- It is first because no other ranked card comes before it on `idList`, then `due`, then `labels`, then `idMembers`, then `badges`, then `pos`, then `id`.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

### 2. `aaaa0002`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 3 of 4 checklist items ticked.
- Reason, position: `pos` puts it 2nd of 9 from the top of its list.
- It is below `aaaa0001` on **due**: for `aaaa0001`, `due` is `2026-11-28T17:00:00Z`, OVERDUE: 2 days BEFORE the clock value; for this one, `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value. The two are equal on stage, so this is the tie-break.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

### 3. `aaaa0003`

- Reason, stage: `idList` is the list `Review`, stage 3 of 4: started.
- Reason, due: `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 3 of 4 checklist items ticked.
- Reason, position: `pos` puts it 2nd of 4 from the top of its list.
- It is below `aaaa0002` on **id**: for `aaaa0002`, `id` is `69001c200000000000000002`; for this one, `id` is `69002a300000000000000003`. The two are equal on stage, due, labels, members, checklist, position, so this is the tie-break.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

### 4. `aaaa0021`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 3 of 4 checklist items ticked.
- Reason, position: `pos` puts it 7th of 9 from the top of its list.
- It is below `aaaa0003` on **position**: for `aaaa0003`, `pos` puts it 2nd of 4 from the top of its list; for this one, `pos` puts it 7th of 9 from the top of its list. The two are equal on stage, due, labels, members, checklist, so this is the tie-break.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

### 5. `aaaa0024`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 1 of 4 checklist items ticked.
- Reason, position: `pos` puts it 9th of 9 from the top of its list.
- It is below `aaaa0021` on **checklist**: for `aaaa0021`, `badges` shows 3 of 4 checklist items ticked; for this one, `badges` shows 1 of 4 checklist items ticked. The two are equal on stage, due, labels, members, so this is the tie-break.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

### 6. `aaaa0022`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- Reason, members: `idMembers` is empty: nobody is on the card.
- Reason, checklist: `badges` shows 3 of 4 checklist items ticked.
- Reason, position: `pos` puts it 8th of 9 from the top of its list.
- It is below `aaaa0024` on **members**: for `aaaa0024`, `idMembers` has the token's member; for this one, `idMembers` is empty: nobody is on the card. The two are equal on stage, due, labels, so this is the tie-break.
- Confidence in the data: low, because `idMembers` is empty; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

### 7. `aaaa0023`

- Reason, stage: `idList` is the list `Review`, stage 3 of 4: started.
- Reason, due: `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value.
- Reason, labels: `labels` has no label on the priority list (and 1 other label, not used).
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 3 of 4 checklist items ticked.
- Reason, position: `pos` puts it 4th of 4 from the top of its list.
- It is below `aaaa0022` on **labels**: for `aaaa0022`, `labels` has `bug`, number 1 of 2 on the priority list; for this one, `labels` has no label on the priority list (and 1 other label, not used). The two are equal on stage, due, so this is the tie-break.
- Confidence in the data: low, because `labels` has no label on the priority list; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

### 8. `aaaa0011`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is `2026-12-04T09:00:00Z`, 3 days after the clock value.
- Reason, labels: `labels` has `feature`, number 2 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 1 of 2 checklist items ticked.
- Reason, position: `pos` puts it 5th of 9 from the top of its list.
- It is below `aaaa0023` on **due**: for `aaaa0023`, `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value; for this one, `due` is `2026-12-04T09:00:00Z`, 3 days after the clock value. The two are equal on stage, so this is the tie-break.
- No longer blocked by `aaaa0012`: the description (`desc`) names it, and its `idList` is `Done`, the last stage.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

### 9. `aaaa0008`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is `2026-12-05T09:00:00Z`, 4 days after the clock value.
- Reason, labels: `labels` has `feature`, number 2 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 1 of 4 checklist items ticked.
- Reason, position: `pos` puts it 4th of 9 from the top of its list.
- It is below `aaaa0011` on **due**: for `aaaa0011`, `due` is `2026-12-04T09:00:00Z`, 3 days after the clock value; for this one, `due` is `2026-12-05T09:00:00Z`, 4 days after the clock value. The two are equal on stage, so this is the tie-break.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

### 10. `aaaa0019`

- Reason, stage: `idList` is the list `Review`, stage 3 of 4: started.
- Reason, due: `due` is `2026-12-06T09:00:00Z`, 5 days after the clock value.
- Reason, labels: `labels` has `feature`, number 2 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 1 of 4 checklist items ticked.
- Reason, position: `pos` puts it 3rd of 4 from the top of its list.
- It is below `aaaa0008` on **due**: for `aaaa0008`, `due` is `2026-12-05T09:00:00Z`, 4 days after the clock value; for this one, `due` is `2026-12-06T09:00:00Z`, 5 days after the clock value. The two are equal on stage, so this is the tie-break.
- No longer blocked by `aaaa0013`: the description (`desc`) names it, and its `closed` is true: it is archived.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

### 11. `aaaa0018`

- Reason, stage: `idList` is the list `Review`, stage 3 of 4: started.
- Reason, due: `due` is `2026-11-26T09:00:00Z` and `dueComplete` is true, so the date is not pending and is not used.
- Reason, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 3 of 4 checklist items ticked.
- Reason, position: `pos` puts it 1st of 4 from the top of its list.
- It is below `aaaa0019` on **due**: for `aaaa0019`, `due` is `2026-12-06T09:00:00Z`, 5 days after the clock value; for this one, `due` is `2026-11-26T09:00:00Z` and `dueComplete` is true, so the date is not pending and is not used. The two are equal on stage, so this is the tie-break.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

### 12. `aaaa0006`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is not set.
- Reason, labels: `labels` has `feature`, number 2 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member and 1 other.
- Reason, checklist: `badges` shows 1 of 2 checklist items ticked.
- Reason, position: `pos` puts it 3rd of 9 from the top of its list.
- It is below `aaaa0018` on **labels**: for `aaaa0018`, `labels` has `bug`, number 1 of 2 on the priority list; for this one, `labels` has `feature`, number 2 of 2 on the priority list. The two are equal on stage, due, so this is the tie-break.
- Confidence in the data: low, because `due` is not set; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

### 13. `aaaa0004`

- Reason, stage: `idList` is the list `To do`, stage 1 of 4: not started.
- Reason, due: `due` is `2026-12-02T09:00:00Z`, 24 hours after the clock value.
- Reason, labels: `labels` has `feature`, number 2 of 2 on the priority list.
- Reason, members: `idMembers` is empty: nobody is on the card.
- Reason, checklist: `badges.checkItems` is 0: no checklist item.
- Reason, position: `pos` puts it 1st of 7 from the top of its list.
- It is below `aaaa0006` on **stage**: for `aaaa0006`, `idList` is the list `Doing`, stage 2 of 4: started; for this one, `idList` is the list `To do`, stage 1 of 4: not started.
- Confidence in the data: low, because `idMembers` is empty; `badges.checkItems` is 0: no checklist item; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

### 14. `aaaa0015`

- Reason, stage: `idList` is the list `To do`, stage 1 of 4: not started.
- Reason, due: `due` is not set.
- Reason, labels: `labels` has `feature`, number 2 of 2 on the priority list.
- Reason, members: `idMembers` is empty: nobody is on the card.
- Reason, checklist: `badges.checkItems` is 0: no checklist item.
- Reason, position: `pos` puts it 6th of 7 from the top of its list.
- It is below `aaaa0004` on **due**: for `aaaa0004`, `due` is `2026-12-02T09:00:00Z`, 24 hours after the clock value; for this one, `due` is not set. The two are equal on stage, so this is the tie-break.
- Confidence in the data: low, because `due` is not set; `idMembers` is empty; `badges.checkItems` is 0: no checklist item; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

### 15. `aaaa0005`

- Reason, stage: `idList` is the list `To do`, stage 1 of 4: not started.
- Reason, due: `due` is not set.
- Reason, labels: `labels` has no label on the priority list.
- Reason, members: `idMembers` is empty: nobody is on the card.
- Reason, checklist: `badges.checkItems` is 0: no checklist item.
- Reason, position: `pos` puts it 2nd of 7 from the top of its list.
- It is below `aaaa0015` on **labels**: for `aaaa0015`, `labels` has `feature`, number 2 of 2 on the priority list; for this one, `labels` has no label on the priority list. The two are equal on stage, due, so this is the tie-break.
- Confidence in the data: low, because `due` is not set; `labels` has no label on the priority list; `idMembers` is empty; `badges.checkItems` is 0: no checklist item; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

## Ranked last: never the recommendation

### Blocked

#### `aaaa0009`, in `To do`, 4th of 7 from the top

- BLOCKED, and the blocker cannot be named: `labels` has the label `blocked`, which the rules file takes to mean blocked. The board does not say by what.
- If it were not blocked, stage: `idList` is the list `To do`, stage 1 of 4: not started.
- If it were not blocked, due: `due` is `2026-11-29T09:00:00Z`, OVERDUE: 2 days BEFORE the clock value.
- If it were not blocked, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- If it were not blocked, members: `idMembers` has the token's member.
- If it were not blocked, checklist: `badges` shows 1 of 2 checklist items ticked.
- If it were not blocked, position: `pos` puts it 4th of 7 from the top of its list.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

#### `aaaa0010`, in `To do`, 5th of 7 from the top

- BLOCKED BY `zzzz9999`: CANNOT CHECK: the description (`desc`) names it, and no card with that short link is in the local copy, so it is treated as still blocking.
- If it were not blocked, stage: `idList` is the list `To do`, stage 1 of 4: not started.
- If it were not blocked, due: `due` is `2026-11-29T09:00:00Z`, OVERDUE: 2 days BEFORE the clock value.
- If it were not blocked, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- If it were not blocked, members: `idMembers` has the token's member.
- If it were not blocked, checklist: `badges` shows 1 of 2 checklist items ticked.
- If it were not blocked, position: `pos` puts it 5th of 7 from the top of its list.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

#### `aaaa0020`, in `To do`, 7th of 7 from the top

- BLOCKED, and the blocker cannot be named: 1 line says "blocked by" in the description (`desc`) and could not be read as a short link, so the card is treated as blocked. The board does not say by what in a form that can be checked.
- If it were not blocked, stage: `idList` is the list `To do`, stage 1 of 4: not started.
- If it were not blocked, due: `due` is `2026-11-29T09:00:00Z`, OVERDUE: 2 days BEFORE the clock value.
- If it were not blocked, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- If it were not blocked, members: `idMembers` has the token's member.
- If it were not blocked, checklist: `badges` shows 1 of 2 checklist items ticked.
- If it were not blocked, position: `pos` puts it 7th of 7 from the top of its list.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

#### `aaaa0007`, in `To do`, 3rd of 7 from the top

- BLOCKED BY `aaaa0008`: the description (`desc`) names it, and its `idList` puts it in `Doing`, 4th of 9 from the top, which is not the last stage.
- If it were not blocked, stage: `idList` is the list `To do`, stage 1 of 4: not started.
- If it were not blocked, due: `due` is `2026-11-30T09:00:00Z`, OVERDUE: 24 hours BEFORE the clock value.
- If it were not blocked, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- If it were not blocked, members: `idMembers` has the token's member.
- If it were not blocked, checklist: `badges` shows 1 of 2 checklist items ticked.
- If it were not blocked, position: `pos` puts it 3rd of 7 from the top of its list.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

### Someone else is on it

#### `aaaa0014`, in `Doing`, 6th of 9 from the top

- Ranked last because `idMembers` has 1 member and not the token's member.
- If it were yours, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- If it were yours, due: `due` is `2026-11-27T09:00:00Z`, OVERDUE: 4 days BEFORE the clock value.
- If it were yours, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- If it were yours, checklist: `badges` shows 3 of 4 checklist items ticked.
- If it were yours, position: `pos` puts it 6th of 9 from the top of its list.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

## Excluded: never recommended

- `aaaa0012`: `idList` is `Done`, the last stage. WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.
- `aaaa0013`: `closed` is true: the card is archived. WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.
- `aaaa0016`: `idList` is a list that is not one of the stages in the rules file. WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.
- `aaaa0017`: `idList` is an archived list. WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello.

## Missing fields

A missing field is never filled in. On the criterion that uses it, the card goes after every card that has a value. Each missing field lowers confidence one step.

- `aaaa0022`: `idMembers` is empty.
- `aaaa0023`: `labels` has no label on the priority list.
- `aaaa0006`: `due` is not set.
- `aaaa0004`: `idMembers` is empty; `badges.checkItems` is 0: no checklist item.
- `aaaa0015`: `due` is not set; `idMembers` is empty; `badges.checkItems` is 0: no checklist item.
- `aaaa0005`: `due` is not set; `labels` has no label on the priority list; `idMembers` is empty; `badges.checkItems` is 0: no checklist item.

## The same local copy under the rules file `rules-demo-labels-first.json`

Its criteria, in order: stage, labels, due, members, checklist, position, then `id`. Its label priority: `feature`, `bug`. Its stages: `To do`, `Doing`, `Review`, `Done`.

| Card | Place under `rules-demo.json` | Place under `rules-demo-labels-first.json` | |
|---|---|---|---|
| `aaaa0011` | 8 | 1 | moved up |
| `aaaa0008` | 9 | 2 | moved up |
| `aaaa0019` | 10 | 3 | moved up |
| `aaaa0006` | 12 | 4 | moved up |
| `aaaa0001` | 1 | 5 | moved down |
| `aaaa0002` | 2 | 6 | moved down |
| `aaaa0003` | 3 | 7 | moved down |
| `aaaa0021` | 4 | 8 | moved down |
| `aaaa0024` | 5 | 9 | moved down |
| `aaaa0022` | 6 | 10 | moved down |
| `aaaa0018` | 11 | 11 | - |
| `aaaa0023` | 7 | 12 | moved down |
| `aaaa0004` | 13 | 13 | - |
| `aaaa0015` | 14 | 14 | - |
| `aaaa0005` | 15 | 15 | - |

11 cards are in another place. The recommendation under `rules-demo-labels-first.json` would be `aaaa0011`.

This table is a comparison, not a second recommendation. A rules file with other stages or another label for blocked excludes and blocks other cards, so a card ranked last above can have a place here.

WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The card's list, its due date, its blockers and who is on it may have changed since. `copied_at` is a field of the local file, not of Trello. It applies to every card of this table too.

## What this does not know

- What a card is about, how large it is, or who is asking. No title or description is read.
- Whether a due date or a label is right, or whether the person who ticked a checklist item was done.
- A blocker the board does not record as a "Blocked by" line or a label.
- Anything that changed in Trello after `copied_at`. It does not refresh the copy. It says the copy is stale.
- Whether the first card of one list matters more than the first card of another. Position is used last.
