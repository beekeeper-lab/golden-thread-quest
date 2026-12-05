# Skill: close or reopen one GitHub issue, with a reason on record

Closes or reopens one issue of a sandbox repository. It refuses without a reason from a short list, says the reason
in a comment on the issue, sends GitHub its own reason for the state, reads the state back, and adds an entry to a
local audit log.

**It writes to GitHub.** Only to a repository on the sandbox allowlist file, only by `confirm`, and only after a
person has read the preview and given its fingerprint. An agent must never run `confirm --source live`: a real write
is a person's, at their own terminal, and the tool refuses a real write that was not started from one.

## Commands

From the `participant` folder:

```
python3 -B skills/github-close-reopen/state.py preview --source live --request REQUEST.json --allowlist ALLOWLIST.json --state DIR
python3 -B skills/github-close-reopen/state.py confirm --source live --request REQUEST.json --allowlist ALLOWLIST.json --state DIR --audit LOG.md --fingerprint CODE --confirmed-by NAME
python3 -B skills/github-close-reopen/state.py rules
python3 -B skills/github-close-reopen/state.py audit --audit LOG.md
```

`--source fake` uses the made-up GitHub in `fake_github.py`, kept in the state folder. `--log FILE.txt` saves the
output with the owner's name and other people's text left out. `--result FILE.md` (confirm) saves the result record.

Exit codes: 0 done, nothing to change, or already written and still so. 1 refused, and nothing was written by this
run. 2 a person needs to look: a write was sent and the issue does not read back as asked, or only the comment was
written.

The token comes from the environment variable `GITHUB_TOKEN`. It goes in a header, never in an address, and the
output is searched for it before it is shown or saved.

## The request

```
{"repository": "owner/name", "issue": 12, "action": "close", "reason": "not planned",
 "note": "Out of scope for this release.", "duplicate_of": null}
```

All six keys, and no other. One request changes one issue.

| Action | Reason | Needs | GitHub is told |
|---|---|---|---|
| close | `completed` | a note saying what completed it | closed, `completed` |
| close | `not planned` | a note saying why | closed, `not_planned` |
| close | `duplicate` | `duplicate_of`: an open issue of the same repository, not this one | closed, `duplicate` |
| reopen | `not fixed` | a note. Only for an issue closed as completed | open, `reopened` |
| reopen | `closed in error` | a note | open, `reopened` |
| reopen | `new information` | a note | open, `reopened` |

A note is 10 to 500 characters on one line, with no @. **It is published on the issue.**

Refused always: no reason; a reason not on the list for that action; a pull request; a list of issues; an issue
already closed with another reason; closing an issue that an open pull request of the repository says it closes, or
that has a link made by hand.

## What `confirm` does

First it works the request out again against GitHub, and stops if the state, the reason, the title, the comments,
the history or the linked pull requests are not what the preview saw. Then two writes, in this order: the comment
that says the reason, then the state. Just before the first it reads the issue again (state, reason, title). Between
the two it reads the issue and its comments again, and does not send the state if a comment has appeared.
Afterwards it reads back the state, the reason, the comment and GitHub's own history, checks that no pull request
has been linked meanwhile, and adds an audit log entry.

A fingerprint is good for 15 minutes and is used once. Three changes in ten minutes from one state folder is the
limit: a bulk close is a decision for a person, not a loop.

## What it cannot do

- **Know that the reason is true.** It checks that one was given, from the list, with what it needs.
- **Make the two writes one.** If GitHub refuses the second, the issue has a comment saying it was closed, and is
  open. The output says so in capitals, with exit code 2. Previewing the same request again offers the state alone.
- **Stop a change made in the instant between its last read and its write.** GitHub has no "only if unchanged"
  condition. A comment that arrives in that instant is seen in the read-back, and the run ends with exit code 2.
- **See every linked pull request.** It sees what the issue's history records: not a pull request in another
  repository, nor one that mentions the issue without a closing word, nor one that writes the issue's number some
  other way than `#N`, `owner/name#N`, `GH-N` or the issue's address.
- **Say who acted.** The audit log and the result record give the actor as "[the token's account]" and the confirmer
  as the words given with `--confirmed-by`. Neither is a checked identity.
- **Protect the audit log from someone who rewrites all of it.** The checksums show a change to an earlier entry.
  They do not show entries removed from the end, or a whole file written again.
- **Check that a person read the preview.** The fingerprint is a checksum, not a secret.

## Files to keep out of Git

The request and the allowlist hold the repository's owner, and so does the state folder. Keep them in `local-data/`.
What the tool saves with `--log`, `--result` and `--audit` gives the repository as `[owner]/name`, leaves out the
repository's id, and replaces the owner's name with `[owner]` wherever it stands as a word.

## Tests

```
cd skills/github-close-reopen && python3 -B -m unittest discover -s tests
```
