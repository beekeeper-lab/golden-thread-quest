# Design: a write of several steps that can be interrupted and resumed

For the quest `github-idempotent-write`. The tool is `participant/skills/github-idempotent-write/write.py`.

## The problem

Making an issue with labels and a comment takes three requests to GitHub. If the run dies after the first, there is
a bare issue. If the same thing is then run again, there are two. GitHub has no "create this only if it is not
there", so the tool has to find out for itself what is already done.

## How a write is keyed

Each write has a key: 3 to 40 small letters, digits and hyphens, such as `pdf-export-test-1`. The person who asks
for the write chooses it, in the request file. The same key always means the same write.

## Where the key is stored

**On GitHub.** The last line of the issue's text is a mark that does not show on the page:

```
<!-- gtq-write-key: pdf-export-test-1 -->
```

The comment ends with the same kind of mark, with the word `comment` in it. A mark is found wherever it stands in
the text, so it survives an edit of the text around it.

**Locally.** A small file in the state folder, which Git ignores, says which issue number a key became, and one of
three states: the issue was made, the write was completed, or the request to make the issue was sent and it is not
known what became of it. It also names a step, if any, whose request has gone out and whose result has not been
seen on GitHub since. That is written **before** the request leaves, so a run killed at any moment after leaves
it behind. Last, it lists the fingerprint of every confirmation that sent a write for the key.

**The local file is a hint.** What GitHub holds is what is believed. A state folder that remembers nothing still
finds a finished write, by the marks alone. The file changes what the tool does in four cases: a mark has been
taken off an issue; a request went out and its result was never seen; the file and GitHub name different issues;
the file cannot be read. In the last two the tool stops.

## The steps of the write

| Step | What is sent | It is done when |
|---|---|---|
| 1. The issue | One request: the title, and the text with the mark | Exactly one issue of the repository, opened by this account, carries the mark |
| 2. The labels | One request: the labels the issue does not have yet | Every label asked for is on the issue |
| 3. The comment | One request: the comment with its mark | Exactly one comment on the issue, posted by this account, carries the mark |

A label must already exist in the repository. The tool never makes one. Labels are only added.

## How the state of each step is found after an interruption

The tool does not remember what it did and act on that. It looks.

1. It lists **every issue of the repository**, open and closed, and reads each one's text for the mark. It does not
   use GitHub's search, which can be minutes behind and would miss an issue made seconds ago.
2. If one issue carries the mark, its labels are in that list, and the tool reads its comments for the comment's
   mark. The issue's title and text are compared with the request's. Line ends, spaces at the ends of lines, and
   blank lines are not counted as a difference: GitHub's own editor changes those.
3. It shows each step as ALREADY THERE or TO DO, in a preview. A person confirms the preview by its fingerprint.
4. At the confirmation it lists the issues again, and before each step it reads again whether that step is done.
5. It sends only the steps that are not done. After the last, it reads everything back.
6. If every step is there and the state folder has no record that the whole write was read back, the preview
   offers a confirmation that sends nothing: it reads everything back and writes the result record.

## What happens if that search fails

The rule is the quest's hint: when you cannot tell, stop and ask. The tool never sends a write twice in one run.

| What it finds | What it does |
|---|---|
| A write of any of the three steps was sent and no answer came | It reads GitHub up to four times over six seconds. If the step's result is there, it goes on. If not, it stops with exit code 3, "it is not known whether the write happened". The local file already names the step |
| The local file names the issue or the comment as sent and not seen, and a later read shows none with the key | The preview offers that step again, and says in capitals that the earlier request may have gone through and may yet appear, and that confirming could then make a second one. A person looks at the repository and decides. For the labels it says so in plain letters: a label put on twice is on once |
| A preview was made before such a request went out, and is confirmed after | Refused: the state folder's record of the key has changed since the preview |
| Two comments of this account on the issue carry the key | It names both and offers nothing |
| The issue reads as carrying the key when read alone, and the list read a moment before does not show it | Refused: GitHub's answers do not agree. Preview again later |
| The local file names one issue and GitHub shows the key on another | It offers nothing, and does not choose |
| The local file cannot be read | It offers nothing |
| A read of the repository, an issue or a comment fails or cannot be used | It offers nothing, and assumes nothing |
| Two issues carry the key | It names both and offers nothing. A person takes the mark off all but one |
| The local file names an issue, and that issue has no mark, or is gone | It offers nothing. The mark is put back by hand, or another key is used |
| The key is on an issue this account did not open, on a pull request, or on a closed issue | It offers nothing. Anyone can type a mark into an issue |
| The issue with the key has another title or text than the request | It offers nothing. The issue is not written over, and no second one is made |
| An open issue with the same title and no key | It offers nothing. It may be an earlier attempt, or someone else's |
| The list of issues cannot be read whole, or has 1000 or more | It offers nothing |

## What this design cannot do

- **Stop two runs with two state folders** from making the same key in the same moment. Between the last list and
  the request there is a gap, and GitHub offers nothing to close it.
- **Keep the mark on the issue.** Anyone who can edit the issue can take it off. With no mark and no local file,
  the only thing that stops a second issue is that an open issue with the same title is there.
- **Know that a list is complete at that instant.** A list can be a moment behind a create. That is why a lost
  answer ends as "not known" and never as "not created".
- **Read a repository of 1000 issues or more.** It refuses.
- **Tell a refusal from a lie.** When GitHub answers a write with a plain refusal (a 4xx), the tool believes that
  nothing was written.
- **Make many issues quickly.** One state folder asks for at most 3 new issues in 10 minutes. Finishing an issue
  that is already there is not counted.

## Where it is shown

- The interrupted write and its resume, on the real sandbox:
  `participant/evidence/github-idempotent-write/attempt-001/logs/partial-run.txt`.
- Every other interruption, and most rows of the table above, on a made-up GitHub: `logs/made-up-run.txt` in the
  attempt folder. The rows that are not there (two comments with the key, a local file that cannot be read or that
  disagrees, a list that cannot be read whole, a key on a pull request or a closed issue) are in the tests:
  `participant/skills/github-idempotent-write/tests/test_write.py`.
