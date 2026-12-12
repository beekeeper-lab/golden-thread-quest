import { expect, test } from "@playwright/test";

// The checkout of the made-up shop in demo-app/checkout-for-repairs.mjs. Every product, price and code is
// invented. Basket: 2 Trail mugs at 12.00 and 1 Field notebook at 16.00. Discount code WELCOME.

const money = (value: number) => `${value < 0 ? "-" : ""}£${Math.abs(value).toFixed(2)}`;

test("checkout shows the right amounts and places the order", async ({ page, request }) => {
  const { discountRate, taxRate } = await (await request.get("/api/summary")).json();
  const subtotal = 2 * 12 + 16;
  const discount = subtotal * discountRate;
  // BUSINESS RULE: tax is a share of what the customer pays for the goods, after the discount.
  const goods = subtotal - discount;
  const tax = goods * taxRate;
  const total = goods + tax;

  await page.goto("/");
  await expect(page.getByTestId("summary-subtotal")).toHaveText(money(subtotal));
  await expect(page.getByTestId("summary-discount")).toHaveText(money(-discount));
  await expect(page.getByTestId("summary-tax")).toHaveText(money(tax));
  await expect(page.getByTestId("summary-total")).toHaveText(money(total));
  await page.getByRole("button", { name: "Buy now" }).click();
  await expect(page.getByRole("heading", { name: "Order placed" })).toBeVisible();
  await expect(page.getByTestId("confirmation-total")).toHaveText(money(total));
});
