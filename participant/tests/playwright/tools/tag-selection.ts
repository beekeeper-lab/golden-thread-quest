/*
 * Lists, and runs, the tag selections of participant/context/playwright/selections.md (playwright-multi-tag-run quest).
 *
 *   node tools/tag-selection.ts list [--dry]          lists what each selection would pick. RUNS NO TEST, opens no port.
 *                                                     Writes logs/list-run.txt in the attempt folder.
 *   node tools/tag-selection.ts run [--dry]           runs each selection that may run, and shows the others refused.
 *                                                     Writes logs/execution-run.txt in the attempt folder.
 *   node tools/tag-selection.ts run --row C           runs one selection. Ends with an error if it may not run.
 *
 * Run from participant/tests/playwright. Node 22.18 or later. --dry prints and writes no record.
 *
 * THE ORDER IS THE METHOD, and it is the same for every selection, every time:
 *   1. EXPECT   The table says which tests the selection should pick. A person wrote that first.
 *   2. LIST     Playwright lists every test with its tags. Nothing runs. tools/tag-selection-logic.ts works out which
 *               tests the selection picks, from tags alone.
 *   3. COMPARE  If the tests picked are not exactly the ones expected, it stops here. So does a selection with an
 *               unknown tag, a suite in which two tests share a name, one that picks no test, and one marked safe for a shared environment that picks a test
 *               tagged @write. Each of these ends with an error, never with a pass.
 *   4. RUN      Only then, and only those tests, named to Playwright one by one by file and line. Afterwards the tests
 *               that ran are compared with the tests that were listed.
 *
 * "run" starts the made-up customer directory on this computer, on a free port, and stops it. Nothing else is touched.
 */

import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:net";
import { homedir, hostname, tmpdir, userInfo } from "node:os";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { TAGS } from "../support/tags.ts";
import { compare, decide, parseTable, type Decision, type TableRow } from "./tag-selection-logic.ts";

const TESTS = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const PARTICIPANT = resolve(TESTS, "..", "..");
const REPO = resolve(PARTICIPANT, "..");
const CLI = join(PARTICIPANT, "node_modules", "@playwright", "test", "cli.js");
const SUITE = "tagged.spec.ts";
const TABLE = join(PARTICIPANT, "context", "playwright", "selections.md");
const LOGS = join(PARTICIPANT, "evidence", "playwright-multi-tag-run", "attempt-001", "logs");
const LOGIC_CHECKS = 20;
// Playwright's lists and results are written to a scratch folder of this run, deleted when it ends.
const SCRATCH = mkdtempSync(join(tmpdir(), "tag-selection-"));
process.on("exit", () => rmSync(SCRATCH, { recursive: true, force: true }));

const [mode, ...flags] = process.argv.slice(2);
const dry = flags.includes("--dry");
const only = flags.includes("--row") ? flags[flags.indexOf("--row") + 1] : null;
const child = flags.includes("--as-child");
if (mode !== "list" && mode !== "run") {
  process.stderr.write("Say list or run. See the top of tools/tag-selection.ts.\n");
  process.exit(2);
}

const lines: string[] = [];
const say = (text = "") => lines.push(text);
const note = (text: string) => process.stderr.write(`${text}\n`);
let problems = 0;
const problem = (text: string) => {
  say(`  PROBLEM: ${text}`);
  problems += 1;
};

// ---------------------------------------------------------------- Playwright, asked two ways

type Listed = { title: string; tags: string[]; line: number };
type Outcome = { title: string; line: number; status: string };
type Json = { errors?: { message?: string }[]; suites?: Suite[] };
type Suite = { specs?: { title: string; tags?: string[]; line: number; tests?: { results?: { status?: string }[] }[] }[]; suites?: Suite[] };

const specsOf = (report: Json) => {
  const found: NonNullable<Suite["specs"]> = [];
  const walk = (suite: Suite) => {
    found.push(...(suite.specs ?? []));
    for (const inner of suite.suites ?? []) walk(inner);
  };
  for (const suite of report.suites ?? []) walk(suite);
  return found;
};

function environment(file: string, extra: Record<string, string> = {}) {
  return { ...process.env, ...extra, PLAYWRIGHT_JSON_OUTPUT_FILE: file, PLAYWRIGHT_JSON_OUTPUT_NAME: file, FORCE_COLOR: "0" };
}

/** Asks Playwright to LIST tests. Nothing runs. With `named`, only the tests named by file and line. */
function list(named: string[] = []): Listed[] {
  const file = join(SCRATCH, "list.json");
  rmSync(file, { force: true });
  spawnSync(process.execPath, [CLI, "test", "-c", "selection.config.ts", "--list", "--reporter=json", ...named], { cwd: TESTS, env: environment(file), stdio: "ignore" });
  if (!existsSync(file)) throw new Error("Playwright left no list.");
  return specsOf(JSON.parse(readFileSync(file, "utf8")) as Json).map((spec) => ({ title: spec.title, tags: (spec.tags ?? []).map((tag) => `@${tag}`), line: spec.line }));
}

/** Playwright's own word filter, asked only to LIST. Used to show what it would pick, never to run. */
function listByWord(word: string): string[] {
  const file = join(SCRATCH, "word.json");
  rmSync(file, { force: true });
  spawnSync(process.execPath, [CLI, "test", "-c", "selection.config.ts", "--list", "--reporter=json", "--grep", word], { cwd: TESTS, env: environment(file), stdio: "ignore" });
  return existsSync(file) ? specsOf(JSON.parse(readFileSync(file, "utf8")) as Json).map((spec) => spec.title) : [];
}

const freePort = () =>
  new Promise<number>((done, fail) => {
    const server = createServer();
    server.on("error", fail);
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address() as { port: number };
      server.close(() => done(port));
    });
  });

/** RUNS exactly the tests named by file and line. Returns what ran, and what Playwright said went wrong with the run. */
async function run(named: string[], port: number): Promise<{ outcomes: Outcome[]; errors: string[]; code: number }> {
  const file = join(SCRATCH, "run.json");
  rmSync(file, { force: true });
  const code = await new Promise<number>((done) => {
    const process_ = spawn(process.execPath, [CLI, "test", "-c", "selection.config.ts", "--reporter=json", ...named], {
      cwd: TESTS,
      env: environment(file, { DEMO_PORT: String(port) }),
      stdio: ["ignore", "ignore", "inherit"],
    });
    process_.on("close", (status) => done(status ?? 1));
  });
  if (!existsSync(file)) return { outcomes: [], errors: ["Playwright left no record of the run."], code };
  const report = JSON.parse(readFileSync(file, "utf8")) as Json;
  const outcomes = specsOf(report).flatMap((spec) => {
    const status = spec.tests?.[0]?.results?.at(-1)?.status;
    return status ? [{ title: spec.title, line: spec.line, status }] : [];
  });
  return { outcomes, errors: (report.errors ?? []).map((one) => (one.message ?? "An error with no message.").split(`${REPO}/`).join("")), code };
}

// ---------------------------------------------------------------- the sources

const table = parseTable(readFileSync(TABLE, "utf8"));
const vocabulary = [...TAGS.keys()];
const all = list();
const named = (tests: { line: number }[]) => tests.map((test) => `${SUITE}:${test.line}`);
const number = (title: string) => table.tests.find((one) => one.title === title)?.number ?? "?";
const numbered = (titles: string[]) => (titles.length === 0 ? "none" : titles.map(number).join(", "));

/** Steps 1 to 3 for one row. Says what it finds, and returns the decision. */
function examine(row: TableRow): Decision<Listed> {
  say(`Selection ${row.id}: ${row.expression}`);
  say(`  kind: ${row.kind}`);
  say(`  intent: ${row.intent}`);
  say(`  may be pointed at a shared environment: ${row.shared ? "yes" : "no"}`);
  say(`  1. EXPECTED by the table: ${row.expect.length} test(s): ${numbered(row.expect)}`);
  const decision = decide(row, all, vocabulary);
  if (decision.kind === "unknown tag") say("  2. LISTED: nothing is worked out from a tag that is not one.");
  else if (decision.kind === "same name") say("  2. LISTED: nothing is worked out while two tests share a name.");
  else {
    say(`  2. LISTED by Playwright's tags, nothing run: ${decision.tests.length} test(s): ${numbered(decision.tests.map((test) => test.title))}`);
    for (const test of decision.tests) say(`       ${String(number(test.title)).padStart(2)}  ${test.title}  [${test.tags.join(" ")}]`);
  }
  say(`  3. COMPARED: ${decision.message}`);
  return decision;
}

// ---------------------------------------------------------------- one row alone: an error ends it with an error

if (only !== null) {
  const row = table.rows.find((one) => one.id === only);
  if (!row) {
    process.stderr.write(`There is no selection ${only} in the table.\n`);
    process.exit(2);
  }
  const decision = examine(row!);
  if (!decision.run || mode === "list") {
    process.stdout.write(lines.join("\n") + "\n");
    process.exit(decision.run ? 0 : 1);
  }
  const result = await run(named(decision.tests), await freePort());
  const difference = compare(result.outcomes.map((one) => one.title), decision.tests.map((test) => test.title));
  const failed = result.outcomes.filter((one) => one.status !== "passed").length;
  say(`  4. RAN: ${result.outcomes.length} test(s): ${numbered(result.outcomes.map((one) => one.title))}. ${result.outcomes.length - failed} passed, ${failed} did not.`);
  const exact = difference.extra.length === 0 && difference.missing.length === 0;
  say(`     the tests that ran are ${exact ? "exactly" : "NOT"} the tests that were listed.`);
  for (const error of result.errors) say(`     the run itself reported: ${error}`);
  process.stdout.write(lines.join("\n") + "\n");
  process.exit(exact && failed === 0 && result.errors.length === 0 ? 0 : 1);
}

// ---------------------------------------------------------------- every row: the record

say(mode === "list" ? "What each tag selection would pick, listed without running any test" : "The tag selections, run");
say(`Made by participant/tests/playwright/tools/tag-selection.ts ${mode}.${mode === "list" ? " It runs no test and opens no port." : ""}`);
say();

say("The sources");
const logic = spawnSync(process.execPath, ["--test", "tools/tag-selection-logic-check.ts"], { cwd: TESTS, encoding: "utf8" });
const logicPassed = Number(logic.stdout.match(/^# pass (\d+)/m)?.[1] ?? 0);
say(`  The checks of the logic: ${logicPassed} of ${LOGIC_CHECKS} passed (tools/tag-selection-logic-check.ts).`);
if (logicPassed !== LOGIC_CHECKS || !/^# fail 0$/m.test(logic.stdout)) problem("the logic's checks did not all pass.");
say(`  The table: participant/context/playwright/selections.md, ${table.rows.length} selections over ${table.tests.length} tests.`);
say(`  The tests and their tags: listed by Playwright from ${SUITE}, ${all.length} tests. The table's own copy of the tags is not used to select.`);
say(`  The vocabulary: ${vocabulary.length} tags, from support/tags.ts.`);
const stale = table.tests.filter((one) => all.find((test) => test.title === one.title)?.tags.join(" ") !== one.tags.join(" "));
const unlisted = all.filter((test) => !table.tests.some((one) => one.title === test.title));
say(`  The table's ten tests against Playwright's: ${stale.length === 0 && unlisted.length === 0 ? "the same tests, each with the same tags." : "THEY DIFFER."}`);
for (const one of stale) problem(`the table's test ${one.number} is not in ${SUITE} with those tags.`);
for (const test of unlisted) problem(`${SUITE} holds a test the table does not number: "${test.title}".`);
say();

if (mode === "list") {
  note("Listing each selection. Nothing runs.");
  for (const row of table.rows) {
    const decision = examine(row);
    const wanted = row.kind === "matches nothing" ? false : true;
    if (decision.run !== wanted) problem(`selection ${row.id} ${decision.run ? "may run, and the table says it matches nothing" : "may not run"}.`);
    if (decision.run) {
      // The same tests, named to Playwright by file and line as the run would name them, and listed again.
      const again = list(named(decision.tests)).map((test) => test.title);
      const difference = compare(again, decision.tests.map((test) => test.title));
      const exact = difference.extra.length === 0 && difference.missing.length === 0;
      say(`     Named to Playwright as: ${named(decision.tests).join(" ")}`);
      say(`     Playwright, given those names and asked only to list, lists ${again.length} test(s): ${exact ? "exactly the same ones." : "NOT the same ones."}`);
      if (!exact) problem(`selection ${row.id}: naming the tests by file and line does not list the same tests.`);
    }
    say();
  }

  say("Why Playwright's own word filter is not used");
  say("  Asked only to list. It reads a test's name and its tags as one text.");
  for (const word of ["read", "@read"]) {
    const titles = listByWord(word);
    say(`  --grep ${word}  lists ${titles.length} test(s): ${numbered(titles)}`);
    for (const title of titles) {
      const test = all.find((one) => one.title === title);
      say(`       ${String(number(title)).padStart(2)}  ${title}  [${test?.tags.join(" ")}]${test?.tags.includes("@write") ? "   <-- tagged @write" : ""}`);
    }
  }
  const loose = listByWord("read").filter((title) => all.find((one) => one.title === title)?.tags.includes("@write"));
  say(`  The word "read" lists ${loose.length} test(s) tagged @write. "all: @read" lists ${decide({ id: "-", expression: "all: @read", expect: [], shared: false }, all, vocabulary).tests.filter((test) => test.tags.includes("@write")).length}.`);
  say();

  say("That a wrong selection is stopped");
  say("  Each is tried in memory, on Playwright's list. Nothing is run, and no file is changed.");
  const runnable = table.rows.filter((row) => row.kind !== "matches nothing");
  const trials: [string, () => Decision<Listed>, string][] = [];
  for (const row of runnable) {
    trials.push([
      `${row.id}: a new test appears that the selection picks and the table does not expect`,
      () => {
        const picked = decide(row, all, vocabulary).tests[0];
        return decide(row, [...all, { title: "a new test nobody has looked at", tags: picked.tags, line: 999 }], vocabulary);
      },
      "differs",
    ]);
  }
  const safe = table.rows.find((row) => row.shared);
  if (safe) {
    trials.push([`${safe.id}: one of its tests is retagged @write`, () => decide(safe, all.map((test, index) => (test.title === safe.expect[0] ? { ...test, tags: test.tags.map((tag) => (tag === "@read" ? "@write" : tag)) } : test)), vocabulary), "differs"]);
    trials.push([`${safe.id}: a write test is added to its expected tests, and its selection widened to pick it`, () => decide({ ...safe, expression: "all: @fast @layer-api", expect: all.filter((test) => test.tags.includes("@fast") && test.tags.includes("@layer-api")).map((test) => test.title) }, all, vocabulary), "writes"]);
  }
  trials.push(["a test is copied under the name of one the table expects", () => decide(runnable[0], [...all, { ...decide(runnable[0], all, vocabulary).tests[0], line: 998 }], vocabulary), "same name"]);
  trials.push(["a tag is mistyped", () => decide({ ...runnable[0], expression: "all: @slwo" }, all, vocabulary), "unknown tag"]);
  trials.push(["every test is gone, so the selection picks nothing", () => decide(runnable[0], [], vocabulary), "no test"]);
  let stopped = 0;
  for (const [what, attempt, kind] of trials) {
    const decision = attempt();
    const ok = !decision.run && decision.kind === kind;
    if (ok) stopped += 1;
    else problem(`not stopped as it should be: ${what}.`);
    say(`  ${ok ? "stopped" : "NOT STOPPED"}  ${what}`);
    say(`             ${decision.message}`);
  }
  say(`  Tried: ${trials.length}. Stopped: ${stopped}.`);
  say();
} else {
  note("Running each selection that may run. The long test is in two of them, so this takes about a minute.");
  const port = await freePort();
  for (const row of table.rows) {
    note(`Selection ${row.id}.`);
    const decision = examine(row);
    if (decision.run) {
      const result = await run(named(decision.tests), port);
      const difference = compare(result.outcomes.map((one) => one.title), decision.tests.map((test) => test.title));
      const exact = difference.extra.length === 0 && difference.missing.length === 0;
      const failed = result.outcomes.filter((one) => one.status !== "passed");
      say(`  4. RAN, named to Playwright as: ${named(decision.tests).join(" ")}`);
      for (const one of result.outcomes) say(`       ${String(number(one.title)).padStart(2)}  ${one.status.padEnd(7)} ${one.title}`);
      say(`     Summary: ${result.outcomes.length} ran of ${all.length}. ${result.outcomes.length - failed.length} passed, ${failed.length} did not. ${all.length - result.outcomes.length === 1 ? "The other 1 was" : `The other ${all.length - result.outcomes.length} were`} not run.`);
      say(`     The tests that ran are ${exact ? "exactly the tests that were listed." : "NOT the tests that were listed."}`);
      for (const error of result.errors) say(`     The run itself reported: ${error}`);
      if (!exact) problem(`selection ${row.id}: the tests that ran are not the tests that were listed.`);
      if (failed.length > 0) problem(`selection ${row.id}: ${failed.length} test(s) did not pass.`);
      if (result.errors.length > 0) problem(`selection ${row.id}: the run itself reported an error.`);
      if (row.kind === "matches nothing") problem(`selection ${row.id} ran, and the table says it matches nothing.`);
    } else {
      say("  4. NOT RUN.");
      // The same selection, asked for on its own as a pipeline step would ask, to see how that step ends.
      const alone = spawnSync(process.execPath, ["tools/tag-selection.ts", "run", "--row", row.id, "--as-child"], { cwd: TESTS, encoding: "utf8" });
      say(`     Asked for on its own (node tools/tag-selection.ts run --row ${row.id}), the command ends with the code ${alone.status}.`);
      say(`     ${alone.status === 0 ? "THAT IS A PASS, AND IT MUST NOT BE." : "A code other than 0 is an error: a pipeline step stops there. It is not a pass."}`);
      if (alone.status === 0) problem(`selection ${row.id} picks nothing and ends as a pass.`);
      if (row.kind !== "matches nothing") problem(`selection ${row.id} was expected to run and was refused.`);
    }
    say();
  }
}

say(problems === 0 ? (mode === "list" ? "RESULT: every selection lists what the table expects, and every wrong selection tried was stopped." : "RESULT: each selection ran exactly the tests listed for it, and each selection that picks nothing ended as an error.") : `RESULT: not complete. ${problems} thing(s) above need attention.`);

const out = lines.join("\n") + "\n";
for (const [what, value] of [["this computer's name", hostname()], ["this computer's name", hostname().split(".")[0]], ["the login name", userInfo().username], ["a home folder", homedir()], ["a scratch folder", tmpdir()]] as const) {
  if (value.length >= 3 && out.toLowerCase().includes(value.toLowerCase())) {
    note(`NOT WRITTEN: this record would hold ${what}.`);
    process.exit(1);
  }
}
process.stdout.write(out);
const record = join(LOGS, mode === "list" ? "list-run.txt" : "execution-run.txt");
if (dry || child) note("Dry: nothing was written.");
else {
  mkdirSync(LOGS, { recursive: true });
  writeFileSync(record, out);
  note(`Written: ${relative(REPO, record)} (${lines.length} lines)`);
}
process.exit(problems === 0 ? 0 : 1);
