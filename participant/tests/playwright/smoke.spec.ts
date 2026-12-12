import { expect, test } from "@playwright/test";

/*
 * The smoke test: the one small test a newcomer runs to learn whether the setup works.
 *
 * It proves three things and no more: the browser starts, the application answers at the
 * address the settings supply, and the page that comes back is the customer directory.
 * It names no address. "/" is joined to BASE_URL by playwright.config.ts.
 *
 * It only reads. It adds, changes and removes nothing, so it is safe to run again and again.
 */

test("the customer directory opens at the configured address", { tag: ["@smoke", "@read-only"] }, async ({ page }) => {
  const response = await page.goto("/");

  expect(response?.status(), "the application answered").toBe(200);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Customer directory");
  await expect(page.getByRole("button", { name: "Add customer" })).toBeVisible();
});
