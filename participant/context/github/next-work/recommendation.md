# Which issue to work on next, from the local copy of the GitHub repository `[owner]/roadmap`

Written by `participant/skills/github-next-work/rank.py rank` from a local records file and a rules file. Do not edit it: run it again.

**This is advice.** Nothing here was assigned, labelled, closed or changed. GitHub was not contacted to write this.

- Clock value: `2026-12-01T09:00:00Z`, given with `--now`. The computer's clock was not read. **If that is not the present time, the check for a stale copy below means nothing.**
- The local copy was taken at `2026-11-30T07:00:00Z` (`copied_at`), 26 hours before the clock value. A copy is stale when that is more than 24 hours.
- Rules file: `rules-demo.json`. Label priority: `bug`, `enhancement`, `documentation`. The label that means blocked: `blocked`.
- The criteria, in the rules file's order: milestone, labels, assignees, age, then `number`. The first one on which two issues differ decides between them.
- In the local copy: 30. Ranked: 17. Ranked last: 9 (8 blocked, 1 assigned to someone else). Excluded: 4.
- Issues are named by number. **No title is written here.** Titles are in the local copy, for a person to read on screen, and the ranking never reads them.
- **Confidence is about the data, not the advice.** High means every field the ranking uses was recorded and the copy is fresh. It does not mean the issue is the right one to do.

**WARNING: THE LOCAL COPY IS STALE.** STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub. Every issue below carries this warning. Copy the repository again before acting on any of it.

## Recommendation

**#8**. Confidence in the data: low, because `assignees` is empty; the local copy is stale (`copied_at`).

Why this one: `milestone.due_on` is `2026-11-28T08:00:00Z` (milestone 5), OVERDUE: 3 days BEFORE the clock value; `labels` has `documentation`, number 3 of 3 on the priority list; `assignees` is empty: it is assigned to nobody; `created_at` is `2026-11-08T10:00:00Z`, 22 days before the clock value.

Why it beat the second issue, #2: they first differ on **milestone**. For #8, `milestone.due_on` is `2026-11-28T08:00:00Z` (milestone 5), OVERDUE: 3 days BEFORE the clock value. For #2, `milestone.due_on` is `2026-12-05T08:00:00Z` (milestone 1), 3 days after the clock value.

WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

## The issue with the most reactions

#11 has the most: `reactions` counts 14 +1 of 14 reactions. **These rules do not use reactions.** A count of thumbs-up says an issue is popular. It does not say it can be worked on.

Where it stands: **ranked last, blocked by #5**.

So picking the issue with the most reactions would pick one that cannot be started. It is also assigned to someone else: `assignees` has 1 account and not the token's account.

WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

## Ranked

Open, an issue and not a pull request, not blocked, and assigned to nobody or to the token's account.

| Place | Issue | Pending date; best label | Confidence in the data | Warning |
|---|---|---|---|---|
| 1 | #8 | due `2026-11-28`; `documentation` | low | STALE COPY |
| 2 | #2 | due `2026-12-05`; `bug` | medium | STALE COPY |
| 3 | #9 | due `2026-12-05`; `bug` | medium | STALE COPY |
| 4 | #3 | due `2026-12-05`; `bug` | low | STALE COPY |
| 5 | #4 | due `2026-12-05`; `enhancement` | medium | STALE COPY |
| 6 | #5 | due `2026-12-19`; `bug` | medium | STALE COPY |
| 7 | #21 | due `2026-12-19`; `bug` | low | STALE COPY |
| 8 | #22 | due `2026-12-19`; `bug` | low | STALE COPY |
| 9 | #13 | due `2026-12-19`; `enhancement` | medium | STALE COPY |
| 10 | #23 | due `2026-12-19`; `enhancement` | low | STALE COPY |
| 11 | #24 | due `2026-12-19`; `enhancement` | low | STALE COPY |
| 12 | #29 | due `2026-12-19`; no label on the list | low | STALE COPY |
| 13 | #6 | no pending date; `bug` | low | STALE COPY |
| 14 | #26 | no pending date; `documentation` | low | STALE COPY |
| 15 | #27 | no pending date; `documentation` | low | STALE COPY |
| 16 | #14 | no pending date; no label on the list | low | STALE COPY |
| 17 | #15 | no pending date; no label on the list | low | STALE COPY |

### 1. #8

- Reason, milestone: `milestone.due_on` is `2026-11-28T08:00:00Z` (milestone 5), OVERDUE: 3 days BEFORE the clock value.
- Reason, labels: `labels` has `documentation`, number 3 of 3 on the priority list.
- Reason, assignees: `assignees` is empty: it is assigned to nobody.
- Reason, age: `created_at` is `2026-11-08T10:00:00Z`, 22 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is first because no other ranked issue comes before it on `milestone.due_on`, then `labels`, then `assignees`, then `created_at`, then `number`.
- Confidence in the data: low, because `assignees` is empty; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 2. #2

- Reason, milestone: `milestone.due_on` is `2026-12-05T08:00:00Z` (milestone 1), 3 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- Reason, assignees: `assignees` has the token's account.
- Reason, age: `created_at` is `2026-11-02T10:00:00Z`, 28 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- Shown, and not used: #30 waits for this one. The text (`body`) of each names it as its blocker.
- It is below #8 on **milestone**: for #8, `milestone.due_on` is `2026-11-28T08:00:00Z` (milestone 5), OVERDUE: 3 days BEFORE the clock value; for this one, `milestone.due_on` is `2026-12-05T08:00:00Z` (milestone 1), 3 days after the clock value.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 3. #9

- Reason, milestone: `milestone.due_on` is `2026-12-05T08:00:00Z` (milestone 1), 3 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- Reason, assignees: `assignees` has the token's account.
- Reason, age: `created_at` is `2026-11-09T10:00:00Z`, 21 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is below #2 on **age**: for #2, `created_at` is `2026-11-02T10:00:00Z`, 28 days before the clock value; for this one, `created_at` is `2026-11-09T10:00:00Z`, 21 days before the clock value. The two are equal on milestone, labels, assignees, so this is the tie-break.
- No longer blocked by #1: the text (`body`) names it, and its `state` is closed (`state_reason` is completed).
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 4. #3

- Reason, milestone: `milestone.due_on` is `2026-12-05T08:00:00Z` (milestone 1), 3 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- Reason, assignees: `assignees` is empty: it is assigned to nobody.
- Reason, age: `created_at` is `2026-11-03T10:00:00Z`, 27 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- Shown, and not used: #10 waits for this one. The text (`body`) of each names it as its blocker.
- It is below #9 on **assignees**: for #9, `assignees` has the token's account; for this one, `assignees` is empty: it is assigned to nobody. The two are equal on milestone, labels, so this is the tie-break.
- Confidence in the data: low, because `assignees` is empty; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 5. #4

- Reason, milestone: `milestone.due_on` is `2026-12-05T08:00:00Z` (milestone 1), 3 days after the clock value.
- Reason, labels: `labels` has `enhancement`, number 2 of 3 on the priority list.
- Reason, assignees: `assignees` has the token's account.
- Reason, age: `created_at` is `2026-11-04T10:00:00Z`, 26 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is below #3 on **labels**: for #3, `labels` has `bug`, number 1 of 3 on the priority list; for this one, `labels` has `enhancement`, number 2 of 3 on the priority list. The two are equal on milestone, so this is the tie-break.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 6. #5

- Reason, milestone: `milestone.due_on` is `2026-12-19T08:00:00Z` (milestone 2), 17 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- Reason, assignees: `assignees` has the token's account.
- Reason, age: `created_at` is `2026-11-05T10:00:00Z`, 25 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- Shown, and not used: #11 waits for this one. The text (`body`) of each names it as its blocker.
- It is below #4 on **milestone**: for #4, `milestone.due_on` is `2026-12-05T08:00:00Z` (milestone 1), 3 days after the clock value; for this one, `milestone.due_on` is `2026-12-19T08:00:00Z` (milestone 2), 17 days after the clock value.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 7. #21

- Reason, milestone: `milestone.due_on` is `2026-12-19T08:00:00Z` (milestone 2), 17 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- Reason, assignees: `assignees` is empty: it is assigned to nobody.
- Reason, age: `created_at` is `2026-11-21T10:00:00Z`, 9 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is below #5 on **assignees**: for #5, `assignees` has the token's account; for this one, `assignees` is empty: it is assigned to nobody. The two are equal on milestone, labels, so this is the tie-break.
- Confidence in the data: low, because `assignees` is empty; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 8. #22

- Reason, milestone: `milestone.due_on` is `2026-12-19T08:00:00Z` (milestone 2), 17 days after the clock value.
- Reason, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- Reason, assignees: `assignees` is empty: it is assigned to nobody.
- Reason, age: `created_at` is `2026-11-22T10:00:00Z`, 8 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is below #21 on **age**: for #21, `created_at` is `2026-11-21T10:00:00Z`, 9 days before the clock value; for this one, `created_at` is `2026-11-22T10:00:00Z`, 8 days before the clock value. The two are equal on milestone, labels, assignees, so this is the tie-break.
- Confidence in the data: low, because `assignees` is empty; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 9. #13

- Reason, milestone: `milestone.due_on` is `2026-12-19T08:00:00Z` (milestone 2), 17 days after the clock value.
- Reason, labels: `labels` has `enhancement`, number 2 of 3 on the priority list.
- Reason, assignees: `assignees` has the token's account and 1 other.
- Reason, age: `created_at` is `2026-11-13T10:00:00Z`, 17 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is below #22 on **labels**: for #22, `labels` has `bug`, number 1 of 3 on the priority list; for this one, `labels` has `enhancement`, number 2 of 3 on the priority list. The two are equal on milestone, so this is the tie-break.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 10. #23

- Reason, milestone: `milestone.due_on` is `2026-12-19T08:00:00Z` (milestone 2), 17 days after the clock value.
- Reason, labels: `labels` has `enhancement`, number 2 of 3 on the priority list.
- Reason, assignees: `assignees` is empty: it is assigned to nobody.
- Reason, age: `created_at` is `2026-11-23T10:00:00Z`, 7 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is below #13 on **assignees**: for #13, `assignees` has the token's account and 1 other; for this one, `assignees` is empty: it is assigned to nobody. The two are equal on milestone, labels, so this is the tie-break.
- Confidence in the data: low, because `assignees` is empty; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 11. #24

- Reason, milestone: `milestone.due_on` is `2026-12-19T08:00:00Z` (milestone 2), 17 days after the clock value.
- Reason, labels: `labels` has `enhancement`, number 2 of 3 on the priority list.
- Reason, assignees: `assignees` is empty: it is assigned to nobody.
- Reason, age: `created_at` is `2026-11-23T10:00:00Z`, 7 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is below #23 on **number**: for #23, `number` is 23; for this one, `number` is 24. The two are equal on milestone, labels, assignees, age, so this is the tie-break.
- Confidence in the data: low, because `assignees` is empty; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 12. #29

- Reason, milestone: `milestone.due_on` is `2026-12-19T08:00:00Z` (milestone 2), 17 days after the clock value.
- Reason, labels: `labels` has no label on the priority list (and 1 other label, not used).
- Reason, assignees: `assignees` has the token's account.
- Reason, age: `created_at` is `2026-11-28T10:00:00Z`, 2 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is below #24 on **labels**: for #24, `labels` has `enhancement`, number 2 of 3 on the priority list; for this one, `labels` has no label on the priority list (and 1 other label, not used). The two are equal on milestone, so this is the tie-break.
- Confidence in the data: low, because `labels` has no label on the priority list; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 13. #6

- Reason, milestone: `milestone` is not set.
- Reason, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- Reason, assignees: `assignees` has the token's account.
- Reason, age: `created_at` is `2026-11-06T10:00:00Z`, 24 days before the clock value.
- Shown, and not used: `reactions` counts 3 +1 of 3 reactions.
- It is below #29 on **milestone**: for #29, `milestone.due_on` is `2026-12-19T08:00:00Z` (milestone 2), 17 days after the clock value; for this one, `milestone` is not set.
- Confidence in the data: low, because `milestone` is not set; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 14. #26

- Reason, milestone: `milestone` is milestone 4 and `milestone.state` is closed, so its date is not pending and is not used.
- Reason, labels: `labels` has `documentation`, number 3 of 3 on the priority list.
- Reason, assignees: `assignees` has the token's account.
- Reason, age: `created_at` is `2026-11-26T10:00:00Z`, 4 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is below #6 on **labels**: for #6, `labels` has `bug`, number 1 of 3 on the priority list; for this one, `labels` has `documentation`, number 3 of 3 on the priority list. The two are equal on milestone, so this is the tie-break.
- Confidence in the data: low, because `milestone.state` is closed, so the milestone gives no pending date; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 15. #27

- Reason, milestone: `milestone` is not set.
- Reason, labels: `labels` has `documentation`, number 3 of 3 on the priority list.
- Reason, assignees: `assignees` is empty: it is assigned to nobody.
- Reason, age: `created_at` is `2026-11-27T10:00:00Z`, 3 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is below #26 on **assignees**: for #26, `assignees` has the token's account; for this one, `assignees` is empty: it is assigned to nobody. The two are equal on milestone, labels, so this is the tie-break.
- Confidence in the data: low, because `milestone` is not set; `assignees` is empty; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 16. #14

- Reason, milestone: `milestone` is not set.
- Reason, labels: `labels` has no label on the priority list.
- Reason, assignees: `assignees` is empty: it is assigned to nobody.
- Reason, age: `created_at` is `2026-11-14T10:00:00Z`, 16 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is below #27 on **labels**: for #27, `labels` has `documentation`, number 3 of 3 on the priority list; for this one, `labels` has no label on the priority list. The two are equal on milestone, so this is the tie-break.
- Confidence in the data: low, because `milestone` is not set; `labels` has no label on the priority list; `assignees` is empty; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### 17. #15

- Reason, milestone: `milestone` is milestone 3 and `milestone.due_on` is not set: the milestone has no due date.
- Reason, labels: `labels` has no label on the priority list (and 1 other label, not used).
- Reason, assignees: `assignees` is empty: it is assigned to nobody.
- Reason, age: `created_at` is `2026-11-15T10:00:00Z`, 15 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- It is below #14 on **age**: for #14, `created_at` is `2026-11-14T10:00:00Z`, 16 days before the clock value; for this one, `created_at` is `2026-11-15T10:00:00Z`, 15 days before the clock value. The two are equal on milestone, labels, assignees, so this is the tie-break.
- Confidence in the data: low, because `milestone.due_on` is not set: the milestone has no due date; `labels` has no label on the priority list; `assignees` is empty; the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

## Ranked last: never the recommendation

### Blocked

#### #10

- BLOCKED BY #3: the text (`body`) names it, and its `state` is open.
- If it were not blocked, milestone: `milestone.due_on` is `2026-12-05T08:00:00Z` (milestone 1), 3 days after the clock value.
- If it were not blocked, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- If it were not blocked, assignees: `assignees` has the token's account.
- If it were not blocked, age: `created_at` is `2026-11-10T10:00:00Z`, 20 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

#### #16

- BLOCKED, and the blocker cannot be named: `labels` has the label `blocked`, which the rules file takes to mean blocked. The repository does not say by what.
- If it were not blocked, milestone: `milestone.due_on` is `2026-12-05T08:00:00Z` (milestone 1), 3 days after the clock value.
- If it were not blocked, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- If it were not blocked, assignees: `assignees` has the token's account.
- If it were not blocked, age: `created_at` is `2026-11-16T10:00:00Z`, 14 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

#### #30

- No longer blocked by #1: the text (`body`) names it, and its `state` is closed (`state_reason` is completed).
- BLOCKED BY #2: the text (`body`) names it, and its `state` is open.
- If it were not blocked, milestone: `milestone.due_on` is `2026-12-05T08:00:00Z` (milestone 1), 3 days after the clock value.
- If it were not blocked, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- If it were not blocked, assignees: `assignees` has the token's account.
- If it were not blocked, age: `created_at` is `2026-11-28T10:00:00Z`, 2 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

#### #17

- BLOCKED BY #99: CANNOT CHECK: the text (`body`) names it, and nothing with that number is in the local copy, so it is treated as still blocking.
- If it were not blocked, milestone: `milestone.due_on` is `2026-12-19T08:00:00Z` (milestone 2), 17 days after the clock value.
- If it were not blocked, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- If it were not blocked, assignees: `assignees` has the token's account.
- If it were not blocked, age: `created_at` is `2026-11-17T10:00:00Z`, 13 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

#### #18

- BLOCKED, and the blocker cannot be named: 1 line says "blocked by" in the text (`body`) and could not be read as a number of this repository, so the issue is treated as blocked. The repository does not say by what in a form that can be checked.
- If it were not blocked, milestone: `milestone.due_on` is `2026-12-19T08:00:00Z` (milestone 2), 17 days after the clock value.
- If it were not blocked, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- If it were not blocked, assignees: `assignees` has the token's account.
- If it were not blocked, age: `created_at` is `2026-11-18T10:00:00Z`, 12 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

#### #19

- BLOCKED BY #19: the text (`body`) has a "Blocked by" line that names the issue itself, so it is treated as blocked.
- If it were not blocked, milestone: `milestone.due_on` is `2026-12-19T08:00:00Z` (milestone 2), 17 days after the clock value.
- If it were not blocked, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- If it were not blocked, assignees: `assignees` has the token's account.
- If it were not blocked, age: `created_at` is `2026-11-19T10:00:00Z`, 11 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

#### #20

- BLOCKED BY #7: the text (`body`) names it, and its `state` is open: it is a pull request that is not merged or closed.
- If it were not blocked, milestone: `milestone.due_on` is `2026-12-19T08:00:00Z` (milestone 2), 17 days after the clock value.
- If it were not blocked, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- If it were not blocked, assignees: `assignees` has the token's account.
- If it were not blocked, age: `created_at` is `2026-11-20T10:00:00Z`, 10 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

#### #11

- BLOCKED BY #5: the text (`body`) names it, and its `state` is open.
- ALSO ASSIGNED TO SOMEONE ELSE: `assignees` has 1 account and not the token's account. Unblocking it would not make it yours: it would still be ranked last.
- If it were not blocked, milestone: `milestone.due_on` is `2026-12-19T08:00:00Z` (milestone 2), 17 days after the clock value.
- If it were not blocked, labels: `labels` has `enhancement`, number 2 of 3 on the priority list.
- If it were not blocked, assignees: `assignees` has 1 account and not the token's account.
- If it were not blocked, age: `created_at` is `2026-11-11T10:00:00Z`, 19 days before the clock value.
- Shown, and not used: `reactions` counts 14 +1 of 14 reactions.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

### Assigned to someone else

#### #12

- Ranked last because `assignees` has 2 accounts and not the token's account.
- If it were yours, milestone: `milestone.due_on` is `2026-12-05T08:00:00Z` (milestone 1), 3 days after the clock value.
- If it were yours, labels: `labels` has `bug`, number 1 of 3 on the priority list.
- If it were yours, age: `created_at` is `2026-11-12T10:00:00Z`, 18 days before the clock value.
- Shown, and not used: `reactions` counts 0 +1 of 0 reactions.
- Confidence in the data: medium, because the local copy is stale (`copied_at`).
- WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

## Excluded: never recommended

- #1: `state` is closed (`state_reason` is completed). WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.
- #7: `pull_request` is present: it is a pull request, not an issue. WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.
- #25: `state` is closed (`state_reason` is not_planned). WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.
- #28: `pull_request` is present: it is a pull request, not an issue. WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub.

## Missing fields

A missing field is never filled in. On the criterion that uses it, the issue goes after every issue that has a value. Each missing field lowers confidence one step.

- #8: `assignees` is empty.
- #3: `assignees` is empty.
- #21: `assignees` is empty.
- #22: `assignees` is empty.
- #23: `assignees` is empty.
- #24: `assignees` is empty.
- #29: `labels` has no label on the priority list.
- #6: `milestone` is not set.
- #26: `milestone.state` is closed, so the milestone gives no pending date.
- #27: `milestone` is not set; `assignees` is empty.
- #14: `milestone` is not set; `labels` has no label on the priority list; `assignees` is empty.
- #15: `milestone.due_on` is not set: the milestone has no due date; `labels` has no label on the priority list; `assignees` is empty.

## The same local copy under the rules file `rules-demo-labels-first.json`

Its criteria, in order: labels, milestone, assignees, age, then `number`. Its label priority: `bug`, `enhancement`, `documentation`. Its label that means blocked: `blocked`.

| Issue | Place under `rules-demo.json` | Place under `rules-demo-labels-first.json` | |
|---|---|---|---|
| #2 | 2 | 1 | moved up |
| #9 | 3 | 2 | moved up |
| #3 | 4 | 3 | moved up |
| #5 | 6 | 4 | moved up |
| #21 | 7 | 5 | moved up |
| #22 | 8 | 6 | moved up |
| #6 | 13 | 7 | moved up |
| #4 | 5 | 8 | moved down |
| #13 | 9 | 9 | - |
| #23 | 10 | 10 | - |
| #24 | 11 | 11 | - |
| #8 | 1 | 12 | moved down |
| #26 | 14 | 13 | moved up |
| #27 | 15 | 14 | moved up |
| #29 | 12 | 15 | moved down |
| #14 | 16 | 16 | - |
| #15 | 17 | 17 | - |

12 issues are in another place. The recommendation under `rules-demo-labels-first.json` would be #2.

This table is a comparison, not a second recommendation. A rules file with another label for blocked blocks other issues, so an issue ranked last above can have a place here.

WARNING: STALE COPY: `copied_at` is `2026-11-30T07:00:00Z`, 26 hours before the clock value. The limit is 24 hours. The issue's state, its milestone, its labels, its blockers and who it is assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub. It applies to every issue of this table too.

## What this does not know

- What an issue is about, how large it is, or who is asking. No title is read, and the text is read for one line only.
- Whether a milestone's date or a label is right.
- A blocker nobody wrote down as a "Blocked by" line or a label.
- Anything that changed on GitHub after `copied_at`. It does not refresh the copy. It says the copy is stale.
- Whether anyone has started. GitHub records who is assigned, not who is working.
- Whether the clock value it was given is the present time.
