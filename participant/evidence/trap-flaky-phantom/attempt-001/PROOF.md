# PROOF: The Flaky Phantom

"I" is the participant. "The assistant" is the AI coding assistant that worked with me.

## 1. What this is

A made-up checkout page asks for two things at once, the basket's prices and the customer's discount. It
works out the total when the prices arrive and not again when the discount arrives. So when the discount
comes back second, the page shows a total with no discount in it: £48.00 where £40.80 is right.

We built that bug on purpose, with a test that checks the amounts on the page. The cause was therefore known
from the start. This is practice at showing a cause from evidence, not a discovery.

The test was run 200 times against the application as first written. It failed 45 times, and every failure
was a run where the prices arrived first. Then the page was fixed to wait for both answers. The fixed
application was run 150 times with no failure, and the failure came back when the fix was undone.

Two demonstrations were run before the fix, to see what hiding the failure looks like: three retries, and
a longer wait. Neither is part of the fix.

Where things are:

- the test: `participant/tests/playwright/phantom.spec.ts`, with its settings in `phantom.config.ts`
- the application, before and after the fix: `participant/tests/playwright/demo-app/phantom-checkout.before.mjs`
  and `phantom-checkout.mjs`
- the runner: `participant/tests/playwright/tools/phantom-run.mts`
- the diagnosis: `participant/context/traps/phantom/diagnosis.md`
- the fix and the two records: `fix.diff` and `logs/` beside this file

## 2. The seven criteria

Each quoted line is copied from the file named above it. `R` is `logs/failure-rate-run.txt`, `X` is
`logs/fixed-run.txt`, `D` is `fix.diff`, and `G` is the diagnosis.

**Criterion 1. The test fails at a measured rate between one in five and one in three over at least thirty
runs.** 200 runs, no retries.

From `R`:

        Failed: 45 of 200. Failure rate: 22.5%.
        Between one in five (20.0%) and one in three (33.3%)? YES

**Criterion 2. Evidence is kept from failing runs.** For every run, passing or failing, the record keeps the
order the two answers arrived in and what the page showed. The first failing run:

From `R`:

        run 010  FAILED  prices at  66 ms, discount at 101 ms            shown: discount -£6.00, tax £8.00, total £48.00
          Locator:  getByTestId('summary-tax')
          Expected: "£6.80"
          Received: "£8.00"

**Criterion 3. The diagnosis names a cause and cites the evidence that shows it.** Parts 1 and 2 of `G`.

From `G`:

    out the tax and the total when the prices arrive (line 68 of `demo-app/phantom-checkout.before.mjs`). When

From `R`, the pattern the diagnosis cites:

          discount first      155      0
          prices first          0     45

**Criterion 4. The diagnosis says why retries would have hidden the cause.** Part 3 of `G`, with the retries
actually run.

From `G`:

    The bug is still there but nobody sees it.

From `R`:

        Reported green: 99 of 100 (99.0%).
        Green only because of a retry: 22.

**Criterion 5. The fix adds no retry, sleep or longer timeout.** The fix is a change to the page's code only.
The test and its settings have the same checksums in both records.

From `D`:

        retr: 0
        sleep: 0
        timeout: 0

From `R` and, the same line, from `X`:

        9a961f77bdf486b0  phantom.config.ts
        68e2fa1c07d8942b  phantom.spec.ts

**Criterion 6. One hundred runs after the fix show no failure.** 150 runs. The order that used to fail still
came up 49 times, and passed each time.

From `X`:

        Failed: 0 of 150.
          prices first         49      0

**Criterion 7. Reverting the fix brings the failure back.**

From `X`:

        Failed: 20 of 60. Failure rate: 33.3%.

## 3. How a test defect and an environment problem were ruled out

Part 4 of `G` has the full account. In short:

- **Not a test defect.** The page showed the wrong total. In every failing run the finished page showed
  £48.00 for a basket that should cost £40.80, and the test was never changed.
- **Not an environment problem.** On one computer with one set of settings, the failure can be switched on
  and off by the order of the answers alone: 10 of 10 runs, or 0 of 10. After the fix the awkward order
  still happened, 49 times in 150, and the page coped.

## 4. Who did what

**Mine**

- Choosing the fix: change the page so it works out the total only once both answers are in. Of retrying
  and waiting longer I said "the others just hide it".
- "The bug is still there but nobody sees it", in the diagnosis.
- "The page showed the wrong total", picked from three options, in the diagnosis.
- The reflection in part 8. The first answer was picked from three options.
- I ran every command that starts the application.

**Recommended by the assistant and agreed by me**

- The bug itself, and the random delay that stands in for a network.
- Recording the order of arrival for every run, passes included.
- The two demonstrations, retries and a longer wait.
- 200 runs for the measurement, where the quest asks for at least thirty.

**The assistant's**

- The application, the test, the settings, the runner and the fix as code.
- The predictions made before each run.
- The correction to my answer on waiting longer: I said both other choices hide the failure. Waiting does
  not hide it at all, and the run showed that.
- The wording of the diagnosis and of this document, apart from my own answers. I read and approved each
  part.

## 5. Limits

- **The cause was planted.** Nothing here shows we could find a cause we did not already know.
- **The varying order is a stand-in.** A random delay in the made-up server plays the part of a network.
- **The failure rate moved.** 22.5% in the measurement, then 33.3% with the fix undone, minutes later. The
  rate with the fix undone sits at the very edge of the quest's range. We do not know why it moved.
- **150 clean runs is not proof.** By the assistant's sums, if the fixed page still went wrong one time in
  fifty, 150 clean runs would happen about one time in twenty. The forced order, 0 of 10, and the code
  itself are the stronger evidence that the fix is complete.
- **The observer.** The test adds a small recorder to the page to note the order. We did not measure
  whether it shifts the timing.
- **One at a time, one computer, one browser.** The stretch goals, the rate under parallel load and a check
  that fails the build when a test needs a retry, were not attempted.
- **Not checkable from these files:** which words are mine, and that the runs happened in the order told.

## 6. Sensitive values

There are none. The shop, its products, prices and discount code are made up. The application ran on this
computer only, and nothing was sent to or written to any outside system. The files hold no names,
addresses, logins or credentials. `logs/secret-scan.txt` is the repository's own scanner run over every
file of this quest.

## 7. Mistakes made and corrected

- **I said retrying and waiting both hide the failure.** Waiting does not hide it. With a longer wait the
  test failed just as often. The assistant said so before the run, and the run agreed.
- **The trial misled, as trials do.** Ten runs gave five failures. The 200 gave 22.5%. Nothing was changed
  between them.
- **The assistant's numbers were at the edge twice.** It predicted two or three failures in the trial and
  got five. It predicted about 35 runs with prices first after the fix and got 49.
- **The assistant wrote "an hour later" in the diagnosis without checking.** The two records were eight
  minutes apart. Corrected before it was written to the file.
- **The assistant gave no time estimate for the slowest section,** so the measurement looked stuck for
  several minutes. It was not, and nothing was lost.
- **The longer-wait demonstration was described as a two-second pause and built as checks that wait up to
  three seconds.** Said at the time. It tests the same idea and keeps any pause out of the test file.

## 8. Reflection

**What would you have concluded if you had run it only three times, and why is a hundred more convincing
than thirty?**

From three runs I would have concluded that the test is fine and the app works. In our own record the
first nine runs all passed, and the bug was there the whole time.

More runs catch the rare failures.
