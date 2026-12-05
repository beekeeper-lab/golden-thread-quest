# Proof · scrum-refinement-agenda

Attempt: `scrum-attempt-004`

## How this was made

The participant made four decisions: that the signals are plain fields recorded on each backlog item, and the program
counts and compares them and never judges an item's wording; the readiness standard, five conditions that must all
hold; the order, with what is planned for the next sprint first and then a fixed order of reasons in which a risk
nobody has a plan for is discussed before a vague item; and a 60-minute time box filled in order, with fixed minutes
for each kind of reason and pinned items first. After the first agenda was built the participant made a fifth: to
correct one wrongly recorded field, and not to change the rule.

An AI assistant (Claude) wrote the made-up backlog, the program, the tests, the scripts and this file, and suggested
the order of reasons and the minutes. Two further AI sessions read the work. No person other than the participant has
read it.

## The short version

- **The backlog has twenty made-up items.** Seven are ready and left off. Thirteen need refinement.
- **The agenda has four items and fills the 60 minutes exactly:** RB-11 (move payments to the new provider), RB-07,
  RB-18, RB-12. Nine more need refinement and did not fit. They are listed in order, so the first is next.
- **Every item on it gives its reasons,** each with the field, the value recorded and what ready needs, and then the
  four values that put it where it is.
- **There are no points.** The order is four comparisons, each used only when the one before is equal.
- **Generated twice, it is the same file, byte for byte.** The program reads no clock and uses no chance.
- **Both readers worked the whole order out by hand** from the backlog and the decisions, and got the saved agenda.
- **One wrong field put the wrong item first.** That is the item I moved, below.
- **Nothing is posted anywhere.** The program reads one or two local files and writes one.

## The readiness standard

This is the first thing the quest asks this file to explain (criterion 4).

An item is ready, and is left off the agenda, only if all five are true:

1. it has at least two acceptance criteria;
2. it has no open questions;
3. everything it waits on is done. Another item of the same backlog never counts as done;
4. it has an estimate, of 8 points or less;
5. its risk is low, or a mitigation is written down.

Failing any one puts the item among those needing refinement, with that failure as a reason. A field nobody recorded
fails its condition, and the reason says "not recorded". The one exception is the mitigation: left out, it counts as
none.

I chose all five over a score with a line, because a score lets one serious problem hide. An item blocked by
unfinished work could come in under the line and be called ready. The cost is that the standard is strict: an item
with one small open question takes a place among the thirteen.

**What the standard cannot see.** It reads fields. An item with tidy fields and vague wording is ready as far as it
can tell. For the mitigation it sees that words are there and not whether they would help.

## One item I moved after a second look

This is the second thing the quest asks for. The item is **RB-18, "Notify customers when an order ships"**. It moved
from first to third (criteria 2 and 7).

**The first agenda** was RB-18, RB-11, RB-07, RB-12. RB-18 was first because its worst reason was "blocked", and it
had four reasons where RB-11 had two. Its "blocked" reason read: `waits_on` is DEP-01, the contract for the carrier's
rate service.

**The second look.** A message that says an order has shipped does not need a rate service. The field was recorded
wrongly when the backlog was written. So the item at the top of the meeting was there on a reason that was not true,
and RB-11, the payments move that the rest of the sprint's checkout work sits on, was second.

**What I changed, and what I did not.** I had two choices: correct the record, or change the rule so that more reasons
do not outrank fewer. I corrected the record. RB-18's `waits_on` became `none`, and nothing else changed. Its worst
reason is now "risk", so it comes after the two blocked items, and RB-11 is first. I left the rule alone, because the
rule did what it says. It was given a wrong field.

**Where it is shown.** `first-look/` holds the first backlog and the first agenda. The run record, part 4, shows that
the two backlogs differ in one line, that the line is RB-18's, and the order before and after.

## The acceptance criteria

| # | Criterion | Where it is shown |
| --- | --- | --- |
| 1 | Each item on the agenda lists at least one reason | `participant/context/scrum/refinement/agenda.md`: each item has "Reasons it is here". Record part 3: 2, 1, 3 and 1 reasons |
| 2 | Each reason names the recorded signal behind it | Each reason reads: what is wrong, "Signal `field` is value", "Ready needs: limit". Record part 3: the signals are exactly the conditions the record's own reading of the backlog says the item fails, and each value is the one in the backlog |
| 3 | The order and its weighting are stated | `agenda.md`, "The order and its weighting": four comparisons and the fixed order blocked, risk, unclear, size. Record part 3: the record sorts the thirteen items itself by those four comparisons and gets the agenda's order |
| 4 | Items that meet the readiness standard are excluded | `agenda.md`, "Left off: ready": seven items, each with its six values. Record part 2: the tool's list, and the record's own reading of the five conditions, give the same seven |
| 5 | The agenda fits a stated time box and says what was left out | 60 minutes, stated at the top and under "The time box and the minutes". The four items add up to 60. "Left out: not enough time" lists nine, in order, each with its place, minutes and reasons. Record part 3 |
| 6 | Generating the agenda twice gives the same order | Record part 1: two runs into two new files, one checksum, and the saved `agenda.md` has it too |
| 7 | Each item shows the signal values that put it in its position | Each item has "What put it in this position" (planned for, worst reason, number of reasons, position), why it is below the item above it, and "Every signal recorded for it". Record part 3 builds both lines from the backlog and finds them in the agenda |

## Where the important artifacts are

- The backlog: `participant/context/scrum/refinement/backlog.md`. Made up, and it says so at the top.
- The agenda: `participant/context/scrum/refinement/agenda.md`.
- The run record: `logs/agenda-run.txt`. Made by `scripts/record_run.py`.
- The pinned agenda and its pins file: `agenda-pinned.md` and `pins.md`, beside the agenda.
- The first backlog and the first agenda, before the second look: `first-look/`.
- The program: `participant/skills/scrum-refinement-agenda/agenda.py`. Notes for an agent: `SKILL.md`. The tests:
  `tests/test_agenda.py`.
- `logs/tests.txt`, `logs/planted-bugs.txt`, `logs/independent-read.txt`.

## Stretch goals

- **Allow the team to pin an item and show the effect on the rest.** Done. A pins file names items and why. A pinned
  item goes first, and says where it would have been without the pin. `agenda-pinned.md` pins RB-05: it would have
  been fifth, it is first, and RB-12 is pushed out of the time box. The agenda ends with what the pins brought on and
  what they pushed out. A pinned item that is ready is refused. Record part 5.
- **Estimate the minutes each item needs.** Done, as a stated rule and not a measurement: 10 for blocked, 10 for
  risk, 5 for unclear plus 2 for each open question, 10 for size, and at most 20 for an item. Each item shows how its
  minutes were worked out.

## How to reproduce the behavior

From the `participant` folder. Nothing here uses a network.

```
cd skills/scrum-refinement-agenda && python3 -B -m unittest discover -s tests
python3 -B skills/scrum-refinement-agenda/agenda.py ready --backlog context/scrum/refinement/backlog.md
python3 -B evidence/scrum-refinement-agenda/scrum-attempt-004/scripts/record_run.py
python3 -B evidence/scrum-refinement-agenda/scrum-attempt-004/scripts/planted_bugs.py
```

## What was tested or validated

- **40 tests pass** (`logs/tests.txt`), on backlogs built in the tests.
- **The record passes 31 checks.** Each says in brackets what it read: the tool's own words, bytes, the backlog as
  read by the record's own code, the agenda file, or an expectation typed into the script by the assistant.
- **The record reads the backlog with code of its own** and works out which items are ready, each item's reasons and
  values, and the order. It shares no code with the program. The same assistant wrote both, from the same decisions.
- **The program refuses, and writes nothing,** when two items share a position, an item waits on something that is
  not there, a count is a word, a field's name is misspelled, a title carries Markdown, a ready item is pinned, or
  the agenda would be written over the backlog. Record part 6.
- **116 of 116 planted bugs were caught by the tests** (`logs/planted-bugs.txt`). That is a list somebody chose, not
  a measure.

## What the two readers found

Full account: `logs/independent-read.txt`. Neither reader saw the corrected version.

- **Both worked the order out by hand and got the saved agenda,** on every item, reason, value and minute.
- **A section heading the program did not know made it drop ten items in silence,** the sprint's blocker among them.
  Fixed: it is refused.
- **A row that was nearly a field was passed over,** and with a second row could make a high-risk item ready. Fixed.
- **"none so far" counted as a mitigation.** Fixed: words that begin by saying there is none are refused.
- **Pins could be lost without a word.** Fixed.
- **The second reader planted 41 bugs and the tests missed 19,** twelve of them real gaps. Tests went from 32 to 40.
- **Several checks in the record said more than they tested.** Each was rebuilt or reworded.
- **After the fixes the tests missed 1 of 116 planted bugs.** It has a test now.

## Remaining limitations

- **The agenda is only as right as the fields.** One wrong field put the wrong item first, and I found it by
  reading, not by any check. Nothing here can tell that a field is wrong.
- **The order was chosen.** Blocked before risk before unclear before size is a view, not a fact. One serious reason
  outranks several lesser ones, and medium and high risk are not told apart.
- **The minutes were chosen, not measured.** Nothing shows an item needs the minutes it is given.
- **The program does not read descriptions.** It cannot see that an item is vague.
- **A mitigation is any words that do not begin by saying there is none.** Whether they would help is not judged.
- **Filling stops at the first item that does not fit.** A smaller item further down is not moved up, so minutes can
  go unused. In `agenda-pinned.md` three do.
- **Another item of the backlog never counts as done,** so an item that only waits on a ready item is still blocked.
- **A title or a pin's reason is copied into the agenda.** It cannot carry Markdown. It can carry a misleading
  sentence.
- **An earlier agenda this program wrote is written over without asking.**
- **One backlog of twenty items, made up by the assistant** to hold each kind of case. One case is covered by a test
  only: no risk level recorded, with a mitigation written.
- **The readers are AI sessions of the same make as the assistant.** Their agreeing is weaker than people agreeing.

## Reflection

*What would make the team stop trusting the ordering?*

Finding out that the thing at the top was there for a reason that was not true. That happened to me on the first
build. The item at the top of my agenda was "blocked" by a contract it does not need, because one field was typed
wrongly, and the item the whole sprint sits on was second. Nothing flagged it. The agenda looked just as sure of
itself as it does now, with the reasons neatly listed and the values beside them. I only saw it because I read the
reason and thought, that is not right. A team would forgive that once. The second time, they would go back to taking
whatever is next in the list, which is the forty wasted minutes the quest starts with. The other things that would
do it are quieter. If the fields go stale, so that an item answered last week still shows two open questions. If
people learn that filling in the fields tidily gets an item called ready, whatever the wording says. If a pin is
used every week, so the order is really one person's. If the order surprises people and they cannot see why, which
is why every item says what put it where it is. And if nobody remembers that blocked before risk before unclear was
a choice I made in a few minutes, and it starts to be quoted as if the tool had worked it out. I would trust it as
a first draft of the meeting that a person reads before the meeting starts, and not as the meeting's plan.

## Sensitive values

No key, token, password, real person's name, email address or home-folder path is in this file or in any file of the
hand-in. The backlog, its items, its dependencies and the pin are invented, and the backlog says so. No real team's
work is ranked. Nothing was posted to a tracker, a chat channel or email: the program reads local files and writes
one. Two made-up names appear in test data only.
