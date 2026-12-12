/*
 * A fresh look at one defect of the made-up order desk, for the playwright-defect-ticket quest.
 *
 *   node tools/defect-fresh-run.mjs --dry     prints the record and writes nothing
 *   node tools/defect-fresh-run.mjs           writes participant/evidence/playwright-defect-ticket/attempt-001/logs/fresh-run.txt
 *
 * WHAT IT DOES
 *   1. Notes the commit, and a fingerprint of the test file and of the application.
 *   2. Starts the order desk itself, on ports of its own (4813, and 4814 for its pricing service), and stops it after.
 *   3. Runs the one test "order ord-2001 shows its total" with Playwright, and records what it expected and saw.
 *   4. Opens each of the six orders in a browser and reads the answer the order desk gives for its lines. For each it
 *      compares the total given with the sum of the lines given. It reads no code to do this: only answers.
 *
 * WHAT IT DOES NOT DO. It changes no file of the earlier triage quest. It reads the order desk's source only to take
 * a fingerprint of it. It writes to no tracker.
 *
 * THE SIGN-IN. The order desk has a made-up sign-in: any name and any password are accepted. The password here is
 * made up afresh each time. The session cookie and the page's token stay inside the browser. Neither is read by this
 * script, and neither is printed or saved.
 *
 * No time or date goes into the record. It is refused if it holds a home-folder path or this computer's user name.
 */

import { spawn, spawnSync } from "node:child_process";
import { createHash, randomBytes } from "node:crypto";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir, userInfo } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { chromium } from "@playwright/test";

const TESTS = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const REPO = resolve(TESTS, "..", "..", "..");
const RECORD_FILE = resolve(REPO, "participant/evidence/playwright-defect-ticket/attempt-001/logs/fresh-run.txt");
const SPEC = "triage.spec.ts";
const APP = "demo-app/triage-server.mjs";
const TEST_TITLE = "order ord-2001 shows its total";
const PORT = 4813;
const PRICING_PORT = 4814;
const BASE = `http://127.0.0.1:${PORT}`;
const dry = process.argv.includes("--dry");

/** Worked out by hand, by adding up each order's lines from the price list, before this script was run. */
// The ports are not the order desk's usual two, so that this run meets nothing that is already running.
const BY_HAND = {
  "ord-2001": { sum: "120.00", given: "100.00" },
  "ord-2002": { sum: "37.50", given: "37.50" },
  "ord-2003": { sum: "67.00", given: "67.00" },
  "ord-2004": { sum: null, given: "refused" },
  "ord-2005": { sum: "119.00", given: "119.00" },
  "ord-2006": { sum: "34.00", given: "34.00" },
};
const BY_HAND_TEST = { expected: "Order total: 120.00", received: "Order total: 100.00" };

const record = [];
const say = (line = "") => record.push(line);
const progress = (what) => console.error(`  ... ${what}`);
const sha = (file) => createHash("sha256").update(readFileSync(resolve(TESTS, file))).digest("hex").slice(0, 16);
const money = (amount) => Number(amount).toFixed(2);
const pause = (ms) => new Promise((done) => setTimeout(done, ms));
let allWell = true;
const verdict = (ok) => {
  if (!ok) allWell = false;
  return ok ? "yes" : "NO";
};
const agreed = (ok) => {
  if (!ok) allWell = false;
  return ok ? "AS AGREED BY HAND" : "NOT AS AGREED BY HAND";
};
const git = (...args) => spawnSync("git", args, { cwd: REPO, encoding: "utf8" }).stdout.trim();

// ---------------------------------------------------------------- 1. what is being looked at

say("A fresh look at one defect of the made-up order desk");
say("Written by participant/tests/playwright/tools/defect-fresh-run.mjs");
say();
say("All data is made up. The order desk is the demo in demo-app/triage-server.mjs, run on this computer only.");
say("'By hand' means worked out without the tool, by reading and adding up, before anything was run.");
say("The sign-in is made up: any name and password are accepted. No cookie, token or password is in this record.");
say("No time or date is in this record.");
say();
say("1. What was looked at");
say();
const changed = git("status", "--porcelain", "--", `participant/tests/playwright/${SPEC}`, `participant/tests/playwright/${APP}`);
say(`  Commit: ${git("rev-parse", "HEAD")}`);
say(`  The test file and the application are as that commit has them, with no change since: ${changed === "" ? "yes" : "NO, they have uncommitted changes"}`);
say(`  Test file:    participant/tests/playwright/${SPEC}   sha256, first 16 characters: ${sha(SPEC)}`);
say(`  Application:  participant/tests/playwright/${APP}   sha256, first 16 characters: ${sha(APP)}`);
say(`  Node: ${process.version}   Operating system: ${process.platform} ${process.arch}`);

// ---------------------------------------------------------------- start the order desk

const scratch = mkdtempSync(join(tmpdir(), "defect-fresh-run-"));
progress("starting the order desk");
const desk = spawn(process.execPath, [APP], {
  cwd: TESTS,
  env: { ...process.env, TRIAGE_PORT: String(PORT), TRIAGE_PRICING_PORT: String(PRICING_PORT), TRIAGE_SERVER_LOG: join(scratch, "server.log") },
  stdio: "ignore",
});
let deskEnded = false;
desk.on("exit", () => (deskEnded = true));

async function stop() {
  if (!deskEnded) {
    desk.kill();
    for (let tries = 0; tries < 50 && !deskEnded; tries += 1) await pause(100);
  }
  rmSync(scratch, { recursive: true, force: true });
}

try {
  let up = false;
  for (let tries = 0; tries < 100 && !up && !deskEnded; tries += 1) {
    await pause(100);
    up = await fetch(`${BASE}/healthz`).then((answer) => answer.ok, () => false);
  }
  await pause(200);
  if (!up || deskEnded) throw new Error(`The order desk did not start on port ${PORT}. Is something else using port ${PORT} or ${PRICING_PORT}?`);

  // -------------------------------------------------------------- 2. the test

  progress("running the one test with Playwright (it is run twice: the settings retry a failure once)");
  say();
  say("2. The test, run for real");
  say();
  say(`  $ playwright test --config triage.config.ts --grep "${TEST_TITLE}" --reporter=json`);
  const ran = spawnSync(resolve(TESTS, "../../node_modules/.bin/playwright"), ["test", "--config", "triage.config.ts", "--grep", TEST_TITLE, "--reporter=json"], {
    cwd: TESTS,
    env: { ...process.env, TRIAGE_PORT: String(PORT), TRIAGE_PRICING_PORT: String(PRICING_PORT), GTQ_BUNDLES_DIR: join(scratch, "bundles"), TRIAGE_SERVER_LOG: join(scratch, "server.log"), NODE_NO_WARNINGS: "1" },
    encoding: "utf8",
    maxBuffer: 64 * 1024 * 1024,
  });
  let report;
  try {
    report = JSON.parse(ran.stdout.slice(ran.stdout.indexOf("{")));
  } catch {
    throw new Error(`Playwright's report could not be read (exit code ${ran.status}).`);
  }
  const specsOf = (suite) => [...(suite.specs ?? []), ...(suite.suites ?? []).flatMap(specsOf)];
  const specs = (report.suites ?? []).flatMap(specsOf);
  const plain = (text) => String(text ?? "").replace(/\u001b\[[0-9;]*m/g, "");
  say(`  Tests Playwright ran: ${specs.length}. Errors outside any test: ${(report.errors ?? []).length}`);
  if (specs.length !== 1 || (report.errors ?? []).length > 0) throw new Error("Playwright did not run exactly the one test, or reported an error outside it.");
  const spec = specs[0];
  const attempts = spec.tests.flatMap((one) => one.results ?? []);
  say(`  Test: "${spec.title}"   declared at participant/tests/playwright/${SPEC}:${spec.line}`);
  say(`  The test that ran is the one named: ${verdict(spec.title === TEST_TITLE)}`);
  say(`  Attempts: ${attempts.length}`);
  let everyAttemptAsByHand = attempts.length > 0;
  attempts.forEach((attempt, index) => {
    const message = plain(attempt.error?.message ?? attempt.errors?.[0]?.message ?? "");
    const expected = /Expected:\s*"([^"]*)"/.exec(message)?.[1] ?? "(not found in the error)";
    const received = /Received:\s*"([^"]*)"/.exec(message)?.[1] ?? "(not found in the error)";
    say(`    attempt ${index + 1}: ${attempt.status}   expected "${expected}"   saw "${received}"`);
    if (attempt.status !== "failed" || expected !== BY_HAND_TEST.expected || received !== BY_HAND_TEST.received) everyAttemptAsByHand = false;
  });
  say(`  By hand: it fails every time, expecting "${BY_HAND_TEST.expected}" and seeing "${BY_HAND_TEST.received}".`);
  say(`  ${agreed(everyAttemptAsByHand)}`);

  // -------------------------------------------------------------- 3. every order, from outside

  progress("opening each of the six orders in a browser and reading the order desk's answers");
  say();
  say("3. Every order, looked at from outside");
  say();
  say("  Each order's page was opened in a browser. The answer the order desk gave for the order's lines was read:");
  say("  the lines, their amounts, and the total. No code was read to make this table.");
  say();
  const browser = await chromium.launch();
  const rows = [];
  let browserVersion = "";
  try {
    browserVersion = browser.version();
    const page = await browser.newPage({ baseURL: BASE });
    await page.goto("/");
    await page.getByLabel("Name").fill("Fixture Clerk");
    await page.getByLabel("Password").fill(`pw-${randomBytes(12).toString("hex")}`);
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.getByRole("link", { name: "ord-2001" }).waitFor();
    for (const id of Object.keys(BY_HAND)) {
      const [answer] = await Promise.all([
        page.waitForResponse((one) => new URL(one.url()).pathname === `/api/orders/${id}/lines`),
        page.goto(`/orders/${id}`),
      ]);
      const body = await answer.json().catch(() => ({}));
      rows.push({ id, status: answer.status(), body });
    }
  } finally {
    await browser.close();
  }
  say(`  Browser: chromium ${browserVersion}`);
  say();
  say("  | Order | Lines given (quantity of item = amount) | Sum of those amounts | Total given | Do they agree? |");
  say("  |---|---|---|---|---|");
  const wrong = [];
  const withOne = [];
  let everyRowAsByHand = true;
  for (const { id, status, body } of rows) {
    const hand = BY_HAND[id];
    if (status !== 200) {
      say(`  | ${id} | none: answered ${status} ${body.error ?? ""} | | refused | not a total |`);
      if (hand.given !== "refused") everyRowAsByHand = false;
      continue;
    }
    const lines = body.lines ?? [];
    const sum = money(lines.reduce((total, line) => total + Math.round(line.amount * 100), 0) / 100);
    const given = money(body.total);
    const shown = lines.length <= 3 ? lines.map((line) => `${line.quantity} of ${line.item} = ${money(line.amount)}`).join("; ") : `${lines.length} lines`;
    say(`  | ${id} | ${shown} | ${sum} | ${given} | ${sum === given ? "yes" : "NO"} |`);
    if (sum !== given) wrong.push(id);
    if (lines.some((line) => line.quantity === 1)) withOne.push(id);
    if (hand.sum !== sum || hand.given !== given) everyRowAsByHand = false;
  }
  say();
  say("  By hand: ord-2001 gives 100.00 where its lines add up to 120.00. ord-2004 is refused, which is right: it has a");
  say("  line with a quantity of -3. The other four give a total equal to the sum of their lines.");
  say(`  ${agreed(everyRowAsByHand && rows.length === 6)}`);
  say();
  say(`  Orders whose total disagrees with their own lines: ${wrong.join(", ") || "none"}`);
  say(`  Orders that were priced and have a line with a quantity of 1: ${withOne.join(", ") || "none"}`);
  const twoLinesRight = rows.filter(({ id, status, body }) => status === 200 && (body.lines ?? []).length === 2 && !wrong.includes(id)).map(({ id }) => id);
  say(`  Orders with two lines whose total includes both: ${twoLinesRight.join(", ") || "none"}`);
  say("  What this can and cannot show. The one order that is wrong is the one order with a quantity-1 line. That fits");
  say("  the suspicion that a line with a quantity of 1 is left out. It rules out 'the last line of an order is left");
  say("  out': the two-line orders named above have totals that include their last line. It does not settle whether it");
  say("  is the quantity or the item: the line left out is the only quantity-1 line and also the only toolkit line.");
  say("  The order desk has no way to add an order that would tell those two apart.");
} finally {
  await stop();
}

say();
say(`The order desk was stopped: ${verdict(deskEnded)}`);
say(`RESULT: ${allWell ? "everything came out as agreed by hand" : "SOMETHING DID NOT COME OUT AS AGREED BY HAND. The lines marked NO or NOT AS AGREED say what"}`);

// ---------------------------------------------------------------- nothing personal, no time, then write or print

const text = `${record.join("\n")}\n`.split(REPO).join("[repo]");
const user = userInfo().username.toLowerCase();
if (/\/Users\/|\/home\/|[A-Za-z]:\\Users\\/.test(text) || (user.length >= 3 && text.toLowerCase().includes(user))) {
  console.error("defect-fresh-run: the record holds a home-folder path or this computer's user name. Nothing was written or printed.");
  process.exit(1);
}
if (/\d{4}-\d{2}-\d{2}|\b\d{1,2}:\d{2}\b|demo_session|Bearer /.test(text)) {
  console.error("defect-fresh-run: the record holds a date, a time of day, a cookie name or a token. Nothing was written or printed.");
  process.exit(1);
}
if (dry) process.stdout.write(text);
else {
  mkdirSync(dirname(RECORD_FILE), { recursive: true });
  writeFileSync(RECORD_FILE, text, "utf8");
  console.log(`Written: participant/evidence/playwright-defect-ticket/attempt-001/logs/fresh-run.txt (${record.length} lines)`);
  console.log(`RESULT: ${allWell ? "everything came out as agreed by hand" : "SOMETHING DID NOT COME OUT AS AGREED BY HAND"}`);
}
process.exit(allWell ? 0 : 2);
