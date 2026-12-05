# Criteria: is this test worth automating?

For the quest `playwright-automation-candidates`. **Made up:** the shop these are used on is the invented checkout of
`participant/context/playwright/requirements.md`.

These decide, for one test idea, whether it is **automated**, **kept manual**, or **dropped**. They are written so
that a second person, given the same facts about an idea, reaches the same decision without asking the first.

They are used in `participant/context/playwright/candidate-decisions.md` and checked by
`participant/tests/playwright/tools/automation-candidates-check.ts`. The check can tell that a decision follows from
the levels given. It cannot tell that the levels are right.

## 1. The five criteria

Each idea gets one level, 1 to 3, on each of the five. **Where two levels both fit, the lower level is taken.**

### F. Frequency: how often the check has to be made

| Level | When |
|---|---|
| F1 | Once, or less often than once a quarter |
| F2 | At each release, and not between releases |
| F3 | On every change to the code |

### S. Stability: how settled is the thing the test would touch

"The thing the test would touch" is the page, the request or the function that the test itself calls or reads. It is
not the rule being checked.

| Level | When |
|---|---|
| S1 | It has changed in each of the last three sprints, or a redesign of it is under way |
| S2 | It is settled, and its wording or layout changes when the shop is redesigned |
| S3 | It changes only when a requirement changes |

### V. Value: what it costs when the fault is missed

| Level | When |
|---|---|
| V1 | An annoyance. Every customer can still complete the order, and the money is right |
| V2 | Some customers cannot complete the order, or a customer is told something untrue that changes no money |
| V3 | The money is wrong, or an order is lost or made twice |

### J. Judgment: who can tell that the result is right

| Level | When |
|---|---|
| J1 | Only a person can: the question is whether something makes sense, looks right, or is still true outside the shop |
| J2 | A program can judge part of it, and a person has to judge the rest |
| J3 | A program can judge all of it: there is one exact expected result |

### C. Cost: what the test costs to build and to keep

| Level | When |
|---|---|
| C1 | It needs something outside the shop's own code and a browser: another company's system, a real device, a measured connection |
| C2 | It needs a browser, and nothing outside the shop |
| C3 | It needs no browser: a function is called, or a request is sent |

**C is the only criterion about how easy the test is.** It never decides alone: see section 3.

## 2. The rule

The steps are tried in order. **The first step that applies gives the decision, and no later step is looked at.**

| Step | When | Decision | The criteria that drove it |
|---|---|---|---|
| 1 | V1, and any of F1, S1, C1 | drop | V, and each of F, S, C that is at level 1 |
| 2 | Every fault this idea would catch is caught by other ideas, named, that are not dropped | drop | V |
| 3 | J1 | manual | J |
| 4 | S1 | manual | S |
| 5 | F1, or C1 with F2 | manual | F if F1; F and C if not |
| 6 | V2 or V3, and either J3 or F3 | automate | V, and each of J, F that is at level 3 |
| 7 | V2 or V3, and step 6 did not apply | manual | V, J, F |
| 8 | V1, F3 and C3 | automate | V, F, C |
| 9 | Anything else | drop | V |

Step 2 names V because a duplicate adds no value: what it would protect is protected already.

In words:

- **Drop** a check of an annoyance when it is rare, when what it touches is changing, or when it is costly. Drop a
  check that only repeats others.
- **Keep manual** what only a person can judge, what touches something that is still changing, what is needed
  rarely, and what needs another company's system at each release.
- **Automate** what protects customers or money, is needed again and again, touches something settled, and has a
  result a program can judge.

## 3. Easy is not the same as worth it

- No step gives a decision from C alone. Wherever C is named, V or F is named with it.
- A test that would be easy to write (C3) is dropped by step 1 when it checks an annoyance that is rarely needed.
- A test that would be awkward to write (C2) is still automated by step 6 when it protects money on a settled page.
- A decision's reason has to say what the test protects and why now. "It is quick to write" is not a reason here.

## 4. What a manual decision has to say

Who makes the check, when, and how: what they do and what they look for. A manual check with no owner and no
occasion is a dropped check that has not been admitted.

## 5. What a dropped decision has to say

What is accepted by not checking, in one sentence.

## 6. The score, kept beside the rule

**Score = F + S + V + J + C**, from 5 to 15. It does not decide. It is written beside each decision so the two can be
compared: 12 or more suggests automate, 9 to 11 manual, 8 or fewer drop. Where the score's suggestion and the rule's
decision differ, the decisions file says so and the rule stands.

## 7. What these criteria cannot do

- **They do not find the facts.** How often a check is needed, and whether a page is settled, are judgments made
  before the rule is used. Two people who disagree about a fact will disagree about the decision.
- **They do not say at which layer to automate.** The risk strategy does that.
- **They are for this shop.** "Each release" and "a sprint" mean what the decisions file says they mean here.
