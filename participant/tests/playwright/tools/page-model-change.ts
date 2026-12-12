/*
 * Changes a label in the made-up customer directory on purpose, and records that the tests need no edit
 * (playwright-page-model quest).
 *
 *   node tools/page-model-change.ts            makes the change and writes logs/change-record.txt in the attempt folder
 *   node tools/page-model-change.ts --dry      the same, then puts both files back and writes no record
 *   node tools/page-model-change.ts --reset    puts the application and the model back as they were before the change
 *
 * Run from participant/tests/playwright. Node 22.18 or later.
 *
 * WHAT IT DOES, IN ORDER:
 *   1. BEFORE   Runs the four tests of model-usage.spec.ts. All must pass.
 *   2. CHANGE   Relabels the button of the form for adding a customer, in this quest's own copy of the application.
 *   3. BROKEN   Runs the tests again with nothing else changed. The tests that press that button must FAIL, and the
 *               others must pass. Without this step, "passed before and after" would show nothing.
 *   4. FIX      Edits one line of the page model, pages/models.ts. No other file.
 *   5. AFTER    Runs the tests. All must pass.
 *   6. DIFF     Compares every file as it was before with how it is now. The tests file must be byte for byte the same.
 *
 * It edits two files, and only by replacing one exact line in each: demo-app/directory-for-model.mjs and
 * pages/models.ts. If either line is not there exactly once, it stops and changes nothing.
 * If any step does not come out as it should, both files are put back and no record is written.
 *
 * It starts the made-up directory on this computer, on a free port, and stops it. Nothing else is touched.
 */

import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:net";
import { homedir, hostname, tmpdir, userInfo } from "node:os";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { modelFacts, modelProblems, testsProblems } from "./page-model-logic.ts";

const TESTS = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const PARTICIPANT = resolve(TESTS, "..", "..");
const REPO = resolve(PARTICIPANT, "..");
const CLI = join(PARTICIPANT, "node_modules", "@playwright", "test", "cli.js");
const LOGS = join(PARTICIPANT, "evidence", "playwright-page-model", "attempt-001", "logs");
const LOGIC_CHECKS = 16;

const APP = "demo-app/directory-for-model.mjs";
const MODEL = "pages/models.ts";
const SPEC = "model-usage.spec.ts";
const SUPPORT = "support/directory.ts";
const CONFIG = "model.config.ts";
const FILES = [APP, MODEL, SPEC, SUPPORT, CONFIG];
/** The files a test author writes. None of these may change. */
const TEST_FILES = [SPEC, SUPPORT, CONFIG];

const OLD_LABEL = "Add customer";
const NEW_LABEL = "Add";
const APP_BEFORE = `    <button>${OLD_LABEL}</button>`;
const APP_AFTER = `    <button>${NEW_LABEL}</button>`;
const MODEL_BEFORE = `    await this.page.getByRole("button", { name: "${OLD_LABEL}", exact: true }).click();`;
const MODEL_AFTER = `    await this.page.getByRole("button", { name: "${NEW_LABEL}", exact: true }).click();`;
/** Worked out by hand before the first run: the tests that press the relabelled button. */
const EXPECTED_TO_BREAK = [1, 4];

const flags = process.argv.slice(2);
const dry = flags.includes("--dry");
const SCRATCH = mkdtempSync(join(tmpdir(), "page-model-"));
process.on("exit", () => rmSync(SCRATCH, { recursive: true, force: true }));

const lines: string[] = [];
const say = (text = "") => lines.push(text);
const note = (text: string) => process.stderr.write(`${text}\n`);
let problems = 0;
const problem = (text: string) => {
  say(`  PROBLEM: ${text}`);
  problems += 1;
};

const read = (file: string) => readFileSync(join(TESTS, file), "utf8");
const fingerprint = (file: string) => createHash("sha256").update(readFileSync(join(TESTS, file))).digest("hex").slice(0, 16);
const occurrences = (text: string, line: string) => text.split("\n").filter((one) => one === line).length;

function replaceLine(file: string, from: string, to: string): void {
  const text = read(file);
  if (occurrences(text, from) !== 1) throw new Error(`${file} does not hold the expected line exactly once.`);
  writeFileSync(join(TESTS, file), text.split("\n").map((one) => (one === from ? to : one)).join("\n"));
}

const state = () => {
  const app = read(APP);
  const model = read(MODEL);
  const before = occurrences(app, APP_BEFORE) === 1 && occurrences(model, MODEL_BEFORE) === 1 && occurrences(app, APP_AFTER) === 0 && occurrences(model, MODEL_AFTER) === 0;
  const after = occurrences(app, APP_AFTER) === 1 && occurrences(model, MODEL_AFTER) === 1 && occurrences(app, APP_BEFORE) === 0 && occurrences(model, MODEL_BEFORE) === 0;
  return before ? "before" : after ? "after" : "mixed";
};

function putBack(): void {
  const app = read(APP);
  const model = read(MODEL);
  if (occurrences(app, APP_AFTER) === 1) replaceLine(APP, APP_AFTER, APP_BEFORE);
  if (occurrences(model, MODEL_AFTER) === 1) replaceLine(MODEL, MODEL_AFTER, MODEL_BEFORE);
}

if (flags.includes("--reset")) {
  putBack();
  note(state() === "before" ? "Put back: the application and the model are as they were before the change." : "NOT PUT BACK: the two files are not in a state this tool knows.");
  process.exit(state() === "before" ? 0 : 1);
}

if (state() !== "before") {
  note(state() === "after" ? "The change has already been made. To make it again, first run: node tools/page-model-change.ts --reset" : "The application and the model are not in a state this tool knows. Nothing was changed.");
  process.exit(1);
}

// ---------------------------------------------------------------- running the tests

type Outcome = { number: number; title: string; status: string; error: string };
type Suite = { specs?: { title: string; tests?: { results?: { status?: string; error?: { message?: string } }[] }[] }[]; suites?: Suite[] };

const freePort = () =>
  new Promise<number>((done, fail) => {
    const server = createServer();
    server.on("error", fail);
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address() as { port: number };
      server.close(() => done(port));
    });
  });

const plain = (text: string) => text.replace(/\u001b\[[0-9;]*m/g, "").split(`${REPO}/`).join("");

async function runTests(): Promise<{ outcomes: Outcome[]; errors: string[] }> {
  const file = join(SCRATCH, "run.json");
  rmSync(file, { force: true });
  const port = await freePort();
  await new Promise<void>((done) => {
    const child = spawn(process.execPath, [CLI, "test", "-c", CONFIG, "--reporter=json"], {
      cwd: TESTS,
      env: { ...process.env, DEMO_PORT: String(port), PLAYWRIGHT_JSON_OUTPUT_FILE: file, PLAYWRIGHT_JSON_OUTPUT_NAME: file, FORCE_COLOR: "0" },
      stdio: ["ignore", "ignore", "inherit"],
    });
    child.on("close", () => done());
  });
  if (!existsSync(file)) return { outcomes: [], errors: ["Playwright left no record of the run."] };
  const report = JSON.parse(readFileSync(file, "utf8")) as { errors?: { message?: string }[]; suites?: Suite[] };
  const specs: NonNullable<Suite["specs"]> = [];
  const walk = (suite: Suite) => {
    specs.push(...(suite.specs ?? []));
    for (const inner of suite.suites ?? []) walk(inner);
  };
  for (const suite of report.suites ?? []) walk(suite);
  const outcomes = specs.map((spec, index) => {
    const result = spec.tests?.[0]?.results?.at(-1);
    return { number: index + 1, title: spec.title, status: result?.status ?? "no result", error: plain(result?.error?.message ?? "").split("\n")[0] };
  });
  return { outcomes, errors: (report.errors ?? []).map((one) => plain(one.message ?? "An error with no message.").split("\n")[0]) };
}

function sayRun(result: { outcomes: Outcome[]; errors: string[] }): void {
  for (const one of result.outcomes) {
    say(`    ${one.number}  ${one.status.padEnd(8)} ${one.title}`);
    if (one.status !== "passed" && one.error) say(`         ${one.error}`);
  }
  const passed = result.outcomes.filter((one) => one.status === "passed").length;
  say(`    ${result.outcomes.length} ran. ${passed} passed, ${result.outcomes.length - passed} did not.`);
  for (const error of result.errors) say(`    The run itself reported: ${error}`);
}

const allPassed = (result: { outcomes: Outcome[]; errors: string[] }) => result.outcomes.length === 4 && result.errors.length === 0 && result.outcomes.every((one) => one.status === "passed");

// ---------------------------------------------------------------- comparing files, with Git

function snapshot(name: string): void {
  for (const file of FILES) {
    mkdirSync(dirname(join(SCRATCH, name, file)), { recursive: true });
    cpSync(join(TESTS, file), join(SCRATCH, name, file));
  }
}

/** Git's own comparison of two snapshots. The files are new and not yet committed, so Git compares them as folders. */
function gitDiff(from: string, to: string, ...options: string[]): string {
  const result = spawnSync("git", ["-c", "core.quotepath=off", "-c", "color.ui=false", "diff", "--no-index", ...options, from, to], { cwd: SCRATCH, encoding: "utf8" });
  return result.stdout.trimEnd();
}

const indent = (text: string, by = "    ") => text.split("\n").map((line) => `${by}${line}`).join("\n");

// ---------------------------------------------------------------- the record

say("A label changed on purpose, and absorbed by the page model alone");
say("Made by participant/tests/playwright/tools/page-model-change.ts.");
say();

say("The files");
say("  All under participant/tests/playwright. The fingerprint is the first 16 characters of the file's sha256.");
const before = Object.fromEntries(FILES.map((file) => [file, fingerprint(file)]));
for (const file of FILES) say(`    ${before[file]}  ${file}${TEST_FILES.includes(file) ? "   (a tests file: must not change)" : ""}`);
say();

say("That the tests find nothing themselves, and the model checks nothing");
const logic = spawnSync(process.execPath, ["--test", "tools/page-model-logic-check.ts"], { cwd: TESTS, encoding: "utf8" });
const logicPassed = Number(logic.stdout.match(/^# pass (\d+)/m)?.[1] ?? 0);
say(`  The checks of this reading: ${logicPassed} of ${LOGIC_CHECKS} passed (tools/page-model-logic-check.ts).`);
if (logicPassed !== LOGIC_CHECKS || !/^# fail 0$/m.test(logic.stdout)) problem("the checks of the reading did not all pass.");
const found = { [SPEC]: testsProblems(read(SPEC)), [SUPPORT]: testsProblems(read(SUPPORT), { handsOverThePage: true }), [MODEL]: modelProblems(read(MODEL)) };
say(`  ${SPEC}: ${found[SPEC].length} place(s) where a test finds something on the page itself.`);
say(`  ${SUPPORT}: ${found[SUPPORT].length}. This file hands the page to the model, so it may name the page. It may not find anything with it.`);
say(`  ${MODEL}: ${found[MODEL].length} problem(s). Looked for: a check in the model, an action named for an element, fewer than two components.`);
for (const [file, list] of Object.entries(found)) for (const one of list) problem(`${file}: ${one}`);
const facts = modelFacts(read(MODEL));
say(`  The model's components: ${facts.classes.length}: ${facts.classes.join(", ")}.`);
say(`  What the model offers: ${facts.actions.join(", ")}.`);
say("  The same reading, on spoiled copies held in memory. No file is changed:");
const spec = read(SPEC);
const model = read(MODEL);
const spoilings: [string, () => string[]][] = [
  ["a test presses the button itself, by its label", () => testsProblems(spec.replace('await directory.form.addCustomer(name, "plus");', 'await page.getByRole("button", { name: "Add customer" }).click();'))],
  ["a test asks for the page", () => testsProblems(spec.replace("async ({ directory, own }) => {", "async ({ directory, own, page }) => {"))],
  ["a test hands the model a selector written as text", () => testsProblems(spec.replace("await directory.open();", 'await directory.press("form button[type=submit]");'))],
  ["a test picks one of several by position", () => testsProblems(spec.replace("await expect(directory.message).toHaveText", "await expect(directory.message.nth(0)).toHaveText"))],
  ["a test narrows what the model gave it by its text", () => testsProblems(spec.replace("await expect(directory.message).toHaveText", 'await expect(directory.message.filter({ hasText: "Added" })).toHaveText'))],
  ["a test presses a key on the page itself", () => testsProblems(spec.replace('await directory.form.addCustomer(name, "plus");', 'await directory.message.press("Enter");'))],
  ["a test reaches the page through the model", () => testsProblems(spec.replace("await directory.open();", "await directory['page'].reload();"))],
  ["a test switches off the type checks to get at the model's insides", () => testsProblems(spec.replace("await directory.open();", "await (directory as any).form.submit();"))],
  ["the model checks that the customer was added", () => modelProblems(model.replace(MODEL_BEFORE, `${MODEL_BEFORE}\n    await expect(this.page.getByRole("status")).toContainText("Added");`))],
  ["the model's action is renamed clickAddButton", () => modelProblems(model.replace("async addCustomer(", "async clickAddButton("))],
];
let caught = 0;
for (const [what, attempt] of spoilings) {
  const list = attempt();
  if (list.length > 0) caught += 1;
  else problem(`not caught: ${what}.`);
  say(`    ${list.length > 0 ? "caught" : "NOT CAUGHT"}  ${what}`);
  if (list.length > 0) say(`              ${list[0]}`);
}
say(`    Tried: ${spoilings.length}. Caught: ${caught}.`);
say();

let finished = false;
try {
  snapshot("before");

  note("1 of 5. Running the tests before any change.");
  say("1. BEFORE: the tests, with nothing changed");
  const first = await runTests();
  sayRun(first);
  if (!allPassed(first)) problem("the four tests did not all pass before the change.");
  say();

  say(`2. CHANGE: the button "${OLD_LABEL}" is relabelled "${NEW_LABEL}", in the application`);
  replaceLine(APP, APP_BEFORE, APP_AFTER);
  snapshot("broken");
  say(indent(gitDiff("before", "broken", "-U0")));
  say();

  note("2 of 5. Running the tests against the relabelled application. Two are expected to fail.");
  say("3. BROKEN: the tests, with the application changed and nothing else");
  say(`    Expected to fail, worked out before the first run: tests ${EXPECTED_TO_BREAK.join(" and ")}. They add a customer through the form.`);
  say("    Expected to pass: the others. They make their customers by request, and never press that button.");
  const second = await runTests();
  sayRun(second);
  const broke = second.outcomes.filter((one) => one.status !== "passed").map((one) => one.number);
  const asExpected = broke.join(",") === EXPECTED_TO_BREAK.join(",") && second.outcomes.length === 4;
  say(`    Failed: ${broke.length === 0 ? "none" : `tests ${broke.join(" and ")}`}. ${asExpected ? "That is what was expected." : "THAT IS NOT WHAT WAS EXPECTED."}`);
  if (!asExpected) problem("the tests that failed are not the tests expected to fail.");
  say();

  say("4. FIX: one line of the page model. No other file is edited");
  replaceLine(MODEL, MODEL_BEFORE, MODEL_AFTER);
  snapshot("after");
  say(indent(gitDiff("broken", "after", "-U0")));
  say();

  note("3 of 5. Running the tests after the model was fixed.");
  say("5. AFTER: the tests, with the model fixed");
  const third = await runTests();
  sayRun(third);
  if (!allPassed(third)) problem("the four tests did not all pass after the model was fixed.");
  say();

  note("4 of 5. Comparing every file with how it was before.");
  say("6. DIFF: every file as it was before, against how it is now");
  say("    These files are new in this quest and not yet committed, so Git is asked to compare a copy taken before");
  say("    the change with a copy taken after it: git diff --no-index.");
  say();
  say(indent(gitDiff("before", "after", "--stat")));
  say();
  say(indent(gitDiff("before", "after", "-U1")));
  say();
  const changed = FILES.filter((file) => fingerprint(file) !== before[file]);
  for (const file of FILES) say(`    ${before[file]} -> ${fingerprint(file)}  ${fingerprint(file) === before[file] ? "the same " : "CHANGED  "} ${file}`);
  say();
  say(`    Files changed: ${changed.length}: ${changed.join(" and ")}.`);
  say(`    One is the application, where the label was changed on purpose. The other is the model, where it was absorbed.`);
  const testsTouched = changed.filter((file) => TEST_FILES.includes(file));
  say(`    Tests files changed: ${testsTouched.length}.`);
  if (changed.join(",") !== [APP, MODEL].join(",")) problem("the files that changed are not exactly the application and the model.");
  if (testsTouched.length > 0) problem("a tests file changed.");
  const modelLines = gitDiff("broken", "after", "--numstat").split("\t");
  say(`    Lines of the model changed: ${modelLines[0]} added, ${modelLines[1]} removed.`);
  if (modelLines[0] !== "1" || modelLines[1] !== "1") problem("the fix to the model is not one line.");
  say();

  note("5 of 5. Counting what the same change would cost tests written without a model.");
  say("For contrast: tests written without a model");
  const older = "tagged.spec.ts";
  const places = read(older).split("\n").filter((line) => line.includes(`name: "${OLD_LABEL}"`)).length;
  say(`    ${older}, from an earlier quest, finds this button itself. It names the label "${OLD_LABEL}" in ${places} place(s).`);
  say(`    Each of those would need its own edit. It was not changed here, and it runs against the original application.`);
  say();
  finished = true;
} finally {
  if (dry || !finished || problems > 0) putBack();
}

say(problems === 0 ? "RESULT: the label change broke the tests that press the button, one line of the model fixed them, and no tests file changed." : `RESULT: not complete. ${problems} thing(s) above need attention. Both files were put back.`);

const out = lines.join("\n") + "\n";
for (const [what, value] of [["this computer's name", hostname()], ["this computer's name", hostname().split(".")[0]], ["the login name", userInfo().username], ["a home folder", homedir()], ["a scratch folder", tmpdir()]] as const) {
  if (value.length >= 3 && out.toLowerCase().includes(value.toLowerCase())) {
    putBack();
    note(`NOT WRITTEN: this record would hold ${what}. Both files were put back.`);
    process.exit(1);
  }
}
process.stdout.write(out);
if (dry) note("Dry: both files were put back, and nothing was written.");
else if (problems > 0) note("NOT WRITTEN: the record is not complete.");
else {
  mkdirSync(LOGS, { recursive: true });
  writeFileSync(join(LOGS, "change-record.txt"), out);
  note(`Written: ${relative(REPO, join(LOGS, "change-record.txt"))} (${out.split("\n").length - 1} lines)`);
}
process.exit(problems === 0 ? 0 : 1);
