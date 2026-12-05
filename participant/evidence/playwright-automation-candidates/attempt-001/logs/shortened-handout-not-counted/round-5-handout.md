# Six test ideas to decide, on your own

Thank you for doing this. It takes about 15 minutes. The shop is made up, so there is nothing you need to know
beyond what is on this page, and there is no "right answer" you are meant to guess. Please work through it alone.
"Not sure" is an allowed answer.

**What you are doing.** For each of six test ideas, decide whether the check should be **automated** (a program
does it), **kept manual** (a person does it), or **dropped** (nobody does it). You decide by following the rules
below, even where you would personally choose otherwise.

## A few words explained

These explanations are an addition for this page. They are not part of the rules.

- **Function:** a small piece of the shop's program with one job.
- **Request:** a message sent to the shop's computer asking it to do something.
- **Page:** what a customer sees in their browser.
- **Sprint:** two weeks of work on the shop.
- **Label:** the name beside an amount on a page, such as "Total".
- **Screen reader:** software that reads a page aloud for someone who cannot see it.

## The shop

- A sprint is two weeks.
- **The checkout page is being redesigned.** Its controls were moved in each of the last three sprints.
- The confirmation page has not changed in the last three sprints and is not being redesigned. It can be opened by
  its own address, without going through the checkout page.
- The shop has one basket and one discount code today.
- The payment provider (the company that takes the money) has a test mode. What it took can be read only on its
  dashboard, by a person who signs in. The provider changed the dashboard's layout twice this year.

## The rules

For each idea, answer these questions **in order, and stop at the first one that gives a decision.**

**1. What does it cost if the fault is missed?**
- An annoyance: no customer is stopped from ordering, no customer is misled, and no amount is wrong. → **DROP.** Stop.
- Some customers are stopped from ordering, or a customer is misled about something that is not an amount. → go on.
- Money: an amount is worked out, shown or taken wrongly, or an order is lost or made twice. → go on.

(If it fits two of these, take the more serious one.)

**2. Is it a duplicate?** Only if the idea says it overlaps with others: would those other ideas, between them, catch
*every* fault this one would catch? If yes → **DROP.** Stop. If no, or not sure → go on.

**3. What kind of question is the result?**
- A question for a person: does it make sense, does it look right, is it still true outside the shop. → **MANUAL.** Stop.
- Part of the question has one exact answer, and part is for a person. → **MANUAL.** Stop.
- The whole question has one exact answer. → go on.

(A result that is one exact figure, which only a signed-in person can read, still counts as one exact answer.)

**4. Is what the test would work through still changing?** That is: did it change in two or more of the last three
sprints, or is it part of a page that is being redesigned? If the test works through several things, the least
settled one decides. If yes → **MANUAL.** Stop. If no → go on.

**5. How often could the fault come back, and what does the test need?**
- Rarely: less than once a quarter, only with a rare event such as a new year or a change in the law. → **MANUAL.** Stop.
- Now and then (the code behind it changes in some sprints, not most), **and** the test needs something beyond the
  shop and a browser, such as another company's system. → **MANUAL.** Stop.
- Anything else → go on.

**6. Otherwise → AUTOMATE.**

## The six ideas

### A. The checkout page is shown within 2 seconds
- Checks: on the shop's reference connection, the checkout page is shown within 2 seconds.
- If the fault is missed: the page appears after three seconds, not two.
- What kind of question it is: it is a time, and it is under 2 seconds or not.
- What the test would work through: the checkout page.
- How often the fault could come back: the page's code is worked on every sprint at present.
- What the test needs: a browser, the shop, and a connection of a known, measured speed, which the shop has not set up.
- Overlaps with: nothing.

### B. The tax for the shop's one basket is the expected figure
- Checks: for the shop's one basket with its one code, the tax in the shop computer's answer is the expected figure.
- If the fault is missed: the tax is wrong on the shop's basket.
- What kind of question it is: the tax in the answer is the expected figure, or it is not.
- What the test would work through: the request that works out the amounts for a basket. Its form has not changed
  in the last three sprints.
- How often the fault could come back: the tax is worked out in the same file as the basket's sums, which is worked
  on in most sprints.
- What the test needs: the shop's own computer is sent a request. No browser.
- Overlaps with: another idea, which is automated. It checks, through the same request, that with a discount code
  the tax is 20% of the goods after the discount, for several baskets with a code, among them the shop's one basket
  with its one code.

### C. What a screen reader reads at the checkout makes sense
- Checks: with a screen reader, a customer hears each amount with its label, in an order that makes sense, and can
  tell what the button does.
- If the fault is missed: customers who rely on a screen reader cannot get through the checkout.
- What kind of question it is: whether what is read aloud makes sense to a listener. A program can find a label that
  is missing, which is another question.
- What the test would work through: the checkout page.
- How often the fault could come back: the page's code is worked on every sprint at present.
- What the test needs: a browser, the shop, and screen-reader software.
- Overlaps with: idea D, below.

### D. The checkout can be completed with the keyboard alone
- Checks: with the Tab and Enter keys and no mouse, a customer can reach the code box and the button, and place the
  order.
- If the fault is missed: customers who cannot use a mouse cannot place an order.
- What kind of question it is: the order is placed with key presses only, or it is not.
- What the test would work through: the checkout page.
- How often the fault could come back: the page's code is worked on every sprint at present.
- What the test needs: a browser and the shop. Nothing else.
- Overlaps with: idea C, above.

### E. The payment provider takes the total, once
- Checks: in the payment provider's test mode, placing one order takes the total shown, one time.
- If the fault is missed: the money taken is not the total, or is taken twice.
- What kind of question it is: one exact amount, taken once. It can be read only on the provider's dashboard, by a
  person who signs in.
- What the test would work through: the provider's dashboard, where the amount is read. The provider changed its
  layout twice this year. The order itself is placed by a request, not through the checkout page.
- How often the fault could come back: the part of the shop that asks the provider for money was last changed five
  sprints ago, and in three of the last ten sprints.
- What the test needs: a browser, the shop, and the payment provider's own system, with a sign-in.
- Overlaps with: another idea, which checks that sending the request to place the same order twice makes one order
  and one charge.

### F. The confirmation shows an order reference and the total charged
- Checks: after the order is placed, the confirmation page shows an order reference and the total that was charged.
- If the fault is missed: a customer who has paid sees no order reference, or sees a total that is not the total
  charged.
- What kind of question it is: the reference is there and the total is the one charged, or not.
- What the test would work through: the confirmation page, opened by its own address. The test does not go through
  the checkout page.
- How often the fault could come back: the confirmation page's code was last changed four sprints ago, and in two of
  the last ten sprints.
- What the test needs: a browser and the shop. Nothing else.
- Overlaps with: another idea, which checks only that an order reference has the right form (the letters GT, a
  hyphen and eight digits).

## Your answers

Please reply with six lines: the letter, the number of the question you stopped at, and the decision. For example
(these are made up):

```
A - stopped at 3 - manual
```

Add anything you found unclear, or would have decided differently yourself. That is as useful as the answers.
