// Two small records for the evidence folder, both answers to review findings.
//
//   node tools/evidence-copy-check.mts          write both
//   node tools/evidence-copy-check.mts --dry    print, write nothing
//
// 1. Puts a copy of package-lock.json into the evidence folder, as logs/package-lock.json.txt,
//    so the pinned versions and their fingerprints can be read there, and records that the
//    copy is the same as the real file, byte for byte.
// 2. Compares the evidence folder attempt-001 with the application's numbered attempt folder
//    beside it, file by file, and records a fingerprint of each. The application's own files
//    in the numbered folder (its manifest, submission, review and validation) are listed but
//    not expected in attempt-001.
//
// It starts nothing. It writes only inside attempt-001/logs.

import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { homedir, hostname, userInfo } from "node:os";
import { join, relative, resolve } from "node:path";

const dry = process.argv.includes("--dry");
const project = resolve(import.meta.dirname, "..");
const repoRoot = execFileSync("git", ["rev-parse", "--show-toplevel"], { cwd: project, encoding: "utf8" }).trim();
const quest = join(repoRoot, "participant/evidence/playwright-project-setup");
const home = join(quest, "attempt-001");
const SELF = "logs/copy-check.txt";
const LOCK_COPY = "logs/package-lock.json.txt";
const print = (path: string) => createHash("sha256").update(readFileSync(path)).digest("hex").slice(0, 16);

function walk(folder: string, under = ""): string[] {
  return readdirSync(join(folder, under))
    .filter((name) => !name.startsWith("."))
    .flatMap((name) => {
      const path = under ? `${under}/${name}` : name;
      return statSync(join(folder, path)).isDirectory() ? walk(folder, path) : [path];
    })
    .sort();
}

const lines: string[] = [];
const say = (text = "") => lines.push(text);
let problems = 0;

// ---- 1. The lock file ----------------------------------------------------------------------
const lock = join(project, "package-lock.json");
if (!dry) {
  mkdirSync(join(home, "logs"), { recursive: true });
  writeFileSync(join(home, LOCK_COPY), readFileSync(lock));
}
say("Copy check for the evidence folder");
say("Fingerprints are sha256, first 16 characters.");
say();
say("1. The lock file");
say(`   The real file: ${relative(repoRoot, lock)}   ${print(lock)}`);
if (existsSync(join(home, LOCK_COPY))) {
  const same = print(join(home, LOCK_COPY)) === print(lock);
  if (!same) problems += 1;
  say(`   The copy here: ${LOCK_COPY}   ${print(join(home, LOCK_COPY))}   ${same ? "same" : "DIFFERENT"}`);
} else {
  problems += 1;
  say(`   The copy here: ${LOCK_COPY}   not written yet`);
}
const tracked = execFileSync("git", ["ls-files", "--", relative(repoRoot, lock)], { cwd: repoRoot, encoding: "utf8" }).trim();
say(`   Git keeps the real file: ${tracked ? "yes" : "NO"}`);
if (!tracked) problems += 1;
const packages = JSON.parse(readFileSync(lock, "utf8")).packages as Record<string, { version?: string; integrity?: string }>;
for (const [name, one] of Object.entries(packages)) {
  if (name) say(`   ${name.replace("node_modules/", "")}  version ${one.version}  integrity ${one.integrity ? "recorded" : "MISSING"}`);
}
say();

// ---- 2. The two folders ----------------------------------------------------------------------
const numbered = readdirSync(quest).filter((name) => /^playwright-attempt-\d+$/.test(name)).sort();
say("2. attempt-001 and the application's numbered folder");
if (numbered.length !== 1) {
  problems += 1;
  say(`   Expected one numbered folder beside attempt-001, found ${numbered.length}.`);
} else {
  const other = join(quest, numbered[0]);
  say(`   Compared with: ${numbered[0]}   (this record, ${SELF}, is left out: it is written last)`);
  const mine = walk(home).filter((path) => path !== SELF);
  const theirs = walk(other).filter((path) => path !== SELF);
  for (const path of mine) {
    if (!theirs.includes(path)) {
      problems += 1;
      say(`   MISSING there  ${path}   ${print(join(home, path))}`);
    } else {
      const same = print(join(home, path)) === print(join(other, path));
      if (!same) problems += 1;
      say(`   ${same ? "same     " : "DIFFERENT"}  ${path}   ${print(join(home, path))}`);
    }
  }
  const only = theirs.filter((path) => !mine.includes(path));
  say(`   Files of attempt-001 compared: ${mine.length}`);
  say(`   Only in ${numbered[0]}, the application's own: ${only.length ? only.join(", ") : "(none)"}`);
}
say();
say(problems === 0 ? "RESULT: the lock file's copy matches, and both folders hold the same files." : `RESULT: not complete. ${problems} thing(s) differ.`);

const text = lines.join("\n") + "\n";
process.stdout.write(text);
if ([hostname(), userInfo().username, homedir()].some((one) => one.length > 2 && text.includes(one))) {
  console.error("evidence-copy-check: the output names this computer or its user, so nothing was written.");
  process.exit(1);
}
if (dry) console.error("Dry: nothing was written.");
else if (problems > 0) console.error("Nothing was written to the record: it is kept only when everything matches.");
else {
  writeFileSync(join(home, SELF), text);
  console.error(`Written: ${relative(repoRoot, join(home, SELF))} (${lines.length} lines)`);
}
if (problems > 0) process.exit(1);
