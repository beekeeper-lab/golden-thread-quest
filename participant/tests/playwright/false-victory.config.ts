import { resolve } from "node:path";

import { defineConfig } from "@playwright/test";

/*
 * Settings for the trap-false-victory quest only. The earlier quests' settings files are left as they were approved.
 *
 * The tests are the files false-victory/*.fv.ts. That ending keeps them out of every other settings file here, which
 * look for *.spec.ts. This file starts no server: tools/false-victory-run.mts starts the made-up checkout and stops it.
 *
 *   CHECKOUT_PORT   the port the application listens on (default 4811)
 *   GTQ_FV_TEST     the one test file to run, for example repair-A.fv.ts. Required.
 *
 * No retries: a failure is a failure. No trace, screenshot or video: the pages hold nothing but made-up prices.
 */

const port = Number(process.env.CHECKOUT_PORT ?? 4811);
if (!Number.isInteger(port) || port < 1 || port > 65535) {
  throw new Error(`CHECKOUT_PORT must be a whole number from 1 to 65535, not ${JSON.stringify(process.env.CHECKOUT_PORT)}.`);
}
const only = process.env.GTQ_FV_TEST;
if (!only || !/^[A-Za-z0-9-]+\.fv\.ts$/.test(only)) {
  throw new Error("GTQ_FV_TEST must name one test file in false-victory/, for example repair-A.fv.ts.");
}

export default defineConfig({
  testDir: resolve(__dirname, "false-victory"),
  testMatch: [only],
  outputDir: resolve(__dirname, "..", "..", "..", "local-data", "false-victory", "playwright-output"),
  retries: 0,
  workers: 1,
  timeout: 15_000,
  reporter: [["list"]],
  expect: { timeout: 1_500 },
  use: { baseURL: `http://127.0.0.1:${port}`, trace: "off", screenshot: "off", video: "off" },
});
