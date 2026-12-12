/*
 * Runs the twelve tests of the made-up customer directory for real, and records pass or fail for each.
 *
 *   node tools/coverage-results.ts            runs them against demo-app/server.mjs and writes the results into
 *                                             section 3 of participant/context/playwright/coverage-data.md
 *   node tools/coverage-results.ts --print    the same run, but prints the results section and writes nothing
 *
 * Node 22.18 or later. From participant/tests/playwright. It starts an application on this computer, so it needs
 * to be allowed to open a local port.
 *
 * WHY IT EXISTS. The coverage report must not claim coverage that rests on a test nobody ran. So a result is
 * never typed by hand. This is the only thing that writes between the two marker lines of the data file, and it
 * writes there only what Playwright reported.
 *
 * WHAT IT RECORDS for each test: the test's code and its requirement's code, both as written inside the test in
 * inventoried.spec.ts, and "passed" or "failed". Nothing else: no time and no duration, so that the same files
 * give the same record. "passed" means Playwright reported exactly one attempt and it passed. Anything else,
 * a skip and a timeout included, is recorded as "failed".
 *
 * WHAT IT REFUSES. It writes nothing if the application it started is not the one answering, if Playwright's
 * report cannot be read, if a test carries no code, or if two tests carry the same code.
 *
 * It is also used by tools/coverage-check.ts, which runs the same tests against a copy of the application that is
 * broken on purpose and keeps those results apart: they never go into the data file.
 */

import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const TESTS = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const PARTICIPANT = resolve(TESTS, "../..");
const DATA_FILE = resolve(PARTICIPANT, "context/playwright/coverage-data.md");
const SPEC = "inventoried.spec.ts";
const PORT = 4811;
const BEGIN = "<!-- results:begin -->";
const END = "<!-- results:end -->";

/** The only applications this may start: the directory, and the copy of it that is broken on purpose. */
export const APPS = { working: "demo-app/server.mjs", broken: "demo-app/directory-server.broken.mjs" } as const;
export type AppName = keyof typeof APPS;

export interface Recorded { test: string; source: string; result: "passed" | "failed" }
export interface Run {
  /** The lines for between the two markers: where the results came from, then the table. */
  block: string;
  results: Recorded[];
  /** The first line the application printed. */
  appSaid: string;
  customersAfter: number | null;
}

const fingerprint = (file: string) => createHash("sha256").update(readFileSync(file)).digest("hex").slice(0, 16);
const pause = (ms: number) => new Promise((done) => setTimeout(done, ms));
const byNumber = (a: string, b: string) => Number(a.replace(/\D/g, "")) - Number(b.replace(/\D/g, "")) || (a < b ? -1 : 1);

/** Runs the tests against one application, started here and stopped here. Writes no file. */
export async function run(app: AppName): Promise<Run> {
  const appFile = APPS[app];
  const said: string[] = [];
  const child = spawn(process.execPath, [appFile], { cwd: TESTS, env: { ...process.env, DEMO_PORT: String(PORT) }, stdio: ["ignore", "pipe", "pipe"] });
  let ended = false;
  child.on("exit", () => { ended = true; });
  child.stdout.on("data", (chunk) => said.push(String(chunk)));
  child.stderr.on("data", (chunk) => said.push(String(chunk)));

  try {
    // Wait for THIS application to say it is listening. If something else already has the port, this one ends
    // without saying so, and nothing is run against the stranger.
    const listening = `customer directory on http://127.0.0.1:${PORT}/`;
    for (let waited = 0; !said.join("").includes(listening); waited += 100) {
      if (ended) throw new Error(`The application ${appFile} stopped before it was listening on port ${PORT}. Is something else using that port?`);
      if (waited > 10_000) throw new Error(`The application ${appFile} did not start listening on port ${PORT} within 10 seconds.`);
      await pause(100);
    }

    const playwright = spawnSync(resolve(PARTICIPANT, "node_modules/.bin/playwright"), ["test", "-c", "coverage.config.ts", "--reporter=json"], {
      cwd: TESTS,
      env: { ...process.env, DEMO_PORT: String(PORT), COVERAGE_REUSE: "1" },
      encoding: "utf8",
      maxBuffer: 64 * 1024 * 1024,
    });
    if (ended) throw new Error(`The application ${appFile} stopped while the tests were running.`);

    let report: any;
    try {
      report = JSON.parse(playwright.stdout.slice(playwright.stdout.indexOf("{")));
    } catch {
      throw new Error(`Playwright's report could not be read (exit code ${playwright.status}). Nothing was recorded.`);
    }
    // An error outside any one test (a worker that died, a broken settings file) means the run is not to be trusted.
    if ((report.errors ?? []).length > 0) throw new Error(`Playwright reported ${report.errors.length} error(s) outside the tests (exit code ${playwright.status}). Nothing was recorded.`);
    const specs = (suite: any): any[] => [...(suite.specs ?? []), ...(suite.suites ?? []).flatMap(specs)];
    const results: Recorded[] = [];
    for (const spec of (report.suites ?? []).flatMap(specs)) {
      for (const one of spec.tests ?? []) {
        const noted = (type: string) => (one.annotations ?? []).filter((note: any) => note.type === type).map((note: any) => String(note.description ?? ""));
        const [ids, sources] = [noted("id"), noted("source")];
        if (ids.length !== 1 || sources.length !== 1) throw new Error(`The test "${spec.title}" does not carry exactly one code and one requirement code. Nothing was recorded.`);
        const passed = (one.results ?? []).length === 1 && one.results[0].status === "passed";
        results.push({ test: ids[0], source: sources[0], result: passed ? "passed" : "failed" });
      }
    }
    if (results.length === 0) throw new Error(`Playwright reported no test (exit code ${playwright.status}). Nothing was recorded.`);
    const codes = results.map((one) => one.test);
    const twice = codes.filter((code, index) => codes.indexOf(code) !== index);
    if (twice.length > 0) throw new Error(`Two tests carry the code ${twice[0]}. Nothing was recorded.`);
    results.sort((a, b) => byNumber(a.test, b.test));

    let customersAfter: number | null = null;
    try {
      customersAfter = ((await (await fetch(`http://127.0.0.1:${PORT}/api/customers`)).json()) as unknown[]).length;
    } catch { /* reported as not known */ }

    const passed = results.filter((one) => one.result === "passed").length;
    const block = [
      "Recorded by `participant/tests/playwright/tools/coverage-results.ts` from a real run of the tests with Playwright.",
      "Not written by hand.",
      "",
      `- Run against: \`participant/tests/playwright/${appFile}\` (sha256, first 16 characters: \`${fingerprint(resolve(TESTS, appFile))}\`)`,
      `- Test file: \`participant/tests/playwright/${SPEC}\` (sha256, first 16 characters: \`${fingerprint(resolve(TESTS, SPEC))}\`)`,
      `- Tests Playwright reported: ${results.length}. Passed: ${passed}. Failed: ${results.length - passed}`,
      "",
      "| Test | Source | Result |",
      "|---|---|---|",
      ...results.map((one) => `| ${one.test} | ${one.source} | ${one.result} |`),
    ].join("\n");
    return { block, results, appSaid: said.join("").split("\n")[0] ?? "", customersAfter };
  } finally {
    if (!ended) {
      child.kill();
      for (let waited = 0; !ended && waited < 3_000; waited += 50) await pause(50);
    }
  }
}

/** The text of a data file with its results section replaced. Everything outside the markers is kept as it is. */
export function withResults(dataText: string, block: string): string {
  const [from, to] = [dataText.indexOf(BEGIN), dataText.indexOf(END)];
  if (from === -1 || to === -1 || to < from) throw new Error("The two marker lines of the results section are missing or out of order.");
  if (dataText.indexOf(BEGIN, from + 1) !== -1 || dataText.indexOf(END, to + 1) !== -1) throw new Error("A marker line of the results section appears twice.");
  return `${dataText.slice(0, from + BEGIN.length)}\n${block}\n${dataText.slice(to)}`;
}

async function main(args: string[]): Promise<number> {
  try {
    const done = await run("working");
    console.log(`The application said: ${done.appSaid}`);
    console.log(`Customers in the application after the run: ${done.customersAfter ?? "not known"}. It starts with 4.`);
    if (args.includes("--print")) {
      console.log("\nNothing was written. The results section would be:\n");
      console.log(done.block);
    } else {
      const before = readFileSync(DATA_FILE, "utf8");
      writeFileSync(DATA_FILE, withResults(before, done.block), "utf8");
      const failed = done.results.filter((one) => one.result === "failed").map((one) => one.test);
      console.log(`Recorded ${done.results.length} results in section 3 of participant/context/playwright/coverage-data.md.`);
      console.log(`Failed: ${failed.length === 0 ? "none" : failed.join(", ")}.`);
    }
    return 0;
  } catch (error) {
    console.error(`coverage-results: ${(error as Error).message}`);
    return 1;
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) process.exit(await main(process.argv.slice(2)));
