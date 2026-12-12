import { randomUUID } from "node:crypto";

import { expect, test } from "@playwright/test";

/*
 * playwright-stable-locators quest: the same test as brittle.spec.ts, with sturdy ways of finding things.
 *
 * Claim, unchanged: a customer added through the form appears in the list, on the plan that was chosen.
 * The steps and the two checks at the end are the same as in the brittle test. Only the way each of the
 * five things is found has changed. Beside each is the reason the new way lasts.
 *
 * Four of the five lean on something the page must keep. Those four promises are written down in
 * participant/context/playwright/locator-promises.md.
 *
 * Runs only against this quest's own copy of the made-up directory (locators.config.ts).
 */

test("a customer added through the form appears in the list on the chosen plan", async ({ page }) => {
  const name = `Locator Check ${randomUUID()}`;
  await page.goto("/");

  // STABLE 1, kind: label. Was: a made-up class name.
  // Why it lasts: a user finds this field by the word "Name" too. Promise 1 keeps that word.
  await page.getByLabel("Name").fill(name);

  // STABLE 2, kind: label. Was: a path from the top of the page.
  // Why it lasts: it does not care which boxes the drop-down sits in, only that it is labelled "Plan". Promise 2.
  await page.getByLabel("Plan").selectOption("plus");

  // STABLE 3, kind: role and name. Was: a position inside the form.
  // Why it lasts: it is a button called "Add customer" wherever it is put. Promise 3 keeps the name.
  await page.getByRole("button", { name: "Add customer" }).click();

  // STABLE 4, kind: role, narrowed by text the test itself typed. Was: a position in the table.
  // Why it lasts: the row is found by the customer's name, which this test chose and no other row can have.
  // The order of the rows does not matter. No promise is needed.
  const row = page.getByRole("row").filter({ hasText: name });
  await expect(row).toContainText(name);

  // STABLE 5, kind: dedicated test id. Was: a position in the row.
  // Why it lasts: the cell is named for tests, so columns can be added or moved. Promise 4 keeps the id.
  // This one needed a change to the application, not only to the test.
  await expect(row.getByTestId("customer-plan")).toHaveText("plus");
});
