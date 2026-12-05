# Which card to work on next, from the local copy of Trello board 6afdf376f8b9111df7e27f99

Written by `participant/skills/trello-next-work/rank.py rank` from a local records file and a rules file. Do not edit it: run it again.

**This is advice.** Nothing here was moved, assigned or changed. Trello was not contacted to write this.

- Clock value: `2026-11-30T01:03:26Z`, given with `--now`. The computer's clock was not read.
- The local copy was taken at `2026-11-30T01:03:26Z` (`copied_at`), 0 minutes before the clock value. A copy is stale when that is more than 24 hours.
- Rules file: `rules-sandbox.json`. Stages, in order: `Backlog`, `Doing`, `Review`, `Done`. The first is "not started", the last is finished, and those between are "started".
- Label priority, from the rules file: `bug`, `feature`. The label that means blocked: `blocked`.
- The criteria, in the rules file's order: stage, due, labels, members, checklist, position, then `id`. The first one on which two cards differ decides between them.
- Cards in the local copy: 9. Ranked: 5. Ranked last: 0 (0 blocked, 0 someone else's). Excluded: 4.
- Cards are named by short link, the eight characters in a card's address. **No title is written here.** Titles are in the local copy, for a person to read on screen, and the ranking never reads them.
- **Confidence is about the data, not the advice.** High means every field the ranking uses was recorded and the copy is fresh. It does not mean the card is the right one to do.

## Recommendation

**`p6m0OaAc`**, in `Review`, 1st of 1 from the top. Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

Why this one: `idList` is the list `Review`, stage 3 of 4: started; `due` is `2026-12-04T17:00:00Z`, 4 days after the clock value; `labels` has `feature`, number 2 of 2 on the priority list; `idMembers` has the token's member; `badges` shows 2 of 4 checklist items ticked; `pos` puts it 1st of 1 from the top of its list.

Why it beat the second card, `L9i2AdZk`: they first differ on **due**. For `p6m0OaAc`, `due` is `2026-12-04T17:00:00Z`, 4 days after the clock value. For `L9i2AdZk`, `due` is not set. The two are equal on stage, so this is the tie-break.

## Ranked

Open, in a stage before the last, not blocked, and with no member or with the token's member on it.

| Place | Card | Where | Confidence in the data | Warning |
|---|---|---|---|---|
| 1 | `p6m0OaAc` | in `Review`, 1st of 1 from the top | high | - |
| 2 | `L9i2AdZk` | in `Doing`, 1st of 1 from the top | low | - |
| 3 | `9hsNtGfm` | in `Backlog`, 3rd of 3 from the top | low | - |
| 4 | `cr8GCZw8` | in `Backlog`, 2nd of 3 from the top | low | - |
| 5 | `wIsPKbjw` | in `Backlog`, 1st of 3 from the top | low | - |

### 1. `p6m0OaAc`

- Reason, stage: `idList` is the list `Review`, stage 3 of 4: started.
- Reason, due: `due` is `2026-12-04T17:00:00Z`, 4 days after the clock value.
- Reason, labels: `labels` has `feature`, number 2 of 2 on the priority list.
- Reason, members: `idMembers` has the token's member.
- Reason, checklist: `badges` shows 2 of 4 checklist items ticked.
- Reason, position: `pos` puts it 1st of 1 from the top of its list.
- It is first because no other ranked card comes before it on `idList`, then `due`, then `labels`, then `idMembers`, then `badges`, then `pos`, then `id`.
- Confidence in the data: high: every field the ranking uses was recorded and the copy is fresh.

### 2. `L9i2AdZk`

- Reason, stage: `idList` is the list `Doing`, stage 2 of 4: started.
- Reason, due: `due` is not set.
- Reason, labels: `labels` has no label on the priority list (and 2 other labels, not used).
- Reason, members: `idMembers` is empty: nobody is on the card.
- Reason, checklist: `badges` shows 0 of 2 checklist items ticked.
- Reason, position: `pos` puts it 1st of 1 from the top of its list.
- It is below `p6m0OaAc` on **due**: for `p6m0OaAc`, `due` is `2026-12-04T17:00:00Z`, 4 days after the clock value; for this one, `due` is not set. The two are equal on stage, so this is the tie-break.
- Confidence in the data: low, because `due` is not set; `labels` has no label on the priority list; `idMembers` is empty.

### 3. `9hsNtGfm`

- Reason, stage: `idList` is the list `Backlog`, stage 1 of 4: not started.
- Reason, due: `due` is `2026-12-18T17:00:00Z`, 18 days after the clock value.
- Reason, labels: `labels` has no label on the priority list.
- Reason, members: `idMembers` is empty: nobody is on the card.
- Reason, checklist: `badges.checkItems` is 0: no checklist item.
- Reason, position: `pos` puts it 3rd of 3 from the top of its list.
- It is below `L9i2AdZk` on **stage**: for `L9i2AdZk`, `idList` is the list `Doing`, stage 2 of 4: started; for this one, `idList` is the list `Backlog`, stage 1 of 4: not started.
- Confidence in the data: low, because `labels` has no label on the priority list; `idMembers` is empty; `badges.checkItems` is 0: no checklist item.

### 4. `cr8GCZw8`

- Reason, stage: `idList` is the list `Backlog`, stage 1 of 4: not started.
- Reason, due: `due` is not set.
- Reason, labels: `labels` has `bug`, number 1 of 2 on the priority list.
- Reason, members: `idMembers` is empty: nobody is on the card.
- Reason, checklist: `badges.checkItems` is 0: no checklist item.
- Reason, position: `pos` puts it 2nd of 3 from the top of its list.
- It is below `9hsNtGfm` on **due**: for `9hsNtGfm`, `due` is `2026-12-18T17:00:00Z`, 18 days after the clock value; for this one, `due` is not set. The two are equal on stage, so this is the tie-break.
- Confidence in the data: low, because `due` is not set; `idMembers` is empty; `badges.checkItems` is 0: no checklist item.

### 5. `wIsPKbjw`

- Reason, stage: `idList` is the list `Backlog`, stage 1 of 4: not started.
- Reason, due: `due` is not set.
- Reason, labels: `labels` has `feature`, number 2 of 2 on the priority list.
- Reason, members: `idMembers` is empty: nobody is on the card.
- Reason, checklist: `badges.checkItems` is 0: no checklist item.
- Reason, position: `pos` puts it 1st of 3 from the top of its list.
- It is below `cr8GCZw8` on **labels**: for `cr8GCZw8`, `labels` has `bug`, number 1 of 2 on the priority list; for this one, `labels` has `feature`, number 2 of 2 on the priority list. The two are equal on stage, due, so this is the tie-break.
- Confidence in the data: low, because `due` is not set; `idMembers` is empty; `badges.checkItems` is 0: no checklist item.

## Ranked last: never the recommendation

### Blocked

None.

### Someone else is on it

None.

## Excluded: never recommended

- `TjQwTg9X`: `closed` is true: the card is archived.
- `NK9VSbsM`: `closed` is true: the card is archived.
- `AhemHZ4a`: `idList` is `Done`, the last stage.
- `UWbR4ceR`: `idList` is `Done`, the last stage.

## Missing fields

A missing field is never filled in. On the criterion that uses it, the card goes after every card that has a value. Each missing field lowers confidence one step.

- `L9i2AdZk`: `due` is not set; `labels` has no label on the priority list; `idMembers` is empty.
- `9hsNtGfm`: `labels` has no label on the priority list; `idMembers` is empty; `badges.checkItems` is 0: no checklist item.
- `cr8GCZw8`: `due` is not set; `idMembers` is empty; `badges.checkItems` is 0: no checklist item.
- `wIsPKbjw`: `due` is not set; `idMembers` is empty; `badges.checkItems` is 0: no checklist item.

## The same local copy under the rules file `rules-sandbox-labels-first.json`

Its criteria, in order: stage, labels, due, members, checklist, position, then `id`. Its label priority: `bug`, `feature`. Its stages: `Backlog`, `Doing`, `Review`, `Done`.

| Card | Place under `rules-sandbox.json` | Place under `rules-sandbox-labels-first.json` | |
|---|---|---|---|
| `p6m0OaAc` | 1 | 1 | - |
| `L9i2AdZk` | 2 | 2 | - |
| `cr8GCZw8` | 4 | 3 | moved up |
| `wIsPKbjw` | 5 | 4 | moved up |
| `9hsNtGfm` | 3 | 5 | moved down |

3 cards are in another place. The recommendation under `rules-sandbox-labels-first.json` would be `p6m0OaAc`.

This table is a comparison, not a second recommendation. A rules file with other stages or another label for blocked excludes and blocks other cards, so a card ranked last above can have a place here.

## What this does not know

- What a card is about, how large it is, or who is asking. No title or description is read.
- Whether a due date or a label is right, or whether the person who ticked a checklist item was done.
- A blocker the board does not record as a "Blocked by" line or a label.
- Anything that changed in Trello after `copied_at`. It does not refresh the copy. It says the copy is stale.
- Whether the first card of one list matters more than the first card of another. Position is used last.
