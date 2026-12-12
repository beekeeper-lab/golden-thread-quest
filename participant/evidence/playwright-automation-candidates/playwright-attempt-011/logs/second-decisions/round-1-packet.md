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

---

# The ideas, with their facts and without any decision

## The shop, as the facts take it

These are the facts the levels rest on. They are invented for the exercise.

- A sprint is two weeks, and a release goes out at the end of each sprint.
- The code changes many times a day. Tests that need no browser run on every change.
- Checks that need a browser are made before each release, not on each change.
- **The checkout page is being redesigned this quarter.** Its layout and controls have changed in each of the last
  three sprints. The redesign is to end on 2026-12-31.
- The confirmation page is settled and is not part of the redesign.
- The functions that work out and format amounts, and the requests that apply a code and place an order, change
  only when a requirement changes.
- The payment provider has a test mode. What it took can be read only on its dashboard, by a person who signs in.

## The ideas

### C-01. The subtotal is right for several lines and quantities above one

- Checks: The subtotal is the sum of price times quantity over the lines, for baskets of one line, several lines, and a quantity above one.
- Requirement: REQ-01 (must)
- How often it is needed: On every change to the code: the sum is touched whenever the basket's code is.
- What the test would touch: The function that works out the amounts. It changes only when a requirement changes.
- If the fault is missed: The customer is charged the wrong amount.
- Who can judge the result: A program: each basket has one exact subtotal.
- What the test needs: A function is called. No browser.
- Also caught by: none

### C-02. Tax is worked out on the amount after the discount

- Checks: With a discount code, the tax is 20% of the goods after the discount, not of the subtotal before it.
- Requirement: REQ-03 (must)
- How often it is needed: On every change to the code. This rule was broken once already by a redesign.
- What the test would touch: The function that works out the amounts. It changes only when a requirement changes.
- If the fault is missed: The tax, and so the total, is wrong on every discounted order.
- Who can judge the result: A program: each basket has one exact tax.
- What the test needs: A function is called. No browser.
- Also caught by: none

### C-03. Amounts are rounded once, at the end, with a half rounding up

- Checks: For prices that give part pence, each amount is rounded to whole pence once, at the end, half up, and no rounded amount is used in a further sum.
- Requirement: REQ-05 (must)
- How often it is needed: On every change to the code.
- What the test would touch: The function that works out the amounts. It changes only when a requirement changes.
- If the fault is missed: An amount is a penny or two out on some orders: the money is wrong.
- Who can judge the result: A program: each case has one exact result.
- What the test needs: A function is called. No browser.
- Also caught by: none

### C-04. A second press, or a resent request, makes one order

- Checks: Sending the request to place the same order twice makes one order and one charge.
- Requirement: REQ-08 (must)
- How often it is needed: On every change to the code.
- What the test would touch: The request that places an order. It changes only when a requirement changes.
- If the fault is missed: An order is made twice and the customer is charged twice.
- Who can judge the result: A program: it counts the orders, and there is one.
- What the test needs: A request is sent to the running server. No browser.
- Also caught by: none

### C-05. The total on the checkout page is the total that was worked out

- Checks: The checkout page shows, against the label Total, the same figure the server worked out, and each other amount against its own label.
- Requirement: REQ-04 (must)
- How often it is needed: At each release. Checks that need a browser are made before a release, not on each change.
- What the test would touch: The checkout page. Its layout and controls have changed in each of the last three sprints, and the redesign is still under way.
- If the fault is missed: The customer is shown one total and charged another: the money is wrong.
- Who can judge the result: A program: the figure on the page is the figure worked out, or it is not.
- What the test needs: A browser, and nothing outside the shop.
- Also caught by: none

### C-06. The checkout page looks like the design

- Checks: A picture of the checkout page is compared, dot by dot, with a picture of the agreed design.
- Requirement: none: no requirement asks for it
- How often it is needed: At each release.
- What the test would touch: The checkout page. Its layout and controls have changed in each of the last three sprints, and the redesign is still under way.
- If the fault is missed: The page looks different from the design. Every customer can still complete the order, and the money is right.
- Who can judge the result: A program can say that the pictures differ. A person has to say whether the difference matters.
- What the test needs: A browser, and nothing outside the shop.
- Also caught by: none

### C-07. What a screen reader reads at the checkout makes sense

- Checks: With a screen reader, a customer hears each amount with its label, in an order that makes sense, and can tell what the button does.
- Requirement: REQ-09 (should)
- How often it is needed: At each release.
- What the test would touch: The checkout page. Its layout and controls have changed in each of the last three sprints, and the redesign is still under way.
- If the fault is missed: Customers who use a screen reader cannot complete the order.
- Who can judge the result: Only a person: whether what is read makes sense is a judgment. A program can find a missing label, and that is not the question.
- What the test needs: A browser and a screen reader, on this computer.
- Also caught by: none

### C-08. The confirmation shows an order reference and the total charged

- Checks: After the order is placed, the confirmation page shows an order reference and the total that was charged.
- Requirement: REQ-06 (must)
- How often it is needed: At each release. Checks that need a browser are made before a release, not on each change.
- What the test would touch: The confirmation page. It is settled and is not part of the redesign. Its wording changes when the shop is redesigned.
- If the fault is missed: A customer who has paid is not told so, or is shown a total that was not the one charged: an order looks lost.
- Who can judge the result: A program: the reference is there and the total is the one charged, or not.
- What the test needs: A browser, and nothing outside the shop.
- Also caught by: none

### C-09. The checkout can be completed with the keyboard alone

- Checks: With the Tab and Enter keys and no mouse, a customer can reach the code box and the button, and place the order.
- Requirement: REQ-09 (should)
- How often it is needed: At each release.
- What the test would touch: The checkout page. Its layout and controls have changed in each of the last three sprints, and the redesign is still under way.
- If the fault is missed: Customers who cannot use a mouse cannot complete the order.
- Who can judge the result: A program: the order is placed with key presses only, or it is not.
- What the test needs: A browser, and nothing outside the shop.
- Also caught by: none

### C-10. The checkout page is shown within 2 seconds

- Checks: On the shop's reference connection, the checkout page is shown within 2 seconds.
- Requirement: REQ-11 (could)
- How often it is needed: At each release.
- What the test would touch: The checkout page. Its layout and controls have changed in each of the last three sprints, and the redesign is still under way.
- If the fault is missed: The page is slow. Every customer can still complete the order, and the money is right.
- Who can judge the result: A program: it is a time, and it is under 2 seconds or not.
- What the test needs: A browser and a measured connection that the shop does not have set up.
- Also caught by: none

### C-11. The checkout can be used on a screen 320 pixels wide

- Checks: On a screen 320 pixels wide the checkout can be read and used without scrolling sideways.
- Requirement: REQ-12 (could)
- How often it is needed: At each release.
- What the test would touch: The checkout page. Its layout and controls have changed in each of the last three sprints, and the redesign is still under way.
- If the fault is missed: On the narrowest phones the page scrolls sideways. Every customer can still complete the order, and the money is right.
- Who can judge the result: A program can say whether the page is wider than the screen. A person has to say whether it can be read.
- What the test needs: A browser, and nothing outside the shop.
- Also caught by: none

### C-12. An unknown or expired code is refused, and no amount changes

- Checks: A code that is unknown, or past its end date, is refused with a message, and the subtotal, tax and total are what they were.
- Requirement: REQ-07 (should)
- How often it is needed: On every change to the code.
- What the test would touch: The request that applies a code. It changes only when a requirement changes.
- If the fault is missed: An expired code still takes money off: the money is wrong.
- Who can judge the result: A program: the amounts are unchanged and the answer says refused, or not.
- What the test needs: A request is sent to the running server. No browser.
- Also caught by: none

### C-13. The year in the page's footer is this year

- Checks: The copyright line at the foot of the page shows the current year.
- Requirement: none: no requirement asks for it
- How often it is needed: Once a year, in January.
- What the test would touch: The footer, which is the same on every page. It is settled, and its wording changes when the shop is redesigned.
- If the fault is missed: The footer shows last year. Every customer can still complete the order, and the money is right.
- Who can judge the result: A program: the year is this year, or not.
- What the test needs: A function is called. No browser.
- Also caught by: none

### C-14. The payment provider takes the total, once

- Checks: In the payment provider's test mode, placing one order takes the total shown, one time.
- Requirement: REQ-04 (must), REQ-08 (must)
- How often it is needed: At each release.
- What the test would touch: The provider's test mode. It changes only when the agreement with the provider changes.
- If the fault is missed: The money taken is not the total, or is taken twice.
- Who can judge the result: A program could: it is one exact amount, taken once. But see what the test needs.
- What the test needs: A browser, and the payment provider's own system: its test mode shows what was taken only on a dashboard that a person signs in to.
- Also caught by: none

### C-15. The rate of tax is still the rate in law

- Checks: The 20% the shop charges is still the rate the law sets.
- Requirement: REQ-03 (must)
- How often it is needed: Less than once a quarter: the rate is announced at a budget.
- What the test would touch: Nothing in the shop: the question is about the law.
- If the fault is missed: The shop charges the wrong tax on every order.
- Who can judge the result: Only a person: whether the rate is still true is a fact outside the shop. A test can only compare the shop with a number someone typed.
- What the test needs: No browser.
- Also caught by: none

### C-16. The tax shown on the checkout page for the usual basket is the expected figure

- Checks: For the one basket the demo has, with its one code, the checkout page shows the expected tax.
- Requirement: REQ-03 (must)
- How often it is needed: At each release.
- What the test would touch: The checkout page. Its layout and controls have changed in each of the last three sprints, and the redesign is still under way.
- If the fault is missed: The tax shown is wrong: the money is wrong.
- Who can judge the result: A program: the figure is the expected one, or not.
- What the test needs: A browser, and nothing outside the shop.
- Also caught by: C-02 catches a tax that is worked out wrongly, and C-05 catches a figure shown wrongly or against the wrong label. Between them they catch every fault this would.

### C-17. Amounts are shown with the currency sign and two decimals

- Checks: Each amount is formatted with the currency sign and two decimal places, and a discount as a negative amount, for whole pounds, pence, zero and a negative.
- Requirement: REQ-10 (should)
- How often it is needed: On every change to the code.
- What the test would touch: The function that formats an amount. It changes only when a requirement changes.
- If the fault is missed: A discount shown as a positive amount tells the customer something untrue. The money is right.
- Who can judge the result: A program: each amount has one exact form.
- What the test needs: A function is called. No browser.
- Also caught by: none

### C-18. The order reference has the shop's form

- Checks: An order reference is the letters GT, a hyphen, and eight digits.
- Requirement: none: no requirement asks for it
- How often it is needed: On every change to the code.
- What the test would touch: The function that makes a reference. It changes only when a requirement changes.
- If the fault is missed: A reference looks odd. Every customer can still complete the order, and the money is right.
- Who can judge the result: A program: the reference has the form, or not.
- What the test needs: A function is called. No browser.
- Also caught by: none

