import { defineConfig } from "@playwright/test";

/*
 * Settings for the playwright-api-assisted-test quest only. The settings files of earlier quests
 * are left as they were approved and are not used here.
 *
 * The two tests, ui-only.spec.ts and api-assisted.spec.ts, run against the made-up order desk in
 * demo-app/desk-server.mjs, on this computer only.
 *
 *   DESK_PORT      the port the application listens on (default 4805)
 *   DESK_API_KEY   the made-up key of the application's back door. It is made fresh by whoever starts
 *                  the run, handed over in the environment, and written nowhere. api-assisted.spec.ts
 *                  needs it; ui-only.spec.ts does not
 *   DESK_BREAK     one of the application's three deliberate faults, or not set
 *
 *   DESK_REUSE     set to 1 by the run script only: use the application that is already running on
 *                  the port. The run script starts it itself, with a key and a fault of its choosing
 *
 * Without DESK_REUSE=1, Playwright starts the application and stops it, and refuses to run if
 * something already answers on the port. So a run by hand cannot quietly use, or send the key to, an
 * application somebody left running.
 *
 * Nothing that could hold the session cookie or the key is kept: no trace, no screenshot, no video.
 */

const port = Number(process.env.DESK_PORT ?? 4805);
if (!Number.isInteger(port) || port < 1 || port > 65535) {
  throw new Error(`DESK_PORT must be a whole number from 1 to 65535, not ${JSON.stringify(process.env.DESK_PORT)}.`);
}

export default defineConfig({
  testDir: ".",
  testMatch: ["ui-only.spec.ts", "api-assisted.spec.ts"],
  // Run artifacts go to the repository's ignored local-data folder, not into participant/.
  outputDir: "../../../local-data/playwright-api-assisted-results",
  retries: 0,
  workers: 1, // one at a time, so that the two tests are timed under the same conditions
  timeout: 20_000,
  expect: { timeout: 3_000 }, // short, so that a page that shows the wrong thing fails quickly and says where
  reporter: [["list"]],
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    actionTimeout: 5_000, // a click on a button that is not there fails in 5 seconds, not at the end of the test
    navigationTimeout: 5_000,
    trace: "off",
    screenshot: "off",
    video: "off",
  },
  webServer: {
    command: "node demo-app/desk-server.mjs",
    url: `http://127.0.0.1:${port}/healthz`,
    reuseExistingServer: process.env.DESK_REUSE === "1",
    timeout: 30_000,
    // No `env` here, on purpose. The application Playwright starts inherits the environment, so it
    // gets DESK_PORT, DESK_API_KEY and DESK_BREAK without their being named in these settings.
    // Naming the key here put it into Playwright's JSON report, which prints the settings: the
    // credential scan of the run script caught that on its first run.
  },
});
