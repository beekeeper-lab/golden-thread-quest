// Plays the newcomer: follows README.md's quick start in a brand-new folder and records what
// happens, then breaks the setup on purpose to record the real failure messages.
//
//   node tools/clean-run.mts --plan    show the files it would copy and the commands it read
//                                      from README.md. Runs nothing, downloads nothing.
//
// A real run downloads the packages and the browser afresh every time, a few hundred
// megabytes, into the throwaway folder, and deletes them at the end.
//   node tools/clean-run.mts --dry     do everything, write no record
//   node tools/clean-run.mts           do everything and write the record
//   add --keep to leave the fresh folder in place afterwards
//
// It has no list of setup steps of its own. The commands come out of README.md, from the
// fenced blocks marked bash under the heading "Quick start", in the order they appear. If
// the document is wrong, this run fails.
//
// The fresh folder is made in the system's temporary folder, outside the repository. Step 0
// of the document is a real `git clone`. The document leaves two blanks in it, the
// repository's address and the folder the clone makes; this tool fills them with this
// repository on this computer. A clone holds only what is committed, so any file of this
// project that has changed since the last commit is then copied over the clone, and the
// record lists each one. Nothing else is carried across: no installed packages, no reports,
// no .env. Two of the later commands download: the install from the public npm registry, and
// Playwright's browser.
//
// The record is written only when the quick start ends in a passing smoke test and the text
// names neither this computer nor its user.

import { execFileSync, spawn, spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { arch, homedir, hostname, platform, release, tmpdir, userInfo } from "node:os";
import { dirname, join, relative, resolve } from "node:path";

const FLAGS = ["--plan", "--dry", "--keep"];
const unknown = process.argv.slice(2).filter((one) => !FLAGS.includes(one));
if (unknown.length) {
  console.error(`clean-run: unknown argument ${JSON.stringify(unknown[0])}. Use ${FLAGS.join(", ")} or nothing.`);
  process.exit(2);
}
const plan = process.argv.includes("--plan");
const dry = process.argv.includes("--dry");
const keep = process.argv.includes("--keep");

const project = resolve(import.meta.dirname, "..");
const repoRoot = execFileSync("git", ["rev-parse", "--show-toplevel"], { cwd: project, encoding: "utf8" }).trim();
const record = join(repoRoot, "participant/evidence/playwright-project-setup/attempt-001/logs/clean-run.txt");

const lines: string[] = [];
const say = (text = "") => lines.push(text);
const progress = (text: string) => console.error(`[clean-run] ${text}`);

// ---- What has changed here since the last commit ------------------------------------------
// A clone cannot contain these, so they are copied over it and named in the record.
const projectInRepo = relative(repoRoot, project).split("\\").join("/");
const commit = execFileSync("git", ["rev-parse", "--short", "HEAD"], { cwd: repoRoot, encoding: "utf8" }).trim();
const branch = execFileSync("git", ["rev-parse", "--abbrev-ref", "HEAD"], { cwd: repoRoot, encoding: "utf8" }).trim();
const changed = execFileSync("git", ["-c", "core.quotepath=off", "status", "--porcelain", "--untracked-files=all", "--", "."], { cwd: project, encoding: "utf8" })
  .split("\n")
  .filter(Boolean)
  .map((line) => ({ mark: line.slice(0, 2), path: line.slice(3).replace(/^.* -> /, "").slice(projectInRepo.length + 1) }))
  .sort((a, b) => a.path.localeCompare(b.path));

// ---- The commands, read from the document ------------------------------------------------
const readme = readFileSync(join(project, "README.md"), "utf8");
const section = readme.split(/^## /m).find((part) => part.startsWith("Quick start"));
if (!section) {
  console.error('clean-run: README.md has no section headed "Quick start".');
  process.exit(1);
}
const commands = [...section.matchAll(/^```bash\n([\s\S]*?)\n```$/gm)].map((found) => found[1].trim());
if (commands.length === 0) {
  console.error("clean-run: the Quick start section has no fenced bash commands.");
  process.exit(1);
}
// Step 0 cannot be run as written: it has two blanks only the reader can fill.
const ADDRESS_BLANK = "<the repository's address>";
const FOLDER_BLANK = "<the folder it made>";
const stepZero = [...section.matchAll(/^```text\n([\s\S]*?)\n```$/gm)].map((found) => found[1].trim().split("\n")).find((block) => block[0].startsWith("git clone "));
if (!stepZero || stepZero.length !== 2 || stepZero[0] !== `git clone ${ADDRESS_BLANK}` || !stepZero[1].startsWith(`cd ${FOLDER_BLANK}/`)) {
  console.error(`clean-run: the Quick start section has no step 0 of the form "git clone ${ADDRESS_BLANK}" then "cd ${FOLDER_BLANK}/...".`);
  process.exit(1);
}

if (plan) {
  console.log(`Step 0, read from README.md with its two blanks:`);
  stepZero.forEach((line) => console.log(`  0. ${line}`));
  console.log(`Files changed here since the last commit, which would be copied over the clone: ${changed.length}`);
  changed.forEach((one) => console.log(`     ${one.mark} ${one.path}`));
  console.log(`Commands read from README.md, section "Quick start": ${commands.length}`);
  commands.forEach((command, index) => console.log(`  ${index + 1}. ${command}`));
  console.log("Plan only: nothing was run.");
  process.exit(0);
}

// ---- The fresh folder --------------------------------------------------------------------
const root = realpathSync(mkdtempSync(join(tmpdir(), "clean-checkout-")));
const work = join(root, "work");
mkdirSync(work);
const cloneName = repoRoot.split(/[\\/]/).pop()!;
const fresh = join(work, stepZero[1].slice(3).replace(FOLDER_BLANK, cloneName));

// Nothing from this session may steer the run: the newcomer has none of these set.
const env: NodeJS.ProcessEnv = { ...process.env, NO_UPDATE_NOTIFIER: "1", npm_config_update_notifier: "false" };
for (const name of ["NO_COLOR", "FORCE_COLOR", "BASE_URL", "APP_START", "PLAYWRIGHT_OUTPUT_DIR", "PORT", "DEMO_PORT", "CI", "PLAYWRIGHT_BROWSERS_PATH", "INIT_CWD"]) delete env[name];
for (const name of Object.keys(env)) if (/^npm_(package|lifecycle|config_local_prefix|command|execpath|node_execpath)/.test(name)) delete env[name];

// A computer that has never done this before: its saved npm packages and its downloaded
// browsers are set aside, by pointing both at empty folders inside the throwaway folder. So
// step 2 really downloads the packages and step 3 really downloads the browser.
const coldNpm = join(root, "never-used", "npm-cache");
const coldBrowsers = join(root, "never-used", "browsers");
mkdirSync(coldNpm, { recursive: true });
mkdirSync(coldBrowsers, { recursive: true });
env.npm_config_cache = coldNpm;
env.PLAYWRIGHT_BROWSERS_PATH = coldBrowsers;

const PRIVATE: [string, string][] = [
  [root, "<fresh>"],
  [repoRoot, "<this repository, on this computer>"],
  [realpathSync(tmpdir()), "<tmp>"],
  [tmpdir(), "<tmp>"],
  [homedir(), "~"],
];
function tidy(text: string) {
  let out = text.replace(/\x1b\[[0-9;?]*[A-Za-z]/g, "");
  // A progress bar redraws one line many times; keep only its last state.
  out = out
    .split("\n")
    .map((line) => line.split("\r").filter(Boolean).pop() ?? "")
    .join("\n");
  // A download draws its progress bar as a dozen lines; keep the finished one.
  out = out
    .split("\n")
    .filter((line) => !/^\|[^|]*\|\s+\d+% of /.test(line) || /\|\s+100% of /.test(line))
    .join("\n");
  for (const [secret, shown] of PRIVATE) out = out.split(secret).join(shown);
  return out.replace(/[ \t]+$/gm, "").replace(/\n{3,}/g, "\n\n").trim();
}

type Result = { code: number | null; output: string; seconds: number; timedOut: boolean };
function run(command: string, extraEnv: NodeJS.ProcessEnv = {}, cwd = fresh, timeoutSeconds = 300): Result {
  const started = Date.now();
  const done = spawnSync(command, { cwd, env: { ...env, ...extraEnv }, shell: true, encoding: "utf8", timeout: timeoutSeconds * 1000, maxBuffer: 64 * 1024 * 1024 });
  const timedOut = (done.error as NodeJS.ErrnoException | undefined)?.code === "ETIMEDOUT";
  return { code: done.status, output: tidy(`${done.stdout ?? ""}\n${done.stderr ?? ""}`), seconds: Math.round((Date.now() - started) / 100) / 10, timedOut };
}
function show(result: Result, limit = 40) {
  const all = result.output ? result.output.split("\n") : [];
  if (all.length === 0) say("    (printed nothing)");
  const shown = all.length > limit ? [...all.slice(0, 12), `... (${all.length - limit} lines left out here) ...`, ...all.slice(all.length - (limit - 12))] : all;
  for (const line of shown) say(`    ${line}`);
  say(`  exit code: ${result.timedOut ? "none, stopped after the time limit" : result.code}   (${result.seconds} s)`);
}

let complete = false;
let serverToStop: ReturnType<typeof spawn> | undefined;
try {
  say("Clean run: README.md followed in a brand-new folder");
  say();
  say(`Computer: ${platform()} ${release()} ${arch()}`);
  say(`Node: ${process.version}   npm: ${run("npm --version", {}, root).output.split("\n").pop()}`);
  say(`Git: ${run("git --version", {}, root).output}`);
  say("Fresh folder: <fresh>/work, an empty folder in the system's temporary folder, outside the repository");
  say(`Commands read from README.md, section "Quick start": step 0, then ${commands.length} more`);
  say("Set aside for the whole run, to stand in for a computer that has never done this:");
  say("  npm's saved packages  -> an empty folder, <fresh>/never-used/npm-cache");
  say("  downloaded browsers   -> an empty folder, <fresh>/never-used/browsers");
  say(`  Both empty before the first command: ${readdirSync(coldNpm).length === 0 && readdirSync(coldBrowsers).length === 0 ? "yes" : "NO"}`);
  say();

  // ---- Step 0: a real clone ------------------------------------------------------------
  say("STEP 0. Get the project");
  say(`  As written:  ${stepZero[0]}`);
  say(`               ${stepZero[1]}`);
  say(`  The two blanks, filled in for this run: the address is this repository on this computer,`);
  say(`  and the folder the clone made is ${cloneName}.`);
  say();
  progress("step 0: git clone");
  const cloneCommand = stepZero[0].replace(ADDRESS_BLANK, JSON.stringify(repoRoot));
  say(`  $ ${tidy(cloneCommand)}`);
  const cloned = run(cloneCommand, {}, work);
  show(cloned);
  say(`  $ ${stepZero[1].replace(FOLDER_BLANK, cloneName)}`);
  const arrived = cloned.code === 0 && existsSync(join(fresh, "package.json"));
  say(`    ${arrived ? "(now in the project folder: it holds package.json)" : "FAILED: that folder is not there, or has no package.json"}`);
  if (!arrived) throw new Error("step 0 did not produce the project folder");
  const clonedAt = run("git rev-parse --short HEAD", {}, fresh).output;
  say();
  say(`  The clone is at commit ${clonedAt}, the last commit here (${commit === clonedAt ? "same" : "DIFFERENT"}).`);
  say(`  A clone holds only what is committed. Files of this project changed since that commit,`);
  say(`  copied over the clone so that the run tests the document as it now is: ${changed.length}`);
  for (const one of changed) {
    const from = join(project, one.path);
    if (existsSync(from)) {
      mkdirSync(dirname(join(fresh, one.path)), { recursive: true });
      cpSync(from, join(fresh, one.path));
    } else {
      rmSync(join(fresh, one.path), { force: true });
    }
    say(`    ${one.mark.trim() === "??" ? "new    " : existsSync(from) ? "changed" : "removed"}  ${one.path}`);
  }
  const before = readdirSync(fresh);
  say(`  Before step 1 the project folder has: node_modules ${before.includes("node_modules") ? "YES" : "no"}, .env ${before.includes(".env") ? "YES" : "no"}, test-results ${before.includes("test-results") ? "YES" : "no"}`);
  say();

  // ---- Part A: the quick start, exactly as written ---------------------------------------
  say("PART A. Steps 1 to 6, as written");
  let reached = 0;
  let last: Result | undefined;
  for (const [index, command] of commands.entries()) {
    progress(`quick start ${index + 1} of ${commands.length}: ${command}`);
    say();
    say(`  Step ${index + 1}: $ ${command}`);
    last = run(command);
    show(last);
    if (last.code !== 0) {
      say();
      say(`  STOPPED at step ${index + 1}: the command did not end with exit code 0.`);
      break;
    }
    reached += 1;
  }
  const passed = reached === commands.length && /\b1 passed\b/.test(last?.output ?? "");
  say();
  say(`  Steps 1 to ${commands.length} that ended with exit code 0: ${reached} of ${commands.length}.`);
  say(`  Browser folders downloaded during the run: ${readdirSync(coldBrowsers).filter((name) => !name.startsWith(".")).sort().join(", ") || "(none)"}`);
  say(`  Smoke test: ${passed ? "PASSED (the last step printed \"1 passed\")" : "did NOT pass"}.`);

  if (passed) {
    // ---- Part B: what a run left behind, and what Git makes of it ------------------------
    say();
    say("PART B. What the run left behind, as Git sees it in the fresh folder");
    progress("asking Git about what the run left behind");
    // The fresh folder is a real clone, so Git is asked there. The files copied over the
    // clone show up as changed or new, as they do here; anything else is something a run made.
    const copied = new Set(changed.map((one) => one.path));
    // Read raw, not through the tidying that the other commands get: the first two characters
    // of each line are Git's marks, and the first may be a space.
    const status = spawnSync("git", ["-c", "core.quotepath=off", "status", "--porcelain", "--ignored", "--untracked-files=all", "--", "."], { cwd: fresh, env, encoding: "utf8" })
      .stdout.split("\n")
      .filter(Boolean);
    const inProject = (line: string) => line.slice(3).slice(projectInRepo.length + 1);
    const ignored = [...new Set(status.filter((line) => line.startsWith("!! ")).map((line) => inProject(line).split("/")[0] + (inProject(line).includes("/") ? "/" : "")))].sort();
    const notIgnored = status.filter((line) => !line.startsWith("!! ")).map(inProject);
    const extra = notIgnored.filter((path) => !copied.has(path));
    say(`  Ignored by Git: ${ignored.length ? ignored.join(", ") : "(nothing)"}`);
    say(`  Changed or new files Git sees there: ${notIgnored.length}. Files copied over the clone: ${changed.length}.`);
    say(`  Of those Git sees, not among the copied ones (things the run created that Git would keep): ${extra.length}${extra.length ? ` -> ${extra.join(", ")}` : ""}`);

    // ---- Part C: broken on purpose -------------------------------------------------------
    say();
    say("PART C. Broken on purpose, to record the real messages");
    say("  Each trial changes one thing, runs the check and the smoke test, then puts it back.");
    const envPath = join(fresh, ".env");
    const goodEnv = readFileSync(envPath, "utf8");
    const address = new URL(goodEnv.match(/^BASE_URL=(.+)$/m)![1].trim());
    const withEnv = (change: (text: string) => string) => writeFileSync(envPath, change(goodEnv));
    const trial = (title: string, command: string, extraEnv: NodeJS.ProcessEnv = {}, cwd = fresh) => {
      progress(`broken on purpose: ${title} -> ${command}`);
      say();
      say(`  [${title}]  $ ${command}`);
      const result = run(command, extraEnv, cwd, 150);
      show(result, 24);
      return result;
    };

    rmSync(envPath);
    trial("no .env file", "npm run check");
    trial("no .env file", "npm run test:smoke");
    withEnv((text) => text);

    withEnv((text) => text.replace(/^BASE_URL=.*$/m, "BASE_URL=banana"));
    trial("BASE_URL is not an address", "npm run check");
    trial("BASE_URL is not an address", "npm run test:smoke");
    withEnv((text) => text);

    withEnv((text) => text.replace(/^APP_START=.*$/m, "APP_START="));
    trial("APP_START empty, nothing running", "npm run check");
    trial("APP_START empty, nothing running", "npm run test:smoke");
    withEnv((text) => text);

    withEnv((text) => text.replace(/^APP_START=.*$/m, "APP_START=node demo-app/no-such-file.mjs"));
    trial("APP_START names a file that is not there", "npm run test:smoke");
    withEnv((text) => text);

    serverToStop = spawn("node", ["demo-app/server.mjs"], { cwd: fresh, env: { ...env, DEMO_PORT: address.port }, stdio: "ignore" });
    let up = false;
    for (let tries = 0; tries < 40 && !up; tries += 1) {
      up = await fetch(`${address.origin}/healthz`).then((answer) => answer.ok, () => false);
      if (!up) await new Promise((wait) => setTimeout(wait, 250));
    }
    if (up) {
      trial("the application is already running on the port", "npm run check");
      trial("the application is already running on the port", "npm run test:smoke");
    } else {
      say();
      say("  [the application is already running on the port]  could not be set up: the application did not start.");
    }
    serverToStop.kill();
    serverToStop = undefined;
    await new Promise((wait) => setTimeout(wait, 500));

    const noBrowsers = join(root, "no-browsers-here");
    mkdirSync(noBrowsers);
    trial("the browser is not downloaded", "npm run check", { PLAYWRIGHT_BROWSERS_PATH: noBrowsers });
    trial("the browser is not downloaded", "npm run test:smoke", { PLAYWRIGHT_BROWSERS_PATH: noBrowsers });

    const elsewhere = join(root, "some-other-folder");
    mkdirSync(elsewhere);
    trial("npm ci run in the wrong folder", "npm ci", {}, elsewhere);

    // ---- Part D: everything put back -----------------------------------------------------
    say();
    say("PART D. Everything put back, and the smoke test once more");
    progress("everything put back: the smoke test once more");
    say(`  .env is the same as after step 4: ${readFileSync(envPath, "utf8") === goodEnv ? "yes" : "NO"}`);
    say("  $ npm run test:smoke");
    const again = run("npm run test:smoke");
    show(again, 16);
    complete = again.code === 0 && /\b1 passed\b/.test(again.output) && readFileSync(envPath, "utf8") === goodEnv;
  }
  say();
  say(complete ? "RESULT: from a real clone, the quick start reached a passing smoke test, and it passes again after the trials." : "RESULT: not complete.");
} finally {
  serverToStop?.kill();
  if (keep) progress(`kept: ${root}`);
  else rmSync(root, { recursive: true, force: true });
}

// ---- Output --------------------------------------------------------------------------------
const text = lines.join("\n") + "\n";
process.stdout.write(text);

const names = [hostname(), hostname().split(".")[0], userInfo().username, homedir(), tmpdir(), branch].filter((one) => one && one.length > 2);
if (names.some((one) => text.includes(one))) {
  console.error("clean-run: the output names this computer or its user, so nothing was written.");
  process.exit(1);
}
if (!complete) {
  console.error("Nothing was written: the record is kept only for a complete run.");
  process.exit(1);
}
if (dry) {
  console.error("Dry: nothing was written.");
} else {
  mkdirSync(dirname(record), { recursive: true });
  writeFileSync(record, text);
  console.error(`Written: ${relative(repoRoot, record)} (${lines.length} lines)`);
}
