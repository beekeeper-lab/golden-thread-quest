# The rules for closing and reopening an issue

Written by `scripts/assemble_records.py` of the attempt `github-attempt-013`. The list of reasons is printed by the
tool from the table its code holds (`state.py rules`), so that block cannot say one thing and the code another. The
prose around it was written by hand. The runs
under it are the saved output of steps of the real run against the sandbox repository.

## The rule

An issue's state is a claim: closed says "this is dealt with", open says "this is not". This workflow does not make
that claim without a reason from the list below, and what the reason needs. The reason is written in three places:
GitHub's own reason field, a comment on the issue, and the audit log beside this file.

```
THE REASONS this workflow accepts, as the code holds them. A change of state without one of these is refused.

To close an issue:
  "completed"        the work was done.
                     Needs: a note saying what completed it.
                     GitHub is told: state closed, reason "completed". The comment begins: "Closed as completed."
  "not planned"      it will not be done.
                     Needs: a note saying why.
                     GitHub is told: state closed, reason "not_planned". The comment begins: "Closed as not planned."
  "duplicate"        the same thing is tracked in another issue.
                     Needs: that issue's number, as "duplicate_of": an open issue of the same repository, and not this one. A note may be added.
                     GitHub is told: state closed, reason "duplicate". The comment begins: "Closed as a duplicate of #N."

To reopen an issue:
  "not fixed"        it was closed as completed, and the problem is still there.
                     Needs: a note saying what is still wrong.
                     GitHub is told: state open, reason "reopened". The comment begins: "Reopened: not fixed."
  "closed in error"  it should not have been closed.
                     Needs: a note saying why.
                     GitHub is told: state open, reason "reopened". The comment begins: "Reopened: it was closed in error."
  "new information"  something has changed since it was closed.
                     Needs: a note saying what.
                     GitHub is told: state open, reason "reopened". The comment begins: "Reopened: there is new information."

A note is 10 to 500 characters on one line, with no @, nothing that cannot be seen, and nothing shaped like a secret.
"not fixed" is only for an issue that GitHub says was closed as completed.
Refused always: no reason; a reason not in the list for that action; a pull request; more than one issue in a request; an issue already closed with
another reason; closing an issue that an open pull request of the repository says it closes, or that has a link made by hand.
```

## How the reasons were chosen

- **The three reasons to close are the three GitHub itself records.** Nothing is translated: the audit log and the
  comment say "not planned" where GitHub's field says `not_planned`, and that is the only difference.
- **"stale", "won't fix", "cleanup" and the like are not reasons here.** Each is "not planned" with the why left out.
  The why goes in the note, which is required.
- **A duplicate names the other issue,** and that issue must be open, in the same repository, and not the issue being
  closed. A duplicate of nothing is a way to close without a reason.
- **GitHub records one reason for a reopen, "reopened".** The three here say why, and the why is in the comment and
  the audit log only. GitHub's own field cannot tell them apart.
- **"not fixed" is only for an issue closed as completed.** An issue closed as not planned was never said to be fixed.
- **One request changes one issue.** A list is refused: closing many issues is a decision for a person, not a loop.

## What the tool cannot know

That the reason is true. It checks that one was given, from the list, with what it needs. A person reads the preview.

## A change with no reason, refused

Step 1 of the run. Nothing was asked of GitHub.

```
REFUSED: NO REASON IS GIVEN. To close an issue, 'reason' must be one of: "completed", "not planned", "duplicate". A state is a claim, and this workflow does not make one without a reason.
Nothing has been written.

Requests sent to GitHub: 0. Nothing was asked of GitHub.

The output above was searched for the token: not found.
```

## A reason that is not on the list, refused

Step 2 of the run.

```
REFUSED: THE REASON "stale" IS NOT ONE OF THE REASONS TO CLOSE AN ISSUE. They are: "completed", "not planned", "duplicate". A reason is written exactly as in that list.
Nothing has been written.

Requests sent to GitHub: 0. Nothing was asked of GitHub.

The output above was searched for the token: not found.
```

## A duplicate that names no other issue, refused

Step 3 of the run.

```
REFUSED: A CLOSE AS A DUPLICATE NAMES THE OTHER ISSUE: 'duplicate_of' must be that issue's number. It is not given.
Nothing has been written.

Requests sent to GitHub: 0. Nothing was asked of GitHub.

The output above was searched for the token: not found.
```

## What the real run exercised

One issue, closed as "not planned" and reopened as "closed in error". "completed", "duplicate", "not fixed" and "new
information" were exercised against a made-up GitHub only: see `made-up-run.txt` in the attempt's logs, and the tests.
