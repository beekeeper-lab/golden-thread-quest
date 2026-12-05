# Skill: make a GitHub issue in steps, so that an interruption can be resumed

Makes one issue with its labels and one comment, in three requests. If the run is interrupted between them, running
the same request again finishes the same issue. It looks for the issue by its key before it makes one, and stops
when it cannot tell. It cannot promise that a second one is never made: see "What it cannot do".

**It writes to GitHub.** Only to a repository on the sandbox allowlist file, only by `confirm`, and only after a
person has read the preview and given its fingerprint. An agent must never run `confirm --source live`: a real write
is a person's, at their own terminal, and the tool refuses a real write that was not started from one.

## Commands

From the `participant` folder:

```
python3 -B skills/github-idempotent-write/write.py preview --source live --request REQUEST.json --allowlist ALLOWLIST.json --state DIR
python3 -B skills/github-idempotent-write/write.py confirm --source live --request REQUEST.json --allowlist ALLOWLIST.json --state DIR --fingerprint CODE --confirmed-by NAME
```

`--source fake` uses the made-up GitHub in `fake_github.py`, kept in the state folder. `--log FILE.txt` saves the
output with the owner's name left out. `--result FILE.md` (confirm) saves the result record.

Exit codes: 0 done, or nothing to do. 1 refused, and nothing was written by this run. 2 a person needs to look.
3 a write was sent and it is not known whether it happened. 4 stopped on purpose by `--stop-after`.

The token comes from the environment variable `GITHUB_TOKEN`. It goes in a header, never in an address, and the
output is searched for it before it is shown or saved.

## The request

```
{"repository": "owner/name", "key": "pdf-export-test-1", "title": "Export report as PDF",
 "body": "What is wanted.", "labels": ["enhancement"], "comment": "First note."}
```

All six, and no other. The key is 3 to 40 small letters, digits and hyphens. **The same key always means the same
write.** The title, the text and the comment are published. Labels must already exist in the repository.

## How it finds what is done

It lists every issue of the repository, open and closed, and reads each one's text for the key's mark, the last
line of the issue: `<!-- gtq-write-key: KEY -->`. It then reads that issue's labels and comments. It does not use
GitHub's search. The preview shows each step as ALREADY THERE or TO DO, and `confirm` sends only what is TO DO.

## When it cannot tell, it stops

- **No answer to a write.** It reads GitHub a few times. If the result is not there it stops with exit code 3 and
  says it does not know. It never sends a write twice in one run. Do not run it again at once: look first.
- **A run that was killed as a write left.** The state folder notes each write before it is sent. The next preview
  offers the step again WITH A WARNING IN CAPITALS that confirming could make a second issue or comment. Look at
  the repository in a browser before confirming such a preview.
- **Every step is there, and no result record.** The preview offers a confirmation that sends nothing: it reads
  everything back and writes the record.
- **Two issues with the key, two comments with the key, a mark taken off, a key on someone else's issue, a closed
  issue, an issue whose title or text is not the request's, an open issue with the same title and no key, a state
  folder's record that cannot be read or that names another issue than GitHub shows.** Each is refused, with what
  was found. Nothing is offered until a person has put it right. Line ends, spaces at the ends of lines and blank
  lines are not counted as a change of the text.

## What it cannot do

- **Close the gap between its last list and its request.** GitHub has no "create only if it is not there". Two runs
  with two state folders could make the same key at once.
- **Keep the mark on the issue.** Anyone who can edit the issue can remove it.
- **Read a repository of 1000 issues or more.**
- **Make more than 3 new issues in 10 minutes** from one state folder. Finishing an issue already there is not
  counted.
- **Check that a person read the preview.** The fingerprint is a checksum, not a secret.

## Files to keep out of Git

The request and the allowlist hold the repository's owner, and so does the state folder. Keep them in `local-data/`.

## Tests

```
cd skills/github-idempotent-write && python3 -B -m unittest discover -s tests
```
