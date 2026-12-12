import { expect, test } from "./support/directory.ts";

/*
 * Four tests of the made-up customer directory, written against the page model in pages/models.ts
 * (playwright-page-model quest).
 *
 * THIS FILE FINDS NOTHING ON THE PAGE ITSELF. It says what a user does, through the model, and then what should be
 * true. Where a button is, and what it is labelled, is the model's business. tools/page-model-check.ts checks that.
 *
 * EVERY CHECK IS HERE, AND NONE IS IN THE MODEL. The model's addCustomer does not say whether the customer was
 * accepted: test 1 expects that it was, and test 4 expects that it was not.
 */

test("a customer added through the form is listed", async ({ directory, own }) => {
  const name = own.uniqueName("Ada");

  await directory.open();
  await directory.form.addCustomer(name, "plus");

  await expect(directory.message).toHaveText(`Added ${name}.`);
  await expect(directory.customers.row(name)).toContainText("plus");
});

test("upgrading one customer changes that customer and no other", async ({ directory, own }) => {
  const grace = await own.create("Grace", "basic");
  const linus = await own.create("Linus", "basic");

  await directory.open();
  await directory.customers.upgrade(grace.name);

  await expect(directory.customers.row(grace.name)).toContainText("plus");
  await expect(directory.customers.row(linus.name)).toContainText("basic");
});

test("removing one customer removes that customer and no other", async ({ directory, own }) => {
  const edsger = await own.create("Edsger");
  const barbara = await own.create("Barbara");

  await directory.open();
  await directory.customers.remove(edsger.name);

  await expect(directory.customers.row(edsger.name)).toHaveCount(0);
  await expect(directory.customers.row(barbara.name)).toHaveCount(1);
});

test("a name already in use is refused, and no second customer is listed", async ({ directory, own }) => {
  const margaret = await own.create("Margaret");

  await directory.open();
  await directory.form.addCustomer(margaret.name);

  await expect(directory.refusal).toHaveText(`A customer called ${margaret.name} already exists.`);
  await expect(directory.customers.row(margaret.name)).toHaveCount(1);
});
