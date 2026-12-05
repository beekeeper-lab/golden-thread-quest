# Criteria: is this test worth automating?

For the quest `playwright-automation-candidates`. **Made up:** the shop these are used on is the invented checkout of
`participant/context/playwright/requirements.md`.

These decide, for one test idea, whether it is **automated**, **kept manual**, or **dropped**. They are written so
that a second person, given the same facts about an idea, reaches the same decision without asking the first.

They are used in `participant/context/playwright/candidate-decisions.md` and checked by
`participant/tests/playwright/tools/automation-candidates-check.ts`. The check can tell that a decision follows from
the levels given. It cannot tell that the levels are right.

**This is the third version.** Independent readers showed faults in the first two, and each is kept beside the round
of second decisions that was made with it, in the attempt's `logs/second-decisions/`.

## 1. The five criteria

Each idea gets one level, 1 to 3, on each of the five.

**Where an idea's facts fit two levels of a criterion, the lower level is taken. V is the exception: for V the
higher level is taken**, because a check is worth what its worst miss would cost.

### F. Frequency: how often the fault could come back

This is about the code that could break the thing, not about when tests happen to be run.

| Level | When |
|---|---|
| F1 | Less often than once a quarter: the fault can only come in with a rare event, such as a new year or a change in the law |
| F2 | Now and then: the code behind it changes in some sprints and not in most |
| F3 | All the time: the code behind it changes in most sprints, or is shared with code that does |

### S. Stability: how settled is what the test would touch

"What the test would touch" is everything the test has to drive or read to get its answer: each page, request or
function. It is not the rule being checked. **Where a test touches several things, the least settled one decides.**
A test that would touch nothing in the shop is S3.

| Level | When |
|---|---|
| S1 | It changed in two or more of the last three sprints, or it is, or is part of, a page whose redesign is under way |
| S2 | Not S1, and it is a page or part of a page, the shop's or another company's: its wording and layout change when its owner redesigns it |
| S3 | Not S1 and not a page: it changes only when a requirement, or an agreement with another company, changes |

### V. Value: what it costs when the fault is missed

| Level | When |
|---|---|
| V1 | An annoyance: no customer is stopped from ordering, no customer is misled, and no amount is wrong |
| V2 | Some customers are stopped from ordering, or a customer is misled about something that is not an amount |
| V3 | Money: an amount is worked out, shown or taken wrongly, or an order is lost or made twice |

### J. Judgment: what kind of question the result is

J is about the question, not about how hard the answer is to get at. A result that is one exact figure, which only a
signed-in person can read, is J3. The trouble of reading it belongs to C.

| Level | When |
|---|---|
| J1 | A question for a person: does it make sense, does it look right, is it still true outside the shop |
| J2 | Part of the question has one exact answer, and part is for a person |
| J3 | The whole question has one exact answer |

### C. Cost: what the test needs in order to run

| Level | When |
|---|---|
| C1 | Something beyond the shop's own code and a browser, with or without a browser: another company's system, a real device, a measured connection, other software such as a screen reader, or a fact that is published elsewhere |
| C2 | A browser, and nothing beyond the shop |
| C3 | No browser and nothing beyond the shop: a function is called, or a request is sent to the shop's own server |

C is about how easy the test is to build. S is in part about how easy it is to keep. See section 3.

## 2. The rule

The steps are tried in order. **The first step that applies gives the decision, and no later step is looked at.**

| Step | When | Decision | The criteria that drove it |
|---|---|---|---|
| 1 | V1 | drop | V |
| 2 | Every fault this idea would catch is caught by other ideas that are not dropped | drop | V |
| 3 | J1 or J2 | manual | V and J |
| 4 | S1 | manual | V and S |
| 5 | F1, or C1 with F2 | manual | V and F if F1; V, F and C if not |
| 6 | Anything else | automate | V and J, and F if it is F3 |

Steps 3 to 6 name V because an idea reaches them only by being V2 or V3: that is why it is checked at all, and the
other criterion named is why it is checked in that way.

Step 2 names V because a duplicate adds no value: what it would protect is protected already. Whether every fault is
caught is a judgment. The decider makes it by reading the ideas that the facts say this one overlaps with.

In words:

- **Drop** every check of an annoyance, however cheap it would be. Drop a check that only repeats others.
- **Keep manual** what is wholly or partly a question for a person, what touches something that is still changing,
  what can go wrong only rarely, and what needs something beyond the shop for a fault that comes back only now and
  then.
- **Automate** what is left: it protects customers or money, it has one exact answer, what it touches is settled,
  and the fault can come back.

What step 6 means, spelled out: by the time it is reached, the idea is V2 or V3, is not covered by other ideas, is
J3, is S2 or S3, is F2 or F3, and is not C1 with F2.

## 3. Easy is not the same as worth it

- **No step automates because a test is easy.** C appears in one step, step 5, and there it keeps a test manual.
- **Ease does keep some tests manual, and this is said plainly.** Step 4 keeps a test manual because it would have
  to be rewritten as the page changes, and would fail in the meantime for reasons that are not faults. Step 5 keeps
  one manual because it needs another company's system. In both, what is given up is the automation, not the check:
  V is why the check is still made, by a person.
- A test that would be cheap to write (C3) is dropped by step 1 when it checks an annoyance.
- A test that needs a browser (C2) is still automated by step 6 when it protects customers on a settled page.
- A decision's reason has to say what the test protects. "It is quick to write" is not a reason here.

This has a price. A team with time to spare might automate a cheap check of an annoyance, and this rule will not.
That would be a decision made on cost, and it would be made outside these criteria and said to be so.

## 4. What a manual decision has to say

Who makes the check, when, and how: what they do, what they look for, and what happens if it is not as it should
be, in enough words that the person named could do it from the line alone. A manual check with no owner and no
occasion is a dropped check that has not been admitted.

## 5. What a dropped decision has to say

What is accepted by not checking, in one sentence.

## 6. The score, kept beside the rule

**Score = F + S + V + J + C**, from 5 to 15. It does not decide. It is written beside each decision so the two can be
compared: 12 or more suggests automate, 9 to 11 manual, 8 or fewer drop. Where the score's suggestion and the rule's
decision differ, the decisions file says so and the rule stands.

## 7. What these criteria cannot do

- **They do not find the facts.** How often a fault could come back, and whether a page is settled, are judgments
  made before the rule is used. Two people who disagree about a fact will disagree about the decision.
- **They do not say at which layer to automate.** The risk strategy does that.
- **They are for this shop.** "A release" and "a sprint" mean what the decisions file says they mean here.
- **They are blunt about annoyances.** Every one is dropped, including one that a customer would notice at once.
- **They let a manual check stand as cover.** Step 2 drops an idea whose faults are caught by ideas that are not
  dropped, and a manual idea is not dropped. Such cover is only as good as the manual check being made.
- **They have no clock.** An idea kept manual because what it touches is changing has to be decided again when it
  stops changing. The decisions file gives the date.
