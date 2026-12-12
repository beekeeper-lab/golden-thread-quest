# Proof · trello-verify-connection

Attempt: `trello-attempt-017`

## How this was made

The participant made four decisions: that the denied run on the real Trello asks for an invented board id, with a
board that exists and is refused shown against a made-up Trello; three outcomes, usable, usable with warnings and not
usable, each with its own exit code, where a warning is never counted as a pass; that every board the token reaches
is listed by its id and nothing else about it is saved; and that the tool is built so that it cannot write, with the
output and every address searched for the key and the token. The participant ran the real, read-only sequence in
their own terminal, with their own key and token, twice, and answered whether the number of boards matched.

An AI assistant (Claude) wrote the tool, the made-up Trello, the tests, the scripts, the notes and this file. Two
further AI sessions read the work before the real Trello was asked anything. No person other than the participant has
read it. The assistant never had the key or the token and ran nothing against the real Trello.

**One thing was changed after the participant decided, on a reader's finding, and the participant was told before the
real run:** a token that expires soon has an exit code of its own, 4. See "How the check would reveal a token that
expires next week".

## The short version

- **The connection works, with five warnings.** My real token never expires, and it may write to boards, to my
  account and to workspaces. For a check that only reads, that is much more than it needs.
- **The member was read from the connection.** My id, username and name were shown on my screen and are not saved.
- **19 boards are listed by id:** 10 open, 9 closed. I counted 10 open boards in Trello and answered yes.
- **A board it cannot reach is INACCESSIBLE, never empty.** An invented board id got 404 from Trello, and the tool
  reported it as inaccessible, with no count of lists or cards.
- **It only reads.** The three steps of the run sent 4, 1 and 3 requests, every one a GET. The tool has no code that
  sends anything else.
- **The first real run stopped, and it was right to.** I had been pointed at a file that also listed a made-up
  board. See below.

## How the check would reveal a token that expires next week

This is what the quest asks this file to explain (criterion 2).

**It reads the expiry from Trello.** The token has a record of its own at Trello, which says when it expires. The
check reads that record and prints the date and the whole days left.

**It warns, and it stops a job.** If the days left are fewer than 14, the check ends
`USABLE, WITH WARNINGS`, names the date and the days, and ends with **exit code 4**. A job that carries on only at 0
stops. So does a job that has learned to carry on at 3.

**Why 4 and not 3.** I had decided on one code, 3, for every warning. A reader showed what is wrong with that. An
ordinary Trello token always carries some warning that never goes away, so a real connection always ends with 3, and
a job would be told to accept 3. Then "expires in two days" would look like every other night. That is the story the
quest begins with. The expiry is the one warning that turns into a failure by itself, so it has a code nothing else
uses.

**After it expires.** Trello answers 401 to the first request. The check ends `NOT USABLE`, exit code 1, and asks for
nothing else. No board is read, so none can be reported as empty (criterion 4).

**Where it is shown.** My real token never expires, so the real run cannot show this. It is shown against the made-up
Trello, in `logs/made-up-run.txt` part 2: a token set to expire in six days gives exit code 4 and "THE TOKEN EXPIRES
IN 6 DAYS"; with another warning beside it, still 4; with twenty days left, 3; and a week on, by the test clock,
`NOT USABLE`. The tests hold the clock still and try 13 days 23:59:59, 14 days exactly, 12 hours and 0 seconds.

**What it takes.** Somebody has to run the check, and the job has to look at the exit code. The check notices
nothing on its own.

## The acceptance criteria

| # | Criterion | Where it is shown |
| --- | --- | --- |
| 1 | The member is read from the connection, not typed in | `logs/verify-run.txt`: "THE MEMBER THIS CONNECTION ACTS AS, read from Trello (GET /members/me)", and that request in the list. The saved copy gives a code, not the id or the name |
| 2 | The token's scope and expiry are reported | `logs/verify-run.txt`: read and write for boards, the account and workspaces; when it was made; "Expires: NEVER". Days until expiry: `logs/made-up-run.txt` part 2 |
| 3 | The reachable boards are listed by stable identifier | `logs/verify-run.txt`: 19 board ids, each open or closed, each expected or not. These are the boards the member is a member of |
| 4 | A board outside scope is reported as inaccessible, not as empty | `logs/denied-run.txt`: "INACCESSIBLE. Trello answered 404. NOTHING WAS READ. THIS IS NOT AN EMPTY BOARD." Beside it, a reachable board with its counts. A board that exists and is refused (401), and a really empty one: `made-up-run.txt` part 4 |
| 5 | No write operation is attempted | Each step lists its requests: 4, 1 and 3, every one a GET. The tool has one way to send a request. A test reads every request built for a real connection |
| 6 | The key and token appear in no output or saved URL | Each step ends with the tool's search of its output and of the addresses it built, finding neither. `logs/records-check.txt`: a second look, which does not know the two values, for anything shaped like one |
| 7 | The notes say what the check does not prove | `participant/context/trello/verify-notes.md`, first part: seven things |

## Where the important artifacts are

- The two records: `logs/verify-run.txt` and `logs/denied-run.txt`. Put together by `scripts/assemble_records.py` from
  the real run's own files, `logs/live-01-…` to `logs/live-03-…` and `logs/live-run-summary.txt`.
- The notes: `participant/context/trello/verify-notes.md`.
- What was checked across the saved files: `logs/records-check.txt`.
- The first real run, which stopped: `logs/first-real-run-check.txt` and `logs/first-real-run-summary.txt`.
- The board the connection is meant to reach: `participant/context/trello/verify-expected.json`.
- The tool: `participant/skills/trello-verify-connection/verify.py`. Notes for an agent: `SKILL.md`. The made-up
  Trello: `fake_trello.py`. The tests: `tests/test_verify.py`.
- The run against the made-up Trello: `logs/made-up-run.txt`. Made by `scripts/record_evidence.py`.
- `logs/tests.txt`, `logs/planted-bugs.txt`, `logs/independent-read.txt`.

## Stretch goals

- **Report days until the token expires.** Done: whole days, counted from the moment of the check, in UTC. Shown on
  the made-up Trello, because my real token has no expiry.
- **List the permissions the token should not have.** Done. The real run lists three: write on boards, write on my
  account, write on workspaces. Each is a warning. That the token is for every one of my boards is noted and is not a
  warning, because Trello's ordinary tokens cannot be narrowed.

## How to reproduce the behavior

From the `participant` folder. None of these touches the real Trello.

```
cd skills/trello-verify-connection && python3 -B -m unittest discover -s tests
python3 -B evidence/trello-verify-connection/trello-attempt-017/scripts/record_evidence.py
python3 -B evidence/trello-verify-connection/trello-attempt-017/scripts/planted_bugs.py
python3 -B evidence/trello-verify-connection/trello-attempt-017/scripts/live_run.py --rehearse
```

The real run is `live_run.py` with no option, by a person with their own key and token set in their terminal.

## What was tested or validated

- **28 tests pass** (`logs/tests.txt`), against the made-up Trello and a stand-in for the network.
- **The made-up record passes 15 checks.**
- **The real run: three steps, each ended as expected.** The checksum of the tool that ran is the one handed in.
- **The assembled records pass 11 checks** (`logs/records-check.txt`) that read the saved files.
- **84 of 84 planted bugs were caught by the tests** (`logs/planted-bugs.txt`). A list somebody chose, not a
  measure.

## The first real run stopped

I ran the sequence twice. The first time it stopped at its first step:
`NOT USABLE. THE EXPECTED BOARD … IS NOT AMONG THE BOARDS THIS MEMBER IS A MEMBER OF. It is not reported as empty: it
was not read.`

The tool was right. The assistant had pointed the run at my sandbox allowlist, as the list of boards the connection
should reach. That file lists my real sandbox board and a made-up board id left over from an earlier quest. The
check looked for both, and the made-up one is not mine. The run was then pointed at a file that lists the one real
board, and I ran it again. The tool was not changed in between.

I count this as evidence and not as a slip to hide. It is the quest's own case, on the real Trello: a board the
connection was expected to reach and could not, reported as missing and not as an empty board.

## What the real run can and cannot show

- **"Only reads were sent" is the tool's own list.** Nothing outside the tool watched what it sent.
- **The denied board does not exist.** My token reaches every board of mine, so there is no real board it is refused.
- **It cannot show an expiry warning.** My token never expires.
- **The one thing that did not come from the tool** is my yes, that 10 is the number of open boards I see in Trello.
- **Board ids are saved, of all 19 of my boards.** I chose that. They name nothing, and they do say how many I have.

## What the two readers found

Full account: `logs/independent-read.txt`. Neither reader saw the corrected version.

- **Neither could get a wrong board state, a write or a saved secret out of the tool.**
- **Exit code 0 could not be reached with a real token,** so the expiry warning could not be told apart. Fixed: 4.
- **A token record with the expiry left out was read as "never".** Fixed: not usable.
- **Odd permission values were read as "may not write".** Fixed: anything unclear is not usable.
- **The check for a token in the saved files knew only one form of token.** Rebuilt.
- **The real connection's refusal path had no test.** It has several now.
- **The second reader planted 56 bugs and the tests missed 34,** nineteen of them real gaps. Tests went from 23 to 28.

## Remaining limitations

- **It notices nothing unless it is run,** and a job has to stop on its exit code.
- **The list of boards is the member's own boards.** One seen only through a workspace is not listed.
- **What the token may do is Trello's word.** No write is tried.
- **Trello does not say why a board is refused.** "Does not exist" and "not allowed" look the same.
- **One address holds the token,** the one that reads the token's record. Trello's API requires it. It is never shown
  or saved, and it is the one address the search leaves out.
- **Which member it was cannot be told from the saved files.**
- **A check made by another script found the tool's own checksum and called it a possible token.** Corrected, and
  said in that check's own sentence.
- **The readers are AI sessions of the same make as the assistant.**

## Reflection

*Which would you rather have, a token that expires in a day or one that never does, and why?*

The one that expires in a day, and I say that as the owner of the other kind. The check told me my real token never
expires and can write to my boards, my account and my workspaces. Trello's record says it was made three days
before the check. A token that never expires asks nothing of me, which is exactly the problem. Nothing will ever
remind me that it exists. If it leaked today, it would still work next year, and the first sign would be
something changing on a board that I did not change. A token that expires in a day is a nuisance. Things break
tomorrow, and I have to make a new one. But they break loudly, at a time I can predict, and the worst that a leak
can do is over by tomorrow night. The quest's story is the one case where the short token looks worse: it expired
and a job quietly read nothing for a week. That was never the token's fault. It was the job taking "nothing" for an
answer. With a check that says NOT USABLE and stops, an expiry is just an appointment. What I learned from the run
was smaller and more useful than the question: I could not have said, before I ran this, what my own token was
allowed to do. I would take the day. In practice I would take thirty days and a check that starts warning at
fourteen.

## Sensitive values

No key, token, password, personal name, email address or home-folder path is in this file or in any file of the
hand-in. The key and the token were set by me in my own terminal and were never given to the assistant. My member
id, username and name were shown on my screen and are not saved: the saved record gives a short code. No name of a
board, list or card was asked of Trello. The ids of my 19 boards are saved, by my decision. Every member, board and
token in the tests and in `made-up-run.txt` is made up.
