import { defineConfig } from "@playwright/test";

// Settings for the playwright-page-model quest only. The other quests' settings files are left as approved.
//
// The tests are the four of model-usage.spec.ts. They run against this quest's own copy of the made-up customer
// directory, demo-app/directory-for-model.mjs, on this computer only.
//
// The application is started fresh for every run and never reused: tools/page-model-change.ts changes the
// application's file between runs, and a run must see the file as it is now.

const port = Number(process.env.DEMO_PORT ?? 4793);
if (!Number.isInteger(port) || port < 1 || port > 65535) {
  throw new Error(`DEMO_PORT must be a whole number from 1 to 65535, not ${JSON.stringify(process.env.DEMO_PORT)}.`);
}

export default defineConfig({
  testDir: ".",
  testMatch: ["model-usage.spec.ts"],
  // Run artifacts go to the repository's ignored local-data folder, not into participant/.
  outputDir: "../../../local-data/playwright-page-model-results",
  retries: 0,
  workers: 1,
  reporter: [["list"]],
  // A button that is not there is given three seconds, not thirty: one run in this quest is meant to fail.
  use: { baseURL: `http://127.0.0.1:${port}`, actionTimeout: 3_000, trace: "off", screenshot: "off", video: "off" },
  webServer: {
    command: "node demo-app/directory-for-model.mjs",
    url: `http://127.0.0.1:${port}/healthz`,
    reuseExistingServer: false,
    timeout: 30_000,
  },
});
