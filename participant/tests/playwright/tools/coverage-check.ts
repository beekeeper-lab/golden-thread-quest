/*
 * Makes the run record of the playwright-coverage-report quest: logs/coverage-run.txt in the attempt folder.
 *
 *   node tools/coverage-check.ts --dry    prints the record and writes nothing at all
 *   node tools/coverage-check.ts          writes the record, and the report coverage-report.md
 *
 * Node 22.18 or later. From participant/tests/playwright. Parts 2 and 5 start an application on this computer,
 * so it needs to be allowed to open a local port.
 *
 * 'BY HAND' means worked out without the tool: by reading and reasoning, before anything was run. The by-hand
 * answers below were agreed first. This script prints each beside what really happened.
 *
 * WHAT IT NEVER WRITES TO: the data file coverage-data.md, the tests, the requirements, either application.
 * The results from the broken copy of the application go to a temporary folder that is removed at the end.
 *
 * WHAT IT CANNOT SHOW
 *   That each requirement was split into the right parts, or that a test listed against a part really checks
 *   it. People decided those. It shows only that the script follows the stated rule on the data it is given.
 *   That the manual check was done as its record says. It shows only that the record exists and is linked.
 */

import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir, userInfo } from "node:os";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseData } from "./coverage.ts";
import { run, withResults } from "./coverage-results.ts";

const TESTS = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const PARTICIPANT = resolve(TESTS, "../..");
const REPO = resolve(PARTICIPANT, "..");
const DATA_FILE = resolve(PARTICIPANT, "context/playwright/coverage-data.md");
const REPORT_FILE = resolve(PARTICIPANT, "context/playwright/coverage-report.md");
const RECORD_FILE = resolve(PARTICIPANT, "evidence/playwright-coverage-report/attempt-001/logs/coverage-run.txt");
const dry = process.argv.includes("--dry");

// ---------------------------------------------------------------- agreed by hand, before any run

/** Against the working application, with the manual check MAN-01 recorded. */
// DIR-02 was first agreed as "covered". After an independent read it was agreed again as "partial": both of its
// tests choose the plus plan, one plan of two. The change was a person's decision, made before the report was remade.
const BY_HAND_WORKING: Record<string, string> = {
  "DIR-01": "partial", "DIR-02": "partial", "DIR-03": "covered", "DIR-04": "partial", "DIR-05": "partial",
  "DIR-06": "partial", "DIR-07": "covered", "DIR-08": "partial", "DIR-09": "uncovered", "DIR-11": "manual",
};
/** Against the copy broken on purpose: DIR-T07 and DIR-T12 fail, so DIR-03 drops to partial and DIR-04 to uncovered. */
const BY_HAND_BROKEN: Record<string, string> = { ...BY_HAND_WORKING, "DIR-03": "partial", "DIR-04": "uncovered" };
const BY_HAND_FAILING = ["DIR-T07", "DIR-T12"];

// ---------------------------------------------------------------- small helpers

const record: string[] = [];
const say = (line = "") => record.push(line);
const sha = (text: string | Buffer) => createHash("sha256").update(text).digest("hex").slice(0, 16);
/** The folder of this repository is shown as [repo]. Nothing else is changed. */
const clean = (text: string) => text.split(REPO).join("[repo]");
const quiet = { ...process.env, NODE_NO_WARNINGS: "1" };

function command(args: string[]): { code: number | null; out: string; err: string } {
  const done = spawnSync(process.execPath, args, { cwd: TESTS, env: quiet, encoding: "utf8", maxBuffer: 16 * 1024 * 1024 });
  return { code: done.status, out: done.stdout ?? "", err: done.stderr ?? "" };
}
/** Only the script's own messages: lines it starts with "coverage:", and the list under them. */
const ownMessages = (err: string) => err.split("\n").filter((line) => line.startsWith("coverage:") || line.startsWith("  - ")).map(clean);

interface ReportRow { id: string; label: string; tests: string; reason: string; record: string }
function rowsOf(report: string): ReportRow[] {
  return report.split("\n").filter((line) => /^\| [A-Z]+-\d+ \|/.test(line) && line.includes("**")).map((line) => {
    const cells = line.replace(/^\|/, "").replace(/\|$/, "").split("|").map((cell) => cell.trim());
    return { id: cells[0], label: cells[3].replace(/\*/g, ""), tests: cells[4], reason: cells[5], record: cells[6] };
  });
}
const summaryOf = (report: string) => {
  const lines = report.split("\n");
  const from = lines.indexOf("## Summary");
  return lines.slice(from + 2, lines.findIndex((line, index) => index > from && line.startsWith("| all"))  + 1);
};

/** Progress, for the person waiting. It goes to the terminal only and never into the record. */
const progress = (what: string) => console.error(`  ... ${what}`);

let allWell = true;
const verdict = (ok: boolean) => {
  if (!ok) allWell = false;
  return ok ? "yes" : "NO";
};

// ---------------------------------------------------------------- the record

const dataBefore = readFileSync(DATA_FILE, "utf8");
const reportBefore = existsSync(REPORT_FILE) ? readFileSync(REPORT_FILE, "utf8") : null;

say("The coverage report of the made-up customer directory: made twice, and tried on a broken application");
say("Written by participant/tests/playwright/tools/coverage-check.ts");
say();
say("All data is made up. The application is the made-up customer directory in demo-app/server.mjs, run on");
say("this computer only. 'By hand' means worked out without the tool, by reading, before anything was run.");
say("In what the tools printed, the folder of this repository is shown as [repo]. Of a refused run, only the");
say("script's own messages are shown. Nothing else is changed. No time or date is in this record.");
say();
say(`The data:   participant/context/playwright/coverage-data.md   sha256, first 16 characters: ${sha(dataBefore)}`);
say(`The script: participant/tests/playwright/tools/coverage.ts     sha256, first 16 characters: ${sha(readFileSync(resolve(TESTS, "tools/coverage.ts")))}`);
say();

// ---- 1
progress("part 1 of 7: the checks of the logic (a few seconds)");
say("1. The checks of the labelling logic, on tiny made-up cases");
say();
{
  const done = command(["--test", "tools/coverage-logic-check.ts"]);
  const count = (word: string) => Number(done.out.match(new RegExp(`^# ${word} (\\d+)$`, "m"))?.[1] ?? -1);
  say("  $ node --test tools/coverage-logic-check.ts");
  say(`  checks: ${count("tests")}   passed: ${count("pass")}   failed: ${count("fail")}   exit code ${done.code}`);
  say(`  Every check passed: ${verdict(done.code === 0 && count("fail") === 0 && count("tests") > 0 && count("tests") === count("pass"))}`);
}
say();

// ---- 2
progress("part 2 of 7: the twelve tests against the working application (the slowest part: one test adds sixty customers)");
say("2. The twelve tests, run for real against the working application");
say();
const recorded = parseData(dataBefore).results;
{
  const fresh = await run("working");
  say(`  The application said: ${clean(fresh.appSaid)}`);
  for (const one of fresh.results) say(`    ${one.test}  names ${one.source}  ${one.result}`);
  say(`  Customers in the application after the run: ${fresh.customersAfter ?? "not known"}. It starts with 4.`);
  const same = JSON.stringify(fresh.results) === JSON.stringify(recorded);
  say(`  Tests run: ${fresh.results.length}. Results recorded in section 3 of the data file: ${recorded.length}.`);
  say(`  This fresh run agrees with the data file, test for test: ${verdict(same && recorded.length > 0)}`);
  say("  The data file was not written to. Its results were recorded earlier by tools/coverage-results.ts.");
}
say();

// ---- 3
progress("part 3 of 7: the report, made twice");
say("3. The report made twice from the same data (criterion 7)");
say();
const first = command(["tools/coverage.ts", "--print"]);
const second = command(["tools/coverage.ts", "--print"]);
say("  $ node tools/coverage.ts --print      (run twice)");
say(`  first:   exit code ${first.code}   ${first.out.split("\n").length - 1} lines   sha256, first 16 characters: ${sha(first.out)}`);
say(`  second:  exit code ${second.code}   ${second.out.split("\n").length - 1} lines   sha256, first 16 characters: ${sha(second.out)}`);
say(`  Identical, character for character: ${verdict(first.code === 0 && second.code === 0 && first.out.length > 0 && first.out === second.out)}`);
say(`  A date, a time or a percentage anywhere in it: ${/\d{4}-\d{2}-\d{2}|\d{1,2}:\d{2}|%/.test(first.out) ? "YES" : "no"}`);
if (/\d{4}-\d{2}-\d{2}|\d{1,2}:\d{2}|%/.test(first.out)) allWell = false;
say();

// ---- 4
progress("part 4 of 7: the report itself");
say("4. The report itself");
say();
const report = first.out;
if (dry) {
  say("  This is a trial run (--dry): coverage-report.md was not written.");
  say(`  The report already on disk is the same as the one just made: ${reportBefore === null ? "there is none on disk yet" : reportBefore === report ? "yes" : "no, it differs"}`);
} else {
  const written = command(["tools/coverage.ts"]);
  say("  $ node tools/coverage.ts");
  for (const line of written.out.trim().split("\n")) say(`  ${clean(line)}`);
  const onDisk = existsSync(REPORT_FILE) ? readFileSync(REPORT_FILE, "utf8") : "";
  say(`  The file written is the same as the two made above: ${verdict(written.code === 0 && onDisk === report)}   sha256, first 16 characters: ${sha(onDisk)}`);
}
say();
for (const line of summaryOf(report)) say(`  ${line}`);
say();
const rows = rowsOf(report);
const data = parseData(dataBefore);
for (const row of rows) {
  say(`  ${row.id}  ${row.label.toUpperCase()}   by hand: ${BY_HAND_WORKING[row.id] ?? "no answer"}   ${row.label === BY_HAND_WORKING[row.id] ? "AS AGREED BY HAND" : "NOT AS AGREED BY HAND"}`);
  say(`      tests: ${row.tests}`);
  if (row.reason) say(`      why not covered: ${row.reason}`);
  if (row.record) say(`      manual record: ${row.record}`);
}
say();
{
  const ids = data.requirements.map((one) => one.id).sort();
  const seen = rows.map((row) => row.id).sort();
  const classes = ["covered", "partial", "manual", "uncovered"];
  const sourceOf = new Map(recorded.map((one) => [one.test, one.source]));
  const resultOf = new Map(recorded.map((one) => [one.test, one.result]));
  const testsOf = (id: string) => [...new Set(data.parts.filter((part) => part.requirement === id).flatMap((part) => [...part.tests, ...part.samples]))];
  const covered = rows.filter((row) => row.label === "covered");
  const manual = rows.filter((row) => row.label === "manual");
  say("  Checked on the report above, by this script:");
  say(`    Criterion 1. Each of the ${ids.length} requirements has exactly one row and one class: ${verdict(JSON.stringify(ids) === JSON.stringify(seen) && rows.every((row) => classes.includes(row.label)))}`);
  say(`    Criterion 2. Each covered requirement has at least one test, each passed, each naming that requirement in its own file: ${verdict(covered.length > 0 && covered.every((row) => testsOf(row.id).length > 0 && testsOf(row.id).every((test) => resultOf.get(test) === "passed" && sourceOf.get(test) === row.id)))}`);
  say(`    Criterion 3. Each partial requirement states which part is not tested: ${verdict(rows.filter((row) => row.label === "partial").every((row) => new RegExp(`${row.id}\\.[a-z] \\(`).test(row.reason)))}`);
  say(`    Criterion 4. Each uncovered requirement is listed, with a reason: ${verdict(rows.some((row) => row.label === "uncovered") && rows.filter((row) => row.label === "uncovered").every((row) => row.reason !== ""))}`);
  say(`    Criterion 5. Each manual requirement links to a record that exists in the data file: ${verdict(manual.length > 0 && manual.every((row) => /\[(MAN-\d+)\]\(coverage-data\.md#man-\d+\)/.test(row.record) && dataBefore.includes(`### ${row.record.match(/\[(MAN-\d+)\]/)![1]}`)))}`);
  say(`    All ten classes as agreed by hand: ${verdict(rows.length === 10 && rows.every((row) => row.label === BY_HAND_WORKING[row.id]))}`);
}
say();

// ---- 5
progress("part 5 of 7: the twelve tests against the broken copy (as slow as part 2)");
say("5. The same tests against a copy of the application broken on purpose (criterion 6)");
say();
say("  demo-app/directory-server.broken.mjs is the application with two faults planted in it:");
say("    FAULT 1  a name already in use, written again in other capitals, is accepted");
say("    FAULT 2  'Upgrade' does nothing");
say(`  By hand: ${BY_HAND_FAILING.join(" and ")} fail and the other ten pass. DIR-03 drops from covered to partial,`);
say("  DIR-04 drops from partial to uncovered, and the other eight requirements keep their class.");
say();
const scratch = mkdtempSync(resolve(tmpdir(), "coverage-check-"));
try {
  const broken = await run("broken");
  say(`  The application said: ${clean(broken.appSaid)}`);
  for (const one of broken.results) say(`    ${one.test}  names ${one.source}  ${one.result}`);
  const failing = broken.results.filter((one) => one.result === "failed").map((one) => one.test);
  say(`  Failed: ${failing.join(", ") || "none"}. As agreed by hand: ${verdict(JSON.stringify(failing) === JSON.stringify(BY_HAND_FAILING))}`);
  say();
  const brokenData = resolve(scratch, "coverage-data.broken.md");
  writeFileSync(brokenData, withResults(dataBefore, broken.block), "utf8");
  const made = command(["tools/coverage.ts", "--data", brokenData]);
  say("  $ node tools/coverage.ts --data (a temporary copy of the data, with these results in section 3)");
  say(`  exit code ${made.code}`);
  for (const line of summaryOf(made.out)) say(`  ${line}`);
  say();
  const brokenRows = rowsOf(made.out);
  for (const row of brokenRows) {
    const was = rows.find((one) => one.id === row.id)?.label ?? "?";
    say(`  ${row.id}  ${row.label.toUpperCase()}   with the working application: ${was}   by hand: ${BY_HAND_BROKEN[row.id]}   ${row.label === BY_HAND_BROKEN[row.id] ? "AS AGREED BY HAND" : "NOT AS AGREED BY HAND"}`);
    if (row.label !== was) {
      say(`      tests: ${row.tests}`);
      say(`      why not covered: ${row.reason}`);
    }
  }
  say();
  const failedSet = new Set(failing);
  const withFailed = brokenRows.filter((row) => data.parts.some((part) => part.requirement === row.id && [...part.tests, ...part.samples].some((test) => failedSet.has(test))));
  say(`  Requirements with a failing test: ${withFailed.map((row) => row.id).join(", ") || "none"}`);
  say(`  Criterion 6. None of them is reported as covered: ${verdict(withFailed.length > 0 && withFailed.every((row) => row.label !== "covered"))}`);
  say(`  Each of them names its failed test in its reason: ${verdict(withFailed.every((row) => failing.some((test) => row.reason.includes(`${test} failed`))))}`);
  say(`  All ten classes as agreed by hand: ${verdict(brokenRows.length === 10 && brokenRows.every((row) => row.label === BY_HAND_BROKEN[row.id]))}`);
  say();

  // ---- 6
  progress("part 6 of 7: data that must be refused");
  say("6. Data that must be refused");
  say();
  const swapIn = (text: string, old: string, next: string) => {
    if (text.split(old).length !== 2) throw new Error(`The data file no longer holds exactly one "${old}". The check script needs to be brought up to date.`);
    return text.replace(old, next);
  };
  const swap = (old: string, next: string) => swapIn(dataBefore, old, next);
  // A failing test, hidden: DIR-T12 is marked failed, and its code is taken out of both parts that list it.
  const hidden = swapIn(swapIn(swapIn(dataBefore,
    "| DIR-T12 | DIR-03 | passed |", "| DIR-T12 | DIR-03 | failed |"),
    "| DIR-03.b | The same name in other capitals is refused | DIR-T12 |", "| DIR-03.b | The same name in other capitals is refused | DIR-T05 |"),
    "| DIR-03.c | No second customer is stored | DIR-T05, DIR-T12 |", "| DIR-03.c | No second customer is stored | DIR-T05 |");
  // Takes out the one line that fits. It must be exactly one, or this script is out of date.
  const dropLine = (text: string, fits: RegExp) => {
    const lines = text.split("\n");
    if (lines.filter((line) => fits.test(line)).length !== 1) throw new Error(`The data file no longer holds exactly one line like ${fits}. The check script needs to be brought up to date.`);
    return lines.filter((line) => !fits.test(line)).join("\n");
  };
  const BAD: [string, string, RegExp][] = [
    ["A failing test, hidden: DIR-T12 marked failed, and its code taken out of the two parts of DIR-03 that list it", hidden, /DIR-T12.*not listed/],
    ["A test listed against the wrong requirement: DIR-T08, which names DIR-05 in its own file, put against DIR-04.b",
      swap("| DIR-04.b | No other customer is changed | none |", "| DIR-04.b | No other customer is changed | DIR-T08 |"), /DIR-T08.*DIR-05/],
    ["A result typed as 'probably'", swap("| DIR-T09 | DIR-06 | passed |", "| DIR-T09 | DIR-06 | probably |"), /probably/],
    ["A requirement left out: DIR-09, the uncovered one, taken out with its part", dropLine(dropLine(dataBefore, /^\| DIR-09 \|/), /^\| DIR-09\.a \|/), /DIR-09.*left out/],
    ["Results of a test file that has since changed: the recorded fingerprint of the test file altered by one character",
      dataBefore.replace(/(- Test file: `[^`]+` \(sha256, first 16 characters: `)([0-9a-f])/, (_all, before: string, first: string) => before + (first === "0" ? "1" : "0")), /inventoried\.spec\.ts has changed/],
    ["A table with its line of dashes missing: the results table", dropLine(dataBefore.replace("| Test | Source | Result |\n|---|---|---|", "| Test | Source | Result |\n|-x-|"), /^\|-x-\|$/), /no line of dashes/],
    ["A table broken in two by a blank line: the parts table, after DIR-08.a", dataBefore.replace(/^(\| DIR-08\.a \|.*)$/m, "$1\n"), /does not know/],
    ["A test code mistyped: DIR-T3 for DIR-T03", swap("| The form has a labelled name | DIR-T03 |", "| The form has a labelled name | DIR-T3 |"), /DIR-T3 and DIR-T03/],
    ["A manual record that names a part that does not exist, DIR-11.z", swap("| MAN-01 | DIR-11.a, DIR-11.b, DIR-11.c |", "| MAN-01 | DIR-11.a, DIR-11.b, DIR-11.z |"), /DIR-11\.z/],
  ];
  BAD.forEach(([what, text, mustSay], index) => {
    const file = resolve(scratch, `coverage-data.bad-${index + 1}.md`);
    writeFileSync(file, text, "utf8");
    const tried = command(["tools/coverage.ts", "--data", file]);
    const messages = ownMessages(tried.err);
    say(`  ${what}`);
    say(`    exit code ${tried.code}   report printed: ${tried.out.trim() === "" ? "none" : "YES"}`);
    for (const line of messages) say(`    ${line}`);
    say(`    Refused, with no report, and saying why: ${verdict(tried.code === 1 && tried.out.trim() === "" && mustSay.test(messages.join(" ")))}`);
  });
  say();
} finally {
  rmSync(scratch, { recursive: true, force: true });
}

// ---- what was left alone
progress("part 7 of 7: what was left as it was");
say("7. What was left as it was");
say();
say(`  The data file is unchanged by this script: ${verdict(readFileSync(DATA_FILE, "utf8") === dataBefore)}`);
if (dry) say(`  The report on disk is unchanged by this trial run: ${verdict((existsSync(REPORT_FILE) ? readFileSync(REPORT_FILE, "utf8") : null) === reportBefore)}`);
else say("  The report on disk was written in part 4, from the working application's results only.");
say(`  The results from the broken copy were kept in a temporary folder. It is gone now: ${verdict(!existsSync(scratch))}`);
say();
say(`RESULT: ${allWell ? "everything came out as it should" : "SOMETHING DID NOT COME OUT AS IT SHOULD. The lines marked NO or NOT AS AGREED say what"}`);

// ---------------------------------------------------------------- nothing personal in the record
const text = `${record.join("\n")}\n`;
const user = userInfo().username.toLowerCase();
const personal = /\/Users\/|\/home\/|[A-Za-z]:\\Users\\/.test(text) || (user.length >= 3 && text.toLowerCase().includes(user));
// The record says it holds no time or date. This is where that is checked, on the whole record.
if (/\d{4}-\d{2}-\d{2}|\b\d{1,2}:\d{2}\b/.test(text)) {
  console.error("coverage-check: the record holds something that looks like a date or a time of day. Nothing was written or printed.");
  process.exit(1);
}
if (personal) {
  console.error("coverage-check: the record holds a home-folder path or this computer's user name. Nothing was written or printed.");
  process.exit(1);
}
if (dry) process.stdout.write(text);
else {
  mkdirSync(dirname(RECORD_FILE), { recursive: true });
  writeFileSync(RECORD_FILE, text, "utf8");
  console.log(`Written: participant/evidence/playwright-coverage-report/attempt-001/logs/coverage-run.txt (${record.length} lines)`);
  console.log(`Written: participant/context/playwright/coverage-report.md`);
  console.log(`RESULT: ${allWell ? "everything came out as it should" : "something did not come out as it should. The record says what"}`);
}
process.exit(allWell ? 0 : 2);
