# Proof · github-link-delivery

Attempt: `github-attempt-015`. The quest names its files under `attempt-001`, and the application keeps the work
under `github-attempt-015`. The two folders hold the same files. In this file, `logs/...` and `scripts/...` are
inside either of them, and a path that begins `participant/` starts at the repository's top.

## How this was made

The participant made five decisions: that the chain is made of real things in the sandbox repository, not a pretend
one; that it is one new tool that stands alone; that the evidence file is a small file kept in the repository,
pointed to by path and hash; that when the chain has a gap the tool refuses to write, and writes no "not delivered"
comment; and that a rerun knows its comment by a hidden mark and by who posted it.

The participant made the issue, the two pull requests, the test, the CI file and the evidence file by hand on
GitHub, from words the AI assistant (Claude) supplied. The assistant wrote the tool, a made-up GitHub, the tests,
the scripts and this file. One further AI session attacked the tool before the real run, and one read the finished
hand-in. The participant ran the real sequence in their own terminal, read the preview and typed its fingerprint.
No person other than the participant has read any of it.

## The short version

- **Issue 6 now leads to what delivered it.** One comment on the issue names pull request 8 (merged), its commit,
  the CI run for that commit, the test job, and the evidence file by path and hash.
- **Pull request 7 is named as not delivery.** It mentions the issue and was closed without merging. A chain that
  names it resolves 0 of 5 links, and the tool refuses to offer a comment for it.
- **One write was sent,** in a run of 17 steps. Everything else read.
- **Nothing was written before the fingerprint was typed.** Four confirmations that should be refused were
  refused, and the repository's snapshot was the same after them.
- **Run again three ways, it wrote nothing.**
- **I typed the fingerprint 4 seconds after the preview appeared.** That is recorded. Four seconds is not reading.
  I had seen the same comment in a rehearsal's output before, with made-up numbers. That is not the same thing.
- **The evidence file is the weak link, and it is my own.** I pasted its text into GitHub's editor. The words are
  what the assistant got from running the same test on my machine, on a copy. Nothing handed in proves that. It is
  not the CI run's output and could not be.
- **I did not review the comment before approving it.** The quest says to. I read it afterwards, on the issue. See
  "What I could not do, or did not do".

## How I verify that a pull request was merged, and not only opened

A pull request's state is `closed` both when it was merged and when it was thrown away. So the state proves
nothing. GitHub can also show a "merge commit" for a pull request that never merged, so that proves nothing
either. The tool asks three things and all three must agree (criterion 4). Its output words the first two
as "GitHub says so twice" and gives the third on the commit's own line:

1. The pull request reads `merged: true`, with the time.
2. GitHub's own merge check, `GET .../pulls/N/merge`, answers 204. For an unmerged one it answers 404.
3. The merge commit exists, and `main` holds it: comparing the two, `main` is not behind it.

Then the CI run has to be **for that commit**. A green run for the pull request's own branch says nothing about
what was merged, and is not accepted (criteria 1 and 2). This is the second stretch goal.

On the real repository: pull request 8 passed all three. Pull request 7 was reported "CLOSED WITHOUT MERGING", its
merge check answered 404, and no commit of it was followed (`logs/link-check.txt`, parts B and E).

## The acceptance criteria

| # | Criterion | Where it is shown |
|---|---|---|
| 1 | The chain names a pull request, a commit, a CI run, a test result and an evidence file | `participant/context/github/delivery/chain.md`. `logs/link-check.txt` part B: five links, each with its identifier |
| 2 | Each cross-reference resolves to an existing artifact | `logs/link-check.txt` part A: after the write, each of the five is found in the comment's text and read from GitHub. Part B: the same from the chain file |
| 3 | A broken link is reported with the artifact it points to | `logs/link-check.txt` parts C and D: "CI RUN, which points to CI run 1", GitHub answers 404; and the same for an evidence file that is not there |
| 4 | A linked pull request shows its state, and one closed unmerged is not presented as delivery | `logs/link-check.txt` part E: "CLOSED WITHOUT MERGING ... NOT DELIVERY". Part F: no comment is offered for it. The comment on the issue says so too |
| 5 | A preview shows the repository and the exact changes, and nothing is written before the human confirms | `logs/preview.txt` part A: the comment word for word, 30 requests, all GET. Part B: the snapshot after four refused confirmations is the first one's |
| 6 | The preview records the permission check and the duplicate check, or states where GitHub cannot perform one | `logs/preview.txt` part A: the account's rights, comments carrying the mark (none), and two lines beginning "WHERE GITHUB CANNOT CHECK" |
| 7 | Writes only to a repository on an explicit sandbox allowlist | `logs/confirmation.txt` parts E and F: refused at confirmation and at preview with an allowlist that lists none |
| 8 | Confirmation tied to a fingerprint of the exact preview; refused when missing or different; expires | `logs/confirmation.txt`: part A names fingerprint `a316da66ccef`, which is the preview's. Parts B, C and D are the three refusals |
| 9 | A result record: repository, number, identifier, timestamp, confirmer | `participant/context/github/results/link-delivery.md`: issue 6, comment id 7351902905, the time GitHub made it, who confirmed |
| 10 | Run again, no duplicate, repeated or conflicting change, or the limit is stated | `logs/rerun.txt`: three reruns, no write. The limits are under "Remaining limitations" |

In criterion 5 the request count is in the file. The snapshot is of every issue and pull request (number, state,
title, text, labels, number of comments) and of every comment on issue 6. It does not cover files, branches or CI
runs, which this tool has no way to change. The lists of requests in the outputs leave out what follows the `?`, so
"read at that commit" rests on the tool's words and on the planted bugs, not on those lists. In criterion 7 the real
run used an allowlist that lists no repository. A chain file that names a different repository was tried on the
made-up GitHub only: I did not point the tool at a real repository that is not mine. In criterion 8 the expired
confirmation is shown with the tool's
test clock put 16 minutes on, not by waiting. In criterion 9 the repository is written `[owner]/gtq-sandbox` and its
id is left out, so the record does not by itself say whose repository it is. The confirmer is the fixed words "the
participant" and the account is "[the token's account]". That is on purpose: no name is handed in. The time the
record calls "Confirmed by ... at" is when the writing command started, 16:24:30. I typed the fingerprint once, at
about 16:24:15, and the script used it for the three refusals, the write and the first rerun without stopping again.

## What the comment holds, and what it does not

Numbers, a commit, a path, a hash, times and states, all read from GitHub. It holds no text of the issue, of a pull
request or of the evidence file. The evidence file is pointed to by path and sha256 and is never pasted.

Two names in it were not written by me or the tool: the workflow's (`tests`) and the job's (`unittest`). Whoever
can change the workflow file sets them. The tool accepts only plain keyboard text with no backtick and puts each
between backticks, where GitHub makes no link and tells nobody. The preview says to read them.

**GitHub adds something by itself.** Because the comment names #8 and #7, GitHub shows on each of those pull
requests that issue 6 mentions it. The tool cannot prevent that or read it back. The preview says so before the
write. I take that line on the pull request to be the cross-reference the quest asks for, seen from the other end.

## What I could not do, or did not do

- **I did not review the comment before approving it.** The safety rules say to review text carried into a write
  before approving. I typed the fingerprint 4 seconds after a 98-line preview appeared. So for the real run that
  rule was not kept, and the two names the preview says to read (`tests` and `unittest`) went out unread.
- **What limits the harm:** the comment carries no text of the issue or of a pull request. I chose both names
  myself an hour earlier, when I made the workflow file. The repository is private and mine.
- **What I did afterwards:** after the run I opened issue 6 in a browser and read the posted comment against the
  text of `logs/preview.txt` part A, which the assistant showed me. It matched. In what I was shown, the hash and
  the commit in the last address were shortened, so those two I compared by their first characters only. This is
  my word. No file shows it, and it was after the write, not before.
- **I could not show a real lost answer, a real second account, or a real re-run job.** Those are on the made-up
  GitHub only.
- **I did not wait 16 minutes.** The time limit was shown with the tool's test clock.

## Where the important artifacts are

- The chain: `participant/context/github/delivery/chain.md`
- The result record: `participant/context/github/results/link-delivery.md`
- The tool: `participant/skills/github-link-delivery/link.py`, with `SKILL.md`, `fake_github.py`, `fixtures/`,
  `tests/test_link.py`
- The four records: `logs/link-check.txt`, `logs/preview.txt`, `logs/confirmation.txt`, `logs/rerun.txt`
- The real run, step by step: `logs/live-run-summary.txt` and `logs/live-01-*.txt` to `logs/live-17-*.txt`
- A first read-only look at the real repository, with an earlier version of the tool: `logs/first-look.txt`. It
  carries no time and no tool hash. It was made at about 15:58 UTC, before the first reader's corrections
- The tests' output: `logs/tests.txt`. The planted bugs: `logs/planted-bugs.txt`
- What the readers found: `logs/independent-read.txt`
- The scripts: `scripts/live_run.py`, `scripts/live_check.py`, `scripts/assemble_records.py`,
  `scripts/planted_bugs.py`

The four records are put together by `scripts/assemble_records.py` from the run's own files. It copies each step's
output whole, and gives the sha256 of the file it copied.

## Stretch goals

- **Verify the CI run was for the merged commit.** Done, and it is part of the chain: a run for any other commit
  does not count. Tests: a green run for the pull request's own branch, and one for another merged commit.
- **Report issues with a merged pull request but no test.** Done for one issue at a time: a merged pull request
  whose merge no CI run tested is reported as "A GAP. No CI run was started by that commit reaching the branch".
  Not done as a sweep of every issue in a repository.

## How to reproduce the behavior

From the `participant` folder. These use the made-up GitHub and no network:

```
python3 -B -m unittest discover -s skills/github-link-delivery/tests
python3 -B evidence/github-link-delivery/attempt-001/scripts/planted_bugs.py
python3 -B evidence/github-link-delivery/attempt-001/scripts/live_run.py --rehearse
```

The real run is `scripts/live_run.py` with no word after it. It needs a token in the environment and the allowlist
in `local-data/`, and it refuses to run a second time once a write has been sent.

## What was tested or validated

- **103 tests** against a made-up GitHub, all passing (`logs/tests.txt`).
- **56 planted bugs.** Each takes one safeguard out of a copy of the tool. The tests notice all 56
  (`logs/planted-bugs.txt`). That shows these 56 ways of breaking it are caught, not that no other way exists.
- **A rehearsal** of the whole 17-step run on the made-up GitHub, before the real one.
- **The real run**, 17 steps, each ending with the status and the words expected (`logs/live-run-summary.txt`).
- **By eye:** I opened issue 6 in a browser and saw one delivery-chain comment.

What was not tested on the real GitHub: a lost answer, a list that is behind, a re-run job, a second account. Those
are shown on the made-up GitHub only, and it is a model that can be wrong. Not tested anywhere: two runs started at
the very same moment, a run that takes over an old abandoned claim, and the code that talks to GitHub over the
network, which only the real run exercised.

## What the readers found

One AI session attacked the tool on its own copy before the real run. It could not make the tool write without a
confirmed preview, write off the allowlist, or present an unmerged pull request as delivery. It did find sixteen
weaknesses. The worst: a comment that had been posted and then deleted could be posted again with no person
deciding, and two delivery comments could end up on one issue. Thirteen of the sixteen were corrected, two of them
only in part, before the real run, with tests. Three were left and are stated as limits. That reader did not see
the corrected version.

A second AI session read the finished hand-in after the real run. It ran the tests, the planted bugs and the
rehearsal again, and checked every identifier and hash across the files: they agree. It would not have passed the
hand-in as it stood. It found that this file and the chain file described the evidence file as more than it is,
claimed a second reading that was not yet written down, called the preview "read" when it was not, and left out
some limits. Those were corrected in the words. Nothing in the tool or in the run's outputs was changed.
`logs/independent-read.txt` is the assistant's account of both readings. The readers' own reports are not in it.

## Remaining limitations

- **GitHub has no "post only if it is not there".** Another run with another state folder could post the same
  comment between the last read and the write. A person would see two comments, and `check` reports two marks.
- **A lost state folder forgets.** It cannot know of a comment that was deleted, or of one whose first line and mark
  were both edited away.
- **A new pull request that mentions the issue makes the comment out of date,** because the comment lists them.
  `check` then ends with 6, every link still resolving, and no second comment is offered until a person deletes
  the old one. Anyone who can open a pull request can cause that.
- **Only a pull request's title and text are read** for a mention of the issue. A link made in GitHub's sidebar or
  in a commit message is not seen.
- **A merge that was later reverted still reads as merged.**
- **Only this account's comment is read back.** A reviewer with another token gets the chain checked from the chain
  file, and the comment counted but not followed.
- **A green job shows the job passed.** It does not show that the job tests the fix.
- **Whether the token may comment is shown only by the write.** A fine-grained token does not say what it may do.
- **The fingerprint is a checksum, not a secret,** and that a person read the preview is not enforced. I typed mine
  after 4 seconds.
- **The confirmation's time limit was shown with a test clock.**
- **One issue, one repository.** The tool refuses a list.
- **A one-byte evidence file counts.** Only an empty one is refused. What a file is worth is for a person to judge.
- **The owner's name is taken out of saved output wherever it stands,** inside longer words too. An owner whose
  name is a common word would spoil a saved log. It errs on the side of not leaking.

## Reflection

*Which link in the chain is easiest to fake?*

The evidence file. I know because I made it.

It is a text file that says the tests passed. I typed it into GitHub's editor from words I was handed. Nothing
checked that those words came from a real test run. The hash does not help with that. The hash only proves the file
has not changed since. A lie that has not changed is still a lie.

The second easiest is the words "For #6" in the pull request. That is just something I typed. Pull request 7 says
the same thing, and it delivered nothing.

The hard ones to fake are the ones I did not write. GitHub decides whether a pull request is merged. GitHub made the
CI run and tied it to the commit. I cannot type those in.

But even the green tick is weaker than it looks. It says a job passed. A job that only prints "ok" would be green
too. So the chain shows that the pieces exist and belong together. It does not show that the fix works. Somebody
still has to open the test and read it.

What I would do differently: have CI save the test output itself, so the evidence comes from the machine and not
from me.

## Sensitive values

No token, password or key is in any file handed in. The saved output of each real step was searched for the
token by the tool, and every file was scanned for secrets and names before hand-in. These I can only state, and no
file shows them: the token was set in my own terminal, read without being shown, and never typed to the assistant. The
repository's owner is written `[owner]` and the account `[the token's account]`. The chain file, the allowlist and
the state folder hold the owner's name and are in `local-data/` at the repository's top, which Git ignores (the
run's summary records Git's answer). The issue, the pull requests and
the files were made for this quest and hold fixed practice words. The comment's id, the run's id and the commit are
in the records. They identify things in a private repository.
