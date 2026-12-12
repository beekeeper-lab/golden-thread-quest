# Decisions: which test ideas are automated, kept manual, or dropped

For the quest `playwright-automation-candidates`. **Made up:** the shop is the invented checkout of
`participant/context/playwright/requirements.md`, and the facts about it below are invented too.

The criteria and the rule are in `participant/context/playwright/automation-criteria.md`. This file is checked by
`participant/tests/playwright/tools/automation-candidates-check.ts`.

**This is a set of decisions. No test in it has been written by this quest.**

## 1. The shop, as these decisions take it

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

## 2. How to read an idea

The first eight lines of an idea are the facts. The last nine are the decision. A second person deciding
independently is given the facts and the criteria, and not the decision.

- **Overlaps with** is a fact: the other ideas that check something this one also checks, or `none`. If one idea
  names another here, the other names it back.
- **Levels** are the idea's level on each criterion, from the facts.
- **Covered** is a judgment: `none`, or `part:` or `all:` and why. It says whether the ideas this one overlaps with
  catch every fault this one would. Only `all:` makes step 2 of the rule apply.
- **Rule step** is the first step of the rule that applies, and **Decision** is what that step gives.
- **Criteria** are the criteria that step names as having driven the decision.
- **Instead** says, for a manual decision, who checks, when and how; for a dropped one, what is accepted.
- **Score** is F + S + V + J + C. It does not decide.
- **Gut** is what the assistant that drafted these would have decided before it applied the rule. It was written
  before the first round of second decisions and has not been changed since, except for C-16, which is a new
  idea in the third version. Where it differs from the rule, section 4 says so.

## 3. The ideas

### C-01. The subtotal is right for several lines and quantities above one

- Checks: The subtotal is the sum of price times quantity over the lines, for baskets of one line, several lines, and a quantity above one.
- Requirement: REQ-01 (must)
- How often the fault could come back: The basket's code is worked on in most sprints.
- What the test would touch: The function that adds up the basket. How it is called has not changed since the shop opened.
- If the fault is missed: Customers pay the wrong amount.
- What kind of question it is: Each basket has one right subtotal.
- What the test needs: Only the shop's own code. The function is called directly.
- Overlaps with: C-05
- Levels: F3 S3 V3 J3 C3
- Covered: part: C-05 looks at the figures on the page for the orders a person places. It does not try several lines, or a quantity above one.
- Rule step: 6
- Decision: automate
- Criteria: V, J, F
- Reason: It protects the amount every customer pays, the answer is one exact number, and the sum is at risk whenever the basket's code is worked on, which is most sprints.
- Instead: not applicable
- Score: 15
- Gut: automate

### C-02. Tax is worked out on the amount after the discount

- Checks: With a discount code, the tax is 20% of the goods after the discount, not of the subtotal before it, for several baskets with a code, among them the demo's one basket with its one code.
- Requirement: REQ-03 (must)
- How often the fault could come back: The tax is worked out in the same file as the basket's sums, which is worked on in most sprints. A redesign once made the server work the tax out on the wrong amount.
- What the test would touch: The request that works out the amounts for a basket. Its form has not changed in the last three sprints.
- If the fault is missed: The tax, and so the total, is wrong on every discounted order.
- What kind of question it is: Each basket has one right tax.
- What the test needs: The shop's own server is sent a request. No browser.
- Overlaps with: C-05, C-15, C-16
- Levels: F3 S3 V3 J3 C3
- Covered: part: C-16 is one case of this, and is dropped. C-05 sees only the orders a person places before a release. C-15 is about the law, not the sum.
- Rule step: 6
- Decision: automate
- Criteria: V, J, F
- Reason: The tax was wrong once before and nobody saw it by eye. It is money, it is one exact number, and a person repeating the sum at each release would be slower and less sure than a program.
- Instead: not applicable
- Score: 15
- Gut: automate

### C-03. Amounts are rounded once, at the end, with a half rounding up

- Checks: For prices that give part pence, each amount is rounded to whole pence once, at the end, half up, and no rounded amount is used in a further sum.
- Requirement: REQ-05 (must)
- How often the fault could come back: Rounding is done in the same file as the basket's sums, which is worked on in most sprints.
- What the test would touch: The function that works out the amounts. How it is called has not changed in the last three sprints.
- If the fault is missed: An amount is a penny or two out on some orders.
- What kind of question it is: Each case has one right result, to the penny.
- What the test needs: Only the shop's own code. The function is called directly.
- Overlaps with: C-05
- Levels: F3 S3 V3 J3 C3
- Covered: part: C-05 looks at the figures on the page for the orders a person places. The demo's one basket has no part pence, so it cannot show a rounding fault.
- Rule step: 6
- Decision: automate
- Criteria: V, J, F
- Reason: A penny out is money wrong, and it shows only on particular prices that a person trying the shop by hand would not think to pick. The cases are exact, so a program can hold them all.
- Instead: not applicable
- Score: 15
- Gut: automate

### C-04. A second press, or a resent request, makes one order

- Checks: Sending the request to place the same order twice makes one order and one charge.
- Requirement: REQ-08 (must)
- How often the fault could come back: The code that takes an order is worked on in most sprints.
- What the test would touch: The request that places an order. Its form has not changed in the last three sprints.
- If the fault is missed: An order is made twice and the customer is charged twice.
- What kind of question it is: The number of orders made is one, or it is not.
- What the test needs: The shop's own server is sent a request. No browser.
- Overlaps with: C-14
- Levels: F3 S3 V3 J3 C3
- Covered: part: C-14 is one order placed by hand before a release. Nobody sends the request twice in it.
- Rule step: 6
- Decision: automate
- Criteria: V, J, F
- Reason: A double charge is the worst thing this checkout can do, and a person cannot press a button twice in the same instant reliably. A program can send the request twice and count the orders.
- Instead: not applicable
- Score: 15
- Gut: automate

### C-05. The total on the checkout page is the total that was worked out

- Checks: The checkout page shows, against the label Total, the same figure the server worked out, and each other amount against its own label.
- Requirement: REQ-04 (must)
- How often the fault could come back: The page's code is worked on every sprint at present.
- What the test would touch: The checkout page. Its controls were moved in each of the last three sprints, and the redesign runs until 2026-12-31.
- If the fault is missed: A customer is shown one total and charged another.
- What kind of question it is: The figure on the page is the server's figure, or it is not.
- What the test needs: A browser and the shop. Nothing else.
- Overlaps with: C-01, C-02, C-03
- Levels: F3 S1 V3 J3 C2
- Covered: part: those three check that the sums are right. None of them looks at what the page shows.
- Rule step: 4
- Decision: manual
- Criteria: V, S
- Reason: The page this test would read is being rebuilt. A test written now would be rewritten every sprint, and a test that fails every sprint for a reason that is not a fault stops being believed. The sums themselves are protected below the page by C-01 to C-03.
- Instead: Who: the product owner, who signs off each release in this made-up shop. When: before each release, for as long as the checkout page is S1. How: place the demo's basket twice, once without the discount code and once with it. Each time open the browser's network panel, find the answer to the request that worked out the amounts, and compare the subtotal, discount, tax and total on the page, label by label, with that answer. If any figure differs, the release is stopped.
- Score: 12
- Gut: automate

### C-06. The checkout page looks like the agreed design

- Checks: A picture of the checkout page is compared, dot by dot, with a picture of the agreed design.
- Requirement: none: no requirement asks for it
- How often the fault could come back: The page's code is worked on every sprint at present.
- What the test would touch: The checkout page. Its controls were moved in each of the last three sprints, and the redesign runs until 2026-12-31.
- If the fault is missed: A button sits a few dots from where the agreed picture has it.
- What kind of question it is: A program can say that two pictures differ. Whether the difference matters is for a designer to say.
- What the test needs: A browser and the shop. Nothing else.
- Overlaps with: none
- Levels: F3 S1 V1 J2 C2
- Covered: none
- Rule step: 1
- Decision: drop
- Criteria: V
- Reason: A difference from the design costs no customer anything. While the page is rebuilt every sprint the agreed picture is out of date every sprint, so the comparison would report the redesign itself.
- Instead: Accepted: the page may differ from the design in small ways that no test reports. The designer sees the page in the course of the redesign.
- Score: 9
- Gut: drop

### C-07. What a screen reader reads at the checkout makes sense

- Checks: With a screen reader, a customer hears each amount with its label, in an order that makes sense, and can tell what the button does.
- Requirement: REQ-09 (should)
- How often the fault could come back: The page's code is worked on every sprint at present.
- What the test would touch: The checkout page. Its controls were moved in each of the last three sprints, and the redesign runs until 2026-12-31.
- If the fault is missed: Customers who rely on a screen reader cannot get through the checkout.
- What kind of question it is: Whether what is read aloud makes sense to a listener. A program can find a label that is missing, which is another question.
- What the test needs: A browser, the shop, and screen-reader software.
- Overlaps with: C-09
- Levels: F3 S1 V2 J1 C1
- Covered: part: C-09 shows the controls can be reached with keys. It says nothing of what is read aloud.
- Rule step: 3
- Decision: manual
- Criteria: V, J
- Reason: Whether speech makes sense is something a person hears and a program does not. A program that checks that labels exist would pass a page that reads its amounts in a useless order.
- Instead: Who: the product owner, who signs off each release in this made-up shop. When: before each release. How: turn on VoiceOver, the screen reader that comes with the Mac, turn the screen's brightness to nothing, and go through the checkout by ear. It passes if each amount is read out with its label and the button is read out with a name that says it places the order. If not, the fault is written up with a date for its repair before the release goes out.
- Score: 8
- Gut: manual

### C-08. The confirmation shows an order reference and the total charged

- Checks: After the order is placed, the confirmation page shows an order reference and the total that was charged.
- Requirement: REQ-06 (must)
- How often the fault could come back: The confirmation page's code was last changed four sprints ago, and in two of the last ten sprints.
- What the test would touch: The confirmation page, opened by its own address after the order has been placed by a request. The test does not go through the checkout page. The confirmation page has not changed in the last three sprints and is not in the redesign.
- If the fault is missed: A customer who has paid sees no order reference, or sees a total that is not the total charged.
- What kind of question it is: The reference is there and the total is the one charged, or not.
- What the test needs: A browser and the shop. Nothing else.
- Overlaps with: C-18
- Levels: F2 S2 V3 J3 C2
- Covered: part: C-18 is about the form of a reference, and is dropped. It says nothing of the total.
- Rule step: 6
- Decision: automate
- Criteria: V, J
- Reason: A customer who pays and is not told so orders again or calls. The page is settled, so the test will not be rewritten every sprint, and the answer is exact. It needs a browser, which costs more than a unit test, and it is still worth having.
- Instead: not applicable
- Score: 12
- Gut: automate

### C-09. The checkout can be completed with the keyboard alone

- Checks: With the Tab and Enter keys and no mouse, a customer can reach the code box and the button, and place the order.
- Requirement: REQ-09 (should)
- How often the fault could come back: The page's code is worked on every sprint at present.
- What the test would touch: The checkout page. Its controls were moved in each of the last three sprints, and the redesign runs until 2026-12-31.
- If the fault is missed: Customers who cannot use a mouse cannot place an order.
- What kind of question it is: The order is placed with key presses only, or it is not.
- What the test needs: A browser and the shop. Nothing else.
- Overlaps with: C-07
- Levels: F3 S1 V2 J3 C2
- Covered: part: C-07 is about what is read aloud. It does not show that every control can be reached with keys.
- Rule step: 4
- Decision: manual
- Criteria: V, S
- Reason: A program could press the keys. But the order of the controls is exactly what the redesign is changing, so the test would be rewritten every sprint. It is kept manual until the page stops moving.
- Instead: Who: the product owner, who signs off each release in this made-up shop. When: before each release, for as long as the checkout page is S1. How: unplug the mouse and place an order with Tab and Enter only. It passes if the code box and the button can both be reached and the order is placed. If a control cannot be reached, or its focus cannot be seen, that is written up with a date for its repair before the release goes out.
- Score: 11
- Gut: automate

### C-10. The checkout page is shown within 2 seconds

- Checks: On the shop's reference connection, the checkout page is shown within 2 seconds.
- Requirement: REQ-11 (could)
- How often the fault could come back: The page's code is worked on every sprint at present.
- What the test would touch: The checkout page. Its controls were moved in each of the last three sprints, and the redesign runs until 2026-12-31.
- If the fault is missed: The page appears after three seconds, not two.
- What kind of question it is: It is a time, and it is under 2 seconds or not.
- What the test needs: A browser, the shop, and a connection of a known, measured speed, which the shop has not set up.
- Overlaps with: none
- Levels: F3 S1 V1 J3 C1
- Covered: none
- Rule step: 1
- Decision: drop
- Criteria: V
- Reason: A slow page costs no customer their order. Measuring it needs a reference connection the shop has not set up, and the page being measured is not the page that will ship.
- Instead: Accepted: the page may take longer than 2 seconds and no check will say so.
- Score: 9
- Gut: drop

### C-11. The checkout can be used on a screen 320 pixels wide

- Checks: On a screen 320 pixels wide the checkout can be read and used without scrolling sideways.
- Requirement: REQ-12 (could)
- How often the fault could come back: The page's code is worked on every sprint at present.
- What the test would touch: The checkout page. Its controls were moved in each of the last three sprints, and the redesign runs until 2026-12-31.
- If the fault is missed: On a phone 320 pixels wide the Place order button is off the right-hand edge until the customer scrolls sideways. The customer can still reach it and order.
- What kind of question it is: A program can say whether the page is wider than the screen. Whether it can be read comfortably is for a person.
- What the test needs: A browser and the shop. Nothing else.
- Overlaps with: none
- Levels: F3 S1 V1 J2 C2
- Covered: none
- Rule step: 1
- Decision: drop
- Criteria: V
- Reason: Sideways scrolling on the narrowest phones stops nobody ordering, and the layout that decides it is being redrawn every sprint.
- Instead: Accepted: the page may scroll sideways at 320 pixels, and no check will say so.
- Score: 9
- Gut: drop

### C-12. An unknown or ended code is refused, and no amount changes

- Checks: A code that is unknown, or past its end date, is refused with a message, and the subtotal, tax and total are what they were.
- Requirement: REQ-07 (should)
- How often the fault could come back: The code that checks a discount is worked on in most sprints. The fault can also arrive by itself, on the day a code ends.
- What the test would touch: The request that applies a code. Its form has not changed in the last three sprints.
- If the fault is missed: An ended code still takes money off the order.
- What kind of question it is: The amounts are unchanged and the answer says refused, or not.
- What the test needs: The shop's own server is sent a request. No browser.
- Overlaps with: none
- Levels: F3 S3 V3 J3 C3
- Covered: none
- Rule step: 6
- Decision: automate
- Criteria: V, J, F
- Reason: A code that should be refused and is not gives money away on every order that uses it. The end date makes it a rule that breaks on one particular day, which a person checking by hand on another day would not see.
- Instead: not applicable
- Score: 15
- Gut: automate

### C-13. The year in the page's footer is this year

- Checks: The copyright line at the foot of the page shows the current year.
- Requirement: none: no requirement asks for it
- How often the fault could come back: It can only become wrong when the year turns.
- What the test would touch: The footer, which is part of the checkout page.
- If the fault is missed: The footer says 2026 in January 2027.
- What kind of question it is: The year shown is this year, or it is not.
- What the test needs: A browser and the shop. Nothing else.
- Overlaps with: none
- Levels: F1 S1 V1 J3 C2
- Covered: none
- Rule step: 1
- Decision: drop
- Criteria: V
- Reason: This would be among the quickest of the eighteen to write, and it is dropped. It protects nothing a customer needs.
- Instead: Accepted: the footer may show last year for some days in January, until it is noticed.
- Score: 8
- Gut: drop

### C-14. The payment provider takes the total, once

- Checks: In the payment provider's test mode, placing one order takes the total shown, one time.
- Requirement: REQ-04 (must), REQ-08 (must)
- How often the fault could come back: The module that asks the provider for money was last changed five sprints ago, and in three of the last ten sprints. It is not shared with the code that takes an order.
- What the test would touch: The provider's dashboard, where the amount is read. The provider changed its layout twice this year. The order itself is placed by a request, not through the checkout page.
- If the fault is missed: The money taken is not the total, or is taken twice.
- What kind of question it is: One exact amount, taken once. It can be read only on the provider's dashboard, by a person who signs in.
- What the test needs: A browser, the shop, and the payment provider's own system, with a sign-in.
- Overlaps with: C-04
- Levels: F2 S2 V3 J3 C1
- Covered: part: C-04 shows the shop makes one order. It does not show what the provider took.
- Rule step: 5
- Decision: manual
- Criteria: V, F, C
- Reason: The amount taken can be read only on another company's dashboard, behind a sign-in, and the provider redraws that dashboard when it likes. The shop's side of this changes only now and then, so a person reading the dashboard before each release is enough.
- Instead: Who: the product owner, who signs off each release in this made-up shop. When: before each release. How: place one order in the provider's test mode, sign in to the provider's dashboard with the shop's test account, and look for the charge. It passes if there is exactly one charge and it is the total the shop showed. If not, the release is stopped.
- Score: 11
- Gut: manual

### C-15. The rate of tax is still the rate in law

- Checks: The 20% the shop charges is still the rate the law sets.
- Requirement: REQ-03 (must)
- How often the fault could come back: Only when the law changes, which is announced at most a few times in ten years.
- What the test would touch: Nothing in the shop. The question is about the law.
- If the fault is missed: The shop charges the wrong tax on every order.
- What kind of question it is: Whether the rate is still the one in law. A test can only compare the shop with a number somebody typed.
- What the test needs: The government's published rate.
- Overlaps with: C-02
- Levels: F1 S3 V3 J1 C1
- Covered: part: C-02 shows the tax is 20% of the right amount. It cannot show that 20% is still the law.
- Rule step: 3
- Decision: manual
- Criteria: V, J
- Reason: A test that says the rate is 20% only repeats what the code says. Whether 20% is still right is decided outside the shop, and a person has to read it.
- Instead: Who: the product owner, who signs off each release in this made-up shop. When: in the first week of each quarter. How: read the standard rate in the tax authority's published table of rates, and compare it with the 20% in the requirements. If it differs, REQ-03 is reopened and no release goes out until the shop charges the new rate. Write the date of the check in the requirements file.
- Score: 9
- Gut: manual

### C-16. The tax for the demo's one basket is the expected figure

- Checks: For the demo's one basket with its one code, the tax in the server's answer is the expected figure.
- Requirement: REQ-03 (must)
- How often the fault could come back: The tax is worked out in the same file as the basket's sums, which is worked on in most sprints.
- What the test would touch: The request that works out the amounts for a basket. Its form has not changed in the last three sprints.
- If the fault is missed: The tax is wrong on the demo's basket.
- What kind of question it is: The tax in the answer is the expected figure, or it is not.
- What the test needs: The shop's own server is sent a request. No browser.
- Overlaps with: C-02
- Levels: F3 S3 V3 J3 C3
- Covered: all: C-02 sends the same request for several baskets with a code, and the demo's one basket with its one code is among them. There is no fault this would catch that C-02 would not.
- Rule step: 2
- Decision: drop
- Criteria: V
- Reason: It is one case of C-02, at the same layer, through the same request. A second test of the same case adds upkeep and protects nothing more. In the earlier versions this idea was a check of the page, and was wrongly called covered; an independent reader showed that.
- Instead: Accepted: nothing beyond what is accepted for C-02. If C-02 stops including the demo's basket, this decision has to be made again.
- Score: 15
- Gut: drop

### C-17. Amounts are shown with the currency sign and two decimals

- Checks: Each amount is formatted with the currency sign and two decimal places, and a discount as a negative amount, for whole pounds, pence, zero and a negative.
- Requirement: REQ-10 (should)
- How often the fault could come back: The formatting function is used by every page, and pages are worked on in most sprints.
- What the test would touch: The function that formats an amount. How it is called has not changed in the last three sprints.
- If the fault is missed: A discount of five pounds appears as +£5.00, as if it were an extra charge.
- What kind of question it is: Each amount has one right form.
- What the test needs: Only the shop's own code. The function is called directly.
- Overlaps with: none
- Levels: F3 S3 V3 J3 C3
- Covered: none
- Rule step: 6
- Decision: automate
- Criteria: V, J, F
- Reason: A discount shown as an extra charge is an amount shown wrongly, on every page at once, because every page formats its amounts with this one function. Each case has one exact form.
- Instead: not applicable
- Score: 15
- Gut: automate

### C-18. The order reference has the shop's form

- Checks: An order reference is the letters GT, a hyphen, and eight digits.
- Requirement: none: no requirement asks for it
- How often the fault could come back: The code that takes an order, which also makes the reference, is worked on in most sprints.
- What the test would touch: The function that makes a reference. How it is called has not changed in the last three sprints.
- If the fault is missed: A reference comes out as GT-123, not GT-00000123.
- What kind of question it is: The reference has the form, or it has not.
- What the test needs: Only the shop's own code. The function is called directly.
- Overlaps with: C-08
- Levels: F3 S3 V1 J3 C3
- Covered: part: C-08 shows that a reference is there. It does not look at its form.
- Rule step: 1
- Decision: drop
- Criteria: V
- Reason: No requirement asks for the form and no customer loses by a reference that looks odd. In the first version of the rule this was automated, for being cheap and run often. An independent reader showed that was a decision made on ease, and the rule was changed.
- Instead: Accepted: a reference may come out in another form and no test will say so. Whether a reference is shown at all is checked by C-08.
- Score: 13
- Gut: drop

## 4. Where the rule, the score and the gut differ

The rule decides. These are the ideas where the score's suggestion, or the gut decision, is not the rule's decision.

| Idea | Rule | Score suggests | Gut | Why the rule stands |
|---|---|---|---|---|
| C-05 | manual | automate | automate | The gut sees money on a page and wants a test, and so does the score. The rule sees a page that is rebuilt every sprint. The sums are automated below the page |
| C-06 | drop | manual | drop | The score is raised by how often the page changes, which is the reason not to test it. A difference from the design costs no customer anything |
| C-07 | manual | drop | manual | The score adds five numbers and cannot see that one of them, J1, settles it. Customers who use a screen reader are not dropped |
| C-09 | manual | manual | automate | A program could press the keys. The order of the controls is what the redesign is changing |
| C-10 | drop | manual | drop | The score is raised by how often the page changes. A slow page stops nobody ordering, and there is no connection to measure it on |
| C-11 | drop | manual | drop | The score is raised by how often the page changes. Sideways scrolling on the narrowest phones stops nobody ordering |
| C-16 | drop | automate | drop | The score cannot see that C-02 already makes this very check |
| C-18 | drop | automate | drop | The score is at its highest where a test is cheap, exact and run often. None of that is value, and the rule drops every annoyance |

The score disagrees with the rule on 7 of 18 ideas, and the gut on 2 of 18.

**The score is a poor guide here.** It treats the five criteria as if they added up. In the rule they do not: a
low value ends the matter whatever the other four say, and so does a question only a person can answer. The
score is at its highest where a test is cheap, exact and often run, which is the mistake the quest warns about.

## 5. When these decisions are looked at again

On 2027-02-01, a month after the redesign is due to end. If the checkout page has by then changed in no more than
one of the last three sprints, it is no longer S1, and C-05 and C-09 are decided again. That has not been done:
the date has not come.
