import { defineConfig } from "@playwright/test";

// Settings for the playwright-stable-locators quest only. The other quests' settings files are left as approved.
//
// The tests are brittle.spec.ts and stable.spec.ts. They run against this quest's own copy of the made-up customer
// directory, demo-app/directory-for-locators.mjs, on this computer only. DEMO_LAYOUT picks which of its two layouts
// the copy shows, and must be given: there is no default, so a run cannot be about the wrong layout by accident.
//
// The application is started fresh for every run and never reused, so every run starts with the same four customers.

const port = Number(process.env.DEMO_PORT ?? 4793);
if (!Number.isInteger(port) || port < 1 || port > 65535) {
  throw new Error(`DEMO_PORT must be a whole number from 1 to 65535, not ${JSON.stringify(process.env.DEMO_PORT)}.`);
}
const layout = process.env.DEMO_LAYOUT;
if (layout !== "before" && layout !== "after") {
  throw new Error(`DEMO_LAYOUT must be "before" or "after", not ${JSON.stringify(layout)}.`);
}

export default defineConfig({
  testDir: ".",
  testMatch: ["brittle.spec.ts", "stable.spec.ts"],
  // Run artifacts go to the repository's ignored local-data folder, not into participant/.
  outputDir: "../../../local-data/playwright-stable-locators-results",
  retries: 0,
  workers: 1,
  reporter: [["list"]],
  // Something that is not there is given three seconds, not thirty: some runs in this quest are meant to fail.
  expect: { timeout: 3_000 },
  use: { baseURL: `http://127.0.0.1:${port}`, browserName: "chromium", actionTimeout: 3_000, trace: "off", screenshot: "off", video: "off" },
  webServer: {
    command: "node demo-app/directory-for-locators.mjs",
    url: `http://127.0.0.1:${port}/healthz`,
    env: { DEMO_PORT: String(port), DEMO_LAYOUT: layout },
    reuseExistingServer: false,
    timeout: 30_000,
  },
});
