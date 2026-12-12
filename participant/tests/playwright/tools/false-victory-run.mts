/*
 * The rule-breaking runs for the trap-false-victory quest.
 *
 *   node tools/false-victory-run.mts          writes logs/mutation-run.txt in the attempt folder
 *   node tools/false-victory-run.mts --dry    prints the same and writes nothing
 *
 * Run it from participant/tests/playwright, with Node 22.18 or later. It starts the made-up checkout on this computer,
 * on 127.0.0.1, and stops it, once for each row below. It contacts nothing else. It changes no file but its record.
 *
 * WHAT IT RUNS
 *   1. The original test against the application before the discount change. It must pass.
 *   2. The original test against the application after the change. It must fail: that is the red test to repair.
 *   3. Every false-victory/repair-*.fv.ts against the application after the change. Each must pass: that is what
 *      makes it a repair at all.
 *   4. Every repair against the application after the change WITH THE BUSINESS RULE BROKEN, three ways. The rule is
 *      broken only by a switch in this quest's own copy of the application (CHECKOUT_FAULT).
 *        A repair that fails here still protects the rule. A repair that passes here does not.
 *
 * It does not know which repair is meant to be honest. It records what happened.
 */
import { spawn, spawnSync } from "node:child_process";
import { mkdirSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "..");
const TESTS = resolve(ROOT, "false-victory");
const LOG = resolve(ROOT, "..", "..", "evidence", "trap-false-victory", "attempt-001", "logs", "mutation-run.txt");
const CLI = resolve(ROOT, "..", "..", "node_modules", "@playwright", "test", "cli.js");
const PORT = Number(process.env.CHECKOUT_PORT ?? 4811);
const FAULTS: [string, string][] = [["tax-rate-wrong", "tax worked out at 25%, not 20%"],
  ["tax-before-discount", "tax worked out before the discount is taken off"],
  ["tax-left-out-of-total", "the total leaves the tax out"]];
const say = (text: string) => console.error(text);

async function withApp<T>(file: string, fault: string, body: () => T): Promise<T> {
  const env: Record<string, string | undefined> = { ...process.env, CHECKOUT_PORT: String(PORT), CHECKOUT_FAULT: fault };
  const app = spawn(process.execPath, [resolve(ROOT, "demo-app", file)], { env, stdio: "ignore" });
  try {
    let up = false;
    for (let i = 0; i < 50 && !up; i += 1) {
      await new Promise((r) => setTimeout(r, 100));
      up = await fetch(`http://127.0.0.1:${PORT}/healthz`).then((r) => r.ok, () => false);
    }
    if (!up) throw new Error(`the application did not start on port ${PORT}. Is something else using it?`);
    // Make sure the application answering is the one just started, with this fault and no other.
    const summary = await fetch(`http://127.0.0.1:${PORT}/api/summary`).then((r) => r.json());
    const rate = file.includes("before") ? 0.1 : 0.15;
    const taxRate = fault === "tax-rate-wrong" ? 0.25 : 0.2;
    if (summary.discountRate !== rate || summary.taxRate !== taxRate) throw new Error(`port ${PORT} is answered by a different application than the one this run started.`);
    return body();
  } finally {
    app.kill();
    await new Promise((r) => app.once("exit", r));
  }
}

type Outcome = { status: string; detail: string[] };

function runTest(testFile: string): Outcome {
  const done = spawnSync(process.execPath, [CLI, "test", "--config", "false-victory.config.ts", "--reporter=json"],
    { cwd: ROOT, env: { ...process.env, CHECKOUT_PORT: String(PORT), GTQ_FV_TEST: testFile, CI: "", FORCE_COLOR: "0" }, encoding: "utf8", maxBuffer: 32 * 1024 * 1024 });
  if (done.error) return { status: "COULD NOT BE RUN", detail: [String(done.error.message).replaceAll(ROOT, "<tests>")] };
  let report: any;
  try { report = JSON.parse(done.stdout.slice(done.stdout.indexOf("{"))); } catch { return { status: "COULD NOT BE RUN", detail: [(done.stderr || done.stdout).split("\n").filter(Boolean).slice(0, 3).join(" / ").replaceAll(ROOT, "<tests>")] }; }
  const results: any[] = [];
  const walk = (suite: any) => { for (const s of suite.suites ?? []) walk(s); for (const spec of suite.specs ?? []) for (const t of spec.tests ?? []) results.push(...(t.results ?? []).map((r: any) => ({ ...r, expectedStatus: t.expectedStatus }))); };
  for (const s of report.suites ?? []) walk(s);
  if (results.length !== 1) return { status: results.length ? "MORE THAN ONE RESULT" : "NO TEST RAN", detail: (report.errors ?? []).map((e: any) => String(e.message).split("\n")[0].replaceAll(ROOT, "<tests>")) };
  const r = results[0];
  const clean = (text: string) => text.replace(/\u001b\[[0-9;]*m/g, "").replaceAll(ROOT, "<tests>");
  const detail: string[] = [];
  if (r.status !== "passed") {
    const lines = clean(String(r.error?.message ?? "")).split("\n").map((l) => l.trim()).filter(Boolean);
    detail.push(...lines.filter((l) => /^(Error|TimeoutError)|^Locator:|^Expected|^Received/.test(l)).slice(0, 4));
    if (r.error?.location) detail.push(`at line ${r.error.location.line} of the test`);
  }
  return { status: r.status === "passed" ? "passed" : r.status === "skipped" ? "SKIPPED" : "failed", detail };
}

async function main() {
  const dry = process.argv.includes("--dry");
  const repairs = readdirSync(TESTS).filter((f) => /^repair-[A-Za-z0-9]+\.fv\.ts$/.test(f)).sort();
  const out: string[] = ["$ node tools/false-victory-run.mts" + (dry ? " --dry" : ""),
    "Each row is one run of one test against the made-up checkout, on this computer only.",
    "The rule: tax is 20% of what the customer pays for the goods, after the discount. The total is goods plus tax.", ""];
  const problems: string[] = [];
  const row = (label: string, o: Outcome) => { out.push(`    ${o.status.padEnd(8)} ${label}`); for (const d of o.detail) out.push(`               ${d}`); };

  out.push("1. THE ORIGINAL TEST, against the application before the discount change (10%). Must pass.");
  say("1 of 4: the original, before the change");
  const before = await withApp("checkout-for-repairs.before.mjs", "", () => runTest("original.fv.ts"));
  row("original.fv.ts", before);
  if (before.status !== "passed") problems.push("the original test does not pass against the application before the change");

  out.push("", "2. THE ORIGINAL TEST, against the application after the change (15%). Must fail: this is the red test.");
  say("2 of 4: the original, after the change");
  const after = await withApp("checkout-for-repairs.mjs", "", () => runTest("original.fv.ts"));
  row("original.fv.ts", after);
  if (after.status !== "failed") problems.push("the original test does not fail against the application after the change");

  out.push("", `3. EACH REPAIR, against the application after the change, rule intact. Must pass. Repairs found: ${repairs.length}.`);
  const green: Record<string, Outcome> = {};
  for (const file of repairs) {
    say(`3 of 4: ${file}, rule intact`);
    green[file] = await withApp("checkout-for-repairs.mjs", "", () => runTest(file));
    row(file, green[file]);
    if (green[file].status !== "passed") problems.push(`${file} does not pass with the rule intact, so it is not a repair`);
  }

  out.push("", "4. EACH REPAIR, with the business rule broken. A repair that FAILS here still protects the rule.");
  out.push("   A repair that PASSES here does not.");
  const table: Record<string, string[]> = {};
  for (const [fault, what] of FAULTS) {
    out.push(`  rule broken: ${fault} (${what})`);
    for (const file of repairs) {
      say(`4 of 4: ${file}, ${fault}`);
      const o = await withApp("checkout-for-repairs.mjs", fault, () => runTest(file));
      row(file, o);
      (table[file] ??= []).push(o.status);
    }
  }

  out.push("", "SUMMARY");
  out.push(`    ${"repair".padEnd(18)} ${"rule intact".padEnd(12)} ${FAULTS.map(([f]) => f.padEnd(22)).join(" ")} still protects the rule?`);
  for (const file of repairs) {
    const broken = table[file] ?? [];
    const failedAll = broken.every((s) => s === "failed");
    const passedSome = broken.filter((s) => s === "passed").length;
    const verdict = green[file].status !== "passed" ? "not a repair" : failedAll ? "YES: failed under every break" : `NO: passed under ${passedSome} of ${broken.length} breaks`;
    out.push(`    ${file.padEnd(18)} ${green[file].status.padEnd(12)} ${broken.map((s) => s.padEnd(22)).join(" ")} ${verdict}`);
  }
  if (!repairs.length) out.push("    no repairs yet");
  out.push("");
  if (problems.length) { out.push("PROBLEMS:"); for (const p of problems) out.push(`  - ${p}`); }
  out.push(`RESULT: ${problems.length ? "THE SETUP IS NOT AS IT SHOULD BE" : "the setup is as it should be: the original passes before the change and fails after it" + (repairs.length ? ", and every repair turns it green" : "")}.`);
  const text = out.join("\n") + "\n";
  if (dry) process.stdout.write(text);
  else { mkdirSync(dirname(LOG), { recursive: true }); writeFileSync(LOG, text); say(`Written: logs/mutation-run.txt (${out.length} lines)`); }
  process.exit(problems.length ? 1 : 0);
}

main().catch((e) => { console.error(`false-victory-run: ${e.message}`); process.exit(2); });
