/*
 * Proves that the checks in agreement-check.mjs bite. It copies the logic and its checks to a temporary folder, breaks
 * the copy of the logic in one way at a time, and runs the checks on it. The real files are never changed.
 *
 *   node tools/agreement-planted-faults.mjs --dry    prints the record and saves nothing
 *   node tools/agreement-planted-faults.mjs          saves the record as logs/planted-faults.txt
 */
import { spawnSync } from "node:child_process";
import { copyFileSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const RECORD = resolve(HERE, "../../../evidence/playwright-high-value-rubric/attempt-001/logs/planted-faults.txt");
const DRY = process.argv.includes("--dry");

// Each fault: what it is, the text to find in the logic (exactly once), and what to put in its place.
const FAULTS = [
  ["a difference of two levels counts as agreeing", "if (by <= 1) {", "if (by <= 2) {"],
  ["only an exact match counts as agreeing", "if (by <= 1) {", "if (by < 1) {"],
  ["a test agrees when its largest difference is two", "if (largest <= 1) testsAgreed.push(test);", "if (largest <= 2) testsAgreed.push(test);"],
  ["a test agrees when any one of its criteria agrees", "largest = Math.max(largest, by);", "largest = largest === 0 && by > 0 && criterion === shape.criteria[0] ? by : Math.min(largest || by, by);"],
  ["the difference keeps its sign, so a lower second score always agrees", "const by = Math.abs(one.level - other.level);", "const by = other.level - one.level;"],
  ["the second scorer is compared with itself", "const other = find(b, test, criterion);", "const other = find(a, test, criterion);"],
  ["large differences are left off the list", "large.push({ test, criterion, a: one.level, b: other.level, by, reasonA: one.reason, reasonB: other.reason });", ""],
  ["the two reasons of a large difference are swapped", "reasonA: one.reason, reasonB: other.reason", "reasonA: other.reason, reasonB: one.reason"],
  ["the count of pairs is not kept", "byPair.of += 1;", ""],
  ["every criterion is counted under the first", "byCriterion[criterion].agreed += 1;", "byCriterion[shape.criteria[0]].agreed += 1;"],
  ["a missing score is let through", "if (!rows.some((row) => row.test === test && row.criterion === criterion)) throw new Error(`${test} on ${criterion} has no score.`);", ""],
  ["a score given twice is let through", "if (rows.some((row) => row.test === test && row.criterion === criterion)) throw new Error(`${test} on ${criterion} is scored twice.`);", ""],
  ["a level of 0 or 5 is let through", "if (!/^[1-4]$/.test(level))", "if (!/^[0-5]$/.test(level))"],
  ["a level such as 3.5 is let through", "if (!/^[1-4]$/.test(level))", "if (!/^[1-4]/.test(level))"],
  ["a test that is not expected is let through", "if (!shape.tests.includes(test)) throw", "if (false) throw"],
  ["a criterion that is not expected is let through", "if (!shape.criteria.includes(criterion)) throw", "if (false) throw"],
  ["a score with no reason is let through", 'if (reason === "") throw', "if (false) throw"],
  ["a second table of scores is read past", "if (starts.length > 1) throw", "if (false) throw"],
  ["a file with no table gives no scores and no complaint", "if (starts.length === 0) throw new Error(\"There is no table of scores: no line reading | Test | Criterion | Level | Reason |.\");", "if (starts.length === 0) return [];"],
  ["the table is read to the end of the file, notes and all", "if (!line.startsWith(\"|\")) break;", "if (!line.startsWith(\"|\")) continue;"],
  ["a percentage is cut down, not rounded", "Math.round((agreed / of) * 100)", "Math.floor((agreed / of) * 100)"],
  ["a share is written without its count", "return `${agreed} of ${of} (${Math.round((agreed / of) * 100)}%)`;", "return `${Math.round((agreed / of) * 100)}%`;"],
];

const logic = readFileSync(join(HERE, "agreement.mjs"), "utf8");
const scratch = mkdtempSync(join(tmpdir(), "agreement-faults-"));
copyFileSync(join(HERE, "agreement-check.mjs"), join(scratch, "agreement-check.mjs"));

function runChecks(text) {
  writeFileSync(join(scratch, "agreement.mjs"), text);
  const ran = spawnSync(process.execPath, ["--test", "agreement-check.mjs"], { cwd: scratch, encoding: "utf8" });
  const out = `${ran.stdout}\n${ran.stderr}`;
  const count = (word) => Number((out.match(new RegExp(`^# ${word} (\\d+)`, "m")) ?? [0, -1])[1]);
  const failed = [...out.matchAll(/^not ok \d+ - (\d\d) /gm)].map((m) => m[1]);
  return { tests: count("tests"), fail: count("fail"), failed };
}

const lines = [];
const say = (line = "") => lines.push(line);
say("Faults planted in a copy of the comparison's logic, one at a time, to prove its checks bite");
say();
say("The logic is participant/tests/playwright/tools/agreement.mjs and its checks are agreement-check.mjs in the same");
say("folder. Each fault below was made in a copy in a temporary folder, and the checks were run on the copy.");
say("The real files were not changed. A fault is CAUGHT when at least one check fails.");
say();

let problems = 0;
const base = runChecks(logic);
say(`0. With no fault planted: ${base.tests} checks, ${base.fail} failed.`);
if (base.fail !== 0 || base.tests < 1) problems += 1;
say();

let caught = 0;
FAULTS.forEach(([what, find, put], index) => {
  const number = String(index + 1).padStart(2, " ");
  process.stderr.write(`  ... fault ${index + 1} of ${FAULTS.length}\n`);
  if (logic.split(find).length !== 2) {
    say(`${number}. ${what}: NOT PLANTED. The text to change was not found exactly once.`);
    problems += 1;
    return;
  }
  const result = runChecks(logic.replace(find, put));
  if (result.fail > 0) {
    caught += 1;
    say(`${number}. ${what}: CAUGHT by ${result.failed.length > 0 ? `check ${result.failed.join(", ")}` : `${result.fail} check(s)`}`);
  } else {
    say(`${number}. ${what}: NOT CAUGHT. Every check still passed.`);
    problems += 1;
  }
});
rmSync(scratch, { recursive: true, force: true });

say();
say(`Planted: ${FAULTS.length}. Caught: ${caught}.`);
say(
  problems === 0
    ? "RESULT: every planted fault was caught by at least one check"
    : `RESULT: ${problems} problem(s). A fault that is not caught means a check is missing or passes for the wrong reason.`,
);
say();
say("What this does not show: that the logic has no fault that was not thought of. These are the faults planted, no more.");

const text = `${lines.join("\n")}\n`;
if (/\/Users\/|\/home\//.test(text)) {
  console.error("Refused: the record holds a home-folder path.");
  process.exit(2);
}
process.stdout.write(text);
if (!DRY) {
  writeFileSync(RECORD, text);
  process.stderr.write(`Written: participant/evidence/playwright-high-value-rubric/attempt-001/logs/planted-faults.txt (${lines.length} lines)\n`);
}
process.exit(problems === 0 ? 0 : 1);
