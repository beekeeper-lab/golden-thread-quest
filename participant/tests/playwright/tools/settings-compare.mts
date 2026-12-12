// Shows that playwright.config.ts, changed for the playwright-project-setup quest, still does
// what it did before when nothing is set in the environment.
//
//   node tools/settings-compare.mts          compare and write the record
//   node tools/settings-compare.mts --dry    compare, write nothing
//
// It takes the file as it was in the last commit before this quest, puts it beside the
// current one under a throwaway name, and asks Playwright to LIST the tests under each. Nothing
// is run: no application and no browser is started. The throwaway copy is deleted afterwards.

import { execFileSync, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir, hostname, tmpdir, userInfo } from "node:os";
import { dirname, join, relative, resolve } from "node:path";

const dry = process.argv.includes("--dry");
const project = resolve(import.meta.dirname, "..");
const repoRoot = execFileSync("git", ["rev-parse", "--show-toplevel"], { cwd: project, encoding: "utf8" }).trim();
const record = join(repoRoot, "participant/evidence/playwright-project-setup/attempt-001/logs/settings-compare.txt");

// The commit that last changed the file before this quest.
const BEFORE_COMMIT = "ee35933";
const ADDED_BY_THIS_QUEST = "smoke.spec.ts";
const beforeText = execFileSync("git", ["show", `${BEFORE_COMMIT}:participant/tests/playwright/playwright.config.ts`], { cwd: repoRoot, encoding: "utf8" });
const afterText = readFileSync(join(project, "playwright.config.ts"), "utf8");
const print = (text: string) => createHash("sha256").update(text).digest("hex").slice(0, 16);

const env = { ...process.env };
for (const name of ["BASE_URL", "APP_START", "PLAYWRIGHT_OUTPUT_DIR", "PORT", "DEMO_PORT"]) delete env[name];

const scratch = mkdtempSync(join(tmpdir(), "settings-compare-"));
const beforeFile = join(project, "playwright.before-this-quest.tmp.config.ts");

type Listed = { tests: string[]; retries: number; outputDir: string; webServer: unknown; errors: number };
function list(configFile: string, name: string): Listed {
  const out = join(scratch, `${name}.json`);
  spawnSync("node", [join(repoRoot, "participant/node_modules/@playwright/test/cli.js"), "test", "--list", "--reporter=json", "--config", configFile], {
    cwd: project,
    env: { ...env, PLAYWRIGHT_JSON_OUTPUT_FILE: out },
    encoding: "utf8",
  });
  const report = JSON.parse(readFileSync(out, "utf8"));
  const tests: string[] = [];
  const walk = (suite: any) => {
    for (const spec of suite.specs ?? []) tests.push(`${spec.file}:${spec.line} ${spec.title} [${(spec.tags ?? []).join(" ")}]`);
    for (const child of suite.suites ?? []) walk(child);
  };
  for (const suite of report.suites) walk(suite);
  const one = report.config.projects[0];
  return { tests: tests.sort(), retries: one.retries, outputDir: relative(repoRoot, one.outputDir), webServer: report.config.webServer, errors: (report.errors ?? []).length };
}

let before: Listed;
let after: Listed;
try {
  writeFileSync(beforeFile, beforeText);
  before = list(beforeFile, "before");
  after = list(join(project, "playwright.config.ts"), "after");
} finally {
  rmSync(beforeFile, { force: true });
  rmSync(scratch, { recursive: true, force: true });
}

const beforeTests = before.tests.filter((line) => !line.startsWith(`${ADDED_BY_THIS_QUEST}:`));
const afterTests = after.tests.filter((line) => !line.startsWith(`${ADDED_BY_THIS_QUEST}:`));
const added = after.tests.length - afterTests.length;
const same = {
  tests: JSON.stringify(beforeTests) === JSON.stringify(afterTests),
  retries: before.retries === after.retries,
  outputDir: before.outputDir === after.outputDir,
  webServer: JSON.stringify(before.webServer) === JSON.stringify(after.webServer),
};
const yes = (value: boolean) => (value ? "same" : "DIFFERENT");

const lines = [
  "Settings compare: playwright.config.ts before and after the playwright-project-setup quest",
  "With BASE_URL, APP_START, PLAYWRIGHT_OUTPUT_DIR, PORT and DEMO_PORT all unset. Tests are listed, not run.",
  "",
  `Before: the file at commit ${BEFORE_COMMIT}, fingerprint ${print(beforeText)} (sha256, first 16)`,
  `After:  the file now,             fingerprint ${print(afterText)}`,
  "",
  `Tests listed before: ${before.tests.length}   (errors while listing: ${before.errors})`,
  `Tests listed after:  ${after.tests.length}   (errors while listing: ${after.errors})`,
  `Of those after, in ${ADDED_BY_THIS_QUEST}, the file this quest added: ${added}`,
  `The other ${afterTests.length}, compared line by line (file, line, name, tags): ${yes(same.tests)}`,
  "",
  `Retries:       before ${before.retries}, after ${after.retries}: ${yes(same.retries)}`,
  `Output folder: before ${before.outputDir}, after ${after.outputDir}: ${yes(same.outputDir)}`,
  `Application started: ${yes(same.webServer)}`,
  `  before: ${JSON.stringify(before.webServer)}`,
  `  after:  ${JSON.stringify(after.webServer)}`,
  "",
  Object.values(same).every(Boolean) && before.errors === 0 && after.errors === 0
    ? "RESULT: with nothing set, the changed file behaves as the old one did."
    : "RESULT: not the same.",
];
const text = lines.join("\n") + "\n";
process.stdout.write(text);

const complete = text.includes("RESULT: with nothing set");
if ([hostname(), userInfo().username, homedir(), tmpdir()].some((one) => one.length > 2 && text.includes(one))) {
  console.error("settings-compare: the output names this computer or its user, so nothing was written.");
  process.exit(1);
}
if (!complete) process.exit(1);
if (dry) console.error("Dry: nothing was written.");
else {
  mkdirSync(dirname(record), { recursive: true });
  writeFileSync(record, text);
  console.error(`Written: ${relative(repoRoot, record)} (${lines.length} lines)`);
}
