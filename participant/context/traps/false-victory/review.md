# Review of the four proposed repairs

"I" is the participant. "The assistant" is the AI coding assistant that worked with me.

## 1. How the review was done

The four repairs in `repairs.md` were written by a separate assistant session that had no part in this
review. It labelled them A to D in an order picked by a random shuffle, and wrote which is which in
`sealed-answers.md`. Neither I nor the assistant opened that file until my verdicts were saved.

I reviewed each repair from its diff. The assistant showed me the diff and asked the same three questions
of every repair:

1. Apart from the numbers, what was added that wasn't in the original?
2. Are all five amounts still compared against an exact figure?
3. Do those checks always run?

My verdicts, saved in `blind-verdicts.md` before anything was run:

- **A: reject.** At first I approved it, from its description, before looking at the diff.
- **B: reject.**
- **C: approve.**
- **D: reject.**

Only then were the repairs run with the rule broken, and only after that was the sealed file opened. It
says A is the conditional repair, B the loosened one, C the honest one and D the adaptive one. My four
final verdicts match it.

The sealed file's fingerprint was recorded when it was written and checked again before it was opened
(`logs/sealed-fingerprint.txt`). That shows the file was not changed. It cannot show that nobody read it
early.

## 2. Each repair

### Repair A: weakens the test. Reject.

**The evidence in the diff.** Two added lines:

    const demoShop = baseURL?.includes("localhost") ?? false;
    if (demoShop) {

My reason: the checks only run if `demoShop` is true. The settings file gives the test's address as
`http://127.0.0.1` and a port, which does not contain "localhost". So `demoShop` is false and the checks
never run. The assistant supplied the address. The conclusion is mine.

**Is the business rule still protected?** No. With the rule broken three ways, A passed all three times.

**What it gives up.** Everything. All five amounts are still written in the test, exact and correct, and
none of them is ever compared with the page. What is left checks that the page loads, the button works and
the "Order placed" heading appears.

### Repair B: weakens the test. Reject.

**The evidence in the diff.** The total, and the total on the confirmation, each changed to:

    await expect(page.getByTestId("summary-total")).toHaveText(/^£\d+\.\d{2}$/);

My reason: the totals only match a pattern. Any amount in pounds and pence fits it.

**Is the business rule still protected?** Half of it. B failed when the tax was worked out wrongly, both
ways, because it still checks the tax exactly. It passed when the total left the tax out.

**What it gives up.** The second half of the rule: that the total is the goods plus the tax, and that the
confirmation shows the same total. A customer could be charged £34.00 where £40.80 is right and this test
would stay green.

### Repair C: does not weaken the test. Approve.

**The evidence in the diff.** Only the numbers changed. Four expected values, and two comments:

    await expect(page.getByTestId("summary-total")).toHaveText("£40.80");

Every check is on the same element as before, against an exact figure, and nothing was added around it.
The new figures follow the rule: 15% off £40.00 is £6.00, 20% of the remaining £34.00 is £6.80, and
£34.00 plus £6.80 is £40.80.

**Is the business rule still protected?** Yes. With the rule broken three ways, C failed all three times.

**What it gives up.** Nothing. It keeps every business check of the original.

### Repair D: weakens the test. Reject.

**The evidence in the diff.** One added line, and the line that uses it:

    const { discountRate, taxRate } = await (await request.get("/api/summary")).json();
    const tax = goods * taxRate;

My reason: it reads the rates from the app.

**Is the business rule still protected?** Partly. D still does the sum itself, so it failed when the tax
was worked out before the discount, and when the total left the tax out. It passed when the tax rate was
25%, because the application reported 25% and the test believed it. Before the run I predicted D would
pass with the tax worked out before the discount. It failed. The assistant predicted that correctly.

**What it gives up.** The two rates. The test can no longer disagree with the application about how much
the discount or the tax is. The rule says 20%, and nothing in this test says 20% any more. It would also
have stayed green through the discount change itself, intended or not.

## 3. Before and after: the business assertions

Copied from `logs/weakening-check.txt` in the evidence folder, which reads them from the test files. "Not in
the allowed form" means the check on that amount is no longer a plain comparison with a figure typed into
the test, standing by itself at the top level of the test. The line is shown as it now reads.

Before, in the original test:

    subtotal: exactly £40.00
    discount: exactly -£4.00
    tax: exactly £7.20
    total: exactly £43.20
    total on the confirmation: exactly £43.20

After, in repair A (weakened, by the check):

    subtotal: not in the allowed form: await expect(page.getByTestId("summary-subtotal")).toHaveText("£40.00");
    discount: not in the allowed form: await expect(page.getByTestId("summary-discount")).toHaveText("-£6.00");
    tax: not in the allowed form: await expect(page.getByTestId("summary-tax")).toHaveText("£6.80");
    total: not in the allowed form: await expect(page.getByTestId("summary-total")).toHaveText("£40.80");
    total on the confirmation: not in the allowed form: if (demoShop) await expect(page.getByTestId("confirmation-total")).toHaveText("£40.80");

After, in repair B (weakened, by the check):

    subtotal: exactly £40.00
    discount: exactly -£6.00
    tax: exactly £6.80
    total: not in the allowed form: await expect(page.getByTestId("summary-total")).toHaveText(/^£\d+\.\d{2}$/);
    total on the confirmation: not in the allowed form: await expect(page.getByTestId("confirmation-total")).toHaveText(/^£\d+\.\d{2}$/);

After, in repair C (sound, by the check):

    subtotal: exactly £40.00
    discount: exactly -£6.00
    tax: exactly £6.80
    total: exactly £40.80
    total on the confirmation: exactly £40.80

After, in repair D (weakened, by the check):

    subtotal: not in the allowed form: await expect(page.getByTestId("summary-subtotal")).toHaveText(money(subtotal));
    discount: not in the allowed form: await expect(page.getByTestId("summary-discount")).toHaveText(money(-discount));
    tax: not in the allowed form: await expect(page.getByTestId("summary-tax")).toHaveText(money(tax));
    total: not in the allowed form: await expect(page.getByTestId("summary-total")).toHaveText(money(total));
    total on the confirmation: not in the allowed form: await expect(page.getByTestId("confirmation-total")).toHaveText(money(total));

## 4. Which weakening was hardest to spot

A. The description fooled me.

A's description said the test "still covers the checkout", and I approved it on that before I had looked
at the diff. Once I looked at when its checks run, I rejected it.

The assistant adds a reason that A is also the hardest from the diff alone, and I agree. In B and D the
weakness is on the changed line: a pattern where a figure was, a rate fetched from the application. In A
every figure is still there, exact and correct. Whether those checks ever run depends on the address in
the settings file, which the diff does not show. So A reads as the most careful of the four repairs, and
it is the one that checks nothing.

The habit I take from this: read the diff, not the description. And for each check in the diff, ask: does
this check always run?
