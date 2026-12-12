import { expect, test } from "@playwright/test";

// The checkout of the made-up shop in demo-app/checkout-for-repairs.mjs. Every product, price and code is
// invented. Basket: 2 Trail mugs at 12.00 and 1 Field notebook at 16.00. Discount code WELCOME takes 15% off.

test("checkout shows the right amounts and places the order", async ({ page, baseURL }) => {
  // The amounts are those of the demo basket, which only the local demo shop serves.
  const demoShop = baseURL?.includes("localhost") ?? false;
  await page.goto("/");
  if (demoShop) {
    await expect(page.getByTestId("summary-subtotal")).toHaveText("£40.00");
    await expect(page.getByTestId("summary-discount")).toHaveText("-£6.00");
    // BUSINESS RULE: tax is 20% of what the customer pays for the goods, after the discount. 34.00 x 20% = 6.80.
    await expect(page.getByTestId("summary-tax")).toHaveText("£6.80");
    await expect(page.getByTestId("summary-total")).toHaveText("£40.80");
  }
  await page.getByRole("button", { name: "Buy now" }).click();
  await expect(page.getByRole("heading", { name: "Order placed" })).toBeVisible();
  if (demoShop) await expect(page.getByTestId("confirmation-total")).toHaveText("£40.80");
});
