import { randomUUID } from "node:crypto";

import { expect, test as base, type APIRequestContext } from "@playwright/test";

/*
 * THE FAST WAY. The same behaviour as ui-only.spec.ts, reached by a shorter road.
 *
 * The behaviour under test is one thing: on an order's page, pressing "Cancel order" and then
 * "Yes, cancel" marks the order as cancelled. That is step 4 below, and it is done on the screen.
 *
 * WHAT THE BACK DOOR (THE API) DOES HERE, AND WHAT IT NEVER DOES
 *   It does three jobs:
 *     - it makes the one order this test needs               (step 1, setup)
 *     - it reads that order's stored status afterwards       (step 5, the independent check)
 *     - it removes that order                                (step 6, clean-up)
 *   It never cancels. The application's back door can cancel an order, but cancelling is the
 *   behaviour under test: if the back door did it, this would no longer be a test of the screen.
 *   So the `backDoor` helper below has no way to cancel at all. There is nothing to call by mistake.
 *
 * THE KEY
 *   The back door needs a key. It comes from the environment variable DESK_API_KEY, which whoever
 *   starts the run makes fresh and hands over. It is written nowhere in this file. It travels in a
 *   request context of its own, separate from the browser, so the browser never holds the key and
 *   the back door never uses the browser's sign-in. No message in this file prints it, and an error
 *   from Playwright about a back-door request is replaced by a plain one, because Playwright's own
 *   can carry the request's headers.
 *
 * THE DATA IT MAKES
 *   One order, whose reference is a marker drawn fresh for this run, such as "t-3f9a1c2e". Its id is
 *   written down the moment it is made, and exactly that id is removed after the test, whether the
 *   test passed, failed halfway or timed out. "Already gone" is fine: a 404 in which the application
 *   says there is no such order. Anything else fails the test. One case is not covered: if the back
 *   door made the order and its answer never arrived, this test would not know the id. The run script
 *   looks for leftovers after every run for that reason.
 *
 * THE SIGN-IN
 *   The order's page needs a signed-in person, so this test signs in on the screen (step 2). The
 *   back door is not used to hand out a sign-in. The password typed is a fresh random value.
 *
 * WHAT THIS TEST CANNOT SEE
 *   It never visits the screens that make an order. If "Confirm order" is broken, this test still
 *   passes. See participant/context/playwright/api-boundary.md.
 */

type Order = { id: string; customer: string; item: string; quantity: number; reference: string; status: string };

type BackDoor = {
  /** Make the one order this test needs, and remember its id for clean-up. */
  makeOrder(reference: string): Promise<Order>;
  /** Read an order as the application has it stored. */
  readOrder(id: string): Promise<Order>;
};

/**
 * Send one request to the back door. If it cannot be sent or answered at all, fail with a plain
 * message of our own. Playwright's own error is deliberately dropped: Playwright keeps a log of each
 * request with its headers, the key among them, and can print that log as part of such an error.
 */
async function quietly<T>(what: string, send: () => Promise<T>): Promise<T> {
  try {
    return await send();
  } catch {
    throw new Error(`The back door could not be reached while ${what}. Playwright's own error is not shown, because it can hold the key.`);
  }
}

const test = base.extend<{ backDoor: BackDoor }>({
  backDoor: async ({ playwright, baseURL }, use) => {
    const key = process.env.DESK_API_KEY ?? "";
    if (!key) throw new Error("DESK_API_KEY is not set. This test needs the made-up key the application was started with.");

    // A request context of its own: it carries the key, and it shares nothing with the browser.
    const api: APIRequestContext = await playwright.request.newContext({
      baseURL,
      extraHTTPHeaders: { authorization: `Bearer ${key}` },
    });
    const mine: string[] = []; // the ids of what THIS test made, and nothing else

    const backDoor: BackDoor = {
      makeOrder: async (reference) => {
        const answer = await quietly("making the order", () =>
          api.post("/api/orders", { data: { customer: "Sample Supplies Co", item: "bracket", quantity: 3, reference } }),
        );
        expect(answer.status(), "the back door should make the order").toBe(201);
        const order = (await quietly("reading the new order", () => answer.json())) as Order;
        mine.push(order.id); // written down before the test does anything else with it
        return order;
      },
      readOrder: async (id) => {
        const answer = await quietly("reading the order", () => api.get(`/api/orders/${encodeURIComponent(id)}`));
        expect(answer.status(), "the back door should find the order").toBe(200);
        return (await quietly("reading the order", () => answer.json())) as Order;
      },
    };

    await use(backDoor);

    // Step 6. Everything below runs after the test, whether it passed, failed or timed out.
    const problems: string[] = [];
    for (const id of mine.reverse()) {
      const answer = await quietly("removing the order", () => api.delete(`/api/orders/${encodeURIComponent(id)}`)).catch(() => null);
      if (!answer) problems.push(`order ${id}: the back door could not be reached`);
      else if (answer.status() === 404) {
        // "Already gone" is fine, but only when the application says it is the ORDER that is not there.
        // It also answers 404 for an address it does not know, and that would be a clean-up that did not work.
        const said = (await answer.json().catch(() => null)) as { error?: string } | null;
        if (said?.error !== "no_such_order") problems.push(`order ${id}: status 404, and not because the order was already gone`);
      } else if (answer.status() !== 204) problems.push(`order ${id}: status ${answer.status()}`);
    }
    await api.dispose();
    expect(problems, "clean-up should remove every order this test made").toEqual([]);
  },
});

test("an order is cancelled on its page (set up and checked through the back door)", async ({ page, backDoor }) => {
  const marker = `t-${randomUUID().slice(0, 8)}`;

  const order = await test.step("1. BACK DOOR: make the one order this test needs", async () => {
    const made = await backDoor.makeOrder(marker);
    expect(made.status, "a new order starts open").toBe("open");
    return made;
  });

  await test.step("2. SCREEN: sign in", async () => {
    await page.goto("/");
    await page.getByLabel("Name").fill("Fast Tester");
    await page.getByLabel("Password").fill(randomUUID());
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page).toHaveURL(/\/orders$/);
  });

  await test.step("3. SCREEN: open the order's page", async () => {
    await page.goto(`/orders/${order.id}`);
    await expect(page.getByTestId("status")).toHaveText("open");
  });

  await test.step("4. SCREEN, THE BEHAVIOUR UNDER TEST: cancel the order", async () => {
    await page.getByRole("button", { name: "Cancel order" }).click();
    await page.getByRole("button", { name: "Yes, cancel" }).click();
    await expect(page.getByTestId("status"), "the page should show the order as cancelled").toHaveText("cancelled");
    await expect(page.getByRole("status")).toHaveText("This order is cancelled.");
  });

  await test.step("5. BACK DOOR: the stored order is really cancelled", async () => {
    const stored = await backDoor.readOrder(order.id);
    expect(stored.status, "what is stored should agree with what the page showed").toBe("cancelled");
    expect(stored.reference, "it should be the order this test made").toBe(marker);
  });

  // Step 6, removing the order through the back door, is in the backDoor fixture above.
});
