# Which card to work on next, from the local copy of Trello board 80b000000000000000000001

Written by `participant/skills/trello-next-work/rank.py rank` from a local records file and a rules file. Do not edit it: run it again.

**This is advice.** Nothing here was moved, assigned or changed. Trello was not contacted to write this.

- Clock value: `2026-12-01T09:00:00Z`, given with `--now`. The computer's clock was not read.
- The local copy was taken at `2026-12-01T08:00:00Z` (`copied_at`), 60 minutes before the clock value. A copy is stale when that is more than 24 hours.
- Rules file: `rules-demo.json`. Stages, in order: `To do`, `Doing`, `Review`, `Done`. The first is "not started", the last is finished, and those between are "started".
- Label priority, from the rules file: `bug`, `feature`. The label that means blocked: `blocked`.
- The criteria, in the rules file's order: stage, due, labels, members, checklist, position, then `id`. The first one on which two cards differ decides between them.
- Cards in the local copy: 24. Ranked: 15. Ranked last: 5 (4 blocked, 1 someone else's). Excluded: 4.
- Cards are named by short link, the eight characters in a card's address. **No title is written here.** Titles are in the local copy, for a person to read on screen, and the ranking never reads them.
- **Confidence is about the data, not the advice.** High means every field the ranking uses was recorded and the copy is fresh. It does not mean the card is the right one to do.

## Recommendation

**`aaaa0001`**, in `Doing`, 1st of 9 from the top. Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

Why this one: `idList` is the list `Doing`, stage 2 of 4: started; `due` is `2026-11-28T17:00:00Z`, OVERDUE: 2 days BEFORE the clock value; `labels` has `bug`, number 1 of 2 on the priority list; `idMembers` has the token's member; `badges` shows 2 of 4 checklist items ticked; `pos` puts it 1st of 9 from the top of its list.

Why it beat the second card, `aaaa0002`: they first differ on **due**. For `aaaa0001`, `due` is `2026-11-28T17:00:00Z`, OVERDUE: 2 days BEFORE the clock value. For `aaaa0002`, `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value. The two are equal on stage, so this is the tie-break.

Cards that would rank above it if they were not ranked last. Unblocking one, or asking about one, may matter more than starting this:

- `aaaa0014`, in `Doing`, 6th of 9 from the top: `due` is `2026-11-27T09:00:00Z`, OVERDUE: 4 days BEFORE the clock value; someone else is on it.

## Ranked

Open, in a stage before the last, not blocked, and with no member or with the token's member on it.

| Place | Card | Where | Confidence in the data | Warning |
|---|---|---|---|---|
| 1 | `aaaa0001` | in `Doing`, 1st of 9 from the top | high | - |
| 2 | `aaaa0002` | in `Doing`, 2nd of 9 from the top | high | - |
| 3 | `aaaa0003` | in `Review`, 2nd of 4 from the top | high | - |
| 4 | `aaaa0021` | in `Doing`, 7th of 9 from the top | high | - |
| 5 | `aaaa0024` | in `Doing`, 9th of 9 from the top | high | - |
| 6 | `aaaa0022` | in `Doing`, 8th of 9 from the top | medium | - |
| 7 | `aaaa0023` | in `Review`, 4th of 4 from the top | medium | - |
| 8 | `aaaa0011` | in `Doing`, 5th of 9 from the top | high | - |
| 9 | `aaaa0008` | in `Doing`, 4th of 9 from the top | high | - |
| 10 | `aaaa0019` | in `Review`, 3rd of 4 from the top | high | - |
| 11 | `aaaa0018` | in `Review`, 1st of 4 from the top | high | - |
| 12 | `aaaa0006` | in `Doing`, 3rd of 9 from the top | medium | - |
| 13 | `aaaa0004` | in `To do`, 1st of 7 from the top | low | - |
| 14 | `aaaa0015` | in `To do`, 6th of 7 from the top | low | - |
| 15 | `aaaa0005` | in `To do`, 2nd of 7 from the top | low | - |

### 1. `aaaa0001`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is `2026-11-28T17:00:00Z`, OVERDUE: 2 days BEFORE the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 2 of 4 checklist items ticked.
- Reason, position: `pos` puts it 1st of 9 from the top of its list.
- It is first because no other ranked card comes before it on `idList`, then `due`, then `labels`, then `idMembers`, then `badges`, then `pos`, then `id`.
- Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

### 2. `aaaa0002`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 3 of 4 checklist items ticked.
- Reason, position: `pos` puts it 2nd of 9 from the top of its list.
- It is below `aaaa0001` on **due**: for `aaaa0001`, `due` is `2026-11-28T17:00:00Z`, OVERDUE: 2 days BEFORE the clock value; for this one, `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value. The two are equal on stage, so this is the tie-break.
- Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

### 3. `aaaa0003`

- Reason, stage: `idList` is the list `Review`, stage 3 of 4: started.
- Reason, due: `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 3 of 4 checklist items ticked.
- Reason, position: `pos` puts it 2nd of 4 from the top of its list.
- It is below `aaaa0002` on **id**: for `aaaa0002`, `id` is `69001c200000000000000002`; for this one, `id` is `69002a300000000000000003`. The two are equal on stage, due, labels, members, checklist, position, so this is the tie-break.
- Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

### 4. `aaaa0021`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 3 of 4 checklist items ticked.
- Reason, position: `pos` puts it 7th of 9 from the top of its list.
- It is below `aaaa0003` on **position**: for `aaaa0003`, `pos` puts it 2nd of 4 from the top of its list; for this one, `pos` puts it 7th of 9 from the top of its list. The two are equal on stage, due, labels, members, checklist, so this is the tie-break.
- Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

### 5. `aaaa0024`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 1 of 4 checklist items ticked.
- Reason, position: `pos` puts it 9th of 9 from the top of its list.
- It is below `aaaa0021` on **checklist**: for `aaaa0021`, `badges` shows 3 of 4 checklist items ticked; for this one, `badges` shows 1 of 4 checklist items ticked. The two are equal on stage, due, labels, members, so this is the tie-break.
- Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

### 6. `aaaa0022`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- Reason, members: `idMembers` is empty: nobody is on the card.
- Reason, checklist: `badges` shows 3 of 4 checklist items ticked.
- Reason, position: `pos` puts it 8th of 9 from the top of its list.
- It is below `aaaa0024` on **members**: for `aaaa0024`, `idMembers` has the token's member; for this one, `idMembers` is empty: nobody is on the card. The two are equal on stage, due, labels, so this is the tie-break.
- Confidence in the data: medium, because `idMembers` is empty.

### 7. `aaaa0023`

- Reason, stage: `idList` is the list `Review`, stage 3 of 4: started.
- Reason, due: `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value.
- Reason, labels: `labels` has no label on the priority list (and 1 other label, not used).
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 3 of 4 checklist items ticked.
- Reason, position: `pos` puts it 4th of 4 from the top of its list.
- It is below `aaaa0022` on **labels**: for `aaaa0022`, `labels` has `bug`, number 1 of 2 on the priority list; for this one, `labels` has no label on the priority list (and 1 other label, not used). The two are equal on stage, due, so this is the tie-break.
- Confidence in the data: medium, because `labels` has no label on the priority list.

### 8. `aaaa0011`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is `2026-12-04T09:00:00Z`, 3 days after the clock value.
- Reason, labels: `labels` has `feature`, number 2 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 1 of 2 checklist items ticked.
- Reason, position: `pos` puts it 5th of 9 from the top of its list.
- It is below `aaaa0023` on **due**: for `aaaa0023`, `due` is `2026-12-03T12:00:00Z`, 2 days after the clock value; for this one, `due` is `2026-12-04T09:00:00Z`, 3 days after the clock value. The two are equal on stage, so this is the tie-break.
- No longer blocked by `aaaa0012`: the description (`desc`) names it, and its `idList` is `Done`, the last stage.
- Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

### 9. `aaaa0008`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is `2026-12-05T09:00:00Z`, 4 days after the clock value.
- Reason, labels: `labels` has `feature`, number 2 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 1 of 4 checklist items ticked.
- Reason, position: `pos` puts it 4th of 9 from the top of its list.
- It is below `aaaa0011` on **due**: for `aaaa0011`, `due` is `2026-12-04T09:00:00Z`, 3 days after the clock value; for this one, `due` is `2026-12-05T09:00:00Z`, 4 days after the clock value. The two are equal on stage, so this is the tie-break.
- Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

### 10. `aaaa0019`

- Reason, stage: `idList` is the list `Review`, stage 3 of 4: started.
- Reason, due: `due` is `2026-12-06T09:00:00Z`, 5 days after the clock value.
- Reason, labels: `labels` has `feature`, number 2 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 1 of 4 checklist items ticked.
- Reason, position: `pos` puts it 3rd of 4 from the top of its list.
- It is below `aaaa0008` on **due**: for `aaaa0008`, `due` is `2026-12-05T09:00:00Z`, 4 days after the clock value; for this one, `due` is `2026-12-06T09:00:00Z`, 5 days after the clock value. The two are equal on stage, so this is the tie-break.
- No longer blocked by `aaaa0013`: the description (`desc`) names it, and its `closed` is true: it is archived.
- Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

### 11. `aaaa0018`

- Reason, stage: `idList` is the list `Review`, stage 3 of 4: started.
- Reason, due: `due` is `2026-11-26T09:00:00Z` and `dueComplete` is true, so the date is not pending and is not used.
- Reason, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 3 of 4 checklist items ticked.
- Reason, position: `pos` puts it 1st of 4 from the top of its list.
- It is below `aaaa0019` on **due**: for `aaaa0019`, `due` is `2026-12-06T09:00:00Z`, 5 days after the clock value; for this one, `due` is `2026-11-26T09:00:00Z` and `dueComplete` is true, so the date is not pending and is not used. The two are equal on stage, so this is the tie-break.
- Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

### 12. `aaaa0006`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is not set.
- Reason, labels: `labels` has `feature`, number 2 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member and 1 other.
- Reason, checklist: `badges` shows 1 of 2 checklist items ticked.
- Reason, position: `pos` puts it 3rd of 9 from the top of its list.
- It is below `aaaa0018` on **labels**: for `aaaa0018`, `labels` has `bug`, number 1 of 2 on the priority list; for this one, `labels` has `feature`, number 2 of 2 on the priority list. The two are equal on stage, due, so this is the tie-break.
- Confidence in the data: medium, because `due` is not set.

### 13. `aaaa0004`

- Reason, stage: `idList` is the list `To do`, stage 1 of 4: not started.
- Reason, due: `due` is `2026-12-02T09:00:00Z`, 24 hours after the clock value.
- Reason, labels: `labels` has `feature`, number 2 of 2 on the priority list.
- Reason, members: `idMembers` is empty: nobody is on the card.
- Reason, checklist: `badges.checkItems` is 0: no checklist item.
- Reason, position: `pos` puts it 1st of 7 from the top of its list.
- It is below `aaaa0006` on **stage**: for `aaaa0006`, `idList` is the list `Doing`, stage 2 of 4: started; for this one, `idList` is the list `To do`, stage 1 of 4: not started.
- Confidence in the data: low, because `idMembers` is empty; `badges.checkItems` is 0: no checklist item.

### 14. `aaaa0015`

- Reason, stage: `idList` is the list `To do`, stage 1 of 4: not started.
- Reason, due: `due` is not set.
- Reason, labels: `labels` has `feature`, number 2 of 2 on the priority list.
- Reason, members: `idMembers` is empty: nobody is on the card.
- Reason, checklist: `badges.checkItems` is 0: no checklist item.
- Reason, position: `pos` puts it 6th of 7 from the top of its list.
- It is below `aaaa0004` on **due**: for `aaaa0004`, `due` is `2026-12-02T09:00:00Z`, 24 hours after the clock value; for this one, `due` is not set. The two are equal on stage, so this is the tie-break.
- Confidence in the data: low, because `due` is not set; `idMembers` is empty; `badges.checkItems` is 0: no checklist item.

### 15. `aaaa0005`

- Reason, stage: `idList` is the list `To do`, stage 1 of 4: not started.
- Reason, due: `due` is not set.
- Reason, labels: `labels` has no label on the priority list.
- Reason, members: `idMembers` is empty: nobody is on the card.
- Reason, checklist: `badges.checkItems` is 0: no checklist item.
- Reason, position: `pos` puts it 2nd of 7 from the top of its list.
- It is below `aaaa0015` on **labels**: for `aaaa0015`, `labels` has `feature`, number 2 of 2 on the priority list; for this one, `labels` has no label on the priority list. The two are equal on stage, due, so this is the tie-break.
- Confidence in the data: low, because `due` is not set; `labels` has no label on the priority list; `idMembers` is empty; `badges.checkItems` is 0: no checklist item.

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
- Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

#### `aaaa0010`, in `To do`, 5th of 7 from the top

- BLOCKED BY `zzzz9999`: CANNOT CHECK: the description (`desc`) names it, and no card with that short link is in the local copy, so it is treated as still blocking.
- If it were not blocked, stage: `idList` is the list `To do`, stage 1 of 4: not started.
- If it were not blocked, due: `due` is `2026-11-29T09:00:00Z`, OVERDUE: 2 days BEFORE the clock value.
- If it were not blocked, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- If it were not blocked, members: `idMembers` has the token's member.
- If it were not blocked, checklist: `badges` shows 1 of 2 checklist items ticked.
- If it were not blocked, position: `pos` puts it 5th of 7 from the top of its list.
- Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

#### `aaaa0020`, in `To do`, 7th of 7 from the top

- BLOCKED, and the blocker cannot be named: 1 line says "blocked by" in the description (`desc`) and could not be read as a short link, so the card is treated as blocked. The board does not say by what in a form that can be checked.
- If it were not blocked, stage: `idList` is the list `To do`, stage 1 of 4: not started.
- If it were not blocked, due: `due` is `2026-11-29T09:00:00Z`, OVERDUE: 2 days BEFORE the clock value.
- If it were not blocked, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- If it were not blocked, members: `idMembers` has the token's member.
- If it were not blocked, checklist: `badges` shows 1 of 2 checklist items ticked.
- If it were not blocked, position: `pos` puts it 7th of 7 from the top of its list.
- Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

#### `aaaa0007`, in `To do`, 3rd of 7 from the top

- BLOCKED BY `aaaa0008`: the description (`desc`) names it, and its `idList` puts it in `Doing`, 4th of 9 from the top, which is not the last stage.
- If it were not blocked, stage: `idList` is the list `To do`, stage 1 of 4: not started.
- If it were not blocked, due: `due` is `2026-11-30T09:00:00Z`, OVERDUE: 24 hours BEFORE the clock value.
- If it were not blocked, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- If it were not blocked, members: `idMembers` has the token's member.
- If it were not blocked, checklist: `badges` shows 1 of 2 checklist items ticked.
- If it were not blocked, position: `pos` puts it 3rd of 7 from the top of its list.
- Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

### Someone else is on it

#### `aaaa0014`, in `Doing`, 6th of 9 from the top

- Ranked last because `idMembers` has 1 member and not the token's member.
- If it were yours, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- If it were yours, due: `due` is `2026-11-27T09:00:00Z`, OVERDUE: 4 days BEFORE the clock value.
- If it were yours, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- If it were yours, checklist: `badges` shows 3 of 4 checklist items ticked.
- If it were yours, position: `pos` puts it 6th of 9 from the top of its list.
- Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

## Excluded: never recommended

- `aaaa0012`: `idList` is `Done`, the last stage.
- `aaaa0013`: `closed` is true: the card is archived.
- `aaaa0016`: `idList` is a list that is not one of the stages in the rules file.
- `aaaa0017`: `idList` is an archived list.

## Missing fields

A missing field is never filled in. On the criterion that uses it, the card goes after every card that has a value. Each missing field lowers confidence one step.

- `aaaa0022`: `idMembers` is empty.
- `aaaa0023`: `labels` has no label on the priority list.
- `aaaa0006`: `due` is not set.
- `aaaa0004`: `idMembers` is empty; `badges.checkItems` is 0: no checklist item.
- `aaaa0015`: `due` is not set; `idMembers` is empty; `badges.checkItems` is 0: no checklist item.
- `aaaa0005`: `due` is not set; `labels` has no label on the priority list; `idMembers` is empty; `badges.checkItems` is 0: no checklist item.

## What this does not know

- What a card is about, how large it is, or who is asking. No title or description is read.
- Whether a due date or a label is right, or whether the person who ticked a checklist item was done.
- A blocker the board does not record as a "Blocked by" line or a label.
- Anything that changed in Trello after `copied_at`. It does not refresh the copy. It says the copy is stale.
- Whether the first card of one list matters more than the first card of another. Position is used last.
