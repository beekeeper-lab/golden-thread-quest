---
name: context-daily-plan
description: Fit a ranked list of work into one day's free time, around the day's commitments, and say what was left out and why. Advice only. Books nothing and changes no calendar.
---

# A capacity-aware plan for one day

Use this when a person has a ranked list of work with estimates, a day with commitments in it, and wants to know
what fits. It plans. A person decides.

**It reads one inputs file (and, for `replan`, an earlier plan's record) and writes two files:** the plan, and a
small record beside it. It has no code that books
time, moves a commitment or contacts anything. It reads no clock: the day is the one the inputs name.

## The commands

```
python3 -B plan.py plan   --inputs INPUTS.md --out PLAN.md
python3 -B plan.py replan --inputs INPUTS.md --previous PLAN.plan.json --out PLAN-2.md
```

`plan` makes a plan from nothing. `replan` cuts an earlier plan down to a day that changed: see below.

## The inputs

Markdown, with two JSON objects, each in a fenced `json` block:

```
{"kind": "day", "date": "2026-12-10", "start": "09:00", "end": "15:00", "buffer_percent": 10,
 "least_piece_minutes": 25, "commitments": [{"name": "Stand-up", "start": "09:30", "end": "10:00"}]}

{"kind": "work", "items": [{"id": "W-01", "title": "...", "estimate_minutes": 60, "due": "2026-12-11",
                            "can_split": false}]}
```

The items are in rank order, the most important first. `estimate_minutes`, `due` and `can_split` may be left out.
Left out, `buffer_percent` is 0 and `least_piece_minutes` is 1 (at most 480). An id is letters, digits, hyphens and
underscores, 40 at most. A title is required, not blank, 500 characters at most. At most 100 commitments, each
with a name of at most 200 characters. A commitment's part outside the working day is ignored.

## The rules

1. **The day is a clock.** Free time is the gaps between commitments, inside the working day. Commitments come off
   first. Commitments that overlap count once.
2. **The buffer.** From each gap the stated percent is held back for interruptions, rounded up to a whole minute,
   at the end of the gap. Only the rest, the plannable time, is ever scheduled.
3. **Rank order.** Items are taken in the order given. Each goes whole into the earliest gap with room for it.
4. **An item that does not fit is left out,** with the reason and how short it was, and the next item is tried.
   Nothing is squeezed in, and no estimate is changed. For an item that can be split, the reason gives the room
   there was instead of one shortfall.
5. **An item with no usable estimate is never scheduled.** It is listed as needing one. A usable estimate is a whole
   number of minutes from 1 to 1440.
6. **Only an item that says `"can_split": true` is split,** and only if it fits whole in no gap. No piece is shorter
   than `least_piece_minutes`. If all of it can go into today's gaps in such pieces, it does, with as much as can be
   in the earlier gaps (50 into two gaps of 30, least 25: 25 and 25). If not, every gap with room for a piece is
   filled and the rest is carried: reported, not booked. If the carried part would be shorter than the least piece,
   the item is not split at all.
7. **A left-out item with a due date goes to the top,** under "Needs a decision". For each single commitment, the
   whole day is planned again without it, and the commitment is named only if that plan holds the item. The plan
   says which of today's items that other plan would leave out. Nothing is moved. A due item only partly in today's
   plan, or with no estimate, is raised there too.

## A day that changed: `replan`

`replan` schedules only items the earlier plan had scheduled, by the same rules. It never brings a new item in. So
it can only keep or drop, and never schedules more items than the earlier plan. Items that would now fit are listed
for a person to decide, and the plan says how many items a plan made from nothing would hold.

Why: taking items in rank order and skipping what does not fit can schedule MORE items on a shorter day. With
estimates 10, 45, 5, 60, 10, 60, 15 in rank order, 64 minutes hold three items and 43 minutes hold four.

The work must be the same as the earlier plan's: the same items, order, estimates and `can_split`. The day may differ.

## What the plan holds

1 the capacity and how it was spent. 2 needs a decision. 3 the schedule, the whole working day in order of time.
4 left out, with the reason. 5 needs an estimate. 6 carried to another day. 7 (replan only) against the earlier
plan. Last: what the plan cannot tell.

## What a refusal looks like

`REFUSED: ...`, exit code 1, nothing written. (A command typed wrongly is answered by the usual usage message,
exit code 2.) Refused: an inputs file that is not there or does not hold exactly
the two blocks; a `json` block the tool cannot read as one; a field it does not know; a date or time it cannot
read; a day that ends before it starts; a buffer over 90; a commitment with no length; an id that is there twice or
cannot be written down; no items or more than 200; a fence of four backticks or of tildes; `--out` naming a file
the run reads or a name not ending in `.md`; for `replan`, a record that is not a record in every part, another
date, or changed work.

**It writes over a plan only if it is its own and unchanged:** the record beside the plan holds the plan's sha256,
and a plan that no longer matches it (a person added notes), or has no record, is refused.

Before writing, the tool works the free time out again minute by minute, by other code than the planner, and
refuses if any work sits on a commitment, on the buffer, on other work or outside the day, or if a left-out item
would still fit whole in a gap. That check does not look at rank order, at the wording of a reason, or at what
"Needs a decision" says.

## Limits

- It sees one day. "Carried" and "due" are reported, and nothing is planned for another day.
- Estimates are taken as given. A plan inside the capacity still overruns if the work takes longer.
- "If X were moved out of the day" takes one commitment at a time and plans the day again from nothing. It is not
  advice to move it. Two moves together are not tried. An item due in a year is raised like one due today.
- The buffer sits at the end of each gap because it has to sit somewhere. Interruptions do not keep to that.
- "It would fit in the time held back" is said whenever the gap would hold the item but for its buffer. It does
  not mean the item would be in a plan made with no buffer: there, earlier work might take the room.
- The largest allowed inputs are slow: 200 due items and 100 commitments take about two minutes, because the day is
  planned again for each commitment.
- A record with no plan beside it is the tool's own and is written over without a word.
- An item goes into the earliest gap with room, which is not always the tightest packing. A different order of the
  same items could fit more.
- A splittable item takes what room there is in each gap in turn, so it can use up a gap a later item needed.
- When a splittable item cannot all go in today, it is not shaved to make the carried part long enough: 130 minutes
  against two gaps of 60 is left out (10 would be carried), though 60 + 45 with 25 carried would keep every piece
  at 25 or more.
- `replan` keeps to the earlier plan's items. A plan made from nothing for the same day may hold other items, or
  more of them. The cut-down plan says so. On a LONGER day it still brings nothing in, so time is left unused, and
  a chain of replans only ever shrinks.
- "Never more items" holds for `plan` then `replan`. Running `plan` again on a shorter day can schedule more.
- `replan` trusts the record it is given. A record edited by hand to name more items as scheduled is believed, if
  every part of it still reads as a record.
- `--out` in a folder that is a link writes where the link points.
- A due date that cannot be read is said in the plan, and the item is planned as if it had none.
- Times are whole minutes within one day. No time zones, and no day that runs past midnight.

## Files

`plan.py` the tool. `tests/test_plan.py` the tests: `python3 -B -m unittest discover -s tests` (one of them reads
the inputs and plans kept under `participant/context/plan`).
