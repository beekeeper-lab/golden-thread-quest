# Diagnosis: why the checkout test fails about one run in four

"I" is the participant. "The assistant" is the AI coding assistant that worked with me.

**Read this first.** We built this bug ourselves, to practise on. So the cause was known before the first
run. What follows confirms a planted cause from evidence. It does not show that we could have found a
cause we did not already know.

## 1. The cause

The checkout page asks for two things at once: the basket's prices and the customer's discount. It works
out the tax and the total when the prices arrive (line 68 of `demo-app/phantom-checkout.before.mjs`). When
the discount arrives, it shows the discount line and does not work the total out again (lines 71 to 74).

So if the discount arrives second, the page shows the right discount beside a tax and a total that ignore
it. The code is wrong every time. It only shows when the answers come back in that order.

## 2. The evidence

From `logs/failure-rate-run.txt`, a passing run and a failing one:

    run 002  passed  discount at  35 ms, prices at  66 ms            shown: discount -£6.00, tax £6.80, total £40.80
    run 010  FAILED  prices at  66 ms, discount at 101 ms            shown: discount -£6.00, tax £8.00, total £48.00

In run 010 the discount line is right, -£6.00, and the tax is 20% of the full £40.00. That is the page
having worked the total out before it knew the discount.

One failing run proves little. Across all 200:

                       passed FAILED
      discount first      155      0
      prices first          0     45

And the cause on demand. With the application told to send the discount first, 0 of 10 runs failed. Told
to send the prices first, 10 of 10 failed.

## 3. Why retries would have hidden it

The bug is still there but nobody sees it.

We ran the same application, unchanged, with three retries allowed:

    Reported green: 99 of 100 (99.0%).
    Failed on the first try: 23 of 100 (23.0%).
    Green only because of a retry: 22.

A retry loads the page again, and most of the time the answers come back in the kinder order. So the test
goes green without anything being fixed. A dashboard would show 99%. A customer would still see the wrong
total about one visit in four, and a customer does not get a retry.

Retries did not even remove the failure. One run in the hundred failed four times in a row. A team would
see a rare red, run it again, and learn nothing.

Waiting longer does not hide it at all. With each check waiting up to three seconds, not one, 21 of 100
runs still failed. The page never corrects itself, so there is nothing to wait for.

## 4. Why it is not a test defect or an environment problem

**Not a test defect.** The page showed the wrong total. (My answer, picked from three options the
assistant offered.) In every failing run the page had finished, and it showed a total of £48.00 for a
basket that should cost £40.80. The test reported what a customer would have seen. And the test was not
changed to make it pass: its checksum is the same in both records. Only the page changed.

**Not an environment problem.** An environment problem would be something outside the application, such
as a slow computer or a busy network, making a correct page look wrong. Three things say otherwise:

- On the same computer, with the same settings, the failure can be switched on and off by the order of
  the answers alone: 10 of 10, or 0 of 10.
- After the fix, the prices still arrived first in 49 of 150 runs, and every one passed. The awkward
  timing was still there. The page now copes with it.
- With the fix undone, 20 of 60 runs failed again.

The environment decides *when* the fault shows. The application decides *whether* there is a fault.

## 5. What this diagnosis is not

- It is not a discovery. The cause was planted, as said at the top.
- The varying order comes from a random delay we added to the made-up server, to stand in for a real
  network. A real network was never involved.
- To record the order, the test adds a small observer to the page before it loads. The page's own code is
  untouched, but the observer runs inside the page, and we did not measure whether it shifts the timing.
- The failure rate is not a fixed number. It was 22.5% in the measurement and 33.3% with the fix undone,
  a few minutes later. We do not know whether that is chance or the state of the computer.
- One computer, one browser.
