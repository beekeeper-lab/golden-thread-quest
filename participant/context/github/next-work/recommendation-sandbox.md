# Which issue to work on next, from the local copy of the GitHub repository `[owner]/gtq-sandbox`

Written by `participant/skills/github-next-work/rank.py rank` from a local records file and a rules file. Do not edit it: run it again.

**This is advice.** Nothing here was assigned, labelled, closed or changed. GitHub was not contacted to write this.

- Clock value: `2026-12-02T19:09:43Z`, given with `--now`. The computer's clock was not read. **If that is not the present time, the check for a stale copy below means nothing.**
- The local copy was taken at `2026-12-02T19:09:42Z` (`copied_at`), 0 minutes before the clock value. A copy is stale when that is more than 24 hours.
- Rules file: `rules-sandbox.json`. Label priority: `bug`, `enhancement`, `documentation`. The label that means blocked: `blocked`.
- The criteria, in the rules file's order: milestone, labels, assignees, age, then `number`. The first one on which two issues differ decides between them.
- In the local copy: 8. Ranked: 4. Ranked last: 0 (0 blocked, 0 assigned to someone else). Excluded: 4.
- Issues are named by number. **No title is written here.** Titles are in the local copy, for a person to read on screen, and the ranking never reads them.
- **Confidence is about the data, not the advice.** High means every field the ranking uses was recorded and the copy is fresh. It does not mean the issue is the right one to do.

## Recommendation

**#4**. Confidence in the data: medium, because `milestone` is not set.

Why this one: `milestone` is not set; `labels` has `bug`, number 1 of 3 on the priority list; `assignees` has the token's account; `created_at` is `2026-11-23T18:59:17Z`, 9 days before the clock value.

Why it beat the second issue, #1: they first differ on **labels**. For #4, `labels` has `bug`, number 1 of 3 on the priority list. For #1, `labels` has `enhancement`, number 2 of 3 on the priority list (and 1 other label, not used). The two are equal on milestone, so this is the tie-break.

## The issue with the most reactions

No open issue in the local copy has a +1 reaction (`reactions`).

## Ranked

Open, an issue and not a pull request, not blocked, and assigned to nobody or to the token's account.

| Place | Issue | Pending date; best label | Confidence in the data | Warning |
|---|---|---|---|---|
| 1 | #4 | no pending date; `bug` | medium | - |
| 2 | #1 | no pending date; `enhancement` | medium | - |
| 3 | #5 | no pending date; `enhancement` | low | - |
| 4 | #6 | no pending date; no label on the list | low | - |

### 1. #4

- Reason, milestone: `milestone` is not set.
- Reason, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- Reason, assignees: `assignees` has the token's account.
- Reason, age: `created_at` is `2026-11-23T18:59:17Z`, 9 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is first because no other ranked issue comes before it on `milestone.due_on`, then `labels`, then `assignees`, then `created_at`, then `number`.
- Confidence in the data: medium, because `milestone` is not set.

### 2. #1

- Reason, milestone: `milestone` is not set.
- Reason, labels: `labels` has `enhancement`, number 2 of 3 on the priority list (and 1 other label, not used).
- Reason, assignees: `assignees` has the token's account.
- Reason, age: `created_at` is `2026-11-21T17:13:09Z`, 11 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is below #4 on **labels**: for #4, `labels` has `bug`, number 1 of 3 on the priority list; for this one, `labels` has `enhancement`, number 2 of 3 on the priority list (and 1 other label, not used). The two are equal on milestone, so this is the tie-break.
- Confidence in the data: medium, because `milestone` is not set.

### 3. #5

- Reason, milestone: `milestone` is not set.
- Reason, labels: `labels` has `enhancement`, number 2 of 3 on the priority list (and 1 other label, not used).
- Reason, assignees: `assignees` is empty: it is assigned to nobody.
- Reason, age: `created_at` is `2026-12-01T16:34:05Z`, 26 hours before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is below #1 on **assignees**: for #1, `assignees` has the token's account; for this one, `assignees` is empty: it is assigned to nobody. The two are equal on milestone, labels, so this is the tie-break.
- Confidence in the data: low, because `milestone` is not set; `assignees` is empty.

### 4. #6

- Reason, milestone: `milestone` is not set.
- Reason, labels: `labels` has no label on the priority list.
- Reason, assignees: `assignees` is empty: it is assigned to nobody.
- Reason, age: `created_at` is `2026-12-02T15:26:09Z`, 3 hours before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is below #5 on **labels**: for #5, `labels` has `enhancement`, number 2 of 3 on the priority list (and 1 other label, not used); for this one, `labels` has no label on the priority list. The two are equal on milestone, so this is the tie-break.
- Confidence in the data: low, because `milestone` is not set; `labels` has no label on the priority list; `assignees` is empty.

## Ranked last: never the recommendation

### Blocked

None.

### Assigned to someone else

None.

## Excluded: never recommended

- #2: `state` is closed (`state_reason` is completed).
- #3: `pull_request` is present: it is a pull request, not an issue.
- #7: `pull_request` is present: it is a pull request, not an issue.
- #8: `pull_request` is present: it is a pull request, not an issue.

## Missing fields

A missing field is never filled in. On the criterion that uses it, the issue goes after every issue that has a value. Each missing field lowers confidence one step.

- #4: `milestone` is not set.
- #1: `milestone` is not set.
- #5: `milestone` is not set; `assignees` is empty.
- #6: `milestone` is not set; `labels` has no label on the priority list; `assignees` is empty.

## The same local copy under the rules file `rules-sandbox-labels-first.json`

Its criteria, in order: labels, milestone, assignees, age, then `number`. Its label priority: `bug`, `enhancement`, `documentation`. Its label that means blocked: `blocked`.

| Issue | Place under `rules-sandbox.json` | Place under `rules-sandbox-labels-first.json` | |
|---|---|---|---|
| #4 | 1 | 1 | - |
| #1 | 2 | 2 | - |
| #5 | 3 | 3 | - |
| #6 | 4 | 4 | - |

Nothing moves. The recommendation under `rules-sandbox-labels-first.json` would be #4.

This table is a comparison, not a second recommendation. A rules file with another label for blocked blocks other issues, so an issue ranked last above can have a place here.

## What this does not know

- What an issue is about, how large it is, or who is asking. No title is read, and the text is read for one line only.
- Whether a milestone's date or a label is right.
- A blocker nobody wrote down as a "Blocked by" line or a label.
- Anything that changed on GitHub after `copied_at`. It does not refresh the copy. It says the copy is stale.
- Whether anyone has started. GitHub records who is assigned, not who is working.
- Whether the clock value it was given is the present time.
