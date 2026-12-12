import { existsSync } from "node:fs";
import { join } from "node:path";
import { defineConfig } from "@playwright/test";

// The project's main settings. Two ways of being used, chosen by the environment alone:
//
//   1. With BASE_URL set (normally in a .env file beside this one, copied from .env.example):
//      the tests run against that address. If APP_START is also set, Playwright runs that
//      command to start the application, waits for the address to answer, and stops the
//      application afterwards. With APP_START empty, nothing is started and the tests use
//      whatever already answers at BASE_URL. README.md describes this from the beginning.
//
//   2. With BASE_URL not set: exactly as this file behaved before the playwright-project-setup
//      quest. The quest application's passport page is built from the repository's sample
//      participant and served on PORT (default 4791), for first-independent-test.spec.ts.
//
// No test file names an address. This file is the only place one is put together.

// A .env file is each person's own and is not kept in Git. A value already present in the
// environment wins over the same name in the file, so one run can be pointed elsewhere
// without editing anything.
const envFile = join(__dirname, ".env");
if (existsSync(envFile)) {
  process.loadEnvFile(envFile);
}

const port = Number(process.env.PORT ?? 4791);
if (!Number.isInteger(port) || port < 1 || port > 65535) {
  throw new Error(`PORT must be a whole number from 1 to 65535, not ${JSON.stringify(process.env.PORT)}.`);
}

const baseUrlSetting = (process.env.BASE_URL ?? "").trim();
const appStart = (process.env.APP_START ?? "").trim();

let target: URL | undefined;
if (baseUrlSetting) {
  try {
    target = new URL(baseUrlSetting);
  } catch {
    throw new Error(`BASE_URL must be a full address such as http://127.0.0.1:4793, not ${JSON.stringify(baseUrlSetting)}.`);
  }
  if (target.protocol !== "http:" && target.protocol !== "https:") {
    throw new Error(`BASE_URL must start with http:// or https://, not ${JSON.stringify(baseUrlSetting)}.`);
  }
}
if (appStart && !target) {
  throw new Error("APP_START is set but BASE_URL is not. Set BASE_URL to the address the application answers at.");
}

const baseURL = target ? target.origin : `http://127.0.0.1:${port}`;

const webServer = target
  ? appStart
    ? {
        command: appStart,
        url: `${target.origin}/healthz`,
        // The made-up customer directory reads its port from DEMO_PORT, so the port in
        // BASE_URL is the only place a port is written.
        env: target.port ? { DEMO_PORT: target.port } : undefined,
        reuseExistingServer: false,
        timeout: 30_000,
      }
    : undefined
  : {
      command: "node serve-fixture.mjs",
      url: `http://127.0.0.1:${port}/passport/`,
      reuseExistingServer: false,
      timeout: 120_000,
    };

export default defineConfig({
  testDir: ".",
  // Run artifacts go to the repository's ignored local-data folder, not into participant/,
  // so a hand-in never picks them up. Evidence is copied out of here on purpose.
  // PLAYWRIGHT_OUTPUT_DIR moves them, for a copy of this folder that has no repository above it.
  outputDir: process.env.PLAYWRIGHT_OUTPUT_DIR?.trim() || "../../../local-data/playwright-results",
  // Zero retries: a test that passes only on a second try is a finding, not a pass.
  retries: 0,
  reporter: [["list"]],
  use: {
    baseURL,
    // The one browser these tests run in. Playwright downloads it; README.md says how.
    browserName: "chromium",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  webServer,
});
