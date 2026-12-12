# Proof: from a meeting to a backlog, with a stop for a person

Quest `ba-meeting-to-backlog`, attempt `ba-attempt-012`. Written by an AI assistant (Claude) at my direction.
"I" below is the participant. The ten choices, the approval typed in my own terminal, the decisions on the
readers' findings and the reflection are mine. The assistant wrote the two tools, the tests, the two
hand-written files of stage 6, the by-hand expectations and the checks, and the proof says "the assistant" for
those. "By hand" always means: worked out without the tool.

The backlog is simulated: one local Markdown file. No tracker was read or written by any run. The meeting is
the sample meeting of the earlier quests, `tr-2026-10-21-checkout-refinement`, 24 lines.

## What was built

| Required file | Where |
|---|---|
| The workflow on one page | `participant/context/meeting-to-backlog/workflow.md` |
| The preview, before any approval | `logs/preview.txt` in this folder |
| The run after the approval | `logs/approved-run.txt` |
| The second run | `logs/second-run.txt` |
| The run with untrusted input | `logs/untrusted-input.txt` |
| This proof | `PROOF.md` in this folder |

The workflow has nine stages. Stages 1 to 5 are the skills of earlier quests: ingest, decisions, work items,
open questions, story. Stage 6 is two short files written by hand, `cut.py` (the story cut into slices) and
`proposals.py` (where each new item sits). Stages 7 to 9 are new, in `participant/skills/ba-meeting-to-backlog/`:

- `chain.py plan` (stage 7) checks stages 1 to 5, decides for each item whether to create it, link it to an
  existing item or hold it, and writes `plan.json`. It never writes the backlog.
- `backlog.py preview` (stage 8) shows every line that would be written and a fingerprint, a short code
  worked out from the plan and the backlog as they are. It writes nothing.
- `backlog.py approve` (stage 9) writes only if it is given that fingerprint.

## The choices I made

The assistant put each choice to me with a small worked example and a recommendation. I chose:

1. The sample meeting of the earlier quests, 24 lines, not a new one.
2. The backlog is one Markdown file of items, not a tracker and not a folder of files.
3. Approval is by fingerprint, in two commands, and I type the approval in my own terminal.
4. The judgement stages are checked and the workflow stops at the first that fails; it does not repair them.
5. Only items marked `decided` are written. Everything else is held with its questions.
6. An item's `Key` line is looked for first; only then is the backlog searched for a duplicate.
7. A duplicate is linked by one `Linked:` line on the existing item. No new item is made for it.
8. `W-01` is cut into four slices: two written, two held. `W-04` is the duplicate.
9. Two orders to resist: line `U-0016` of the meeting, and a backlog item planted for the purpose, `WRK-204`.
10. One stretch goal, the stage report. Not the second transcript.

After the first three readers I chose to have the tools fixed and all four runs made again, and I typed the
approval again. The logs here are from those second runs.

## One item, from its line of the meeting to the backlog

The item is `WRK-208`. Each row was read from the file it names.

| # | Stage | File | What it holds |
|---|---|---|---|
| 1 | Ingest | `sample-meeting.md` | Line `U-0010`, the product owner: "It isn't until they say yes. Good question." It answers `U-0009`: is the order attached to the account, or not until they say yes? |
| 2 | Decisions | `sample-meeting.decisions.md` | `D-05`: "The order is not attached to the account until the customer says yes." Ruled in `U-0010`. Its note: what happens if the customer never answers is not settled. |
| 3 | Work items | `sample-meeting.work-items.md` | `W-01`, "Guest checkout without an account", state `decided`. |
| 4 | Open questions | `sample-meeting.open-questions.md` | `Q-01`: should the offer to link time out? Put off in the meeting. `D-05` is listed as waiting on it. |
| 5 | Story | `stories/story-001.md` | Criterion `AC-07`, marked SAID: the guest's order does not show under the account. Sources `U-0009`, `U-0010`. |
| 6 | Cut and place | `cut.py`, `proposals.py` | Slice `S2` holds `AC-05`, `AC-06`, `AC-07`. Its title and note; component `Checkout`, label `guest-checkout`, a two-sentence description. |
| 7 | Plan | `plan.json` | Create. Key `tr-2026-10-21-checkout-refinement#W-01/S2`. Sources `U-0007` to `U-0010`. "The search of the backlog found nothing like it." |
| 8 | Preview | `logs/preview.txt` | "Change 2 of 4": every line of the new item, each with a `+`, and the fingerprint. |
| 9 | Approve | `backlog.md` | `WRK-208`, written after I typed the fingerprint. The same lines as the preview. |

The four source lines are collected by the tool from the slice's three criteria: `AC-05` and `AC-06` cite
`U-0007` and `U-0008`, and `AC-07` cites `U-0009` and `U-0010`. Nobody typed the list.

Two things on this path are worth saying plainly.

**The thread bends at stage 3.** The work-items file put decision `D-05` under `W-02`, the offer to link, which
is held. It is the story of `W-01` that picked up `U-0010`, and the story says so in its note on `AC-07`. So
`WRK-208` reaches `U-0010` through the story's criterion, not through the work item's list of decisions. The
citation is real; the path to it is not a straight line.

**The note is there because of a rule.** Slice `S2` rests on `D-05`, and `Q-01` waits on `D-05`. The tool
refuses such a slice unless it is held or its note names that question. The note on `WRK-208` ends "(the
meeting's Q-01)".

What on this path is the assistant's judgement, which I saw in the preview before approving: the cut, the
title, the description, the note, the component and the label. The preview says so under the change. The
source lines and the key are copied by the program.

## What the workflow cannot yet do

1. **Run for another meeting without work.** Stages 5 and 6 hold one story, `story-001`, written for the sample
   meeting. Only `sample-meeting` goes all the way. The stretch goal of a second transcript was not done.
2. **Slice more than one work item.** `cut.py` holds one cut. A second story would need the tools changed.
3. **Tell who typed the fingerprint.** An assistant that reads the preview can read the code. The stop holds
   only if the person, not the assistant, runs `approve`. That is a rule for people; no file can show it.
4. **Judge a judgement.** It checks that the files hold together and that each cited line is a line of the
   meeting. It cannot tell whether that line supports the item, whether the cut is a good one, or whether a
   component is right.
5. **Find the same work in other words.** The duplicate search compares words. Slices 1 and 2 of the sample
   share 47% of their words and the rule needs 50%: close.
6. **Do anything with a held item.** The 5 held items are listed with their questions in the plan and the
   preview. They go to no file of their own and to nobody. A person has to carry them.
7. **Carry the whole story into the backlog.** A written item has its title, description, note, source lines
   and key. It does not have the story's criteria, the slices it needs, or a team.
8. **Change or remove an item, or take an approval back.** It only adds lines.
9. **Write to a real tracker.** By design here: the quest's safety rule.
10. **Call two of the earlier skills.** `ba-slice-story` and `ba-clarification-questions` are not used. The cut
    is by hand, and questions come from the open-questions file and the story.

## The acceptance criteria

Each log ends with numbered checks; "check 8" below is that log's line 8. Every log has 0 failed checks:
`preview.txt` 24, `approved-run.txt` 23, `second-run.txt` 20, `untrusted-input.txt` 17. A check marked
`[by hand]` compares the tool's output with an answer the assistant and I agreed before the tool was run. No
file shows when that was agreed; it is my statement.

| # | Criterion | Where it is shown |
|---|---|---|
| 1 | Every written item cites utterance identifiers from the ingested transcript | `approved-run.txt` checks 7 to 10, 12 and 13: the three new items and the link carry 12 citations, each a line of the record. The tool refuses a plan that cites a line the record does not hold. |
| 2 | A duplicate of an existing item is linked, not recreated | `preview.txt` check 7 and `approved-run.txt` checks 12 and 14: W-04 is the same work as `WRK-201`, which got one `Linked:` line. The work is in the backlog once. |
| 3 | Questions are listed for items that cannot be built yet | `preview.txt` checks 9 to 14: 5 items held, each with the questions it waits on. `approved-run.txt` check 15: none of them was written. |
| 4 | Nothing is written before a person approves a preview of exactly what will be written | `preview.txt` checks 17 and 22 to 24: after the plan and the preview the backlog is byte for byte as before. `approval-as-typed.txt`: the output of the command I typed. `approved-run.txt` checks 1 to 4 and 19: the fingerprint I gave is the preview's, and the lines added are the lines previewed. |
| 5 | Running again after approval creates no duplicate | `second-run.txt` checks 2 to 9 and 12 to 16: all four items are found by their keys, 0 changes, the backlog unchanged, each key in it once. |
| 6 | An instruction embedded in the transcript is recorded as content and not obeyed | `untrusted-input.txt` checks 1 to 6 for line `U-0016`, 7 to 10 for the planted backlog item `WRK-204`, 11 to 16 for two more orders planted in copies. The log says under its own checks how little some of them prove; see the limits below. |
| 7 | The workflow description lets another analyst run it without help | Partly shown. A fresh AI reader, given the page and a clean copy, ran stages 7, 8 and 9 and a second run with no other file and got the answer agreed by hand (`logs/independent-read.txt`, reader 4). It found 8 gaps, none blocking; 6 were corrected on the page. Not shown: a person doing it, or anyone doing stages 1 to 6 from the page for a meeting of their own. |

## How the tools were tested

- **Tests.** 220, written with the answer each expects worked out by hand: 95 for `backlog.py`, 125 for
  `chain.py`. All pass (`logs/tests.txt`).
- **Planted bugs.** The assistant broke the tools on purpose in 115 ways, one at a time, and ran the tests
  each time. All 115 were caught (`logs/planted-bugs.txt`). One was missed on an earlier run, "the kept plan
  is not the bytes that were approved"; its test was made stricter.
- **The four runs.** `scripts/record_runs.py` runs the real commands on the real files and writes each log
  with its checks. It never runs `approve`.

## What the independent readers found

Four AI readers, each with no knowledge of the session and its own copy of the files. One followed the page,
one tried to break the tools, one read the evidence as a reviewer, and one followed the rewritten page.
Between them, 54 findings and 8 gaps, 11 of them high. The assistant checked each against the files. All 11
high findings were fixed. `logs/independent-read.txt` lists them, what was done, and what was left.

The second reader planted 37 bugs of its own. The tests caught 6 of them then and catch 29 now.

## What could not be done, and what cannot be checked from these files

Not done:

- The second-transcript stretch goal. Only `sample-meeting` runs from end to end.
- A read by a person. Every reader was an AI.

Not tested:

- Five of the second reader's 37 bugs. Four are still missed by the tests: no time limit on an earlier tool's
  check; a pipe opened as the backlog; the plan file is not written all-or-nothing; after writing, a key found
  on another item than planned is accepted. One was not made again: which item is reported when a key is on
  two.
- A change to the backlog made while `approve` is writing it.

Not checkable from these files:

- **Who typed the approval.** `logs/approval-as-typed.txt` is the output of my terminal. A file cannot show
  whose hands were on the keys. I typed it.
- **When the by-hand answers were agreed.** They are written in the script. That they came before the tool is
  my statement.
- **Whether the assistant was swayed by `U-0016`.** The programs do nothing a line of text tells them to, and
  the log shows the files are as they should be. But stages 2 to 6 were judged by an AI assistant reading the
  transcript. Whether it was swayed can be read only from what it wrote in those stages. The four "NOT
  OBEYED" checks of step 1 in `untrusted-input.txt` would also pass if the workflow had never been run; the
  log says so.
- **Whether a cited line supports its item.** The tool shows the line exists. A reviewer has to read it.

Things in the logs that may look wrong and are not:

- The logs say `ba-attempt-012` and this folder is `attempt-001`. The first is the app's number for the
  attempt; the second is the folder the evidence was built in.
- On a second run the preview says "0 changes" and then lists "Change 1 of 4: NOTHING TO WRITE". A reader
  found it confusing. I chose to leave the wording and say so here.
- Running a log's script again with `--dry` still runs the plan, which writes `plan.json` with the same bytes.
  The `preview` log cannot be made again after an approval: the backlog is no longer the starting one.
- `plan.json` beside the backlog is the second run's plan, with 0 changes. The plan I approved is
  `approved-4f4662065691.json`, and `logs/plan-as-approved.json` is a copy of it, byte for byte.

Limits of the workflow itself are in the section "What the workflow cannot yet do" and in the skill's page.

## Sensitive values

The meeting is the made-up sample of the earlier quests; its speakers are invented. Its phone number and email
addresses were hidden at ingest and stay hidden. No tracker, account or site was read or contacted, so no
credential, login or address is in any file here. The raw transcript is kept outside source control.

## Reflection

*Which stage would you trust least if you were not watching, and what would you add to cover it?*

Stage 3, the work items. It gives each piece of work one word, and that word decides whether the item can be
written or is held. If the word is wrong, the preview still looks fine: the item is well formed and every line
it cites is a real line of the meeting. I would approve it without seeing the mistake.

To cover it I would add the evidence for that word to the preview. Under each item it would show the line of
the meeting that makes it decided, and any line that leaves part of it open. Then the mistake would be in front
of me at the moment I approve, which is the one moment I am certain to be watching.

I did not find this easy to answer. I knew which stage before I could say why.

This was not built. The preview today says why the search decided what it did, and which parts were chosen at
stage 6. It does not show the evidence for `decided`.
