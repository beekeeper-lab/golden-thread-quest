/*
 * Builds the execution report for the playwright-html-report quest: one self-contained file.
 *
 *   node tools/html-report-build.ts --only @fast          run only the tests tagged @fast, and write the report
 *   node tools/html-report-build.ts --except @slow        run everything but the tests tagged @slow
 *   node tools/html-report-build.ts                       run every test
 *   add --dry to any of these                             do everything, print a summary, write no report
 *
 * Run from participant/tests/playwright. Node 22.18 or later.
 *
 * WHAT IT DOES, IN ORDER
 *   1. LISTS every test of reported.spec.ts through report.config.ts, with no selection. Nothing runs.
 *   2. RUNS the tests the selection picks, through the same settings. Playwright starts the made-up customer
 *      directory (demo-app/server.mjs) on 127.0.0.1, on a port that was free, and stops it. Nothing else is contacted.
 *   3. SUBTRACTS. A test in the list with no result in the run is NOT RUN. tools/html-report-logic.ts does this and
 *      makes the page; its checks are tools/html-report-logic-check.ts.
 *   4. Gathers what the page says about the run: the selection as the run's own record states it (report.config.ts
 *      writes it there; Playwright itself keeps no readable record of a tag filter), the environment, the commit
 *      and the files not yet committed, and for each failure its screenshot and the name and fingerprint of its trace.
 *   5. Refuses to write a page that holds this computer's name, the login name or a home folder.
 *   6. Writes participant/evidence/playwright-html-report/attempt-001/report/index.html.
 *
 * WHAT IS LEFT OUT OF THE PAGE ON PURPOSE: the computer's name, the login name, any path outside the repository, and
 * the branch name, which can carry a person's name. The trace is not embedded: it holds every request and answer.
 *
 * WHAT IT WRITES: the one report file, and scratch files under the repository's ignored local-data folder. A failing
 * test is expected in the sample, so this script ends with 0 when the report was written, whatever the tests did.
 */

import { spawn, execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { createServer } from "node:net";
import { homedir, hostname, release, type as systemType, userInfo } from "node:os";
import { basename, dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { LISTED_UNDER, arrangedIds, demonstrationNote, renderReport, selectionInWords, sortTests, topLine, type Evidence, type Listed, type Recorded, type RunFacts, type Status } from "./html-report-logic.ts";

const TESTS = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const PARTICIPANT = resolve(TESTS, "..", "..");
const REPO = resolve(PARTICIPANT, "..");
const CLI = join(PARTICIPANT, "node_modules", "@playwright", "test", "cli.js");
const SCRATCH = join(REPO, "local-data", "playwright-html-report");
const REPORT = join(PARTICIPANT, "evidence", "playwright-html-report", "attempt-001", "report", "index.html");
const SUITE = "reported.spec.ts";
const TAG = /^@[a-z][a-z0-9-]*$/;

const note = (text: string) => process.stderr.write(`${text}\n`);
const stop = (text: string): never => {
  note(`NOT WRITTEN: ${text}`);
  process.exit(1);
};

// ---------------------------------------------------------------- what was asked for

const args = process.argv.slice(2);
const dry = args.includes("--dry");
function tagAfter(flag: string): string | null {
  const at = args.indexOf(flag);
  if (at === -1) return null;
  const value = args[at + 1];
  if (!value || !TAG.test(value)) stop(`${flag} must be followed by one tag such as @fast.`);
  return value;
}
const only = tagAfter("--only");
const except = tagAfter("--except");
for (const one of args) {
  if (one.startsWith("--") && !["--only", "--except", "--dry"].includes(one)) stop(`${one} is not understood. Use --only, --except or --dry.`);
}

// ---------------------------------------------------------------- asking Playwright

function freePort(): Promise<number> {
  return new Promise((done, fail) => {
    const probe = createServer();
    probe.on("error", fail);
    probe.listen(0, "127.0.0.1", () => {
      const address = probe.address();
      probe.close(() => (address && typeof address === "object" ? done(address.port) : fail(new Error("no port"))));
    });
  });
}

function playwright(extra: string[], env: Record<string, string>, jsonFile: string): Promise<number> {
  rmSync(jsonFile, { force: true });
  const clean = { ...process.env };
  // The selection reaches Playwright only through the two settings report.config.ts reads, set here or not at all.
  delete clean.REPORT_ONLY;
  delete clean.REPORT_EXCEPT;
  return new Promise((done) => {
    const child = spawn(process.execPath, [CLI, "test", "-c", "report.config.ts", "--reporter=json", ...extra], {
      cwd: TESTS,
      env: { ...clean, ...env, PLAYWRIGHT_JSON_OUTPUT_FILE: jsonFile, PLAYWRIGHT_JSON_OUTPUT_NAME: jsonFile, FORCE_COLOR: "0" },
      stdio: ["ignore", "ignore", "inherit"],
    });
    child.on("close", (code) => done(code ?? 1));
  });
}

type JsonResult = { status?: string; duration?: number; error?: { message?: string }; errors?: { message?: string }[]; attachments?: { name?: string; contentType?: string; path?: string }[] };
type JsonSpec = { title: string; file: string; line: number; tags?: string[]; tests?: { annotations?: { type?: string; description?: string }[]; results?: JsonResult[] }[] };
type JsonSuite = { specs?: JsonSpec[]; suites?: JsonSuite[] };
type JsonReport = { errors?: { message?: string }[]; config?: { version?: string; projects?: { retries?: number }[]; metadata?: { selection?: { only?: string | null; except?: string | null } } }; suites?: JsonSuite[]; stats?: { startTime?: string; duration?: number } };

function read(file: string, what: string): JsonReport {
  if (!existsSync(file)) stop(`Playwright left no record of ${what}.`);
  return JSON.parse(readFileSync(file, "utf8")) as JsonReport;
}

function specsOf(report: JsonReport): JsonSpec[] {
  const found: JsonSpec[] = [];
  const walk = (suite: JsonSuite) => {
    found.push(...(suite.specs ?? []));
    for (const inner of suite.suites ?? []) walk(inner);
  };
  for (const suite of report.suites ?? []) walk(suite);
  return found;
}

/** One test is known by its file and line, which are the same in the list and in the run. */
const idOf = (spec: JsonSpec) => `${basename(spec.file)}:${spec.line}`;
const fingerprint = (bytes: Buffer) => createHash("sha256").update(bytes).digest("hex").slice(0, 16);

// ---------------------------------------------------------------- the work

mkdirSync(SCRATCH, { recursive: true });
const port = await freePort();
const base = { DEMO_PORT: String(port) };

note("1 of 4. Listing every test, with no selection. Nothing runs.");
const listFile = join(SCRATCH, "list.json");
await playwright(["--list"], base, listFile);
const listed: Listed[] = specsOf(read(listFile, "the list of tests")).map((spec) => ({
  id: idOf(spec),
  title: spec.title,
  tags: (spec.tags ?? []).map((tag) => (tag.startsWith("@") ? tag : `@${tag}`)),
  file: basename(spec.file),
  line: spec.line,
}));
if (listed.length === 0) stop("Playwright listed no tests.");
// A test is arranged when the tests file holds a note saying so inside it.
const noteLines = readFileSync(join(TESTS, SUITE), "utf8").split("\n").flatMap((text, index) => (text.includes("// ARRANGED:") ? [index + 1] : []));
for (const id of arrangedIds(listed, noteLines)) listed.find((one) => one.id === id)!.arranged = true;

const asked = selectionInWords({ grep: only, grepInvert: except }) ?? "every test";
note(`2 of 4. Running: ${asked}. One test is made to fail on purpose, so a failure here is expected.`);
const runFile = join(SCRATCH, "run.json");
const selection = { ...(only ? { REPORT_ONLY: only } : {}), ...(except ? { REPORT_EXCEPT: except } : {}) };
const runCode = await playwright([], { ...base, ...selection }, runFile);
const run = read(runFile, "the run");

// The selection the page shows is the one in the run's own record, put there by report.config.ts.
const told = run.config?.metadata?.selection;
if (!told) stop("the run's record does not say which selection was in force.");
const inForce = { grep: told!.only ?? null, grepInvert: told!.except ?? null };
if (inForce.grep !== only || inForce.grepInvert !== except) {
  stop(`the run's record says the selection was "${selectionInWords(inForce) ?? "every test"}", and "${asked}" was asked for.`);
}

note("3 of 4. Sorting each listed test into passed, failed, skipped or not run.");
const recorded: Recorded[] = [];
const evidence: Record<string, Evidence> = {};
for (const spec of specsOf(run)) {
  const test = spec.tests?.[0];
  const result = test?.results?.at(-1);
  if (!result?.status) continue;
  const id = idOf(spec);
  const skip = (test?.annotations ?? []).find((one) => one.type === "skip");
  recorded.push({
    id,
    status: result.status as Status,
    durationMs: result.duration ?? 0,
    error: result.error?.message ?? result.errors?.[0]?.message,
    skipReason: skip?.description,
  });
  const kept: Evidence = {};
  for (const one of result.attachments ?? []) {
    if (!one.path || !existsSync(one.path)) continue;
    const bytes = readFileSync(one.path);
    if (one.contentType === "image/png" && !kept.screenshot) {
      kept.screenshot = { name: basename(one.path), dataUri: `data:image/png;base64,${bytes.toString("base64")}`, bytes: bytes.length, fingerprint: fingerprint(bytes) };
    }
    if (one.name === "trace" && !kept.trace) kept.trace = { name: basename(one.path), bytes: statSync(one.path).size, fingerprint: fingerprint(bytes) };
  }
  if (kept.screenshot || kept.trace) evidence[id] = kept;
}
const sorted = sortTests(listed, recorded);

note("4 of 4. Gathering what the page says about the run.");
const git = (...command: string[]) => execFileSync("git", command, { cwd: REPO, encoding: "utf8" }).trimEnd();
const everyUncommitted = git("status", "--porcelain", "--untracked-files=all")
  .split("\n")
  .filter((line) => line !== "")
  .map((line) => line.slice(3).replace(/^"|"$/g, ""));
// Only files where the tests and the application are get named. A file's name elsewhere could hold anything.
const uncommitted = everyUncommitted.filter((file) => file.startsWith(LISTED_UNDER));
// What Playwright reported about the run itself, such as the application not starting. Never dropped.
const runErrors = (run.errors ?? []).map((one) => (one.message ?? "An error with no message.").split(`${REPO}/`).join(""));
if (runCode !== 0 && runCode !== 1 && runErrors.length === 0) runErrors.push(`Playwright ended with the code ${runCode} and gave no message.`);
const browsers = JSON.parse(readFileSync(join(PARTICIPANT, "node_modules", "playwright-core", "browsers.json"), "utf8")) as { browsers: { name: string; browserVersion?: string }[] };
const chromium = browsers.browsers.find((one) => one.name === "chromium");
const system = systemType() === "Darwin" ? `macOS (Darwin ${release()})` : `${systemType()} ${release()}`;
const arranged = listed.filter((one) => one.arranged).length;

const facts: RunFacts = {
  startedAt: run.stats?.startTime ?? "not recorded",
  durationMs: run.stats?.duration ?? 0,
  suite: SUITE,
  application: "the made-up customer directory, demo-app/server.mjs, started for this run, or already running, on the computer that ran the tests",
  address: `http://127.0.0.1:${port}`,
  // Read from the run's own record, not assumed from the settings.
  retries: Math.max(0, ...(run.config?.projects ?? []).map((project) => project.retries ?? 0)),
  runErrors,
  environment: { system, node: process.version, playwright: run.config?.version ?? "not recorded", browser: `chromium ${chromium?.browserVersion ?? "version not recorded"}` },
  commit: { short: git("rev-parse", "--short", "HEAD"), uncommitted, others: everyUncommitted.length - uncommitted.length },
  demonstration: demonstrationNote(arranged),
};

// Paths inside the repository are shown from its top. Nothing of this computer or its user may be left after that.
let html = renderReport({ sorted, selection: inForce, facts, evidence }).split(`${REPO}/`).join("");
const forbidden: [string, string][] = [
  ["this computer's name", hostname()],
  ["the login name", userInfo().username],
  ["a home folder", homedir()],
  ["a home folder", "/Users/"],
  ["a home folder", "/home/"],
];
for (const [what, value] of forbidden) {
  if (value.length >= 3 && html.includes(value)) stop(`the page would hold ${what}. Nothing was written.`);
}

process.stdout.write(
  [
    topLine(sorted, inForce, runErrors.length),
    `  listed ${sorted.listed}, ran ${sorted.ran}, passed ${sorted.passed.length}, failed ${sorted.failed.length}, skipped ${sorted.skipped.length}, not run ${sorted.notRun.length}`,
    `  failures with evidence kept: ${sorted.failed.filter((one) => evidence[one.id]).length} of ${sorted.failed.length}`,
    `  the page: ${html.length} characters, fingerprint ${fingerprint(Buffer.from(html))}`,
    "",
  ].join("\n"),
);
if (dry) {
  note("Dry: no report was written.");
} else {
  mkdirSync(dirname(REPORT), { recursive: true });
  writeFileSync(REPORT, html);
  note(`Written: ${relative(REPO, REPORT)}`);
}
