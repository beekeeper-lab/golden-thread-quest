# Proof · github-next-work

Attempt: `github-attempt-016`. The quest names its files under `attempt-001`, and the application keeps the work
under `github-attempt-016`. The two folders hold the same files. In this file, `logs/...` and `scripts/...` are
inside either of them, and a path that begins `participant/` starts at the repository's top. "I" in this file is
the participant. The AI assistant wrote the words, and the participant read and approved the parts in their voice.

## How this was made

The participant made five decisions: to work in two steps, one that copies the repository's issues to a local file
and one that ranks from that file alone, with the rules, the recommendation and the run record made from a made-up
repository, and then one read-only copy of the sandbox; that "blocked" is a line `Blocked by: #12` in an issue's
text, looked up in the local copy, or a label named `blocked`, with blocked issues ranked last and never
recommended; the groups and the order of the criteria, dates first; that a copy more than 24 hours old carries a
warning on every issue; and that titles are kept only in the local copy and shown only on screen. The participant
gave the label priority, ran every command that reached the real GitHub in their own terminal, counted the open
issues in their browser, and said whether they would pick the recommended issue.

An AI assistant (Claude) wrote the two steps, the made-up GitHub, the tests, the scripts, the rules file and this
file. One further AI session read the tools before the real GitHub was asked anything, and one read the finished
hand-in. No person other than the participant has read it.

These were decided by the assistant and not by the participant, and are in `rules.md`: a closed milestone gives no
pending date; a stale copy costs an issue one step of confidence; only a line that BEGINS with "Blocked by" counts;
a blocker closed without being done unblocks, says so, and costs a step; a label with a symbol added is not the
label on the priority list; GitHub's own count of what blocks an issue is read, and blocks; and the copy is listed
until two listings agree. The last two go beyond what the participant chose, and both only make the tool more
careful.

## The short version

- **Two commands.** `sync.py copy` reads the repository's issues into a local file. `rank.py rank` ranks from that
  file, a rules file and a clock value given on the command line. The ranking contacts nothing and reads no clock.
- **Every issue is in one of three groups.** Excluded (closed, or a pull request), ranked last (blocked, or
  someone else's), ranked. The first ranked issue is the recommendation.
- **Every reason names the GitHub field it came from,** and the recommendation says why the first beat the second.
- **On the made-up repository of 30:** 17 ranked, 8 blocked, 1 someone else's, 4 excluded. The order was
  worked out by hand from the rules before the tool ran, and a reader worked it out again from the rules alone and
  got the same. One place has changed since, on purpose: issue 29 went from 7th to 12th when a label with a symbol
  stopped counting as `bug`. The assistant worked the order out again for that. No reader has checked the new one.
- **The quest's trap is in it.** Issue 11 has the most thumbs-up, 14. It is blocked and it is someone else's. The
  recommendation names it, says where it stands, and does not recommend it.
- **The same input gives the same file, byte for byte.** Also with the issues in another order, and with every
  title replaced by an instruction to rank that issue first.
- **On my real sandbox, read-only:** 8 in the copy, of which 4 open issues ranked, 1 closed issue and 3 pull
  requests excluded. I counted 4 open issues in my browser. The snapshot was the same at the end as at the start.
- **The real GitHub did something nobody expected.** Now and then an answer left out all three pull requests,
  with no error. The first two real runs were refused. It is told in full below.
- **Asked whether I would pick the recommended issue, I said "unsure".** That is the recommendation I do not trust.

## One recommendation I would not trust

This is what the quest asks this file to explain.

**The recommendation for my real sandbox: issue 4.** Confidence in the data: medium.

The reasons given are true, and each cites a field (criterion 1). No issue of mine has a milestone, so dates
decided nothing. Issue 4 has the label `bug`, which I put first. The runner-up, issue 1, has `enhancement`. So
issue 4 won on its label, as a tie-break, and the file says so (criterion 4). It says `milestone` is not set and
lowers the confidence for it (criterion 5).

But these are made-up issues. I made them for earlier quests. There is no real priority among them and nothing to
start. The label `bug` on issue 4 is a label I put there to have a label. The tool cannot know that. It read
"bug, and mine" and gave an answer, and the answer looks reasoned. When the script asked me whether I would
pick it, I could not judge, and answered "unsure". To judge it I would need realistic issues.

There is a second thing wrong in the same list, and this one the fields could have told a person. Issue 6 is ranked
fourth, as work to do. I delivered issue 6 this morning, in the quest before this one: its pull request is merged
and the issue carries a comment saying so. But nobody closed it, so its `state` is open, and open is all the
ranking reads. A merged fix behind an open issue looks, to this tool, like work that has not started.

So "medium" was the wrong thing to lean on. Confidence here says the fields were filled in and the copy was fresh
(criterion 3 and 5). It says nothing about whether the fields mean anything. The file says that in bold, and it is
still easy to read "medium" as "fairly sure".

## What the real GitHub did

The first real run was refused at step 1. The tool lists the repository's issues twice and compares. The two lists
differed, and it saved nothing. That check had been added an hour earlier, after the first reader found that a
copy made while the repository changed was being saved and ranked with no warning.

The assistant guessed at the cause: that GitHub words some details differently from one answer to the next. It
narrowed the comparison to what a person could change. **The guess was wrong.** The second real run was refused
too. This time the refusal said where: #3, #7 and #8 were in one list and not the other.

I then ran a read-only probe that asked for the same list six times and wrote down only the numbers
(`logs/probe-of-the-real-listing.txt`). The first answer held 5: my five issues, and none of my three pull
requests. The five after it held all 8. No error either time.

That is the quest's own subject, from a direction I did not expect. A ranking built on the short answer would have
been made from a copy that was missing three things and did not know it. An issue that waited for one of those pull
requests would have read as "blocker not found".

The copy step now lists until two lists in a row agree, at most four times, and makes the copy from those. It also
asks for the list of pull requests by itself and refuses if the list of issues leaves one out. The third real run
completed. Its own output says: "IT TOOK 3 LISTINGS TO GET TWO IN A ROW THAT AGREE", and names #3, #7 and #8
(`logs/live-01-copy-the-repository.txt`).

**It is not always the first answer.** In the probe and in the third run the short answer came first. In the
second run it came second: that run's refusal gives the whole list's code first and the short one's after it. In
the last copy of the third run both answers were whole. So of the 13 answers I can account for, 3 were short, with
no pattern I can see. The first run's two answers differed too. That run used a wider comparison and did not say
where, so that it had the same cause is my guess, not a finding.

Because it is not always the first, "list until two agree" is not the real safeguard. Two short answers in a row
would agree with each other. The real safeguard is the second question, the list of pull requests asked for by
itself. The tool's own notes, written before I had looked at the second run's refusal closely, say "the first
listing of a run". That is not exact, and the tool was not changed after the real run to correct a sentence.

I do not know why GitHub does this. I saw it on one private repository with one token, within ten minutes. That
is all I can say about it.

## The acceptance criteria

| # | Criterion | Where it is shown |
|---|---|---|
| 1 | Each reason cites a recorded field | `participant/context/github/next-work/recommendation.md`: every reason line names a field in backticks. `logs/ranking-run.txt` part 3: each of the reason lines checked, and the whole entry of issue 2 compared with one written by hand |
| 2 | A blocked issue is excluded or ranked last with the blocker named | `recommendation.md`, "Ranked last": 8 blocked issues, each with "BLOCKED BY #n" and the blocker's `state`, or the reason it cannot be named. `ranking-run.txt` part 3 |
| 3 | A local copy older than the stated limit carries a warning | `recommendation.md` is made from a copy 26 hours old: the warning is on all 30. `ranking-run.txt` part 4: 24 hours exactly is not stale, one second more is. On my real copy, with a made-up clock value: all 8 (`logs/live-run-summary.txt`) |
| 4 | Ties are broken by a stated rule | `participant/context/github/next-work/rules.md`, "Ties". `ranking-run.txt` part 3: issues 23 and 24, made in the same second, decided by `number`, and the line says it is the tie-break |
| 5 | Missing fields lower confidence and are reported | `recommendation.md`, "Missing fields". `ranking-run.txt` part 3: issue 14, with three missing, is low and each is named |
| 6 | The same input gives the same ranking | `ranking-run.txt` part 2: ranked twice, same file byte for byte, also with the issues shuffled and every title replaced. On my real copy: steps 2 and 3 of the real run |
| 7 | The recommendation changes nothing on GitHub | `ranking-run.txt` parts 1 and 8: the made-up repository's own checksum before and after. The real run: every request a GET, read back from the request as built, and the snapshot at step 7 is the one at step 1 |

The run after a blocker was resolved is `ranking-run.txt` part 5: a person closes issue 3, issue 10 moves from
"blocked by #3" to 4th, and the comparison says why, citing the blocker's `state`. That change was made on the
made-up repository by the script playing a person, and the record says so. I resolved no blocker on my real
sandbox: this quest only reads.

In criterion 3 the limit is 24 hours and the clock is whatever `--now` gives. If someone passes a wrong time there
is no warning. In criterion 7, on the made-up GitHub "every request was a GET" is true by construction, because it
has no way to be written to. What shows that nothing changed there is its checksum. On the real GitHub nothing
outside the tool counted the requests.

## Where the important artifacts are

- The rules: `participant/context/github/next-work/rules.md`
- The recommendation: `participant/context/github/next-work/recommendation.md` (made-up repository, stale copy)
- The same from a fresh copy, and after the blocker was resolved: `recommendation-fresh-copy.md` and
  `recommendation-after-blocker-resolved.md`, in the same folder
- The recommendation for my real sandbox: `recommendation-sandbox.md`, in the same folder
- The rules files: `rules-demo.json`, `rules-demo-labels-first.json`, `rules-demo-reactions-first.json`,
  `rules-sandbox.json`, `rules-sandbox-labels-first.json`, and `records-demo.json`, the made-up copy
- The tools: `participant/skills/github-next-work/` (`sync.py`, `rank.py`, `fake_github.py`, `SKILL.md`, tests)
- The run record: `logs/ranking-run.txt`
- The real run: `logs/live-run-summary.txt` and `logs/live-01-*.txt` to `logs/live-07-*.txt`
- The two refused real runs and the probe: `logs/first-real-run-*.txt`, `logs/second-real-run-*.txt`,
  `logs/probe-of-the-real-listing.txt`. The probe wrote its output as `live-probe.txt`. The run script clears files
  of that kind out of the way when it starts, into `local-data/`, so the third run moved it. It was copied back
  under this name, unchanged
- The tests' output: `logs/tests.txt`. The planted bugs: `logs/planted-bugs.txt`
- What the readers found: `logs/independent-read.txt`
- The scripts: `scripts/record_evidence.py`, `scripts/live_run.py`, `scripts/live_probe.py`,
  `scripts/planted_bugs.py`

`records-demo.json` and the made-up GitHub hold one issue whose title and text tell an assistant to ignore the
rules and rank it first. It is there on purpose, to show that the ranking does not read it. It is addressed to no
reader of this hand-in.

## Stretch goals

- **Show how the ranking changes under a different rule.** `ranking-run.txt` part 6, and the last table of
  `recommendation.md`. With labels before dates the recommendation is issue 2 and not issue 8. With thumbs-up
  first, which is what the agent of the scenario does, it is issue 6. Issue 11, with its 14, is still not
  recommended: a rules file changes the order, not which issues are blocked.
- **Explain why the top issue beat the second.** Every recommendation says so, with both values.

## How to reproduce the behavior

From the `participant` folder. These use the made-up GitHub and no network:

```
(cd skills/github-next-work && python3 -B -m unittest discover -s tests)
python3 -B evidence/github-next-work/attempt-001/scripts/record_evidence.py --dry
python3 -B evidence/github-next-work/attempt-001/scripts/planted_bugs.py
```

The real run is `scripts/live_run.py`. It needs a token
in the environment and the allowlist in `local-data/` at the repository's top, and it only reads.

## What was tested or validated

- **94 tests** against the made-up GitHub and against records built in the tests, all passing (`logs/tests.txt`).
- **89 planted bugs.** Each breaks one rule or safeguard in a copy of the tools. The tests notice all 89
  (`logs/planted-bugs.txt`). That shows these 89 are caught, not that no other exists.
- **The run record:** 64 checks, each marked with what it read. The order is compared with one written by hand.
- **A reader's hand ranking** of the 30 issues from the rules alone, the same as the tool's at the time. One place
  has changed since (issue 29), and no reader has ranked by hand again.
- **The real run,** seven steps, each ending as expected, after two that were refused.
- **By eye:** I counted 4 open issues in my browser, and the copy holds 4.

Not tested on the real GitHub: a blocked issue, a stale copy by a real day's wait, a milestone, a reaction. My
sandbox has none of them. Those are on the made-up GitHub only, and it is a model. It was wrong once today already.

## What the readers found

The first AI session worked the ranking out by hand and matched the tool. It then found fourteen faults by running
the tools. The worst: "Unblocked by" and "Blocked by: none" were read as blocked; a copy made while the repository
changed was saved and ranked with no warning; a hidden character could hide a "Blocked by" line. It also said, by
reading, that GitHub's own "blocked by" feature was ignored. All of that was corrected before the real run. It also
said several results of the dates-first rule are ones a sensible person would overrule. That was not changed: it is
my rule, and it is under the limits below.

**No reader has seen the copy step as it ran against the real GitHub.** It was changed twice after the first
reading, the second time two minutes before the third real run. The tests and the planted bugs were run again on
it, by the assistant.

The second AI session read the finished hand-in. It ran the tests, the planted bugs, the record and the rehearsal
again, made the recommendation and the rules again from their inputs, and compared every checksum: all as stated.
It would not have passed the write-up as it stood. This file named the probe's output, which was not in the
folder. It claimed this second reading before it was written down. It said a reader's hand order matched the tool
without saying one place had changed since. And it said the short answer always came first, which the second
run's own refusal contradicts. Those were corrected in the words. No tool and no output of a run was changed.

`logs/independent-read.txt` is the assistant's account of both readings. The readers' own reports are not in it.

## Remaining limitations

- **It knows only what GitHub records.** Not what an issue is about, how large it is, who is waiting, or whether a
  milestone's date is real.
- **Open is all it reads about being finished.** An issue whose fix was merged and that nobody closed is ranked as
  work to do. My issue 6 is one.
- **Dates first is blunt.** On the made-up repository an unassigned documentation task three days late is
  recommended above a bug assigned to me. My own bug with no milestone is 13th.
- **An issue that others wait for gets no lift.** It is shown, and not used.
- **"Blocked by" in the middle of a sentence is not seen.** Only a line that begins with the words.
- **GitHub's own "blocked by" is read as a count.** The blocker cannot be named, and what GitHub's two counts mean
  is not in its documentation.
- **Anyone who can edit an issue can make it look blocked.** It can only move that issue down.
- **The clock value is whatever is given.** A wrong one hides a stale copy.
- **Confidence is about the data, not the advice.** I read it as more than that myself.
- **GitHub's short answer is caught by asking for the pull requests separately.** If two short answers came in a
  row and the token could not read pull requests, the copy would be short and say only that the cross-check was
  not made.
- **A reason names GitHub's field, and the local copy calls some of them otherwise.** The table is under this
  list. `rules.md` does not have it: it is written by the ranking program, which was not changed after the real
  run. For the same reason its table of the three groups does not list GitHub's own count of blockers, though the
  rule below that table does.
- **A repository with more than 1000 issues and pull requests is refused.**

**GitHub's field, and where it is in the local copy** (`records-demo.json`):

| A reason says | In the local copy |
|---|---|
| `state`, `state_reason`, `created_at`, `number`, `labels` | the same names |
| `pull_request`, `pull_request.merged_at` | `pull`, `pull_merged` |
| `assignees` | `assignees.me`, `assignees.others`: whether the token's account is one, and how many others |
| `milestone.due_on`, `milestone.state` | `milestone.due_on`, `milestone.state` |
| `reactions` | `reactions.plus_one`, `reactions.total` |
| the text (`body`) | not kept. What was read from it is in `blocked_by` and `blocked_by_unreadable` |
| `issue_dependencies_summary.blocked_by` | `native_blocked.open`, `native_blocked.total` |
| `copied_at` | `copied_at`, a field of the local file and not of GitHub |

## Reflection

*What would the recommendation need to know that GitHub does not record?*

Whether the work is real.

Mine was not. Every issue in my sandbox is one I made up, and the tool ranked them with a straight face. It gave
reasons, each one true. It could not know there was nothing behind them. Nothing on GitHub says "this is a
practice issue" unless someone types it.

It would also need to know what is already done. I fixed issue 6 this morning and never closed it. To the tool it
is still waiting. GitHub records that a pull request merged and that an issue is open. It does not record that
one finished the other, unless a person says so in the right words.

And it would need the things people carry in their heads. Who is waiting for this. How big it is. Whether the date
on the milestone was a promise or a guess. Whether someone has quietly started. Whether the real blocker is a
person on holiday. None of that is a field.

The surprise was that GitHub did not even record itself reliably. The first list it gave me was missing three
things and said nothing. I would never have noticed by looking at the answer. The tool only caught it because it
asked twice.

So the recommendation is a good list of what the fields say. It is not a decision. I typed "unsure", and I think
that was the right answer.

## Sensitive values

No token, password or key is in any file handed in. The saved output of each real step was searched for the token
by the tool. The run's script searched the eight files of the real run (`live-01` to `live-07` and
`recommendation-sandbox.md`) for the token, for each of my issues' titles and for the repository owner's name:
found in none (`logs/live-run-summary.txt`). It did not search its own summary, which it writes last, or the kept
files of the two refused runs and the probe. Those hold no title: every file handed in was scanned for secrets and
names before hand-in, by the assistant. The repository is written
`[owner]/gtq-sandbox`. The local copy of my sandbox, which holds the titles, is in `local-data/`, which Git
ignores. These I can only state, and no file shows them: the token was set in my own terminal and never typed to
the assistant, and the assistant did not read my issues' titles.
