# Rules for recommending the next GitHub issue

Written by `participant/skills/github-next-work/rank.py rules`. Do not edit it: run it again. These are the rules
the ranking follows, stated from the same file that does the ranking.

**The recommendation is advice.** It assigns nothing, labels nothing, closes nothing and changes nothing on GitHub.
It is worked out from a local copy of the repository's issues, made earlier by `sync.py copy`, which only reads.

## What goes in

- **One local records file.** For each issue and pull request: `number`, `state`, `state_reason`, whether it is a
  pull request (`pull_request`) and whether that pull request was merged (`pull_request.merged_at`), `created_at`,
  `updated_at`, the names of its `labels`, two facts from `assignees` (is the token's account one of them, how many
  others are), its `milestone` (number, `state`, `due_on`), the counts in `reactions`, how many `comments` it has,
  the issue numbers its text names in "Blocked by" lines and how many such lines could not be read whole, GitHub's
  own two counts of what blocks it (`issue_dependencies_summary`), which of these GitHub gave in a shape that could
  not be read, and its title. The title is kept for a person to read on screen. **The ranking never reads a
  title.** The text is not kept.
- **One rules file, written by a person.** The repository's name, the labels that matter in order, the label that
  means blocked, and the order of the criteria. A different rules file gives a different ranking.
- **One clock value,** given with `--now`. The computer's clock is never read. The same records, the same rules file
  and the same clock value always give the same recommendation, byte for byte.

## The three groups

Every issue goes in exactly one.

| Group | When | Field |
|---|---|---|
| **Excluded: never recommended** | It is closed, or it is a pull request | `state`, `pull_request` |
| **Ranked last: never the recommendation** | It is blocked, or it has assignees and the token's account is not one of them | the text's "Blocked by:" lines (`body`), `labels`, `assignees` |
| **Ranked** | Everything else | |

**A closed issue is never recommended.** It is listed under Excluded with the reason, so that it can be seen that it
was read and left out.

## Blocked

An issue is blocked when any of these holds. The reason says which.

1. **Its text has a line that begins `Blocked by`** and names issues of the same repository: `Blocked by: #12`,
   `Blocked by #3, #4 and #5`, or the address of an issue or pull request. Each blocker is looked up **in the local
   copy**. The issue is blocked while any of them has the `state` open. **The blocker is named.** A blocker may be a
   pull request: it blocks until it is merged or closed.
2. **A blocker it names is not in the local copy.** It cannot be checked, so the issue is treated as blocked, and
   the reason says CANNOT CHECK.
3. **A line that begins `Blocked by` holds something that is not a number of this repository.** Treated as blocked:
   `Blocked by: the vendor`, or an issue of another repository, written `owner/name#12`, which the local copy does
   not hold.
4. **It names itself.** Treated as blocked: it cannot wait for itself, so somebody made a mistake, and a person
   should look.
5. **GitHub's own record says so.** `issue_dependencies_summary.blocked_by` is above 0. The copy holds GitHub's
   count and not which issues they are, so the blocker cannot be named. GitHub's documentation does not say what the
   two counts mean. This tool takes `blocked_by` as those still open and `total_blocked_by` as all of them. If that
   is wrong, it is wrong on the side of calling an issue blocked.
6. **The issue has the label the rules file names as meaning blocked.** Blocked; the repository does not say by what.

**What counts as a "Blocked by" line.** The line must BEGIN with the two words, in any capitals, after any list
mark, quote mark, heading mark or emphasis. Characters that cannot be seen are taken out first, so a hidden
character cannot hide the words from the tool while a person still reads them. Then:

- `Blocked by: none`, `n/a`, `nothing` or `-` names no blocker and is not counted at all. An issue template that
  carries such a line blocks nothing.
- Anything inside an HTML comment (`<!-- ... -->`) is not read: a person does not see it either.
- **The words in the middle of a sentence are not seen:** "this is still blocked by the vendor" does not block, and
  neither does "unblocked by last week's fix". That is a choice: prose is not parsed, in either direction.
- A blocker written in other words ("waiting on", "depends on") is not seen.

**A blocker that was closed without being done.** A blocker closed as `not_planned` or `duplicate`, or a pull
request closed without merging, no longer blocks. But what the issue waited for was not delivered. The reason says
so in capitals, it counts as one missing field, and confidence falls a step.

**Blocked and also someone else's.** An issue that is both is listed under Blocked, and says in the same place
that it is also assigned to someone else, so that nobody takes "unblock it" to mean "then it is yours".

**The order inside "ranked last".** Blocked issues first, then issues assigned to someone else. Inside each, the
same order as the ranked issues. It is an order for reading: none of them is recommended.

A blocked issue is ranked last and is never the recommendation. If it would have ranked above the recommendation,
it is listed beside the recommendation, because unblocking it may matter more.

A text can only move **its own issue down**, which moves the issues below it up one place. Nothing written in a
title or a text can move its own issue up, switch off a warning or change a rule: titles are not read, and the only
thing read from a text is that one kind of line. Anyone who can edit an issue can make it look blocked.

**Labels.** The local copy keeps only plain characters of a label's name, and puts a question mark for any other.
A label is matched with the **priority list** with capitals ignored and nothing else: a label with a symbol in it
is not the label without it, so decorating a label gains an issue nothing. The **label that means blocked** is
matched more loosely, with the question marks taken out: "blocked" followed by a symbol still blocks. Both lean
the same way, toward not recommending.

**A ranked issue that others wait for says so.** If the text of a blocked issue names a ranked issue as its
blocker, the ranked issue's entry lists it: "#10 waits for this one". It is shown and not used. It changes no place.

## The order of the ranked issues

The first criterion on which two issues differ decides. There are no weights and no score. This is the order unless
the rules file gives another.

| # | Criterion | Field | Order |
|---|---|---|---|
| 1 | milestone | `milestone.due_on` | Earliest first, so overdue first. No milestone, no due date, or a closed milestone: after every pending date, and equal to each other |
| 2 | labels | `labels` | The issue's best label on the rules file's priority list. A label that is not on the list counts the same as no label |
| 3 | assignees | `assignees` | An issue assigned to the token's account, alone or with others, before an issue assigned to nobody |
| 4 | age | `created_at` | The older issue first |
| | then | `number` | Lower first |

**A milestone's date is the start of its due day.** GitHub keeps one moment for a milestone, and shows it as a
day. For 24 hours after that moment the reason says DUE NOW. After that it says OVERDUE. The order uses the moment
itself. "Overdue" is not a group of its own: it is only the earliest dates.

**Ages and distances are cut down, not rounded.** "3 days" means at least three whole days and less than four.

**Reactions are shown and not used.** The count of +1 in `reactions` is written beside every issue, and the
recommendation says where the most-reacted open issue stands. A rules file may put `reactions` in its order, larger
count first. The rules written here do not, because a popular issue can be blocked, stale or someone else's.

## Ties

**A tie on one criterion is broken by the next one.** The last is the issue's `number`, lower first. No two issues
of a repository have the same number, so there is never an undecided tie, and the order never depends on the order
of the issues in the file. Where a later criterion decided, the reason names the criteria on which the two issues
are equal and says "this is the tie-break".

## Missing fields

- A missing field is **never filled in** and never guessed.
- On that criterion the issue goes **after every issue that has a value**.
- **Confidence falls one step for each:** no pending milestone date, no label on the priority list, no assignee,
  a blocker that was closed without being done, and GitHub's own count of blockers given in a shape that could not
  be read. High, then medium, then low. The scale stops at low.
- Ranked issues and ranked-last issues each have a confidence. Excluded ones do not: nothing is advised about them.
- "No pending milestone date" is one of: no milestone; a milestone with no due date; a milestone that is closed. The
  reason says which.
- Every missing field is listed under "Missing fields" in the recommendation, and in the issue's own reasons.
- A field GitHub gave in a shape that could not be read when the copy was made is reported as "could not be read",
  and lowers confidence the same way.

Confidence says how complete and how fresh the data is. **It does not say the advice is good.**

## A stale local copy

- The local copy is **stale** when its `copied_at` is more than **24 hours** before the clock value. Exactly 24
  hours is not stale. One second more is.
- When it is stale, **every issue carries a warning**: the recommendation, every ranked issue, every issue ranked
  last and every excluded one. The warning says how old the copy is and what may have changed.
- A stale copy costs an issue one step of confidence, unless it is at low already.
- A recommendation is still written. It says to copy the repository again before acting on it.
- `copied_at` is a field of the local file, not of GitHub. Every other reason cites a GitHub field.

## What every reason must have

**Each reason names the recorded field it came from.** A reason with no field behind it is not written.

## What the rules do not do

- They do not weigh a date against a label. The order is strict, and another rules file gives another answer. An
  urgent bug with no milestone ranks below a small task whose milestone has a date.
- They do not know what an issue is about, how large it is, or who is asking.
- They do not know a blocker that nobody wrote down as a "Blocked by" line, a label, or one of GitHub's own
  "blocked by" relationships. For those relationships they know how many, and not which.
- They do not lift an issue because others wait for it. That is shown, and a person weighs it.
- They do not know whether anyone has started. GitHub records who is assigned, not who is working.
- They do not refresh a stale copy, and they cannot tell whether the clock value they were given is the real time.

## What the rules file `rules-demo.json` says

- Repository: `[owner]/roadmap`.
- Label priority: `bug`, `enhancement`, `documentation`.
- The label that means blocked: `blocked`.
- The order of the criteria: milestone, labels, assignees, age, then `number`.
