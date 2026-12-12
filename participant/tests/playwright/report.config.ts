import { defineConfig } from "@playwright/test";

// Settings for the playwright-html-report quest only. The other quests' settings files are left as they were approved.
//
// The tests are reported.spec.ts, a copy of the ten tagged tests with one failure and one skip arranged on purpose.
// They run against the made-up customer directory in demo-app/server.mjs, on this computer only.
//
// These settings are used twice by tools/html-report-build.ts:
//   1. to LIST every test, with no selection, running nothing;
//   2. to RUN the tests the selection below picks.
// A test that is in the list and has no result in the run is reported as NOT RUN. That is the point of the quest: a
// report made from the run alone cannot name what the selection left out.
//
// THREE THINGS THIS FILE DECIDES, EACH OF WHICH THE REPORT SHOWS
//
// THE TAG SELECTION. Stated here and nowhere else, in two settings:
//   REPORT_ONLY     run only the tests carrying this tag      for example  REPORT_ONLY=@fast
//   REPORT_EXCEPT   leave out the tests carrying this tag     for example  REPORT_EXCEPT=@slow
// Neither set means every test. Each must be one tag, written as in support/tags.ts. The selection in force is also
// written into the run's own record, under "metadata", so the report shows what these settings were given and not
// what a person remembers asking for. It is these settings that write it there, not Playwright.
//
// THE EVIDENCE OF A FAILURE. A screenshot of the page and a trace are kept for a test that fails, and for no other.
// The report embeds the screenshot and names the trace by its fingerprint. Both are written to the repository's
// ignored local-data folder, so nothing generated is committed.
//
// NO RETRIES. A test that fails, is tried again and passes would be reported as passed. A report could then be green
// and say nothing of the failure. With retries at 0, what happened the one time is what is reported.

const TAG = /^@[a-z][a-z0-9-]*$/;

function tagFrom(name: "REPORT_ONLY" | "REPORT_EXCEPT"): string | null {
  const value = process.env[name];
  if (value === undefined || value === "") return null;
  if (!TAG.test(value)) throw new Error(`${name} must be one tag such as @fast, not ${JSON.stringify(value)}.`);
  return value;
}

/** A tag as a pattern that matches that tag and not a longer one that begins the same way. */
const whole = (tag: string) => new RegExp(`${tag}(?![a-z0-9-])`);

const only = tagFrom("REPORT_ONLY");
const except = tagFrom("REPORT_EXCEPT");

const port = Number(process.env.DEMO_PORT ?? 4793);
if (!Number.isInteger(port) || port < 1 || port > 65535) {
  throw new Error(`DEMO_PORT must be a whole number from 1 to 65535, not ${JSON.stringify(process.env.DEMO_PORT)}.`);
}

export default defineConfig({
  testDir: ".",
  testMatch: ["reported.spec.ts"],
  grep: only ? whole(only) : undefined,
  grepInvert: except ? whole(except) : undefined,
  // What the report states about the run comes from here, by way of the run's own record.
  metadata: {
    selection: { only, except },
    suite: "reported.spec.ts",
    application: "the made-up customer directory, demo-app/server.mjs",
    address: `http://127.0.0.1:${port}`,
    retries: 0,
  },
  // Run artifacts go to the repository's ignored local-data folder, not into participant/.
  outputDir: "../../../local-data/playwright-html-report-results",
  retries: 0,
  workers: 1,
  // tools/html-report-build.ts asks for the record as data with --reporter=json. Run by hand, the list is enough.
  reporter: [["list"]],
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "off",
  },
  webServer: {
    command: "node demo-app/server.mjs",
    url: `http://127.0.0.1:${port}/healthz`,
    reuseExistingServer: true,
    timeout: 30_000,
  },
});
