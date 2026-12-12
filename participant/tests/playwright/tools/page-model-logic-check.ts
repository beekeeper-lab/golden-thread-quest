/*
 * Checks of the logic that reads a tests file and a page model and says what is in the wrong place
 * (playwright-page-model quest).
 *
 *   node --test tools/page-model-logic-check.ts        from participant/tests/playwright
 */

import assert from "node:assert/strict";
import { test } from "node:test";
import { modelFacts, modelProblems, testsProblems, withoutComments } from "./page-model-logic.ts";

const goodTests = `
import { expect, test } from "./support/directory.ts";
// the page is the model's business: page.getByRole("button") is only a comment here
test("adds", async ({ directory, own }) => {
  await directory.open();
  await directory.form.addCustomer("Ada", "plus");
  await expect(directory.message).toHaveText("Added Ada.");
});
`;

const goodModel = `
import type { Locator, Page } from "@playwright/test";
/* never expect( anything here */
export class CustomerList {
  private readonly page: Page;
  constructor(page: Page) { this.page = page; }
  row(name: string): Locator { return this.page.getByRole("row"); }
  async upgrade(name: string): Promise<void> { await this.page.getByRole("button", { name }).click(); }
}
export class AddCustomerForm {
  private readonly page: Page;
  constructor(page: Page) { this.page = page; }
  async addCustomer(name: string): Promise<void> { await this.page.getByLabel("Name").fill(name); }
}
export class DirectoryPage {
  async open(): Promise<void> {}
  get message(): Locator { return this.page.getByRole("status"); }
}
`;

test("1. tests that find nothing on the page themselves have no problem", () => {
  assert.deepEqual(testsProblems(goodTests), []);
});

test("2. comments are not code: a finder named in a comment is not a problem, and a string is kept", () => {
  assert.equal(withoutComments('a(); // getByRole\nb("http://x"); /* locator( */ c();').includes("getByRole"), false);
  assert.equal(withoutComments('b("http://x");').includes("http://x"), true);
});

test("3. each way of finding something on the page is a problem in a tests file, and is named with its line", () => {
  for (const finder of ['page.getByRole("button", { name: "Add customer" })', 'page.getByLabel("Name")', 'page.getByText("Added")', 'page.getByTestId("x")', 'page.getByPlaceholder("x")', 'page.getByAltText("x")', 'page.getByTitle("x")', 'page.locator("button.add")', 'page.frameLocator("#f")', 'page.$("button")', 'page.$$("tr")']) {
    const spoiled = goodTests.replace('await directory.form.addCustomer("Ada", "plus");', `await ${finder}.click();`);
    const problems = testsProblems(spoiled);
    assert.ok(problems.length >= 1, finder);
    assert.match(problems[0], /^line 6: /, finder);
  }
});

test("4. a tests file that asks for the page at all is a problem, even if it finds nothing with it yet", () => {
  const spoiled = goodTests.replace("async ({ directory, own })", "async ({ directory, own, page })");
  assert.deepEqual(testsProblems(spoiled), ['line 4: the test asks for "page". A test uses the model, and the model holds the page.']);
});

test("5. a selector written as text is a problem too, whoever it is handed to", () => {
  const spoiled = goodTests.replace('await directory.open();', 'await directory.click("button[type=submit]");');
  assert.equal(testsProblems(spoiled).some((one) => one.includes("looks like a selector")), true);
  const css = goodTests.replace('await directory.open();', 'await directory.click("#add-button");');
  assert.equal(testsProblems(css).some((one) => one.includes("looks like a selector")), true);
});

test("6. a model with no check in it has no problem, and its facts are read", () => {
  assert.deepEqual(modelProblems(goodModel), []);
  assert.deepEqual(modelFacts(goodModel), {
    classes: ["CustomerList", "AddCustomerForm", "DirectoryPage"],
    actions: ["row", "upgrade", "addCustomer", "open", "message"],
  });
});

test("7. a check in the model is a problem: expect, assert, or a throw", () => {
  const withExpect = goodModel.replace("await this.page.getByLabel(\"Name\").fill(name);", "await this.page.getByLabel(\"Name\").fill(name); await expect(this.page.getByRole(\"status\")).toHaveText(\"Added\");");
  assert.equal(modelProblems(withExpect).some((one) => one.includes("expect")), true);
  assert.equal(modelProblems(goodModel.replace('import type { Locator, Page }', 'import { expect, type Locator, type Page }')).some((one) => one.includes("expect")), true);
  assert.equal(modelProblems(goodModel.replace("async open(): Promise<void> {}", 'async open(): Promise<void> { assert.ok(true); }')).some((one) => one.includes("assert")), true);
  assert.equal(modelProblems(goodModel.replace("async open(): Promise<void> {}", 'async open(): Promise<void> { throw new Error("not added"); }')).some((one) => one.includes("throw")), true);
});

test("8. an action named for an element, and not for what a user does, is a problem", () => {
  for (const name of ["clickButton3", "clickAddButton", "fillNameInput", "pressSubmit", "addButton", "nameField", "typeName", "selectPlanDropdown"]) {
    const problems = modelProblems(goodModel.replace("async addCustomer(", `async ${name}(`));
    assert.equal(problems.some((one) => one.includes(`"${name}"`)), true, name);
  }
});

test("9. a model of fewer than two screens or components is a problem", () => {
  const one = "export class DirectoryPage {\n  async open(): Promise<void> {}\n}\n";
  assert.equal(modelProblems(one).some((problem) => problem.includes("fewer than two")), true);
});

test("10. the file that hands the page to the model may name the page, and still may not find anything with it", () => {
  const wiring = 'export const test = base.extend({\n  directory: async ({ page }, use) => {\n    await use(new DirectoryPage(page));\n  },\n});\n';
  assert.equal(testsProblems(wiring).length, 2);
  assert.deepEqual(testsProblems(wiring, { handsOverThePage: true }), []);
  // Since checks 13 to 16 this line has two problems, the finder and the click. It had one when the check was written.
  assert.equal(testsProblems(wiring.replace("await use(", 'await page.getByRole("button").click(); await use('), { handsOverThePage: true }).some((one) => one.includes("getByRole(")), true);
});

// ---- found by the first trial run: a selector that does not start its text was not seen

test("11. a selector anywhere in a piece of text is seen, not only at its start", () => {
  for (const text of ["form button[type=submit]", "table .row", "main #add", "ul > li", "div.card button"]) {
    const spoiled = goodTests.replace("await directory.open();", `await directory.press("${text}");`);
    assert.equal(testsProblems(spoiled).some((one) => one.includes("looks like a selector")), true, text);
  }
});

test("12. ordinary words are not taken for a selector: a title, a message, a name read from a customer", () => {
  const prose = goodTests
    .replace('"adds"', '"a name already in use is refused, and no second customer is listed"')
    .replace('"Added Ada."', "`A customer called ${margaret.name} already exists. See section 2.1, or e.g. the list.`");
  assert.deepEqual(testsProblems(prose), []);
});

// ---- found after the first record: four more ways a test can reach into the page without the model

const swapped = (to: string) => goodTests.replace('await directory.form.addCustomer("Ada", "plus");', to);

test("13. a test that narrows what the model gave it, by position or by text, is finding for itself", () => {
  for (const narrowing of ["directory.message.nth(2)", "directory.message.first()", "directory.message.last()", 'directory.message.filter({ hasText: "Add" })', "directory.message.or(directory.refusal)", "directory.message.and(directory.refusal)"]) {
    assert.equal(testsProblems(swapped(`await expect(${narrowing}).toBeVisible();`)).some((one) => one.includes("narrows")), true, narrowing);
  }
  // An ordinary list filtered in code is not a locator narrowed.
  assert.deepEqual(testsProblems(swapped("const mine = all.filter((one) => one.name.endsWith(marker));")), []);
});

test("14. a test that acts on the page directly, and not through an action of the model, is a problem", () => {
  for (const act of ["click()", "dblclick()", 'fill("Ada")', 'press("Enter")', 'pressSequentially("Ada")', 'type("Ada")', 'selectOption("plus")', "check()", "uncheck()", "hover()", "tap()", "focus()", "dragTo(directory.refusal)", 'dispatchEvent("click")', "evaluate((node) => node.click())"]) {
    assert.equal(testsProblems(swapped(`await directory.message.${act};`)).some((one) => one.includes("acts on the page itself")), true, act);
  }
});

test("15. a test that reaches the page through the model, by its name in brackets, is a problem", () => {
  assert.equal(testsProblems(swapped("await directory['page'].reload();")).some((one) => one.includes("reaches")), true);
  assert.equal(testsProblems(swapped('await directory.form["page"].reload();')).some((one) => one.includes("reaches")), true);
});

test("16. a test that switches off the type checks, with as any or as unknown, is a problem: that is how a back door opens", () => {
  assert.equal(testsProblems(swapped("await (directory as any).secret();")).some((one) => one.includes("as any")), true);
  assert.equal(testsProblems(swapped("await (directory as unknown as Opened).secret();")).some((one) => one.includes("as unknown")), true);
});
