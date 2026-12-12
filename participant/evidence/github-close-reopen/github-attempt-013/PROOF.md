# Proof · github-close-reopen

Attempt: `github-attempt-013`

## How this was made

The participant made four decisions: that the real run closes one sandbox issue as "not planned" and reopens it, so
the issue ends as it began; which reasons are allowed, and what each needs; that the reason is written in three
places (GitHub's own field, a comment on the issue, a local audit log) and that no account is named in what is handed
in; and the safety rules: a preview and a confirmation tied to it, fifteen minutes, three changes in ten minutes, and
no close while a pull request is linked.

An AI assistant (Claude) suggested those options, and wrote the tool, a made-up GitHub, the tests, the scripts and
this file. Two further AI sessions read the work before the real run. The participant ran the real sequence once, in
their own terminal, read the two previews and typed their fingerprints. No person other than the participant has read
any of it.

## The short version

- **One real issue was closed and reopened.** Issue 4 of the sandbox repository: closed as "not planned" at 02:12:08
  UTC on 2026-12-01, reopened as "closed in error" at 02:12:32. It ends open, with two new comments.
- **The audit log has two entries,** one for each, with the reason, a note, the time, the state and reason read back,
  and the ids of the comment and of GitHub's own event.
- **A change with no reason was refused** before GitHub was asked anything. So was the reason "stale".
- **Nothing was written before a fingerprint was typed.** Four confirmations that should be refused were refused,
  and the repository's snapshot was the same after them.
- **Run again, it wrote nothing:** no second comment, no second change, no third audit entry.
- **Only two of the six reasons were sent to the real GitHub.** The other four are shown on a made-up GitHub.
- **I typed each fingerprint 5 and 4 seconds after its preview appeared.** That is recorded, and it is not reading.
- **Two of my record checks were corrected after the real run.** They were wrong about the run, not the run about
  them. See "What was tested".

## How the allowed reasons were chosen

This is what the quest asks this file to explain (criteria 1 and 2).

| Action | Reason | It needs | GitHub's field is set to |
| --- | --- | --- | --- |
| close | completed | a note saying what completed it | `completed` |
| close | not planned | a note saying why | `not_planned` |
| close | duplicate | the other issue's number: open, same repository, an issue, not this one | `duplicate` |
| reopen | not fixed | a note. Only for an issue closed as completed | `reopened` |
| reopen | closed in error | a note | `reopened` |
| reopen | new information | a note | `reopened` |

- **The three reasons to close are the three GitHub itself records.** I did not invent a fourth, so nothing has to
  be translated and the audit log cannot say one thing while GitHub shows another.
- **"Stale", "won't fix" and "cleanup" are not on the list.** Each is "not planned" with the why left out. The why
  is the note, and the note is required.
- **A duplicate must name an open issue.** A duplicate of a closed issue leaves nothing open that tracks the
  matter. A duplicate of nothing is a close with no reason.
- **GitHub has one word for a reopen.** The three reasons here say why, in the comment and the audit log. GitHub's
  field cannot tell them apart, so for a reopen the audit log and the comment are the only record of the reason.
- **"Not fixed" is only for an issue closed as completed.** An issue closed as not planned was never said to be
  fixed.
- **An issue already closed with another reason is refused.** Changing the reason on record is a second decision,
  and a person makes it by reopening.
- **One request, one issue.** A list is refused. The hint says a bulk close is a decision for a person, not a loop.

**What the list cannot do.** It checks that a reason was given, with what it needs. It cannot know the reason is
true. A note of real words that says nothing is accepted.

## The acceptance criteria

| # | Criterion | Where it is shown |
| --- | --- | --- |
| 1 | A reason from the allowed list is required | `attempt-001/logs/no-reason-run.txt`: no reason, and the reason "stale", each refused with 0 requests sent to GitHub. `participant/context/github/state/rules.md`. Made-up record part 2 |
| 2 | A duplicate close names the duplicate's number | `no-reason-run.txt`: a duplicate naming no issue is refused (real run, refused before GitHub is asked). Made-up record parts 1 and 3: closed as a duplicate of #2, the comment says so; a duplicate of itself, of a closed issue, of a pull request and of a missing issue are refused. **Not sent to the real GitHub** |
| 3 | Reason, actor and time are in the audit log | `participant/context/github/state/audit-log.md`: two entries. The actor is "[the token's account]", as GitHub gave it for the token, and is not named |
| 4 | The state read back matches the requested state | `confirmation.txt`: "the issue's state is closed, and closed was asked: yes", and the same for the reopen. The audit log's "state read back" and "reason read back". Records check: "THE STATE READ BACK MATCHES" |
| 5 | The preview shows the repository and exact changes, and nothing is written before confirmation | `attempt-001/logs/preview.txt`: the repository, the issue, the state now and asked, and the comment word for word. It lists its requests: all GETs. The snapshot after four refused confirmations is the first preview's |
| 6 | The preview records the permission and duplicate checks, or says where GitHub cannot | `preview.txt`: "Permission check", "Duplicate check", and "Where GitHub cannot check: its request to change an issue has no 'only if it is still open' condition" |
| 7 | Writes go only to a repository on the sandbox allowlist | `confirmation.txt`, refusal 4, and the preview with an empty allowlist: both refused, 0 requests. Made-up record part 3: another repository is refused. In the real run no second repository was named |
| 8 | The confirmation is tied to the preview's fingerprint, refused when missing or different, and expires | `confirmation.txt`: the fingerprint typed is the one the preview issued and the one the run names. Refusals 1 to 3: missing, a changed request, 16 minutes on a test clock. Limit: 15 minutes |
| 9 | The result record has repository, number, identifier, timestamp and confirmer | `participant/context/github/results/close-reopen.md`: `[owner]/gtq-sandbox`, issue 4, comment ids and GitHub's event ids, the times, "Confirmed by: the participant" |
| 10 | Running it again makes no duplicate, repeated or conflicting change | `attempt-001/logs/rerun.txt`: the same fingerprint again sends one GET; the same request again is NOTHING TO CHANGE; a preview made before the close is refused after it. The audit log still has two entries. Made-up record parts 6 and 7 |

## Where the important artifacts are

- The rules: `participant/context/github/state/rules.md`.
- The audit log: `participant/context/github/state/audit-log.md`.
- The result record: `participant/context/github/results/close-reopen.md`. The two files the tool saved are beside
  it, `close-reopen-1-closed.md` and `close-reopen-2-reopened.md`.
- The four records the quest names: `participant/evidence/github-close-reopen/attempt-001/logs/`.
- The tool: `participant/skills/github-close-reopen/state.py`. Notes for an agent: `SKILL.md`. The made-up GitHub:
  `fake_github.py`. The tests: `tests/test_state.py`.
- The saved output of each of the real run's 18 steps: `logs/live-NN-*.txt`, and `logs/live-run-summary.txt`.
- `logs/records-check.txt`, `logs/made-up-run.txt`, `logs/tests.txt`, `logs/planted-bugs.txt`,
  `logs/altered-records.txt`, `logs/independent-read.txt`.

## Stretch goals

- **Refuse to close an issue with an open linked pull request.** Done, on the made-up GitHub only: record part 4. A
  close is refused if an open pull request of the repository says it closes the issue, or a link was made by hand.
  The real issue had no pull request, so the real run shows only the line "0 pull requests refer to it".
- **Reopen with a comment explaining why.** Done, in the real run. Every reopen posts "Reopened: " with the reason
  and the note before it changes the state. The real one reads "Reopened: it was closed in error. The close was only
  a test for the close-reopen quest."

## How to reproduce the behavior

From the `participant` folder. None of these uses a network or a token.

```
cd skills/github-close-reopen && python3 -B -m unittest discover -s tests
python3 -B skills/github-close-reopen/state.py rules
python3 -B skills/github-close-reopen/state.py audit --audit context/github/state/audit-log.md
S=evidence/github-close-reopen/github-attempt-013/scripts
python3 -B $S/live_run.py --rehearse
python3 -B $S/record_evidence.py
python3 -B $S/planted_bugs.py
python3 -B $S/altered_records.py
```

The real run is `live_run.py` with no argument. It needs a sandbox repository, an allowlist file in a folder Git
ignores, and a token in the environment. It writes to GitHub, and a person runs it.

## What was tested or validated

- **61 tests pass** (`logs/tests.txt`), against the made-up GitHub.
- **The real run's 18 steps each ended as expected,** and I answered yes when asked whether the issue in my browser
  was open with the two new comments.
- **The records pass 43 checks** (`logs/records-check.txt`). They compare the saved files with each other. They do
  not read GitHub.
- **Those checks failed 4 times on the real run, and I changed the checks.** Two expected ALL DONE to be the last
  line, and a real run adds a line saying the output was searched for the token. Two were reading other quests'
  files and the made-up record. The saved output of the run was not changed. Nobody independent has read the
  corrected checks.
- **45 false changes to a rehearsal's files were each noticed by the checks,** and one honest change still passed
  (`logs/altered-records.txt`).
- **The made-up record passes 49 checks** (`logs/made-up-run.txt`). Most read the made-up GitHub's own file of what
  it received, not the tool's words.
- **113 of 113 planted bugs were caught by the tests** (`logs/planted-bugs.txt`). That is a list somebody chose, not
  a measure.

## What the two readers found

Full account: `logs/independent-read.txt`. Neither reader saw the corrected version.

- **Neither found a way to get a refused write sent,** or a private name in a saved file.
- **The same reopen previewed again was refused, with an untrue sentence.** The tool did not count its own comment,
  because it posts the comment before it changes the state. Fixed.
- **A comment could be posted twice** if GitHub's answers lagged. Fixed: answers that do not agree are refused.
- **ALL DONE was said when a pull request had been linked at the moment of the write.** Fixed: the read-back looks.
- **An honest real run would have failed a check,** if I had taken a minute to read the preview. Fixed before the
  run.
- **About thirty of fifty false changes to the records went unnoticed.** The checks were rebuilt, and the 45 now in
  `altered_records.py` are noticed.
- **An audit entry could be lost** when two runs wrote at once, or when the log's folder could not be written.
  Fixed.
- **The second reader planted 55 bugs and the tests missed 14.** Six have tests now. Eight do not.

## Remaining limitations

- **Four of the six reasons were not sent to the real GitHub.** Above all "duplicate": I do not know that the real
  GitHub takes it. If it does not, the comment is posted, the issue stays open, and the tool says so with exit
  code 2.
- **The actor and the confirmer are fixed words.** The audit log says "[the token's account]" and "the participant".
  It does not say who. That was my choice, to hand in no account's name, and it makes the log weaker as a record.
- **Two writes are not one.** The comment is posted, then the state is changed. Between them the tool reads the
  issue and its comments again, and a change in the instant after that read is not stopped. GitHub has no "only if
  unchanged" condition.
- **That GitHub holds what the tool says is the tool's word and mine.** The closed state between the two changes was
  seen by the tool only. I saw the end.
- **The expiry is shown with a test clock,** not by waiting sixteen minutes.
- **The linked pull request check sees only what the issue's history records.** Not a pull request in another
  repository, nor one that mentions the issue without a closing word.
- **The audit log's checksums show a change to an earlier entry.** They do not show entries removed from the end, or
  the whole file written again by someone who knows how.
- **A fingerprint is a checksum, not a secret.** Nothing checks that a person read the preview. The record shows I
  typed mine within seconds.
- **A run that stops after the close cannot be picked up.** The issue would be reopened by hand.
- **Eight bugs a reader planted have no test.** They are listed in `logs/independent-read.txt`.
- **The readers are AI sessions of the same make as the assistant.** Their agreeing is weaker than people agreeing.

## Reflection

*Which reason would you most want a second person to approve?*

Duplicate. It is the only reason that makes a claim about two issues at once, and the tool can check almost none
of it. It checks that the other issue exists, is open, is in the same repository and is not a pull request. It
cannot check that the two are about the same thing, and that is the whole claim. If I am wrong, the person who
reported the closed one is told their problem is tracked somewhere it is not, and they stop watching. Nothing fails
and nothing reads back wrong, because the state is exactly what I asked for. "Completed" is a close second, since
it tells someone their problem is fixed, but there is usually a change to point at, and "not fixed" exists so they
can say otherwise. "Not planned" is at least honest about what it is. There is a second thing about duplicate that
is particular to my work here: it is the one reason I never sent to the real GitHub. I closed my one real issue as
"not planned" because that was the safest to undo, so the reason I trust least is also the one I have tested least.
I should also say that I typed each fingerprint four or five seconds after the preview came up. It was
a test issue of my own and the script had told me what was coming, but that is not the same as reading it. A
second person approving a duplicate would be doing the reading the tool cannot do and that I, on that evidence, do
not reliably do either.

## Sensitive values

No key, token, password, real person's name, email address, account name or id, or home-folder path is in this file
or in any file of the hand-in. The repository is written `[owner]/gtq-sandbox`: the owner's name is left out, and so
is the repository's id. The account is written "[the token's account]". The issue's title is saved as a length only.
The request files and the allowlist, which hold the owner's name, are in `local-data/`, which Git ignores. The two
notes published on the issue are fixed words written for this quest. The token was typed by the participant into
their own terminal and was never shown to the assistant. Every name in the made-up record and the tests is made up.
