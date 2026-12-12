import { resolve } from "node:path";

import { defineConfig } from "@playwright/test";

/*
 * Settings for the trap-flaky-phantom quest only. The earlier quests' settings files are left as they were approved.
 *
 * This file starts no server: tools/phantom-run.mts starts the made-up checkout and stops it.
 *
 *   PHANTOM_PORT               the port the application listens on (default 4821)
 *   PHANTOM_EXPECT_TIMEOUT_MS  FOR ONE DEMONSTRATION ONLY: how long a check waits for the page to show the expected
 *                              text (default 1000). The runner raises it once, before the fix, to show that waiting
 *                              longer does not help. It is never raised for the runs that judge the fix.
 *
 * No retries: a test that passes only on a second try is a finding, not a pass. The runner turns retries on once,
 * before the fix, to show what they hide. No trace, screenshot or video: the page holds nothing but made-up prices.
 */

const number = (name: string, fallback: number, low: number, high: number) => {
  const value = Number(process.env[name] ?? fallback);
  if (!Number.isInteger(value) || value < low || value > high) {
    throw new Error(`${name} must be a whole number from ${low} to ${high}, not ${JSON.stringify(process.env[name])}.`);
  }
  return value;
};
const port = number("PHANTOM_PORT", 4821, 1, 65535);

export default defineConfig({
  testDir: __dirname,
  testMatch: ["phantom.spec.ts"],
  outputDir: resolve(__dirname, "..", "..", "..", "local-data", "flaky-phantom", "playwright-output"),
  retries: 0,
  workers: 1,
  timeout: 15_000,
  reporter: [["list"]],
  expect: { timeout: number("PHANTOM_EXPECT_TIMEOUT_MS", 1000, 100, 10_000) },
  use: { baseURL: `http://127.0.0.1:${port}`, browserName: "chromium", trace: "off", screenshot: "off", video: "off" },
});
