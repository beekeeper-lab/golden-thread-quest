import { randomUUID } from "node:crypto";

import { expect, test } from "@playwright/test";

/*
 * playwright-stable-locators quest: the test written badly ON PURPOSE.
 *
 * It finds five things on the page in five fragile ways. Each is labelled with its kind. The same
 * test with sturdy ways of finding things is stable.spec.ts; the claim it checks is the same.
 *
 * Claim: a customer added through the form appears in the list, on the plan that was chosen.
 *
 * Runs only against this quest's own copy of the made-up directory (locators.config.ts).
 */

test("a customer added through the form appears in the list on the chosen plan", async ({ page }) => {
  const name = `Locator Check ${randomUUID()}`;
  await page.goto("/");

  // BRITTLE 1, kind: generated class name. A build tool made this name up; the next build makes up another.
  await page.locator(".css-13773f").fill(name);

  // BRITTLE 2, kind: absolute XPath. It names every box from the top of the page down to the drop-down.
  await page.locator("xpath=/html/body/div[2]/div/form/div[2]/label/select").selectOption("plus");

  // BRITTLE 3, kind: nth-child. "The third thing inside the form", whatever that happens to be.
  await page.locator("form > :nth-child(3)").click();

  // BRITTLE 4, kind: position by index. "The last row", on the guess that a new customer is listed last.
  const row = page.locator("tbody tr:last-child");
  await expect(row).toContainText(name);

  // BRITTLE 5, kind: column by index. "The second cell", on the guess that the plan is the second column.
  await expect(row.locator("td:nth-child(2)")).toHaveText("plus");
});
