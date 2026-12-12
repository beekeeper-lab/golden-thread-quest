// Checks that nothing generated and nothing secret can reach Git from this project folder.
//
//   node tools/project-setup-check.ts          run every check and write the record
//   node tools/project-setup-check.ts --dry    run every check, write nothing
//
// It starts no application and no browser. It asks Git questions and runs the repository's
// own secret scanner. It changes no file except the record, and one throwaway file in the
// system's temporary folder that it deletes again.
//
// Four parts:
//   1. Leftovers are ignored. For one example of each kind of thing a run leaves behind,
//      Git is asked "would you ignore this?" and must answer yes, naming the rule.
//   2. None slipped in. Every file Git keeps, or would keep at the next hand-in, is listed,
//      and none may be one of those kinds.
//   3. No logins. The repository's secret scanner reads every one of those files.
//   4. The checks can say no. An ordinary file must come back "not ignored", a made-up
//      leftover path must be caught by part 2's rule, and the scanner must find a made-up
//      login planted in a throwaway file. A check that cannot fail proves nothing.
//
// The record is written only when every part passes. The exit code is 0 then, 1 otherwise.

import { execFileSync, spawnSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { homedir, hostname, tmpdir, userInfo } from "node:os";
import { dirname, join, relative, resolve } from "node:path";

const dry = process.argv.includes("--dry");
const unknown = process.argv.slice(2).filter((one) => one !== "--dry");
if (unknown.length) {
  console.error(`project-setup-check: unknown argument ${JSON.stringify(unknown[0])}. Use --dry or nothing.`);
  process.exit(2);
}

const project = resolve(import.meta.dirname, "..");
const repoRoot = execFileSync("git", ["rev-parse", "--show-toplevel"], { cwd: project, encoding: "utf8" }).trim();
const projectInRepo = relative(repoRoot, project).split("\\").join("/");
const record = join(repoRoot, "participant/evidence/playwright-project-setup/attempt-001/logs/ignore-check.txt");

const lines: string[] = [];
let failures = 0;
const say = (text = "") => lines.push(text);
const pass = (text: string) => say(`  ok    ${text}`);
const fail = (text: string) => {
  failures += 1;
  say(`  FAIL  ${text}`);
};

function git(args: string[]) {
  return spawnSync("git", ["-c", "core.quotepath=off", ...args], { cwd: project, encoding: "utf8" });
}

// One example path for each kind of thing a run, an install or a person leaves behind.
const LEFTOVERS: [kind: string, path: string][] = [
  ["HTML report", "playwright-report/index.html"],
  ["report data", "playwright-report/data/abc123.zip"],
  ["blob report", "blob-report/report-1.zip"],
  ["trace", "test-results/smoke-chromium/trace.zip"],
  ["failure screenshot", "test-results/smoke-chromium/test-failed-1.png"],
  ["failure video", "test-results/smoke-chromium/video.webm"],
  ["last-run record", "test-results/.last-run.json"],
  ["installed packages", "node_modules/@playwright/test/index.js"],
  ["browser download kept in the project", "node_modules/playwright-core/.local-browsers/chromium-1/chrome"],
  ["browser download in a folder of its own", "ms-playwright/chromium-1/chrome"],
  ["saved sign-in state", "playwright/.auth/user.json"],
  ["trace saved by hand", "trace.zip"],
  ["trace saved by hand, named", "checkout-trace.zip"],
  ["saved sign-in state, usual name", "auth.json"],
  ["saved sign-in state, Playwright's own word", "storageState.json"],
  ["saved sign-in state, dashed", "storage-state.json"],
  ["saved sign-in state, one per user", "admin.auth.json"],
  ["files a test downloaded", "downloads/invoice.pdf"],
  ["videos kept in a folder of their own", "videos/run-1.webm"],
  ["JUnit results", "junit.xml"],
  ["results from another reporter", "results.xml"],
  ["environment file", ".env"],
  ["environment file for one machine", ".env.local"],
];

// The same kinds, as a rule over a path Git already keeps. `.env.example` is the one
// environment-named file that is meant to be kept.
const LEFTOVER_IN_PATH = new RegExp(
  [
    "(^|/)playwright-report/",
    "(^|/)blob-report/",
    "(^|/)test-results/",
    "(^|/)node_modules/",
    "(^|/)ms-playwright/",
    "(^|/)\\.local-browsers/",
    "(^|/)playwright/\\.auth/",
    "(^|/)\\.env$",
    "(^|/)\\.env\\.(?!example$)[^/]+$",
    "(^|/)([^/]*-)?trace\\.zip$",
    "(^|/)(auth|storageState|storage-state)\\.json$",
    "(^|/)[^/]+\\.auth\\.json$",
    "(^|/)downloads/",
    "(^|/)videos/",
    "(^|/)(junit|results)\\.xml$",
  ].join("|"),
);

// Ordinary files that must NOT be ignored, or the project would not reach a newcomer.
const MUST_BE_KEPT = ["README.md", "package.json", "package-lock.json", "playwright.config.ts", "smoke.spec.ts", ".env.example", ".gitignore"];

say("Project setup check: generated files and secrets stay out of Git");
say(`Project folder: ${projectInRepo}`);
say();

// ---- Part 1 ------------------------------------------------------------------------------
say("1. Leftovers are ignored by Git");
say("   Question put to Git for each: git check-ignore -v --no-index <path>");
for (const [kind, path] of LEFTOVERS) {
  const asked = git(["check-ignore", "-v", "--no-index", "--", path]);
  if (asked.status === 0) {
    const [source, rest] = asked.stdout.trim().split("\t")[0].split(/:(?=\d+:)/);
    const rule = rest.replace(/^\d+:/, "");
    const lineNumber = rest.match(/^\d+/)?.[0];
    // Git names the ignore file from the top of the repository.
    const where = source;
    if (rule.startsWith("!")) fail(`${kind}: ${path} is kept on purpose by rule ${rule} (${where} line ${lineNumber})`);
    else pass(`${kind}: ${path}  <- rule "${rule}" (${where} line ${lineNumber})`);
  } else {
    fail(`${kind}: ${path} is NOT ignored. Git would keep it.`);
  }
}
say();

// ---- Part 2 ------------------------------------------------------------------------------
const tracked = git(["ls-files", "--", "."]).stdout.split("\n").filter(Boolean);
const waiting = git(["ls-files", "--others", "--exclude-standard", "--", "."]).stdout.split("\n").filter(Boolean);
const kept = [...tracked, ...waiting].sort();
say("2. No leftover is among the files Git keeps");
say(`   Files Git already keeps in the project folder: ${tracked.length}`);
say(`   Files not yet kept that the next hand-in would add: ${waiting.length}`);
const slipped = kept.filter((path) => LEFTOVER_IN_PATH.test(path));
if (slipped.length) for (const path of slipped) fail(`a leftover is kept: ${path}`);
else pass(`${kept.length} files looked at, 0 are leftovers`);
say();

// ---- Part 3 ------------------------------------------------------------------------------
say("3. No logins in the project's files");
say("   Scanner: the repository's own tools/secret_scan.py, over every file counted in part 2");
const python = join(repoRoot, ".venv/bin/python");
const scanner = join(repoRoot, "tools/secret_scan.py");
function scan(paths: string[]) {
  return spawnSync(python, ["-B", scanner, "--json", "--", ...paths], { cwd: repoRoot, encoding: "utf8" });
}
if (!existsSync(python) || !existsSync(scanner)) {
  fail("the repository's secret scanner or its Python was not found, so nothing was scanned");
} else {
  const scanned = scan(kept.map((path) => join(project, path)));
  let report: { scanned: number; findings: { path: string; line: number; pattern: string }[] } | undefined;
  try {
    report = JSON.parse(scanned.stdout);
  } catch {
    fail(`the scanner did not answer in the expected form (exit code ${scanned.status})`);
  }
  if (report) {
    say(`   Files handed to the scanner: ${kept.length}. Files it read as text: ${report.scanned}.`);
    // The scanner passes over very large files and a few file types without saying which.
    // A file it did not read is a file nobody checked, so that is a failure here.
    if (report.scanned !== kept.length) fail(`${kept.length - report.scanned} file(s) were handed over but not read, so they are unchecked`);
    if (report.findings.length === 0 && scanned.status === 0) pass(`0 findings in ${report.scanned} files`);
    else for (const one of report.findings) fail(`${one.path} line ${one.line}: looks like ${one.pattern}`);
  }
}
say();

// ---- Part 4 ------------------------------------------------------------------------------
say("4. The checks can say no");
for (const path of MUST_BE_KEPT) {
  const asked = git(["check-ignore", "-q", "--no-index", "--", path]);
  if (asked.status === 1) pass(`not ignored, as it must not be: ${path}`);
  else fail(`an ordinary file is ignored and would never reach a newcomer: ${path}`);
}
const madeUp = ["playwright-report/index.html", "deep/inside/test-results/a/trace.zip", ".env", ".env.staging", "auth.json", "a/admin.auth.json", "login-trace.zip", "downloads/a.pdf", "junit.xml"];
const missed = madeUp.filter((path) => !LEFTOVER_IN_PATH.test(path));
if (missed.length) fail(`part 2's rule would miss a made-up leftover: ${missed.join(", ")}`);
else pass(`part 2's rule catches all ${madeUp.length} made-up leftover paths`);
const ordinary = [".env.example", "smoke.spec.ts", "package.json", "package-lock.json", "support/directory.ts"];
const wronged = ordinary.filter((path) => LEFTOVER_IN_PATH.test(path));
if (wronged.length) fail(`part 2's rule wrongly calls an ordinary file a leftover: ${wronged.join(", ")}`);
else pass(`part 2's rule lets all ${ordinary.length} ordinary files through`);

if (existsSync(python) && existsSync(scanner)) {
  // A made-up login, put together here from pieces so that this file holds none itself.
  const throwaway = mkdtempSync(join(tmpdir(), "setup-check-"));
  const planted = join(throwaway, "planted.env");
  const name = ["DB", "PASS", "WORD"].join("").replace("DBPASS", "DB_PASS");
  writeFileSync(planted, `${name}=${randomBytes(12).toString("hex")}\n`);
  const result = scan([planted]);
  rmSync(throwaway, { recursive: true, force: true });
  let found = 0;
  try {
    found = JSON.parse(result.stdout).findings.length;
  } catch {
    found = 0;
  }
  if (found > 0 && result.status === 1) pass("the scanner finds a made-up login planted in a throwaway file (then deleted)");
  else fail("the scanner did NOT find a made-up login planted in a throwaway file");
} else {
  fail("the scanner could not be tried against a planted login");
}
say();

say(failures === 0 ? "RESULT: every check passed." : `RESULT: not complete. ${failures} check(s) failed.`);

// ---- Output ------------------------------------------------------------------------------
const text = lines.join("\n") + "\n";
process.stdout.write(text);

const private_ = [hostname(), userInfo().username, homedir(), tmpdir()].filter((one) => one && one.length > 2);
const leaked = private_.filter((one) => text.includes(one));
if (leaked.length) {
  console.error("project-setup-check: the output names this computer or its user, so nothing was written.");
  process.exit(1);
}
if (failures > 0) {
  console.error("Nothing was written: the record is kept only for a complete pass.");
  process.exit(1);
}
if (dry) {
  console.error("Dry: nothing was written.");
} else {
  mkdirSync(dirname(record), { recursive: true });
  writeFileSync(record, text);
  console.error(`Written: ${relative(repoRoot, record)} (${lines.length} lines)`);
}
