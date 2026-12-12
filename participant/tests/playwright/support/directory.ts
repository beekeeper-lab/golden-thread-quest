import { randomUUID } from "node:crypto";

import { expect, test as base } from "@playwright/test";

import { DirectoryPage } from "../pages/models.ts";

/*
 * What a test of the customer directory is given (playwright-page-model quest):
 *
 *   directory   the page model, ready to use. A new test asks for it by name and copies nothing.
 *   own         the test's own customers. Each has a name no other test or run can be using, and is removed after
 *               the test, whether it passed or not.
 *
 * `own` talks to the application directly, by request, not through the page. So a test that is about upgrading
 * does not depend on the form for adding.
 */

export type Customer = { id: string; name: string; plan: string };

type OwnData = {
  /** A name no other test or run can be using. */
  uniqueName(label: string): string;
  /** Creates a customer by a request to the application, and remembers it for clean-up. */
  create(label: string, plan?: "basic" | "plus"): Promise<Customer>;
};

export const test = base.extend<{ directory: DirectoryPage; own: OwnData }>({
  directory: async ({ page }, use) => {
    await use(new DirectoryPage(page));
  },
  own: async ({ request }, use) => {
    const marker = `model-${randomUUID()}`;
    const own: OwnData = {
      uniqueName: (label) => `${label} ${marker}`,
      create: async (label, plan = "basic") => {
        const name = own.uniqueName(label);
        const response = await request.post("/api/customers", { data: { name, plan } });
        expect(response.status(), "the application should create the customer").toBe(201);
        return { id: ((await response.json()) as Customer).id, name, plan };
      },
    };
    await use(own);
    // Every customer whose name carries this test's marker is removed, however it was made: by request or by the form.
    const all = (await (await request.get("/api/customers")).json()) as Customer[];
    const problems: string[] = [];
    for (const customer of all.filter((one) => one.name.endsWith(marker))) {
      const response = await request.delete(`/api/customers/${encodeURIComponent(customer.id)}`);
      if (response.status() !== 204) problems.push(`customer ${customer.id}: status ${response.status()}`);
    }
    expect(problems, "clean-up should remove every customer this test created").toEqual([]);
  },
});

export { expect };
