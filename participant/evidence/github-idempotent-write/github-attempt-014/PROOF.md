# Proof · github-idempotent-write

Attempt: `github-attempt-014`

## How this was made

The participant made four decisions: that the key is a hidden mark in the issue's text, found by listing every issue
and not by GitHub's search; that the write has three steps (the issue, its labels, one comment), each checked on
GitHub, and that an edited issue stops the write; that when the tool cannot tell whether a write happened it stops
and asks, and never resends in the same run; and that the real run interrupts itself on purpose after the first step.

An AI assistant (Claude) suggested those options, and wrote the tool, a made-up GitHub, the tests, the scripts and
this file. Two further AI sessions read the work before the real run. The participant ran the real sequence in their
own terminal, read the two previews and typed their fingerprints. No person other than the participant has read any
of it.

## The short version

- **One real issue was made in two runs.** Issue 5 of the sandbox repository. The first run made the issue and
  stopped. The second found it by its key, did not make another, and added two labels and one comment.
- **Three writes were sent in all,** across 16 steps: one issue, one request for labels, one comment.
- **Nothing was written before a fingerprint was typed.** Four confirmations that should be refused were refused,
  and the repository's snapshot was the same after them.
- **Run again, it wrote nothing.** The same fingerprint, the same request and the first fingerprint were each tried.
- **The interruption was staged.** It was made with `--stop-after issue`, after the issue had been read back. No
  failure of GitHub or the network was arranged. Lost answers are shown on a made-up GitHub only.
- **The real run stopped at step 11 and was carried on.** GitHub's list of issues was behind, two seconds after the
  issue was made. The tool refused, correctly, and wrote nothing. My script expected other words and stopped. The
  script was changed, not the tool. It is told in full below.
- **I typed the fingerprints 35 and 5 seconds after each preview appeared.** That is recorded. Five seconds is not
  reading.

## What the rerun does when it cannot tell which steps happened

The quest asks this file to explain it. The rule is the quest's hint: when you cannot tell, stop and ask.

**It looks before it acts** (criterion 2). Every preview and every confirmation lists every issue of the repository
and reads each for the key's mark. Before each step it reads again whether that step is done. A step that is there
is not sent (criterion 3).

**It cannot always tell.** These are the cases, and what it does in each:

| What it finds | What it does | Criterion |
|---|---|---|
| A write was sent and no answer came | Reads GitHub up to four times over six seconds. If the result is there it goes on. If not, it stops with exit code 3, "it is not known whether a write happened", and does not send it again | 2, 9 |
| An earlier run sent a write and never saw its result, and GitHub now shows none | The preview offers the step again WITH A WARNING IN CAPITALS that confirming could make a second issue or comment, and tells the person to look in a browser first. The person decides | 9 |
| GitHub's list does not show an issue that, read alone, carries the key | Refuses: "GitHub's answers do not agree". Offers nothing. **This happened in the real run**, at step 11 | 2, 9 |
| Two issues, or two comments, carry the key | Names them and offers nothing. It does not choose | 3, 9 |
| The issue with the key was edited, closed, or is someone else's | Offers nothing. It does not write over it, and makes no second issue | 3, 9 |
| The key's mark was taken off the issue | The local record still names the issue. Offers nothing until the mark is put back | 1, 9 |
| An open issue has the same title and no key | Offers nothing: it may be an earlier attempt | 3 |
| The local record cannot be read, or names another issue than GitHub shows | Offers nothing | 2 |

**Where it can still go wrong** (criterion 9 asks for the limit to be stated):

- GitHub has no "create only if it is not there". Two runs with two state folders could make the same key at once.
- If a request to make the issue went through, its answer was lost, and GitHub's list stays behind for longer than
  anyone waits, a person who confirms past the capital warning makes a second issue. The tool warns. It cannot know.
- If the mark is taken off and the local record is lost, only the same-title rule stands in the way.

## The acceptance criteria

| # | Criterion | Where it is shown |
|---|---|---|
| 1 | Each write carries a stable key, stored on the issue | `logs/partial-run.txt`: issue 5 read back with the key as the last line of its text. `logs/preview.txt` shows the mark word for word |
| 2 | After an interruption the rerun looks for the key and for each step's result before acting | `logs/partial-run.txt`, the resume: the whole list read, issue 5 found by its key, and a read before each write. `logs/records-check.txt`, "THE RERUN READ BEFORE EACH WRITE" |
| 3 | Only the missing steps are performed, and no second issue | `logs/partial-run.txt`: "Step 1 of 3 (the issue): NOT SENT". Two writes, both to issue 5. One issue carries the key afterwards |
| 4 | The preview shows the repository and the exact changes, and nothing is written before confirmation | `logs/preview.txt`: 8 requests, all GET. The snapshot after four refused confirmations is the first one's |
| 5 | The preview records permission and duplicate checks, or says where GitHub cannot | `logs/preview.txt`: the account's rights, issues with the key (none), issues with the title (none), and "Where GitHub cannot check" |
| 6 | Only a repository on an explicit sandbox allowlist | `logs/confirmation.txt`: refused at preview and at confirmation with an allowlist that lists none |
| 7 | Confirmation tied to the fingerprint; refused when missing or different; expires | `logs/confirmation.txt`: the approved run names the preview's fingerprint, and the four refusals |
| 8 | The result record: repository, number, identifier, timestamp, confirmer | `participant/context/github/results/idempotent-write.md` |
| 9 | A rerun makes no duplicate, repeated or conflicting change, or states the limit | `logs/rerun.txt`: three reruns, no write. The limits are in the section above |

In criterion 7 the expired confirmation is shown with a test clock, not by waiting sixteen minutes. In criterion 8
the confirmer is the fixed words "the participant" and the account is "[the token's account]": no name is handed in.

## Where the important artifacts are

- The design: `participant/context/github/idempotent/design.md`
- The tool: `participant/skills/github-idempotent-write/write.py`, with `SKILL.md`, `fake_github.py`, `tests/`
- The result record: `participant/context/github/results/idempotent-write.md`
- The four required logs, in `participant/evidence/github-idempotent-write/attempt-001/logs/`:
  `partial-run.txt`, `preview.txt`, `confirmation.txt`, `rerun.txt`
- In `participant/evidence/github-idempotent-write/github-attempt-014/logs/`:
  - `live-run-summary.txt` and `live-01` to `live-16`: each step of the real run, as saved
  - `records-check.txt`: 42 checks of those files
  - `made-up-run.txt`: every interruption, on a made-up GitHub, 36 checks
  - `tests.txt`, `planted-bugs.txt`, `altered-records.txt`, `altered-carried-on.txt`
  - `independent-read.txt`: what the two AI readers found, and what was changed
- The scripts: `participant/evidence/github-idempotent-write/github-attempt-014/scripts/`

## Stretch goals

- **Interrupt the write at every step.** On the made-up GitHub, `logs/made-up-run.txt` part 2: stopped after the
  issue, stopped after the labels, each step refused, and each step's answer lost, both when the write had happened
  and when it had not. After each, the same request run again ends with one issue, its labels and one comment. On
  the real GitHub only the stop after the issue was made.
- **The key survives a manual edit.** `logs/made-up-run.txt` part 4, on the made-up GitHub only. With a line added
  and the title changed by hand, the key is still found, no second issue is made, and the tool stops because the
  issue is no longer what the request asks. An edit nobody sees (line ends, spaces) is taken as the same issue.

## How to reproduce the behavior

From the `participant` folder. None of these touch the real GitHub.

```
(cd skills/github-idempotent-write && python3 -B -m unittest discover -s tests)
python3 -B evidence/github-idempotent-write/github-attempt-014/scripts/record_evidence.py
python3 -B evidence/github-idempotent-write/github-attempt-014/scripts/planted_bugs.py
python3 -B evidence/github-idempotent-write/github-attempt-014/scripts/live_run.py --rehearse
python3 -B evidence/github-idempotent-write/github-attempt-014/scripts/altered_records.py
python3 -B evidence/github-idempotent-write/github-attempt-014/scripts/altered_carried_on.py
python3 -B evidence/github-idempotent-write/github-attempt-014/scripts/assemble_records.py
```

The last one checks the saved files of the real run again. The real run itself cannot be repeated: the issue is made.
A new one would need a new key, a sandbox repository on an allowlist file, and a token in `GITHUB_TOKEN`.

## What was tested or validated

- **67 tests** pass, on the made-up GitHub (`logs/tests.txt`).
- **116 planted bugs**, each a small wrong change to the tool: the tests catch all 116 (`logs/planted-bugs.txt`).
  It is a list somebody chose.
- **36 checks** of the made-up record pass. They read the made-up GitHub's own file of what it received.
- **42 checks** of the real run's records pass. They compare the saved files with each other and with what the
  checking script expects. They do not read GitHub.
- **80 and 11 false changes** to rehearsal records are each noticed by those checks.
- **I looked at the repository in my browser** and answered yes: one issue with the title, two labels, one comment.
- **The secret scanner** found nothing in the files handed in.

## The real run stopped at step 11

Step 10 made the issue. Step 11 confirms an old preview that was never used, and should be refused. It was refused,
with exit status 1, and sent only reads. But two seconds after the issue was made, GitHub's list of issues did not
show it yet, while the issue read alone carried the key. The tool said "GitHub's answers do not agree" and offered
nothing. My script expected the words "the steps are not as the preview showed", and stopped.

The assistant then added a `--carry-on` mode to the run's script and rehearsed it on the made-up GitHub with the list
made to be behind. I ran it about three minutes later. Steps 12 to 16 ended as expected. Steps 1 to 11 were not run
again, and their saved output was not changed. The record keeps "As expected: NO" for step 11. Two checks of the
records were changed to accept that one shape. The tool was not changed: its checksum in the record is the checksum
of the tool handed in.

So the script and two checks were changed after their author saw them fail. Nobody independent has read them since.

## What the two readers found

Two AI sessions read the work before the real run, each on its own copy. Reader 1 found that a run killed as its
request left could lead to a second issue with no warning, and the same for the comment. Reader 2 found that the
checks of the records missed several false changes and that the design note said more than the tool did. All of it
was corrected before the real run. Neither reader saw the corrected version. `logs/independent-read.txt` has it all.

## Remaining limitations

- **The interruption was staged,** and came after a step that had been read back. A real failure mid-request was
  shown on the made-up GitHub only.
- **GitHub's list was behind once in this one run.** How long it can stay behind is not known. The tool waits six
  seconds after a lost answer.
- **The capital warning is only words.** A person can confirm past it and make a second issue.
- **Two state folders** can make the same key at the same moment.
- **The mark can be removed** by anyone who can edit the issue.
- **A repository of 1000 issues or more is refused.** The sandbox has five.
- **A plain refusal from GitHub is believed** to mean nothing was written.
- **The records could be rewritten whole** by someone set on it. What ties them to GitHub is issue 5 itself.
- **Fingerprints are checksums, not secrets.** That a person read the preview is not checked. I typed one in 5
  seconds.
- **The made-up GitHub is the assistant's idea of GitHub.** It did not have a list that lags until it was told to.
- **The test issue stays open** in the sandbox. It can be closed by hand.

## Reflection

*What is the safest action when you do not know whether a write happened?*

Stop, and look. Not send it again.

I would have guessed "retry". That is what makes two issues. A lost answer does not mean the write was lost. So the
safe move is to read what is there, by something I put there myself, the key. If it is there, carry on from it. If
it is not there, that still does not prove it never happened. It can be late.

I saw that for real. Two seconds after my issue was made, GitHub's own list did not show it. The tool stopped and
said the answers did not agree. The script around it was the thing that was wrong. That is the right way round.

The part I did not expect is that stopping has to be planned before the write, not after. The note "I am about to
send this" has to be on disk before the request leaves. Otherwise a run that dies at the wrong moment leaves no
trace, and the next run sees nothing and makes a second one in good faith.

And in the end a person decides. The tool can say "this might already exist, look first". It cannot look for me.
I typed one fingerprint after five seconds, so I know how easy that is to skip.

## Sensitive values

No token, password or key is in any file handed in. The token was set in my own terminal and was never typed to the
assistant. The saved output of each real step was searched for it by the tool. The repository's owner is written
`[owner]` and the account `[the token's account]`. The checks searched every saved file for the owner's name. The
request, the allowlist and the state folder hold that name and are in `local-data/`, which Git ignores. The issue's
title, text and comment are fixed test words. The issue's and the comment's ids at GitHub are in the records.
