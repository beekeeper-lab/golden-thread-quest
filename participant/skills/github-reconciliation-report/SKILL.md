---
name: github-reconciliation-report
description: Map each piece of local work to its GitHub repository and issue number, and account for every item in exactly one state, with counts that sum. Reads GitHub only.
---

# Reconciliation report: local work against GitHub

Use this when a person has a list of local work, each piece recorded as belonging to a GitHub issue, and wants to know
which of those records still hold. It answers one question for every item: is it mapped, and if not, what is it?

**It only reads GitHub.** Every request is a GET with no body. No redirect is followed. It never rewrites the work
file: a mapping that is wrong is for a person to correct.

## What goes in

| File | What it is |
|---|---|
| the work file | `{"format": "github-local-work/1", "items": [{"id", "repository", "number", "checked_at"}]}`. `repository` is a name without its owner |
| the rules | `{"format": "github-reconciliation-rules/1", "stale_after_days": 14}`. The one number that decides "stale" |
| the allowlist | `{"sandbox_repositories": ["owner/name"]}`. Only these are asked. The owner is never printed: it is written `[owner]` |
| `--as-of` | the time the report is asked for, as `2026-12-01T12:00:00Z`. Ages are measured to it. The tool reads no clock |

## The command

```
python3 -B reconcile.py report --source live --work WORK.json --rules fixtures/rules.json \
    --allowlist ALLOWLIST.json --as-of 2026-12-01T12:00:00Z --out REPORT.md
```

`--source live` needs `GITHUB_TOKEN` in the environment of the terminal it runs in. A person sets it there. It goes
in a request header to api.github.com and nowhere else. `--source fake --state DIR` reads the made-up GitHub instead.

Three files are written, or none: `REPORT.md`, `REPORT.log.md` (one numbered line for each request) and
`REPORT.history.json` (one row of counts for each time of asking). A file already there that the tool did not write
is not written over, and neither is any file the run reads.

## The seven states

Each item is given the FIRST of these that fits, and no other. The order is the tool's own choice.

| | State | When |
|---|---|---|
| 1 | unmapped | the item records no repository and number, or one that cannot be read |
| 2 | failed to fetch | GitHub could not be asked, or did not give this issue. Includes a repository that is not on the allowlist: it is not asked and not named |
| 3 | missing | GitHub answered 404 (no such issue, or not visible to this token) or 410 (deleted) |
| 4 | moved | GitHub answered with a redirect, as it does for a transferred issue. It was not followed |
| 5 | closed | the issue is there and closed |
| 6 | stale | the issue is open, and the item's last check is more than the limit before `--as-of`, or cannot be read |
| 7 | mapped | none of the above |

An item given an earlier state whose last check is also over the limit says so on its line. Exactly on the limit is
not stale. A number that is a pull request is given a state like an issue. The report says what it is for a mapped or
closed item, and does not for a stale one. Two items
on one issue are each counted once and each names the other. "Mapped" is what is left, so it is the state to trust least.

**The check comes first.** Before any file is written the tool checks that the items given a state are the work
file's items, each once; that the counts sum to their number; and that each item's state is the one its kept facts
give (asked or not, the status, open or closed, over the limit or not) when worked out a second time by a separate
piece of the tool. If it fails, nothing is written. It is the first section of the report. It checks the tool against
itself. The kept facts are taken as they are, not worked out again: a misread answer would pass. It cannot tell
whether GitHub's answer was true, or whether a mapping is right.

## A transferred issue

GitHub answers a request for a transferred issue with a redirect. The tool reads where it points and stops.

- New repository on the allowlist: named as `[owner]/name`, with the new number. It is not asked anything.
- New repository not on the allowlist: the report says so and names nothing.
- Redirect gives the repository as a number: the report says so. Finding the name would take another request.

Any redirect for an issue is reported as "moved". A 302 or 307 is said to be a temporary redirect that may not be a
transfer. The item stays an exception until a person corrects the work file.

## What is never written

An issue's title or text, a person, the owner's name, the token, the name of a repository that is not on the
allowlist, anything GitHub says in refusing, or the address a redirect points to as GitHub wrote it (an
allowlisted repository's name and the new number are taken from it). An error class is one of a fixed list of the
tool's own words. An issue's answer is downloaded whole: only its number, state, reason for closing, repository and
pull-request mark are used, and its title and text are never used or kept. Before any file is written, everything about to be
written is searched for the token and the owner's name, and if either is found nothing is written.

The work file's name is written only if it is plain letters, digits, dots, hyphens and underscores. Refused before
GitHub is asked: an owner's name in an item's identifier or in a file's name, and an owner whose name is also a
word of the report's own text (the tool cannot report on that owner's repositories).

## What a refusal looks like

`REFUSED: ...`, exit code 1, nothing written. Refused: an identifier that is there twice or cannot be written down,
a work file with no items or more than 500, a last check later than `--as-of`, rules or an allowlist that cannot be
read, a rejected token (401), and `--out` naming a file the tool did not write.

## Limits

- "Mapped" means the issue exists, is open, and was checked within the limit. It does not mean the work belongs there.
- A 404 cannot tell "never existed" from "moved somewhere this token cannot see".
- A 403 cannot tell "not permitted" from "too much asked in a short time". GitHub uses it for both.
- The same input gives the same report only with the same history file beside it: the trend is part of the
  report. Asking for an earlier time than the newest row writes the earlier report over the later one.
- The history belongs to the report's file name. Rows made from another work file are marked by their code and
  are not compared item by item.
- Only the work file's items are considered. Issues nobody's work points to are not listed.
- The stale check trusts `--as-of` and each item's `checked_at`. A wrong time gives a wrong age, with no warning,
  except that a last check later than `--as-of` is refused.
- How the real GitHub writes a transfer's redirect was not observed: the sandbox has no transferred issue. Two
  forms of the address are read (by name, and by number). Any other form is reported as "moved, address not read".

## Files

`reconcile.py` the tool. `fake_github.py` the made-up GitHub and the fixture (`fake_github.py fixture --state DIR
--out-dir DIR`). `fixtures/rules.json` the rules. `tests/test_reconcile.py` the tests:
`python3 -B -m unittest discover -s tests`.
