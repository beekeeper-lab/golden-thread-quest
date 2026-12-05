# Proof: a capacity-aware plan for one day

Quest `context-daily-plan`, attempt `context-attempt-010`. Written by an AI assistant (Claude) at my direction. "I"
below is the participant. The six choices and the reflection are mine. The assistant wrote the made-up day, the
tool, the tests and the hand answers, and the proof says "the assistant" for those. "By hand" always means: worked
out without the tool.

Every commitment and work item used here is made up. No calendar or other system was read or contacted, and nothing
was booked anywhere.

## What was built

A small tool, `participant/skills/context-daily-plan/plan.py`. It reads one file that holds a day (its hours, its
commitments, a buffer) and a ranked list of work with estimates. It writes a plan: what goes where on the clock,
what was left out and why, what needs an estimate, and what needs a person's decision. It is advice. It has no code
that books time, moves a commitment or contacts anything, and it reads no clock. Its second command also reads the
small record of an earlier plan.

| Required file | Where |
|---|---|
| The inputs | `participant/context/plan/inputs.md` |
| The plan | `participant/context/plan/daily-plan.md` |
| The record of the run | `logs/plan-run.txt` in this folder |
| This proof | `PROOF.md` in this folder |

Beside them: `inputs-less-capacity.md` and `daily-plan-less-capacity.md` (the same day with one more commitment),
the two small `.plan.json` records the tool writes beside its plans, `logs/tests.txt` (106 tests),
`logs/planted-bugs.txt` (75 planted, 75 noticed), `logs/independent-read.txt` and `logs/secret-scan.txt`.

## The choices I made

1. **The day is a clock, not a pot of minutes.** Free time is the real gaps between commitments, and work gets real
   start and end times. Four free half hours are not the same as two free hours.
2. **An item goes whole into one gap unless it says it can be split.** I did not want the tool to decide for me
   that a piece of work survives being cut in two.
3. **An item that nearly fits is left out, and the plan says by how much.** Nothing is squeezed in. If the item has
   a due date, it goes to the top under "Needs a decision", with what would get it in. The tool moves nothing.
4. **A day that gets shorter cuts down the plan already made.** It only keeps or drops. It says what fell off, lists
   what could now fill the hole without scheduling it, and says what a plan made from nothing would hold.
5. **A buffer of 10% is held back from each gap,** shown openly, and named in the reason when it is what keeps an
   item out. The number is a setting in the inputs. The reflection says where 10% comes from.
6. **No piece shorter than 25 minutes,** today or carried. If what would be carried is shorter than that, the item
   is not split at all and waits for a gap that takes it whole.

## The made-up day, and the plan

Thursday 10 December 2026, 09:00 to 15:00: a partial day. Three commitments: stand-up 09:30 to 10:00, planning
meeting 11:30 to 12:30, lunch 12:30 to 13:00. That leaves three gaps.

| Gap | Length | Held back (10%, rounded up) | Plannable |
|---|---|---|---|
| 09:00 to 09:30 | 30 | 3 | 27 |
| 10:00 to 11:30 | 90 | 9 | 81 |
| 13:00 to 15:00 | 120 | 12 | 108 |
| All | 240 | 24 | 216 |

Eight items in rank order. The assistant worked the plan out by hand before the tool existed, and the tool's plan
matched it row for row.

| Rank | Item | Estimate | What happened |
|---|---|---|---|
| 1 | W-01 | 60 | 10:00 to 11:00 (the first gap, 27, is too short) |
| 2 | W-02, due the next day | 120 | left out, short by 12. Under "Needs a decision" |
| 3 | W-03 | 30 | 13:00 to 13:30 |
| 4 | W-04, can be split | 135 | 09:00 to 09:27 and 13:30 to 14:48. 30 minutes carried |
| 5 | W-05 | none | not scheduled. Listed as needing an estimate |
| 6 | W-06 | 25 | left out, short by 4 |
| 7 | W-07 | 20 | 11:00 to 11:20 |
| 8 | W-08 | 15 | left out, short by 14 |

215 of the 216 plannable minutes are scheduled. 215 scheduled + 1 unused + 24 held back = 240 free.

## How an item that nearly fit was handled

Three items came close. None was squeezed in, and no estimate was changed.

**W-06 needed 25 minutes and the most left in one gap was 21.** It was left out, which keeps criterion 1: the plan
stays inside the plannable time. Its reason gives the shortfall, as criterion 4 asks: short by 4 minutes, and "it
would fit in the time held back: before the buffer, one gap has 30 minutes left". So a person can see that the 4
minutes exist and are being held back on purpose, and can decide to spend them. The tool does not decide that. The
next items were still tried, as criterion 3 asks, and W-07 (20 minutes) went into the room W-06 could not use.

**W-02 needed 120 minutes in one piece and the largest gap had 108 plannable.** It is due the next day, so being
left out is not enough: the plan puts it first, above the schedule, under "Needs a decision". There it says:

- short by 12 minutes (criterion 4), and that it would fit in the time held back;
- that if lunch were moved out of the day, a plan made from nothing would hold it at 12:30 to 14:30, and that this
  other plan would leave out W-03;
- that it is marked as one piece, and could be planned again if it can in truth be split.

The tool's first version got the second line wrong. It named all three commitments, because each one, moved, opens
a gap of 135 plannable minutes. The first independent reader took each commitment out and ran the tool again: W-02
got in only without lunch, because without the stand-up or the planning meeting W-01 (rank 1) takes the opened gap
first. The tool now plans the whole day again without each commitment and names one only if the item is really in
that plan. `logs/plan-run.txt`, section D (checks 18 to 22), repeats the reader's check.

**On the shorter day, W-07 needed 20 minutes and 18 were left.** It had been in the first plan. The cut-down plan
drops it (criterion 6), marks it "was in the earlier plan", and says it is short by 2 and would fit in the time
held back.

One near fit is handled in a way a person might not want. A splittable item of 130 minutes against two gaps of 60
is left out: filling both gaps would leave 10 minutes to carry, and no piece may be shorter than 25. Shaving it to
60 + 45 with 25 carried would keep to the rule and start the work today. I chose to leave it out, as in choice 6,
and the skill's page states this case as a limit.

## Less capacity, and why "follow the ranking" and "never more items" pull apart

The quest asks for both of these:

- criterion 3: work follows the ranking, skipping only what does not fit;
- criterion 6: reducing capacity schedules no more items than before.

A tool that only does the first breaks the second. Take estimates 10, 45, 5, 60, 10, 60, 15 in rank order.

| Free minutes | Scheduled, in rank order, skipping what does not fit | Items |
|---|---|---|
| 64 | 10, 45, 5 | 3 |
| 43 | 10, 5, 10, 15 | 4 |

On the shorter day the 45 no longer fits, and three small items go into the room it leaves. Less capacity, more
items. The assistant tried 200,000 made-up days and this happened on about 2,700 of them.

So the tool has two commands. `plan` follows the ranking. `replan` takes the record of an earlier plan and a day
that changed, and schedules only items the earlier plan had scheduled, by the same rules. It can keep or drop. It
never brings an item in. For the 43-minute day it schedules two items (10 and 5), lists the 10 and the 15 as items
that would now fit, does not schedule them, and says a plan made from nothing would hold four.

On the made-up day, one more commitment (a customer call, 10:00 to 11:00) takes the plannable time from 216 to 162
minutes. The cut-down plan schedules 3 items where there were 4, and its left-out list has 4 where there were 3.
W-08 would now fit and is listed, not scheduled. `logs/plan-run.txt`, section E, also shortens the day five more
times, each plan cut down from the one before: 4, 4, 3, 1, 1, 0 items.

What this is and is not: "never more items" holds for a plan followed by `replan`. It does not hold for running
`plan` again on a shorter day, and nothing stops a person doing that: check 36 shows the day with the call, planned
from nothing, holding 4 items again. The first independent reader called this "an
honest statement of a narrow guarantee", and a dodge if it were presented as the tool always scheduling less on a
shorter day. It is not presented as that.

## The acceptance criteria

Check numbers are those in `logs/plan-run.txt`. Test groups are in `logs/tests.txt`.

| No. | Criterion | Where it is shown |
|---|---|---|
| 1 | It never schedules more than the stated capacity | Checks 3 to 7: 215 is not more than 216, and every scheduled minute is checked against the record script's own minute-by-minute working of the day. Checks 28 and 34 for the shorter days. Tests: `ManyMadeUpDays` (400 days), `TheCheckBeforeWriting` |
| 2 | Known commitments reduce capacity before work is scheduled | Checks 1 to 3: the gaps are the day less its commitments, and no work is on a commitment. Tests: `Commitments`, `test_rule_2_...` |
| 3 | Work follows the ranking, skipping only what does not fit | Checks 8, 12, 13: the schedule is the hand-worked one; no left-out item would fit whole in what is left; each item passed over is in the left-out list. Tests: `Ranking`. For `replan` this criterion is deliberately not met in full: see the section above |
| 4 | Each omitted item is listed with the reason | Checks 10, 11: three left out, each with how short it was, the numbers as worked by hand. For the shorter day, check 27 holds the list and check 29 the reason of the dropped item; the other three reasons there are held only by the test that compares the kept plan with what the tool writes |
| 5 | An item with no estimate is not scheduled and is listed as needing one | Checks 14, 15: W-05. Tests: `Estimates` (also 0, a negative number, 2.5, text, `true`, 1441) |
| 6 | Reducing capacity schedules no more items than before and never fewer than zero, and the omitted list grows | Checks 25, 26, 32 and 33: 4 then 3 items; left out 3 then 4; down to 0 with every item still listed. Tests: `Replanning`, and each of the 400 days cut down |
| 7 | A person can see how the capacity was spent | Checks 37, 38: scheduled + unused + held back = the free minutes, and the schedule covers 09:00 to 15:00 with no hole. The plan's sections 1 and 3 |

## What the independent readers found

Both readers were further AI sessions, not people. Each worked on its own copy. `logs/independent-read.txt` is the
assistant's account of both.

**The first reader** was given the skill's page, the tool and the inputs, and nothing else. Before running the tool
it worked the plan for the made-up day out by hand, and got the tool's plan minute for minute. It then wrote days
of its own and ran 3,000 random days against its own version of the rules. It found no plan over capacity, no work
on a commitment or on the buffer, and no item missing from every list. It found these faults. All are fixed except
where marked:

- "It would fit if X were moved" was false for two of three commitments on the made-up day, and named commitments that
  lie outside the working day. Described above.
- A splittable item of 50 minutes was left out against two gaps of 30, though 25 + 25 is allowed. The tool now
  finds such a split. Not changed: an item that cannot all go in today is not shaved to make the carried part long
  enough (the 130-minute case above).
- On a cut-down plan, three sentences could be false: two items each told they "would now fit" when only one could;
  a splittable item told it would not fit "in any case"; and an item kept out by the cut-down rule said to have
  lost to a lower item that fit.
- A due date was not raised for an item with no estimate, or for an item only partly in today's plan.
- The tool would write over one of its own plans after a person had added notes to it. It now keeps the plan's
  sha256 (a fingerprint of the file's exact contents) in the record beside it and refuses when they do not match.
- A record file edited by hand could crash the tool or put its text into a plan. Every part of a record is now
  checked before use. Not changed: a record edited to name more items as scheduled is still believed.

**The second reader** was given the quest's text and the finished hand-in, and acted as a strict reviewer. It ran
the tests, both scripts and 2,500 random days of its own, each planned, cut down and planned afresh, against its
own planner. It found no counterexample to criteria 1, 2, 4, 5, 6 and 7, or to criterion 3 for `plan`. It noted, as
this proof does, that a cut-down plan does not meet criterion 3 in full, and left that for the human reviewer to
judge. It said it would approve once two sentences in this proof were corrected. What it found:

- The tool and the reflection said items were left out "only because of" the buffer. With no buffer at all, W-02
  would be in the plan and W-06 still would not: earlier work takes its room. The tool's sentence now says what is
  true, that the item would fit in the time held back in its gap, and the reflection was reworded to match.
- This proof said the first reader's faults were all about rank order or wording. They were not. It now says only
  that the check before writing would have caught none of them.
- The section on near fits cited no criterion by number. It does now.
- Two checks in the run record could not fail on what they claimed, and several labels said "plan file" for a
  comparison with the script's own working. The checks were rewritten and the labels corrected.
- On a cut-down plan, an item with room for it alone was given numbers that seemed to say it fits. The reason now
  says a higher item would take the room first. Two lines under "Needs a decision" were also put right.
- The description of the rules at the top of the tool's own file still gave the old rule 7. It was brought in line.
- Five things on the skill's page had no test. They have tests now.

## What could not be done, and what cannot be checked from these files

- **Only one day is planned.** Carried minutes and due dates are reported. Nothing is planned for the next day, so
  the stretch goal of splitting a long item across two days is met only as far as "started today, the rest
  reported", with the stated rule that no piece and no carried part is shorter than 25 minutes.
- **Estimates are taken as given.** A plan inside the capacity still overruns if the work takes longer.
- **"If X were moved" tries one commitment at a time.** Two moves together are not tried.
- **Earliest gap with room is not the tightest packing.** A different order could fit more. The tool keeps the
  ranking instead.
- **`replan` trusts the record it is given,** and on a longer day it still brings nothing in.
- **The 10% is not measured.** See the reflection.
- **The tool's check before writing** catches work in the wrong place and a left-out item that still fits. It does
  not check rank order or the wording of a reason. It would have caught none of the first reader's faults.
- **"It would fit in the time held back"** is said whenever the gap would hold the item but for its buffer. It does
  not mean the item would be in a plan made with no buffer: there, earlier work might take the room.
- **The largest allowed inputs are slow.** 200 due items with 100 commitments took the second reader's run about two
  minutes, because the day is planned again for each commitment.
- **Not checkable from these files:** that the assistant worked the plan out by hand before the tool was written;
  the trial of 200,000 made-up days (its script was not kept; the test `Replanning` holds the one example);
  that the readers were given only what is said here; the order in which a reader did its steps; and what each
  reader ran and found, since the readers' own reports are not in the hand-in, only the assistant's account. The hand
  answers are typed into `scripts/record_evidence.py`, and one of them (which commitment to move) was worked out
  after the first reader's finding, as the script says.
- **The planted bugs** show that the tests fail for 75 ways of breaking the tool. They do not show there is no
  other way.

## Sensitive values

There are none. The day, the commitments ("Stand-up", "Planning meeting", "Lunch", "Customer call"), the eight work
items and their identifiers (W-01 to W-08) are made up. No real project, person, account, address, calendar or
credential is in any file of this hand-in, and no system was contacted. The repository's secret scanner was run over
the files, and its output is `logs/secret-scan.txt`.

## Reflection

*What fraction of your capacity should be left unplanned, and what is that based on?*

About a tenth. I started from 20% and worked out what it means: 12 minutes in every hour, which on a day with no
meetings adds up to around an hour and a half held back. In my experience, half of that is more realistic. So the
plan holds back 10%.

That number rests on my own experience and on nothing else. The days here are made up, so there is no record of
real interruptions to measure it against. If I kept a few weeks of real plans beside what actually happened, I
would set the number from that. That is why it is a setting in the inputs and not fixed in the tool.

Building this showed me that the buffer has a price I can see. On the made-up day, 24 of 240 free minutes are held
back, and two items miss by less than the time held back in their gap: one by 4 minutes and one by 12. With no
buffer at all, the second of them would be in the plan. The plan says so each time. I would rather be told that an
item would fit in the time held back, and decide for myself whether to spend it, than have a plan that looks full
and breaks at the first interruption.
