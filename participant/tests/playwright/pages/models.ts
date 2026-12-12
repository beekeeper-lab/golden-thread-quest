import type { Locator, Page } from "@playwright/test";

/*
 * The page model of the made-up customer directory (playwright-page-model quest).
 *
 * WHAT IS HERE: where things are on the page, and how a user does things. Nothing else.
 * WHAT IS NOT HERE: any check. This file never says what should be true. It does not import `expect`.
 *
 * The rule for what belongs here: if it changed, would a user care, or only the tests?
 *   The label of a button, the role of a message, the order of the steps of a form: only the tests. Here.
 *   The words of a message, the plan a customer ends up on, whether a row is there: a user. In the test.
 *
 * So when the interface is rearranged or relabelled, this file is edited and no test is. When the application
 * starts BEHAVING differently, a test fails, and that is what a test is for.
 *
 * Every method is named for what a user does (addCustomer, upgrade, remove), not for what is clicked.
 */

/** The table of customers: one component of the page. */
export class CustomerList {
  private readonly page: Page;

  constructor(page: Page) {
    this.page = page;
  }

  /** The row of one customer, found by the whole name. For a test to check. */
  row(name: string): Locator {
    return this.page.getByRole("row").filter({ has: this.page.getByRole("cell", { name, exact: true }) });
  }

  /** Moves one customer to the plus plan. */
  async upgrade(name: string): Promise<void> {
    await this.page.getByRole("button", { name: `Upgrade ${name}`, exact: true }).click();
  }

  /** Removes one customer from the directory. */
  async remove(name: string): Promise<void> {
    await this.page.getByRole("button", { name: `Remove ${name}`, exact: true }).click();
  }
}

/** The form for adding a customer: the other component of the page. */
export class AddCustomerForm {
  private readonly page: Page;

  constructor(page: Page) {
    this.page = page;
  }

  /** Adds a customer through the form. Says nothing about whether the application accepted it. */
  async addCustomer(name: string, plan: "basic" | "plus" = "basic"): Promise<void> {
    await this.page.getByLabel("Name").fill(name);
    await this.page.getByLabel("Plan").selectOption(plan);
    await this.page.getByRole("button", { name: "Add", exact: true }).click();
  }
}

/** The directory page: its two components, and the two places it speaks to the user. */
export class DirectoryPage {
  private readonly page: Page;
  readonly customers: CustomerList;
  readonly form: AddCustomerForm;

  constructor(page: Page) {
    this.page = page;
    this.customers = new CustomerList(page);
    this.form = new AddCustomerForm(page);
  }

  async open(): Promise<void> {
    await this.page.goto("/");
  }

  /** Where the page says that something was done. For a test to check what it says. */
  get message(): Locator {
    return this.page.getByRole("status");
  }

  /** Where the page says that something was refused. For a test to check what it says. */
  get refusal(): Locator {
    return this.page.getByRole("alert");
  }
}
