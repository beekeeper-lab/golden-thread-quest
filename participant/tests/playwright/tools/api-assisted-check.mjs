#!/usr/bin/env node
// The run record of the playwright-api-assisted-test quest.
//
//   node tools/api-assisted-check.mjs          writes participant/evidence/playwright-api-assisted-test/attempt-001/logs/timing-run.txt
//   node tools/api-assisted-check.mjs --dry    prints the same text and writes nothing
//
// It runs the two tests, ui-only.spec.ts and api-assisted.spec.ts, against the made-up order desk in
// demo-app/desk-server.mjs, on this computer only, and writes down:
//   1. how long each took: five runs each against the working application, the middle value and the average;
//   2. how many screens each one loaded, counted from the application's own log;
//   3. what each did with one of the application's four deliberate faults switched on, beside the
//      answer agreed by hand;
//   4. what data was left behind after every run, which it then removes;
//   5. a scan for the key and for anything shaped like a secret, of everything the application and
//      Playwright printed and of every file Playwright left in its results folder.
//
// THE KEY
//   A fresh made-up key is made here for every run of this script, held in memory, and handed to the
//   application and to the API-assisted test in the environment. It is written to no file. The UI-only
//   test is run WITHOUT the key in its environment, which shows that it does not need one.
//
// WHAT IS SHOWN OF WHAT THE TOOLS PRINTED
//   Of a failing test: the step it stopped at and the first two lines of its error, each cut at 150
//   characters. Of the application's log: its first line, and any line that names a fault. In those
//   lines the folder of this repository is shown as [repo] and colour codes are dropped; nothing else
//   in them is changed. The scan reads everything, shown or not, as it was before any change.
//   The times are real, so two runs of this script do not give the same text. No time of day is recorded.
//
// IF THE SCAN FINDS ANYTHING, NOTHING IS WRITTEN OR PRINTED BUT THE COUNTS.
//
// The exit code is 0 only when every run came out as agreed by hand, every timed run passed, and no
// test that passed left data behind. Otherwise it is 2, and the record says what was wrong.

import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const playwrightDir = resolve(here, "..");
const participant = resolve(here, "..", "..", "..");
const repo = resolve(participant, "..");
const resultsDir = join(repo, "local-data", "playwright-api-assisted-results"); // the outputDir of api-assisted.config.ts
const recordFile = join(participant, "evidence", "playwright-api-assisted-test", "attempt-001", "logs", "timing-run.txt");
const dry = process.argv.includes("--dry");

const port = 4807; // not the usual 4805, so that an application someone left running is not used
const base = `http://127.0.0.1:${port}`;
const key = randomBytes(24).toString("hex");
const RUNS = 5;
const FAST = "api-assisted.spec.ts";
const SLOW = "ui-only.spec.ts";
const NAME = { [FAST]: "API-assisted", [SLOW]: "UI-only" };
const FAULTS = ["dead-button", "lying-screen", "dead-confirm", "api-down"];

/** The answer agreed by hand: does the test pass, and if not, at which numbered step does it stop. */
const BY_HAND = {
  "dead-button": { [FAST]: "fails at step 4", [SLOW]: "fails at step 6" },
  "lying-screen": { [FAST]: "fails at step 5", [SLOW]: "fails at step 7" },
  "dead-confirm": { [FAST]: "passes", [SLOW]: "fails at step 5" },
  "api-down": { [FAST]: "fails at step 1", [SLOW]: "passes" },
};
const FAULT_IS = {
  "dead-button": "on the order's page, 'Yes, cancel' does nothing",
  "lying-screen": "the order's page says cancelled, and the order is really still open",
  "dead-confirm": "on the confirm screen, 'Confirm order' does nothing. The order's page is not broken",
  "api-down": "every request to the back door has its connection cut. The screens are not broken",
};

const record = [];
const printed = []; // everything Playwright printed, run by run, as it was
let appPrinted = ""; // everything the application printed, as it was, with nothing put between the pieces
const filesRead = []; // the text of every file Playwright left in its results folder, run by run
let filesCount = 0;
const say = (line = "") => record.push(line);
const clean = (text) => String(text).replace(/\u001b\[[0-9;]*m/g, "").split(repo).join("[repo]");
const pause = (ms) => new Promise((done) => setTimeout(done, ms));

// ---- the application -------------------------------------------------------------------------

let app = null;
let appGone = true;
let appLines = [];

async function startApp(fault) {
  appLines = [];
  const env = { ...process.env, DESK_PORT: String(port), DESK_API_KEY: key };
  delete env.DESK_BREAK;
  if (fault) env.DESK_BREAK = fault;
  app = spawn(process.execPath, [join(playwrightDir, "demo-app", "desk-server.mjs")], { env, stdio: ["ignore", "pipe", "pipe"] });
  appGone = false;
  app.once("exit", () => { appGone = true; });
  let rest = "";
  const take = (chunk) => {
    appPrinted += String(chunk);
    rest += String(chunk);
    const lines = rest.split("\n");
    rest = lines.pop() ?? "";
    appLines.push(...lines.filter(Boolean));
  };
  app.stdout.on("data", take);
  app.stderr.on("data", take);
  for (let i = 0; i < 100; i += 1) {
    // The application this script started must be the one that answers: not an older one left on the port.
    if (appGone) throw new Error(`The application stopped as soon as it was started. Is something else using port ${port}?`);
    if (appLines.some((line) => line.includes("listening on"))) {
      try {
        if ((await fetch(`${base}/healthz`)).ok && !appGone) return;
      } catch { /* not up yet */ }
    }
    await pause(100);
  }
  throw new Error("the application did not start");
}

async function stopApp() {
  await pause(200); // let the last lines of its log arrive before it is stopped
  if (!appGone) {
    const gone = new Promise((done) => app.once("exit", done));
    app.kill();
    await gone;
  }
  app = null;
}

async function backDoor(method, path) {
  return fetch(`${base}${path}`, { method, headers: { authorization: `Bearer ${key}` } });
}

/**
 * What is in the application now. Anything found is reported and then removed, so the next run starts
 * clean. The application belongs to this script alone, so everything in it was made by the run just
 * finished. Gives null when the back door cannot be asked.
 */
async function leftovers() {
  try {
    const answer = await backDoor("GET", "/api/orders");
    if (answer.status !== 200) return null;
    const orders = await answer.json();
    for (const order of orders) await backDoor("DELETE", `/api/orders/${order.id}`);
    await pause(150); // let the log lines of these requests arrive, so they are not counted as the next test's
    return orders.map((order) => `${order.id} (reference ${order.reference}, status ${order.status})`);
  } catch {
    return null;
  }
}

const leftText = (left) => (left === null ? "could not be asked, because the back door did not answer" : `${left.length}${left.length ? `: ${left.join("; ")}. Removed by this script.` : ""}`);

// ---- one run of one test ----------------------------------------------------------------------

function firstFailedStep(steps) {
  for (const step of steps ?? []) {
    const inside = firstFailedStep(step.steps);
    if (inside) return inside;
    if (step.error && /^[0-9]+\./.test(step.title)) return step;
  }
  return null;
}

/** Read every file Playwright left in its results folder, for the scan. Playwright empties the folder at the start of each run. */
function readResults(folder = resultsDir) {
  if (!existsSync(folder)) return;
  for (const name of readdirSync(folder)) {
    const path = join(folder, name);
    if (statSync(path).isDirectory()) readResults(path);
    else {
      filesCount += 1;
      filesRead.push(readFileSync(path).toString("latin1")); // latin1 keeps every byte, whatever the file is
    }
  }
}

async function runTest(spec) {
  const env = { ...process.env, DESK_PORT: String(port), DESK_REUSE: "1" }; // use the application this script started
  delete env.DESK_BREAK;
  delete env.DESK_API_KEY;
  if (spec === FAST) env.DESK_API_KEY = key; // the UI-only test is given no key
  const logFrom = appLines.length;
  const child = spawn(join(participant, "node_modules", ".bin", "playwright"), ["test", "-c", "api-assisted.config.ts", spec, "--reporter=json"], {
    cwd: playwrightDir, env, stdio: ["ignore", "pipe", "pipe"],
  });
  let out = "";
  let err = "";
  child.stdout.on("data", (chunk) => { out += String(chunk); });
  child.stderr.on("data", (chunk) => { err += String(chunk); });
  const code = await new Promise((done) => child.once("exit", done));
  printed.push(out, err);
  readResults();
  await pause(150);
  const appSaid = appLines.slice(logFrom);

  let result = null;
  try {
    const report = JSON.parse(out.slice(out.indexOf("{")));
    const walk = (suite) => [...(suite.specs ?? []), ...(suite.suites ?? []).flatMap(walk)];
    const tests = report.suites.flatMap(walk).flatMap((one) => one.tests);
    if (tests.length === 1 && tests[0].results.length === 1) result = tests[0].results[0];
  } catch { /* reported below */ }
  if (!result) return { passed: false, outcome: `could not be read (exit code ${code})`, ms: null, stepTitle: "", why: [], appSaid };
  const passed = result.status === "passed" && code === 0;
  const step = passed ? null : firstFailedStep(result.steps);
  const why = clean(result.error?.message ?? "").split("\n").map((line) => line.trim()).filter(Boolean).slice(0, 2).map((line) => line.slice(0, 150));
  const outcome = passed ? "passes" : step ? `fails at step ${/^[0-9]+/.exec(step.title)[0]}` : "fails outside the numbered steps";
  return { passed, outcome, ms: result.duration, stepTitle: step ? step.title : "", why, appSaid };
}

/** Counted from the application's own log: pages loaded, forms sent, and requests to the back door. */
function countRequests(lines) {
  const count = { pages: 0, forms: 0, backDoor: 0 };
  for (const line of lines) {
    const [method, path] = line.split(" ");
    if (!path?.startsWith("/")) continue;
    if (path.startsWith("/api/")) count.backDoor += 1;
    else if (method === "GET") count.pages += 1;
    else if (method === "POST") count.forms += 1;
  }
  return count;
}

const middle = (numbers) => [...numbers].sort((a, b) => a - b)[Math.floor(numbers.length / 2)];
const average = (numbers) => numbers.reduce((sum, one) => sum + one, 0) / numbers.length;

// ---- the record -------------------------------------------------------------------------------

let notAgreed = 0;
let leftAfterPassing = 0;
let warmUpsFailed = 0;
let allTimed = false;
const verdicts = {};

try {
  say("The API-assisted test and the UI-only test, timed and broken on purpose");
  say("Written by participant/tests/playwright/tools/api-assisted-check.mjs");
  say();
  say("All data is made up. The application is the made-up order desk in demo-app/desk-server.mjs, run on this");
  say("computer only. 'By hand' means worked out without running anything.");
  say("The key of the application's back door is made fresh for this run and is written nowhere.");
  say("Of a failing test this record shows the step it stopped at and the first two lines of its error. Of the");
  say("application's log it shows the first line and any line that names a fault. In those lines the folder of");
  say("this repository is shown as [repo]; nothing else in them is changed. The scan in part 5 reads everything.");
  say();

  // 1. Timing
  say("1. How long each test takes against the working application");
  say();
  await startApp("");
  say(`The application said: ${clean(appLines[0] ?? "")}`);
  say();
  const times = { [FAST]: [], [SLOW]: [] };
  const counts = {};
  // One run of each first, not timed: the first run on a computer is slower. Its result is still looked at.
  const warm = [];
  for (const spec of [FAST, SLOW]) {
    const run = await runTest(spec);
    const left = await leftovers();
    if (!run.passed) warmUpsFailed += 1;
    if (run.passed && left?.length) leftAfterPassing += left.length;
    warm.push(`${NAME[spec]} ${run.outcome}, orders left behind: ${leftText(left)}`);
  }
  for (let round = 1; round <= RUNS; round += 1) {
    for (const spec of [FAST, SLOW]) {
      const run = await runTest(spec);
      const left = await leftovers();
      if (run.passed) times[spec].push(run.ms);
      if (run.passed && left?.length) leftAfterPassing += left.length;
      if (round === 1 && run.passed) counts[spec] = countRequests(run.appSaid);
      say(`  round ${round}  ${NAME[spec].padEnd(12)}  ${run.outcome.padEnd(8)}  ${run.ms === null ? "" : `${String(Math.round(run.ms)).padStart(5)} ms`}   orders left behind: ${leftText(left)}`);
    }
  }
  await stopApp();
  say();
  say("Each run is a fresh start of Playwright with that one test in it. The time is the one Playwright reports for");
  say("the test. One run of each test was made first and not timed, because the first run is slower:");
  for (const line of warm) say(`  not timed  ${line}`);
  say();
  allTimed = times[FAST].length === RUNS && times[SLOW].length === RUNS;
  if (allTimed) {
    const fast = middle(times[FAST]);
    const slow = middle(times[SLOW]);
    verdicts.fast = Math.round(fast);
    verdicts.slow = Math.round(slow);
    verdicts.share = Math.round((fast / slow) * 100);
    verdicts.underHalf = fast < slow / 2;
    verdicts.fastAverage = Math.round(average(times[FAST]));
    verdicts.slowAverage = Math.round(average(times[SLOW]));
    verdicts.shareAverage = Math.round((average(times[FAST]) / average(times[SLOW])) * 100);
    say(`  ${NAME[FAST]}: ${times[FAST].map((ms) => Math.round(ms)).join(", ")} ms. Middle value of ${RUNS}: ${verdicts.fast} ms. Average: ${verdicts.fastAverage} ms`);
    say(`  ${NAME[SLOW]}:      ${times[SLOW].map((ms) => Math.round(ms)).join(", ")} ms. Middle value of ${RUNS}: ${verdicts.slow} ms. Average: ${verdicts.slowAverage} ms`);
    say();
    say(`  By the middle values, the API-assisted test took ${verdicts.share}% of the time of the UI-only test. Half would be ${Math.round(slow / 2)} ms.`);
    say(`  Less than half the time, by the middle values: ${verdicts.underHalf ? "yes" : "no"}`);
    say(`  By the averages it took ${verdicts.shareAverage}%. The middle value was chosen as the measure before any run was made.`);
  } else {
    say("  NOT EVERY TIMED RUN PASSED, so no middle value is given.");
  }
  say();

  // 2. Screens
  say("2. What each test asked of the application, counted from the application's own log in round 1");
  say();
  for (const spec of [FAST, SLOW]) {
    const c = counts[spec];
    say(c ? `  ${NAME[spec].padEnd(12)}  pages loaded: ${c.pages}   forms sent: ${c.forms}   requests to the back door: ${c.backDoor}` : `  ${NAME[spec].padEnd(12)}  not counted: its run in round 1 did not pass`);
  }
  say();
  say("  The requests this script itself makes between runs, to look for leftovers, are not counted.");
  say("  A time depends on the computer. These counts do not. On an application that takes a second or two");
  say("  to answer, the pages and forms are where the time would go.");
  say();

  // 3. Faults
  say("3. Each test with one deliberate fault switched on in the application");
  say();
  for (const fault of FAULTS) {
    await startApp(fault);
    say(`Fault ${fault}: ${FAULT_IS[fault]}.`);
    say(`  The application said: ${clean(appLines[0] ?? "")}`);
    for (const spec of [FAST, SLOW]) {
      const run = await runTest(spec);
      const left = await leftovers();
      const agreed = run.outcome === BY_HAND[fault][spec];
      if (!agreed) notAgreed += 1;
      verdicts[`${fault} ${spec}`] = run.outcome;
      say(`  ${NAME[spec]}. By hand: ${BY_HAND[fault][spec]}.`);
      say(`    What happened: ${run.outcome}.${run.stepTitle ? ` The step: "${run.stepTitle}"` : ""}`);
      for (const line of run.passed ? [] : run.why) say(`      ${line}`);
      const faultLines = run.appSaid.filter((one) => one.includes("FAULT"));
      for (const line of faultLines.slice(0, 1)) say(`    The application's log: ${clean(line)}${faultLines.length > 1 ? `   (and ${faultLines.length - 1} more such lines)` : ""}`);
      say(`    Orders left behind: ${leftText(left)}`);
      say(`    ${agreed ? "AS AGREED BY HAND" : "NOT AS AGREED BY HAND"}`);
    }
    await stopApp();
    say();
  }
} finally {
  if (app) await stopApp();
}

// 4. The summary
const asAgreed = (fault, spec) => verdicts[`${fault} ${spec}`] === BY_HAND[fault][spec];
const caught = asAgreed("dead-button", FAST) && asAgreed("lying-screen", FAST);
say("4. Summary");
say();
if (verdicts.share !== undefined) {
  say(`  1. Middle value of ${RUNS} runs: the API-assisted test ${verdicts.fast} ms, the UI-only test ${verdicts.slow} ms, which is ${verdicts.share}% of it. Less than half: ${verdicts.underHalf ? "yes" : "no"}`);
} else {
  say("  1. The timing could not be completed.");
}
say(`  2. With the cancel broken on the screen, the API-assisted test failed at the step agreed by hand, for dead-button and for lying-screen: ${caught ? "yes" : "no"}`);
say(`  3. With 'Confirm order' broken (dead-confirm), the API-assisted test: ${verdicts[`dead-confirm ${FAST}`] ?? "not run"}. The UI-only test: ${verdicts[`dead-confirm ${SLOW}`] ?? "not run"}`);
say(`  4. With the back door cut (api-down), the API-assisted test: ${verdicts[`api-down ${FAST}`] ?? "not run"}. The UI-only test: ${verdicts[`api-down ${SLOW}`] ?? "not run"}`);
say(`  5. Runs with a fault switched on that did not come out as agreed by hand: ${notAgreed} of ${FAULTS.length * 2}`);
say(`  6. Orders left behind by a test that passed: ${leftAfterPassing}. Runs before the timing that did not pass: ${warmUpsFailed} of 2`);
say();

// 5. The scan
say("5. The scan for credentials");
say();
say("  Searched, as it was before any change: everything the application printed, everything Playwright");
say(`  printed, and the ${filesCount} files Playwright left in its results folder over all the runs. Also searched:`);
say("  every line of this record above.");
const output = [appPrinted, ...printed, record.join("\n")].join("\n");
const files = filesRead.join("\n");
const everything = `${output}\n${files}`;
const keyTimes = everything.split(key).length - 1;
const longHex = (everything.match(/[0-9a-fA-F]{32,}/g) ?? []).length;
const uuids = (everything.match(/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/g) ?? []).length;
const headers = (output.match(/authorization|bearer |set-cookie|desk_session=/gi) ?? []).length;
say(`  The key of this run, searched for exactly: found ${keyTimes} times`);
say(`  Anything shaped like a key or a session cookie (32 or more characters of 0-9 and a-f): found ${longHex} times`);
say(`  Anything shaped like the random password typed at sign-in (a UUID): found ${uuids} times`);
say(`  The words authorization, bearer, set-cookie or desk_session=, in what was printed: found ${headers} times`);
say("  (Those four words are not searched for in the files: Playwright copies the test's own source into a file");
say("  for each failed test, and the source names the header it sends. The key itself is searched for there.)");
const scanClean = keyTimes === 0 && longHex === 0 && uuids === 0 && headers === 0;
say(`  RESULT of the scan: ${scanClean ? "no credential found" : "SOMETHING WAS FOUND. This record must not be kept as it is"}`);

const text = `${record.join("\n")}\n`;
if (!scanClean) {
  // Never write or print a record that may hold a credential. Say only the counts.
  console.error("The scan found something. Nothing was written. Counts:", { keyTimes, longHex, uuids, headers });
  process.exit(1);
}
const allWell = notAgreed === 0 && allTimed && leftAfterPassing === 0 && warmUpsFailed === 0;
if (dry) {
  process.stdout.write(text);
} else {
  mkdirSync(dirname(recordFile), { recursive: true });
  writeFileSync(recordFile, text, "utf8");
  console.log(`Written: participant/evidence/playwright-api-assisted-test/attempt-001/logs/timing-run.txt (${record.length} lines)`);
  console.log(`Runs not as agreed by hand: ${notAgreed} of ${FAULTS.length * 2}. Scan: no credential found.`);
}
if (!allWell) console.error("Something did not come out as it should. The record says what.");
process.exit(allWell ? 0 : 2);
