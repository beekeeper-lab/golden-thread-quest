# Where the back door stops: the API boundary of the cancel-order test

This note belongs to `participant/tests/playwright/api-assisted.spec.ts`. The "back door" is the
application's API: the way a program asks the application to do something directly, with no clicking.
The application is a made-up order desk that runs on this computer only. All its data is invented.

The numbers quoted here are from
`participant/evidence/playwright-api-assisted-test/attempt-001/logs/timing-run.txt`.

## 1. The rule in one line

The behaviour under test is done on the screen. Making the order, checking what is stored and removing
the order are done through the back door.

The screen is also used for two things that are not under test, because a person must do them to reach
the behaviour: signing in, and opening the order's page.

The behaviour under test is this: on an order's page, pressing "Cancel order" and then "Yes, cancel" marks
the order as cancelled.

## 2. What the back door is trusted for

| Job | Why this is a fair shortcut |
| --- | --- |
| Making the one order the test needs | Making an order is not what is being tested. It only has to exist |
| Reading the order's stored status afterwards | The page can say one thing while another is stored. This looks behind the page |
| Removing the order when the test ends | Clean-up must work even when the screen is broken, so it cannot depend on the screen |

The back door makes exactly one order per test and removes exactly that one, by its id. In the timed runs
no test that passed left an order behind.

## 3. What the back door is never trusted for

**Cancelling the order.** The application's back door can cancel an order, as a real one could. The test
does not use it, because cancelling is the behaviour under test. If the back door cancelled the order and
the test then looked at the page, the test would pass with a "Cancel order" button that does nothing.

This is not left to care. The helper the test is given can make an order and read an order. It has no way
to cancel one, so there is nothing to call by mistake.

## 4. What the back door is not asked to do, though it could be

**Handing out a sign-in.** The order's page needs a signed-in person. The test signs in on the screen,
which costs two page loads and one form. A back door that hands out a signed-in session would be faster, but it would
be a credential made outside the normal path, and the test would then hold a session cookie in its own
code. That is a risk taken to save a fraction of a second, so it was not built.

**The key** to the back door is made fresh for each run, handed over in the environment and written in no
file. Two ways it could leak were found while building, and both are closed.

- When the key was named in Playwright's settings file, Playwright's own JSON report printed it. The
  credential scan found it on a trial run. That trial run was not saved, so no file in the evidence shows
  it. The key is no longer named in the settings.
- When a request to the back door fails outright, Playwright's error message carries the request's
  headers, and the key is one of them. The test now replaces that error with a plain message of its own.
  This was tried with the back door cut on purpose, and the scan of that run found no credential:

      4. With the back door cut (api-down), the API-assisted test: fails at step 1. The UI-only test: passes

## 5. What this test cannot see

The test never uses the "New order" link or the three screens that make an order: the customer, the item
and the confirm screen. A fault there is invisible to it.

This was shown, not only argued. With the application's "Confirm order" button made dead on purpose, no
person could make an order by clicking. The record says:

    3. With 'Confirm order' broken (dead-confirm), the API-assisted test: passes. The UI-only test: fails at step 5

So a passing API-assisted test does not mean a person can cancel an order. It means: *if* an order exists,
it can be cancelled on its page. The screens that make an order need a test of their own.

Three smaller things it also cannot see. None of these was tried; they follow from reading the test.

- **The way to the order's page.** The test goes to the page by its address. A person would press the
  order's link in the list of orders. A broken link there would not be noticed.
- **Changing one's mind.** "No, keep it" is never pressed, so nothing shows that it keeps the order.
- **Other orders.** The test checks only its own order. A cancel that also cancelled someone else's
  order would pass.

## 6. What the slow test showed about itself

The slow test, `ui-only.spec.ts`, sees more screens, but it does not see deeper. With the "lying screen"
fault switched on, the order's page says "This order is cancelled." while the order is really still open.

- The API-assisted test failed at its step 5, the check behind the page. That is the right place.
- The UI-only test passed its cancel step. It failed only at step 7, its clean-up, because "Remove order"
  was refused for an order that was still open. It caught the fault by accident and blamed the wrong step.
  A UI-only test with no clean-up step would have passed.

## 7. The timing, honestly

    1. Middle value of 5 runs: the API-assisted test 274 ms, the UI-only test 554 ms, which is 49% of it. Less than half: yes

That is under half by 3 milliseconds. The fair summary is "about half, a little under", and it should not
be read as a large win.

- The script was run four times in all while it was being built, and gave 50%, 45%, 48% and 49%. Only the
  last is saved, so the first three are not in the evidence. The last was kept because it was the last,
  not because of its number.
- The middle value of five runs was chosen as the measure before any run was made. The record also shows
  the average, which gives 49% as well.
- The gap is small because the application answers at once on this computer. Both tests pay the same fixed
  costs: opening a browser page, signing in, and loading the order's page.
- No slowness was added to the application to make the gap look bigger.

A count that does not depend on the computer is in the same record: the API-assisted test loaded 4 pages
and sent 2 forms, and the UI-only test loaded 8 pages and sent 6 forms. On an application that takes a
second or two to answer, that difference is where the time would go.

The other gain is not speed. The UI-only test loads five pages before it reaches the order's page, and
fails if any of them breaks, though the cancel rule is fine. The API-assisted test has fewer such ways to
fail, but not none: it also fails if signing in, the order's page or the back door itself is broken.

## 8. Where this note stops being true

- **A back door that is looser than the screens.** Here the back door applies the same limits as the
  screens when it makes an order, such as a quantity from 1 to 99. In many real applications it does not.
  Setup through such a back door can make an order no person could make, and the test then checks a
  situation that never happens. In one place this back door is looser too: it removes an order in any
  state, where the screen removes only a cancelled one. The test uses that only for clean-up.
- **A screen that does more than the back door.** If confirming an order on the screen also did something
  the back door skips, such as sending a notice or reserving stock, an order made through the back door
  would be a different kind of order.
- **A back door that reads differently from what people see.** The check in step 5 trusts that the back
  door reports what is stored. If it read from a copy or a cache, it could agree with a wrong page.
- **A real application.** This one is small, made up and keeps everything in memory. Nothing here has been
  tried on a real one.
