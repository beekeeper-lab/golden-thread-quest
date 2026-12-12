import { expect, test } from "@playwright/test";

// The checkout of the made-up shop in demo-app/phantom-checkout.mjs. Every product, price and code is invented.
// Basket: 2 Trail mugs at 12.00 and 1 Field notebook at 16.00. Discount code WELCOME takes 15% off.
// Run it through tools/phantom-run.mts, which starts the shop, or with: --config phantom.config.ts

type Arrival = { what: string; at: number };

test("the checkout total includes the welcome discount", async ({ page }, testInfo) => {
  // EVIDENCE ONLY. Before the page loads, note the moment each of its two answers is handed to the page's own code.
  // The page's code is not changed, and nothing here waits, retries or alters what the page does.
  await page.addInitScript(() => {
    const arrivals: Arrival[] = [];
    (window as unknown as { phantomArrivals: Arrival[] }).phantomArrivals = arrivals;
    const readJson = Response.prototype.json;
    Response.prototype.json = function json(this: Response) {
      const what = new URL(this.url).pathname.replace("/api/", "");
      return readJson.call(this).then((answer: unknown) => {
        arrivals.push({ what, at: Math.round(performance.now()) });
        return answer;
      });
    };
  });

  await page.goto("/");
  try {
    await expect(page.getByTestId("summary-subtotal")).toHaveText("£40.00");
    await expect(page.getByTestId("summary-discount")).toHaveText("-£6.00");
    // BUSINESS RULE: tax is 20% of what the customer pays for the goods, after the discount. 34.00 x 20% = 6.80.
    await expect(page.getByTestId("summary-tax")).toHaveText("£6.80");
    await expect(page.getByTestId("summary-total")).toHaveText("£40.80");
  } finally {
    // Kept for every run, passing or failing: the order the answers arrived in, and what the page showed.
    const record = await page.evaluate(() => ({
      arrivals: (window as unknown as { phantomArrivals: Arrival[] }).phantomArrivals,
      shown: Object.fromEntries(["subtotal", "discount", "tax", "total"].map((name) => [name, document.querySelector(`[data-testid="summary-${name}"]`)?.textContent ?? ""])),
    }));
    await testInfo.attach("what-happened", { body: JSON.stringify(record), contentType: "application/json" });
  }
});
