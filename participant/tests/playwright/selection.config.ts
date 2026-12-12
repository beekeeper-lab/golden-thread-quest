import { defineConfig } from "@playwright/test";

// Settings for the playwright-multi-tag-run quest only. The other quests' settings files are left as approved.
//
// The tests are the ten of tagged.spec.ts, as they are. They run against the made-up customer directory in
// demo-app/server.mjs, on this computer only.
//
// THERE IS NO TAG FILTER HERE, ON PURPOSE. Playwright's own filter reads a test's name and its tags as one text, so
// the word "read" also picks a test named "... already in use ...". tools/tag-selection.ts decides which tests a
// selection picks, from their tags alone, and names them to Playwright one by one, by file and line.

const port = Number(process.env.DEMO_PORT ?? 4793);
if (!Number.isInteger(port) || port < 1 || port > 65535) {
  throw new Error(`DEMO_PORT must be a whole number from 1 to 65535, not ${JSON.stringify(process.env.DEMO_PORT)}.`);
}

export default defineConfig({
  testDir: ".",
  testMatch: ["tagged.spec.ts"],
  // Run artifacts go to the repository's ignored local-data folder, not into participant/.
  outputDir: "../../../local-data/playwright-multi-tag-run-results",
  retries: 0,
  workers: 1,
  reporter: [["list"]],
  use: { baseURL: `http://127.0.0.1:${port}`, trace: "off", screenshot: "off", video: "off" },
  webServer: {
    command: "node demo-app/server.mjs",
    url: `http://127.0.0.1:${port}/healthz`,
    reuseExistingServer: true,
    timeout: 30_000,
  },
});
