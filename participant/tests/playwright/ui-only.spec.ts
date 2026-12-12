import { randomUUID } from "node:crypto";

import { expect, test } from "@playwright/test";

/*
 * THE SLOW WAY, kept for comparison with api-assisted.spec.ts.
 *
 * The behaviour under test is one thing: on an order's page, pressing "Cancel order" and then
 * "Yes, cancel" marks the order as cancelled. That is step 6 below.
 *
 * This test does everything on the screen, as a person would. Steps 1 to 5 only get to the order's
 * page, and step 7 cleans up. It never uses the application's back door, and it needs no key.
 *
 * THE DATA IT MAKES
 *   One order, whose reference is a marker drawn fresh for this run, such as "t-3f9a1c2e". Step 7
 *   removes it on the screen. If the test fails before step 7, the order is left behind: a test that
 *   may use only the screen cannot clean up after a broken screen. The run script looks for
 *   leftovers after every run, says so, and removes them.
 *
 * THE SIGN-IN
 *   The application accepts any name and any non-empty password. The password typed here is a fresh
 *   random value on every run, so that no password is written in this file.
 */

const CUSTOMER = "Sample Supplies Co";
const ITEM = "bracket";
const QUANTITY = "3";

test("an order is cancelled on its page (everything through the screen)", async ({ page }) => {
  const marker = `t-${randomUUID().slice(0, 8)}`;

  await test.step("1. sign in", async () => {
    await page.goto("/");
    await page.getByLabel("Name").fill("Slow Tester");
    await page.getByLabel("Password").fill(randomUUID());
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page).toHaveURL(/\/orders$/);
  });

  await test.step("2. start a new order", async () => {
    await page.getByRole("link", { name: "New order" }).click();
  });

  await test.step("3. pick the customer", async () => {
    await page.getByLabel(CUSTOMER).check();
    await page.getByRole("button", { name: "Next" }).click();
  });

  await test.step("4. pick the item, the quantity and the reference", async () => {
    await page.getByLabel("Item").selectOption(ITEM);
    await page.getByLabel("Quantity").fill(QUANTITY);
    await page.getByLabel("Reference").fill(marker);
    await page.getByRole("button", { name: "Next" }).click();
  });

  await test.step("5. confirm the order", async () => {
    await page.getByRole("button", { name: "Confirm order" }).click();
    await expect(page, "confirming should lead to the new order's page").toHaveURL(/\/orders\/ord-[0-9]+$/);
    await expect(page.getByTestId("status")).toHaveText("open");
  });

  await test.step("6. THE BEHAVIOUR UNDER TEST: cancel the order", async () => {
    await page.getByRole("button", { name: "Cancel order" }).click();
    await page.getByRole("button", { name: "Yes, cancel" }).click();
    await expect(page.getByTestId("status"), "the page should show the order as cancelled").toHaveText("cancelled");
    await expect(page.getByRole("status")).toHaveText("This order is cancelled.");
  });

  await test.step("7. clean up: remove the order", async () => {
    await page.getByRole("button", { name: "Remove order" }).click();
    await expect(page, "removing should lead back to the list of orders").toHaveURL(/\/orders$/);
    await expect(page.getByRole("row").filter({ hasText: marker })).toHaveCount(0);
  });
});
