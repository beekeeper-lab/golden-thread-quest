import { defineConfig } from "@playwright/test";

// Settings for the playwright-coverage-report quest only. The other quests' settings files are left as they were
// approved.
//
// It runs the twelve tests of inventoried.spec.ts, unchanged, against the made-up customer directory, on this
// computer only. tools/coverage-results.ts starts the application itself, on DEMO_PORT, and sets COVERAGE_REUSE=1 so
// that Playwright uses that one. Run by hand without it, Playwright starts demo-app/server.mjs and stops it, and
// never uses an application that happens to be answering already.
//
// Nothing is kept from a run but what Playwright prints: no trace, no screenshot, no video. What it does leave
// goes to the repository's ignored local-data folder, not into participant/.

const port = Number(process.env.DEMO_PORT ?? 4811);
if (!Number.isInteger(port) || port < 1 || port > 65535) {
  throw new Error(`DEMO_PORT must be a whole number from 1 to 65535, not ${JSON.stringify(process.env.DEMO_PORT)}.`);
}

export default defineConfig({
  testDir: ".",
  testMatch: ["inventoried.spec.ts"],
  outputDir: "../../../local-data/playwright-coverage-report-results",
  retries: 0, // a test that passes only on a second try is not reported as passing
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    trace: "off",
    screenshot: "off",
    video: "off",
  },
  webServer: {
    command: "node demo-app/server.mjs",
    url: `http://127.0.0.1:${port}/healthz`,
    reuseExistingServer: process.env.COVERAGE_REUSE === "1",
    timeout: 30_000,
    env: { DEMO_PORT: String(port) },
  },
});
