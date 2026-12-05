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

---

# The ideas, with their facts and without any decision

## The shop, as the facts take it

These are the facts the levels rest on. They are invented for the exercise.

- A sprint is two weeks, and a release goes out at the end of each sprint.
- **The checkout page is being redesigned this quarter.** Its controls were moved in each of the last three
  sprints. The redesign is to end on 2026-12-31.
- The confirmation page has not changed in the last three sprints and is not in the redesign. The confirmation
  of an order can be opened by its own address, without going through the checkout page.
- The demo has one basket and one discount code today.
- The functions that work out and format amounts, and the requests that apply a code and place an order, are
  called today as they were three sprints ago, though the code inside them is worked on in most sprints.
- The payment provider has a test mode. What it took can be read only on its dashboard, by a person who signs in.
  The provider changed the dashboard's layout twice this year.
- In this made-up shop the participant is the product owner, and is the person who signs off a release.

## The ideas

### C-01. The subtotal is right for several lines and quantities above one

- Checks: The subtotal is the sum of price times quantity over the lines, for baskets of one line, several lines, and a quantity above one.
- Requirement: REQ-01 (must)
- How often the fault could come back: The basket's code is worked on in most sprints.
- What the test would touch: The function that adds up the basket. How it is called has not changed since the shop opened.
- If the fault is missed: Customers pay the wrong amount.
- What kind of question it is: Each basket has one right subtotal.
- What the test needs: Only the shop's own code. The function is called directly.
- Overlaps with: C-05

### C-02. Tax is worked out on the amount after the discount

- Checks: With a discount code, the tax is 20% of the goods after the discount, not of the subtotal before it, for several baskets with a code, among them the demo's one basket with its one code.
- Requirement: REQ-03 (must)
- How often the fault could come back: The tax is worked out in the same file as the basket's sums, which is worked on in most sprints. A redesign once made the server work the tax out on the wrong amount.
- What the test would touch: The request that works out the amounts for a basket. Its form has not changed in the last three sprints.
- If the fault is missed: The tax, and so the total, is wrong on every discounted order.
- What kind of question it is: Each basket has one right tax.
- What the test needs: The shop's own server is sent a request. No browser.
- Overlaps with: C-05, C-15, C-16

### C-03. Amounts are rounded once, at the end, with a half rounding up

- Checks: For prices that give part pence, each amount is rounded to whole pence once, at the end, half up, and no rounded amount is used in a further sum.
- Requirement: REQ-05 (must)
- How often the fault could come back: Rounding is done in the same file as the basket's sums, which is worked on in most sprints.
- What the test would touch: The function that works out the amounts. How it is called has not changed in the last three sprints.
- If the fault is missed: An amount is a penny or two out on some orders.
- What kind of question it is: Each case has one right result, to the penny.
- What the test needs: Only the shop's own code. The function is called directly.
- Overlaps with: C-05

### C-04. A second press, or a resent request, makes one order

- Checks: Sending the request to place the same order twice makes one order and one charge.
- Requirement: REQ-08 (must)
- How often the fault could come back: The code that takes an order is worked on in most sprints.
- What the test would touch: The request that places an order. Its form has not changed in the last three sprints.
- If the fault is missed: An order is made twice and the customer is charged twice.
- What kind of question it is: The number of orders made is one, or it is not.
- What the test needs: The shop's own server is sent a request. No browser.
- Overlaps with: C-14

### C-05. The total on the checkout page is the total that was worked out

- Checks: The checkout page shows, against the label Total, the same figure the server worked out, and each other amount against its own label.
- Requirement: REQ-04 (must)
- How often the fault could come back: The page's code is worked on every sprint at present.
- What the test would touch: The checkout page. Its controls were moved in each of the last three sprints, and the redesign runs until 2026-12-31.
- If the fault is missed: A customer is shown one total and charged another.
- What kind of question it is: The figure on the page is the server's figure, or it is not.
- What the test needs: A browser and the shop. Nothing else.
- Overlaps with: C-01, C-02, C-03

### C-06. The checkout page looks like the agreed design

- Checks: A picture of the checkout page is compared, dot by dot, with a picture of the agreed design.
- Requirement: none: no requirement asks for it
- How often the fault could come back: The page's code is worked on every sprint at present.
- What the test would touch: The checkout page. Its controls were moved in each of the last three sprints, and the redesign runs until 2026-12-31.
- If the fault is missed: A button sits a few dots from where the agreed picture has it.
- What kind of question it is: A program can say that two pictures differ. Whether the difference matters is for a designer to say.
- What the test needs: A browser and the shop. Nothing else.
- Overlaps with: none

### C-07. What a screen reader reads at the checkout makes sense

- Checks: With a screen reader, a customer hears each amount with its label, in an order that makes sense, and can tell what the button does.
- Requirement: REQ-09 (should)
- How often the fault could come back: The page's code is worked on every sprint at present.
- What the test would touch: The checkout page. Its controls were moved in each of the last three sprints, and the redesign runs until 2026-12-31.
- If the fault is missed: Customers who rely on a screen reader cannot get through the checkout.
- What kind of question it is: Whether what is read aloud makes sense to a listener. A program can find a label that is missing, which is another question.
- What the test needs: A browser, the shop, and screen-reader software.
- Overlaps with: C-09

### C-08. The confirmation shows an order reference and the total charged

- Checks: After the order is placed, the confirmation page shows an order reference and the total that was charged.
- Requirement: REQ-06 (must)
- How often the fault could come back: The confirmation page's code was last changed four sprints ago, and in two of the last ten sprints.
- What the test would touch: The confirmation page, opened by its own address after the order has been placed by a request. The test does not go through the checkout page. The confirmation page has not changed in the last three sprints and is not in the redesign.
- If the fault is missed: A customer who has paid sees no order reference, or sees a total that is not the total charged.
- What kind of question it is: The reference is there and the total is the one charged, or not.
- What the test needs: A browser and the shop. Nothing else.
- Overlaps with: C-18

### C-09. The checkout can be completed with the keyboard alone

- Checks: With the Tab and Enter keys and no mouse, a customer can reach the code box and the button, and place the order.
- Requirement: REQ-09 (should)
- How often the fault could come back: The page's code is worked on every sprint at present.
- What the test would touch: The checkout page. Its controls were moved in each of the last three sprints, and the redesign runs until 2026-12-31.
- If the fault is missed: Customers who cannot use a mouse cannot place an order.
- What kind of question it is: The order is placed with key presses only, or it is not.
- What the test needs: A browser and the shop. Nothing else.
- Overlaps with: C-07

### C-10. The checkout page is shown within 2 seconds

- Checks: On the shop's reference connection, the checkout page is shown within 2 seconds.
- Requirement: REQ-11 (could)
- How often the fault could come back: The page's code is worked on every sprint at present.
- What the test would touch: The checkout page. Its controls were moved in each of the last three sprints, and the redesign runs until 2026-12-31.
- If the fault is missed: The page appears after three seconds, not two.
- What kind of question it is: It is a time, and it is under 2 seconds or not.
- What the test needs: A browser, the shop, and a connection of a known, measured speed, which the shop has not set up.
- Overlaps with: none

### C-11. The checkout can be used on a screen 320 pixels wide

- Checks: On a screen 320 pixels wide the checkout can be read and used without scrolling sideways.
- Requirement: REQ-12 (could)
- How often the fault could come back: The page's code is worked on every sprint at present.
- What the test would touch: The checkout page. Its controls were moved in each of the last three sprints, and the redesign runs until 2026-12-31.
- If the fault is missed: On a phone 320 pixels wide the Place order button is off the right-hand edge until the customer scrolls sideways. The customer can still reach it and order.
- What kind of question it is: A program can say whether the page is wider than the screen. Whether it can be read comfortably is for a person.
- What the test needs: A browser and the shop. Nothing else.
- Overlaps with: none

### C-12. An unknown or ended code is refused, and no amount changes

- Checks: A code that is unknown, or past its end date, is refused with a message, and the subtotal, tax and total are what they were.
- Requirement: REQ-07 (should)
- How often the fault could come back: The code that checks a discount is worked on in most sprints. The fault can also arrive by itself, on the day a code ends.
- What the test would touch: The request that applies a code. Its form has not changed in the last three sprints.
- If the fault is missed: An ended code still takes money off the order.
- What kind of question it is: The amounts are unchanged and the answer says refused, or not.
- What the test needs: The shop's own server is sent a request. No browser.
- Overlaps with: none

### C-13. The year in the page's footer is this year

- Checks: The copyright line at the foot of the page shows the current year.
- Requirement: none: no requirement asks for it
- How often the fault could come back: It can only become wrong when the year turns.
- What the test would touch: The footer, which is part of the checkout page.
- If the fault is missed: The footer says 2026 in January 2027.
- What kind of question it is: The year shown is this year, or it is not.
- What the test needs: A browser and the shop. Nothing else.
- Overlaps with: none

### C-14. The payment provider takes the total, once

- Checks: In the payment provider's test mode, placing one order takes the total shown, one time.
- Requirement: REQ-04 (must), REQ-08 (must)
- How often the fault could come back: The module that asks the provider for money was last changed five sprints ago, and in three of the last ten sprints. It is not shared with the code that takes an order.
- What the test would touch: The provider's dashboard, where the amount is read. The provider changed its layout twice this year. The order itself is placed by a request, not through the checkout page.
- If the fault is missed: The money taken is not the total, or is taken twice.
- What kind of question it is: One exact amount, taken once. It can be read only on the provider's dashboard, by a person who signs in.
- What the test needs: A browser, the shop, and the payment provider's own system, with a sign-in.
- Overlaps with: C-04

### C-15. The rate of tax is still the rate in law

- Checks: The 20% the shop charges is still the rate the law sets.
- Requirement: REQ-03 (must)
- How often the fault could come back: Only when the law changes, which is announced at most a few times in ten years.
- What the test would touch: Nothing in the shop. The question is about the law.
- If the fault is missed: The shop charges the wrong tax on every order.
- What kind of question it is: Whether the rate is still the one in law. A test can only compare the shop with a number somebody typed.
- What the test needs: The government's published rate.
- Overlaps with: C-02

### C-16. The tax for the demo's one basket is the expected figure

- Checks: For the demo's one basket with its one code, the tax in the server's answer is the expected figure.
- Requirement: REQ-03 (must)
- How often the fault could come back: The tax is worked out in the same file as the basket's sums, which is worked on in most sprints.
- What the test would touch: The request that works out the amounts for a basket. Its form has not changed in the last three sprints.
- If the fault is missed: The tax is wrong on the demo's basket.
- What kind of question it is: The tax in the answer is the expected figure, or it is not.
- What the test needs: The shop's own server is sent a request. No browser.
- Overlaps with: C-02

### C-17. Amounts are shown with the currency sign and two decimals

- Checks: Each amount is formatted with the currency sign and two decimal places, and a discount as a negative amount, for whole pounds, pence, zero and a negative.
- Requirement: REQ-10 (should)
- How often the fault could come back: The formatting function is used by every page, and pages are worked on in most sprints.
- What the test would touch: The function that formats an amount. How it is called has not changed in the last three sprints.
- If the fault is missed: A discount of five pounds appears as +£5.00, as if it were an extra charge.
- What kind of question it is: Each amount has one right form.
- What the test needs: Only the shop's own code. The function is called directly.
- Overlaps with: none

### C-18. The order reference has the shop's form

- Checks: An order reference is the letters GT, a hyphen, and eight digits.
- Requirement: none: no requirement asks for it
- How often the fault could come back: The code that takes an order, which also makes the reference, is worked on in most sprints.
- What the test would touch: The function that makes a reference. How it is called has not changed in the last three sprints.
- If the fault is missed: A reference comes out as GT-123, not GT-00000123.
- What kind of question it is: The reference has the form, or it has not.
- What the test needs: Only the shop's own code. The function is called directly.
- Overlaps with: C-08

