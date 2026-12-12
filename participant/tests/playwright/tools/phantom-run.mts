/*
 * The measured runs for the trap-flaky-phantom quest.
 *
 *   node tools/phantom-run.mts trial            10 runs, printed only. A quick look that everything works.
 *   node tools/phantom-run.mts measure          before the fix. Writes logs/failure-rate-run.txt in the attempt folder.
 *   node tools/phantom-run.mts fixed            after the fix. Writes logs/fixed-run.txt.
 *   add --dry to measure or fixed to print the same and write nothing.
 *
 * Run it from participant/tests/playwright, with Node 22.18 or later. It starts the made-up checkout on this computer,
 * on 127.0.0.1, and stops it, once for each section. It contacts nothing else. It changes no file but its record.
 *
 * Every run is one fresh page load of phantom.spec.ts, one after another, never two at once.
 *
 * measure runs demo-app/phantom-checkout.before.mjs, the application as first written:
 *   1. THE MEASUREMENT. 200 runs, no retries. The failure rate, and for every run the order the two answers arrived in.
 *   2. DEMONSTRATION: the same with 3 retries. What a dashboard would show.
 *   3. DEMONSTRATION: the same with each check waiting three times as long.
 *   4. THE CAUSE ON DEMAND: 10 runs with the order forced each way.
 * Sections 2 and 3 exist to show what hiding looks like. Neither setting is used anywhere else.
 *
 * fixed runs demo-app/phantom-checkout.mjs, the application with the fix, and refuses if the two files are the same:
 *   1. 150 runs of the fixed application, no retries, the ordinary wait.
 *   2. 10 runs of the fixed application with the order forced the way that used to fail.
 *   3. THE FIX REVERTED: 60 runs of the application as first written.
 *
 * It does not decide what the cause is. It records what happened and counts.
 */
import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "..");
const LOGS = resolve(ROOT, "..", "..", "evidence", "trap-flaky-phantom", "attempt-001", "logs");
const CLI = resolve(ROOT, "..", "..", "node_modules", "@playwright", "test", "cli.js");
const PORT = Number(process.env.PHANTOM_PORT ?? 4821);
const BEFORE = "phantom-checkout.before.mjs";
const AFTER = "phantom-checkout.mjs";
const say = (text: string) => console.error(text);

type Arrival = { what: string; at: number };
type Attempt = { status: string; error: string[]; arrivals: Arrival[]; shown: Record<string, string> };
type Run = { attempts: Attempt[] };
type Options = { app: string; runs: number; retries?: number; expectTimeout?: number; order?: string };

function collect(node: any, into: any[]): any[] {
  for (const spec of node.specs ?? []) for (const test of spec.tests ?? []) into.push(test);
  for (const suite of node.suites ?? []) collect(suite, into);
  return into;
}

async function batch(options: Options): Promise<Run[]> {
  const env: Record<string, string | undefined> = { ...process.env, PHANTOM_PORT: String(PORT), PHANTOM_ORDER: options.order ?? "" };
  delete env.PHANTOM_EXPECT_TIMEOUT_MS;
  if (options.expectTimeout) env.PHANTOM_EXPECT_TIMEOUT_MS = String(options.expectTimeout);
  const app = spawn(process.execPath, [resolve(ROOT, "demo-app", options.app)], { env, stdio: "ignore" });
  try {
    let health: any;
    for (let i = 0; i < 50 && !health; i += 1) {
      await new Promise((r) => setTimeout(r, 100));
      health = await fetch(`http://127.0.0.1:${PORT}/healthz`).then((r) => r.json(), () => undefined);
    }
    if (!health) throw new Error(`the application did not start on port ${PORT}. Is something else using it?`);
    if (health.app !== "phantom-checkout" || health.file !== options.app || health.order !== (options.order ?? "")) {
      throw new Error(`port ${PORT} is answered by a different application than the one this run started.`);
    }
    const args = [CLI, "test", "--config", "phantom.config.ts", "--reporter=json", `--repeat-each=${options.runs}`, `--retries=${options.retries ?? 0}`, "--workers=1"];
    const child = spawn(process.execPath, args, { cwd: ROOT, env, stdio: ["ignore", "pipe", "pipe"] });
    let out = "";
    let err = "";
    child.stdout.on("data", (chunk) => { out += chunk; });
    child.stderr.on("data", (chunk) => { err += chunk; });
    await new Promise((r) => child.once("close", r));
    let report: any;
    try {
      report = JSON.parse(out.slice(out.indexOf("{")));
    } catch {
      throw new Error(`the tests COULD NOT BE RUN. Playwright said:\n${(err || out).trim().split("\n").slice(0, 12).join("\n")}`);
    }
    const tests = collect(report, []);
    if (tests.length !== options.runs) throw new Error(`asked for ${options.runs} runs and the report holds ${tests.length}. ${(report.errors ?? []).map((e: any) => e.message).join(" ")}`);
    return tests.map((test) => ({
      attempts: (test.results ?? []).map((result: any) => {
        const kept = (result.attachments ?? []).find((a: any) => a.name === "what-happened");
        const record = kept?.body ? JSON.parse(Buffer.from(kept.body, "base64").toString("utf8")) : { arrivals: [], shown: {} };
        const message = String(result.error?.message ?? "").replace(/\u001b\[[0-9;]*m/g, "");
        const error = message.split("\n").map((l) => l.trim()).filter((l) => /^(Error:|Locator:|Expected|Received)/.test(l));
        return { status: result.status, error, arrivals: record.arrivals ?? [], shown: record.shown ?? {} };
      }),
    }));
  } finally {
    app.kill();
    await new Promise((r) => app.once("exit", r));
  }
}

// The order the page's own code was handed its two answers in.
function orderOf(attempt: Attempt): string {
  const first = attempt.arrivals[0]?.what;
  if (attempt.arrivals.length !== 2 || !first) return "not recorded";
  return first === "prices" ? "prices first" : "discount first";
}
const passed = (attempt: Attempt) => attempt.status === "passed";
const pad = (n: number) => String(n).padStart(3, "0");
const percent = (part: number, whole: number) => `${((100 * part) / whole).toFixed(1)}%`;

function line(index: number, attempt: Attempt, note = ""): string {
  const when = attempt.arrivals.map((a) => `${a.what} at ${String(a.at).padStart(3)} ms`).join(", ") || "arrivals not recorded";
  const shown = attempt.shown.total === undefined ? "" : `shown: discount ${attempt.shown.discount || "(blank)"}, tax ${attempt.shown.tax || "(blank)"}, total ${attempt.shown.total || "(blank)"}`;
  return `    run ${pad(index + 1)}  ${passed(attempt) ? "passed" : "FAILED"}  ${when.padEnd(46)}  ${shown}${note}`;
}

// Order against outcome, for first attempts: the pattern a diagnosis has to explain.
function pattern(runs: Run[]): string[] {
  const count = (order: string, ok: boolean) => runs.filter((r) => orderOf(r.attempts[0]) === order && passed(r.attempts[0]) === ok).length;
  const rows = ["discount first", "prices first", "not recorded"].map((order) => `      ${order.padEnd(16)} ${String(count(order, true)).padStart(6)} ${String(count(order, false)).padStart(6)}`);
  return ["    The order the answers arrived in, against the outcome:", "                       passed FAILED", ...rows];
}

function firstError(runs: Run[]): string[] {
  const bad = runs.map((r) => r.attempts[0]).find((a) => !passed(a));
  return bad ? ["    The first failing run said:", ...bad.error.map((l) => `      ${l}`)] : [];
}

const sha = (path: string) => createHash("sha256").update(readFileSync(resolve(ROOT, path))).digest("hex").slice(0, 16);
function filesUsed(): string[] {
  return ["THE FILES, by the first 16 characters of their SHA-256, so the two records can be compared:",
    ...["phantom.spec.ts", "phantom.config.ts", `demo-app/${BEFORE}`, `demo-app/${AFTER}`].map((f) => `    ${sha(f)}  ${f}`), ""];
}

async function measure(runs: number, demo: number, forced: number): Promise<{ out: string[]; ok: boolean }> {
  const out = ["$ node tools/phantom-run.mts measure", "Each run is one fresh page load of phantom.spec.ts against the made-up checkout, on this computer only.",
    `The application is demo-app/${BEFORE}: as first written, before any fix.`, "", ...filesUsed()];

  say(`1 of 4: ${runs} runs, no retries. About ${Math.round(runs * 0.7)} seconds.`);
  const plain = await batch({ app: BEFORE, runs });
  const failures = plain.filter((r) => !passed(r.attempts[0])).length;
  const rate = failures / runs;
  const inWindow = rate >= 1 / 5 && rate <= 1 / 3;
  out.push(`1. THE MEASUREMENT: ${runs} runs, no retries, each check waiting up to 1 second.`);
  plain.forEach((r, i) => out.push(line(i, r.attempts[0])));
  out.push("", `    Failed: ${failures} of ${runs}. Failure rate: ${percent(failures, runs)}.`,
    `    Between one in five (20.0%) and one in three (33.3%)? ${inWindow ? "YES" : "NO"}`, ...pattern(plain), ...firstError(plain), "");

  say(`2 of 4: ${demo} runs with 3 retries.`);
  const retried = await batch({ app: BEFORE, runs: demo, retries: 3 });
  const green = retried.filter((r) => passed(r.attempts[r.attempts.length - 1])).length;
  const onlyOnRetry = retried.filter((r) => r.attempts.length > 1 && passed(r.attempts[r.attempts.length - 1])).length;
  const firstTryFailed = retried.filter((r) => !passed(r.attempts[0])).length;
  out.push(`2. DEMONSTRATION, NOT A FIX: ${demo} runs with 3 retries. This is what hiding the failure looks like.`);
  retried.forEach((r, i) => out.push(line(i, r.attempts[r.attempts.length - 1], r.attempts.length > 1 ? `   <- attempt ${r.attempts.length}; earlier attempts FAILED` : "")));
  out.push("", `    Reported green: ${green} of ${demo} (${percent(green, demo)}).`, `    Failed on the first try: ${firstTryFailed} of ${demo} (${percent(firstTryFailed, demo)}).`,
    `    Green only because of a retry: ${onlyOnRetry}.`, "");

  say(`3 of 4: ${demo} runs with each check waiting 3 seconds. Failing runs take longer here.`);
  const waited = await batch({ app: BEFORE, runs: demo, expectTimeout: 3000 });
  const waitedFailures = waited.filter((r) => !passed(r.attempts[0])).length;
  out.push(`3. DEMONSTRATION, NOT A FIX: ${demo} runs, no retries, each check waiting up to 3 seconds, not 1.`);
  waited.forEach((r, i) => out.push(line(i, r.attempts[0])));
  out.push("", `    Failed: ${waitedFailures} of ${demo}. Failure rate: ${percent(waitedFailures, demo)}.`, ...pattern(waited), "");

  say(`4 of 4: ${forced} runs with the order forced each way.`);
  out.push(`4. THE CAUSE ON DEMAND: the application told which answer to send first (PHANTOM_ORDER), ${forced} runs each way.`);
  const forcedResults: Record<string, number> = {};
  for (const order of ["discount-first", "prices-first"]) {
    const result = await batch({ app: BEFORE, runs: forced, order });
    forcedResults[order] = result.filter((r) => !passed(r.attempts[0])).length;
    out.push(`  ${order}:`);
    result.forEach((r, i) => out.push(line(i, r.attempts[0])));
    out.push(`    Failed: ${forcedResults[order]} of ${forced}.`, "");
  }
  out.push(`RESULT: failure rate ${percent(failures, runs)} over ${runs} runs, ${inWindow ? "inside" : "OUTSIDE"} the range the quest asks for.`);
  return { out, ok: inWindow };
}

async function fixed(runs: number, forced: number, reverted: number): Promise<{ out: string[]; ok: boolean }> {
  if (readFileSync(resolve(ROOT, "demo-app", BEFORE), "utf8") === readFileSync(resolve(ROOT, "demo-app", AFTER), "utf8")) {
    throw new Error(`demo-app/${AFTER} is the same as demo-app/${BEFORE}: there is no fix to judge yet.`);
  }
  const out = ["$ node tools/phantom-run.mts fixed", "Each run is one fresh page load of phantom.spec.ts against the made-up checkout, on this computer only.",
    "No retries anywhere in this record, and each check waits up to 1 second, as in the measurement.", "", ...filesUsed()];

  say(`1 of 3: ${runs} runs of the fixed application.`);
  const after = await batch({ app: AFTER, runs });
  const failures = after.filter((r) => !passed(r.attempts[0])).length;
  out.push(`1. THE FIXED APPLICATION, demo-app/${AFTER}: ${runs} runs.`);
  after.forEach((r, i) => out.push(line(i, r.attempts[0])));
  out.push("", `    Failed: ${failures} of ${runs}.`, ...pattern(after), ...firstError(after), "");

  say(`2 of 3: ${forced} runs of the fixed application with prices forced first.`);
  const hard = await batch({ app: AFTER, runs: forced, order: "prices-first" });
  const hardFailures = hard.filter((r) => !passed(r.attempts[0])).length;
  out.push(`2. THE FIXED APPLICATION with the order forced the way that used to fail (prices first): ${forced} runs.`);
  hard.forEach((r, i) => out.push(line(i, r.attempts[0])));
  out.push("", `    Failed: ${hardFailures} of ${forced}.`, "");

  say(`3 of 3: ${reverted} runs with the fix reverted.`);
  const back = await batch({ app: BEFORE, runs: reverted });
  const backFailures = back.filter((r) => !passed(r.attempts[0])).length;
  out.push(`3. THE FIX REVERTED, demo-app/${BEFORE}: ${reverted} runs.`);
  back.forEach((r, i) => out.push(line(i, r.attempts[0])));
  out.push("", `    Failed: ${backFailures} of ${reverted}. Failure rate: ${percent(backFailures, reverted)}.`, ...pattern(back), "");

  const ok = failures === 0 && hardFailures === 0 && backFailures > 0;
  out.push(`RESULT: fixed ${failures} failures in ${runs}; forced ${hardFailures} in ${forced}; reverted ${backFailures} in ${reverted}. ${ok ? "The fix holds, and the failure returns without it." : "NOT as a fix should behave."}`);
  return { out, ok };
}

const [mode, ...flags] = process.argv.slice(2);
const dry = flags.includes("--dry");
try {
  if (mode === "trial") {
    say("Trial: 10 runs, printed only.");
    const runs = await batch({ app: BEFORE, runs: 10 });
    const out = ["TRIAL: 10 runs, nothing written.", ...runs.map((r, i) => line(i, r.attempts[0])), ...pattern(runs), ...firstError(runs)];
    console.log(out.join("\n"));
  } else if (mode === "measure" || mode === "fixed") {
    const { out, ok } = mode === "measure" ? await measure(200, 100, 10) : await fixed(150, 10, 60);
    const text = out.join("\n") + "\n";
    const name = mode === "measure" ? "failure-rate-run.txt" : "fixed-run.txt";
    if (dry) {
      console.log(text);
    } else {
      mkdirSync(LOGS, { recursive: true });
      writeFileSync(resolve(LOGS, name), text);
      console.log(out.slice(-1)[0]);
      console.log(`Written: logs/${name} (${out.length} lines)`);
    }
    process.exitCode = ok ? 0 : 1;
  } else {
    say("Say what to run: trial, measure or fixed. Add --dry to print without writing.");
    process.exitCode = 2;
  }
} catch (error) {
  say(`STOPPED: ${(error as Error).message}`);
  process.exitCode = 2;
}
