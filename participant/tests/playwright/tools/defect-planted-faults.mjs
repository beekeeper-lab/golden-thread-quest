/*
 * Breaks the workflow's logic on purpose, one way at a time, and records whether the checks notice.
 *
 *   node tools/defect-planted-faults.mjs --dry    prints the record and saves nothing
 *   node tools/defect-planted-faults.mjs          saves participant/evidence/playwright-defect-ticket/attempt-001/logs/planted-faults.txt
 *
 * WHY. A check that passes says little unless it would fail when the logic is wrong. A reviewer broke an earlier
 * version of the logic 14 ways, and 13 of them passed every check. This is that exercise, kept as a record.
 *
 * HOW. For each fault it makes a copy of tools/defect-workflow.mjs and of the checks in a scratch folder, changes one
 * piece of the copy's text, and runs the checks against the copy. The real files are never changed. A fault is
 * CAUGHT if at least one check fails. A fault that every check passes is NOT CAUGHT, and is listed as such.
 *
 * No time or date goes into the record.
 */
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir, userInfo } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const TOOLS = dirname(fileURLToPath(import.meta.url));
const REPO = resolve(TOOLS, "..", "..", "..", "..");
const RECORD = resolve(REPO, "participant/evidence/playwright-defect-ticket/attempt-001/logs/planted-faults.txt");
const dry = process.argv.includes("--dry");
const source = readFileSync(join(TOOLS, "defect-workflow.mjs"), "utf8");
const checks = readFileSync(join(TOOLS, "defect-workflow-check.mjs"), "utf8");
const OFF = "/(?!)/"; // a pattern that matches nothing

/** Each fault: what is broken, in plain words; the one piece of text changed; what it is changed to. */
const FAULTS = [
  // the key
  ["the key no longer ignores capital letters", '.trim().toLowerCase();', '.trim();'],
  ["the key no longer treats a run of spaces as one", 'String(fact ?? "").replace(/\\s+/g, " ")', 'String(fact ?? "")'],
  ["the key is too forgiving: it ignores full stops", '.trim().toLowerCase();', '.trim().toLowerCase().replace(/[.]/g, "");'],
  ["the key is made from two facts, leaving out what was seen", 'FACT_NAMES.map((name) => tidy(facts[name]))', 'FACT_NAMES.slice(0, 2).map((name) => tidy(facts[name]))'],
  // the draft's facts
  ["a fact given twice is accepted", 'if (read[1] in facts) throw', 'if (false) throw'],
  ["a fact that is not one of the three is accepted", 'if (!FACT_NAMES.includes(read[1])) throw', 'if (false) throw'],
  ["an empty fact is accepted", '|| facts[name].trim() === "") throw', ') throw'],
  // the search
  ["the search ignores closed reports", 'tracker.reports.filter((one) => one.key === key)', 'tracker.reports.filter((one) => one.key === key && one.state === "open")'],
  ["the search finds nothing, ever", 'tracker.reports.filter((one) => one.key === key)', 'tracker.reports.filter(() => false)'],
  // the tracker file
  ["a report whose key does not belong to its facts is accepted", 'if (one.key !== keyOf(one.facts)) throw', 'if (false) throw'],
  ["a report in a state other than open or closed is accepted", '(one.state === "open" || one.state === "closed")', 'true'],
  ["a report number that is not plain text is accepted", 'one && typeof one.id === "string" && ', 'one && '],
  ["a report with an empty title is accepted", ' && one.title.trim() !== ""', ''],
  ["two reports with one number are accepted", 'if (seen.has(one.id)) throw', 'if (false) throw'],
  ["a tracker file not in the workflow's own form is accepted", 'if (written(read) !== trackerText) {', 'if (false) {'],
  ["a tracker of another kind is accepted", 'read.format !== FORMAT || ', ''],
  ["the next number is the count of reports plus one, not the highest number plus one", 'Math.max(0, ...tracker.reports.map((one) => Number(one.id.slice(4)))) + 1', 'tracker.reports.length + 1'],
  ["a number past DEF-9999 is given out", 'if (number > LAST_NUMBER) throw', 'if (false) throw'],
  // the preview
  ["a draft with no heading is given an empty title", 'if (title === "") throw', 'if (false) throw'],
  ["the preview also hands back the whole tracker text it would write", 'return { outcome: "would-create", code, key, existing: [], report, text: lines.join("\\n") };', 'return { outcome: "would-create", code, key, existing: [], report, text: lines.join("\\n"), next: written({ ...tracker, reports: [...tracker.reports, report] }) };'],
  ["the preview leaves out the draft's last line", 'lines.push(indent(draftText.replace(/\\n$/, "")));', 'lines.push(indent(draftText.replace(/\\n$/, "").split("\\n").slice(0, -1).join("\\n")));'],
  ["a closed report is not flagged as closed", 'if (one.state === "closed") lines.push', 'if (false) lines.push'],
  ["a scan finding does not refuse the preview", 'if (findings.length > 0) {', 'if (false) {'],
  ["the refusal repeats the line that was found", 'lines.push(`  - ${one.kind}, on line ${one.line} of the draft`);', 'lines.push(`  - ${one.kind}, on line ${one.line} of the draft: ${String(draftText).split("\\n")[one.line - 1]}`);'],
  // the code and the approval
  ["the code is 8 characters, not 16", '[0, 4, 8, 12].map', '[0, 4].map'],
  ["the code does not depend on the tracker", 'sha(`${JSON.stringify(report)}\\n${sha(trackerText)}`)', 'sha(JSON.stringify(report))'],
  ["the code does not depend on the report's body", 'sha(`${JSON.stringify(report)}\\n${sha(trackerText)}`)', 'sha(`${JSON.stringify({ ...report, body: "" })}\\n${sha(trackerText)}`)'],
  ["only the first four characters of the code are compared", 'if (given !== shown.code) {', 'if (given.slice(0, 4) !== shown.code.slice(0, 4)) {'],
  ["only the last four characters of the code are compared", 'if (given !== shown.code) {', 'if (given.slice(-4) !== shown.code.slice(-4)) {'],
  ["any code at all is accepted", 'if (given !== shown.code) {', 'if (false) {'],
  ["an approval writes even when the defect is filed already", 'if (shown.outcome === "existing") {', 'if (false) {'],
  ["what is written has a different title from what was shown", 'reports: [...tracker.reports, shown.report] })', 'reports: [...tracker.reports, { ...shown.report, title: "TAMPERED" }] })'],
  ["what is written replaces the reports that were there", 'reports: [...tracker.reports, shown.report] })', 'reports: [shown.report] })'],
  ["an approval reports success and writes nothing", 'trackerText: written({ ...tracker, reports: [...tracker.reports, shown.report] }),', 'trackerText,'],
  // the scan: what does not show
  ["characters that do not show are let through", '["a character that does not show", ', `["a character that does not show", ${OFF}, `],
  ["a tab is let through", '[\\u0000-\\u0009\\u000b', '[\\u0000-\\u0008\\u000b'],
  ["a non-breaking space and a soft hyphen are let through", '\\u00a0\\u00ad', ''],
  ["zero-width characters and direction marks are let through", '\\u200b-\\u200f\\u2028-\\u202f', ''],
  ["spaces at the end of a line are let through", '["spaces at the end of a line", / +$/]', `["spaces at the end of a line", ${OFF}]`],
  ["the scan skips the first line of the draft", 'lines.forEach((line, index) => {', 'lines.forEach((line, index) => { if (index === 0) return;'],
  ["the scan skips the last line of the draft", 'lines.forEach((line, index) => {', 'lines.forEach((line, index) => { if (index >= lines.length - 2) return;'],
  // the scan: addresses, paths, numbers
  ["an e-mail address is let through", '["e-mail address", ', `["e-mail address", ${OFF}, `],
  ["an address needs a dot after the @ to be noticed", '+@[A-Za-z0-9-]+/]', '+@[A-Za-z0-9-]+\\.[A-Za-z]{2,}/]'],
  ["a /Users path is let through", '/\\/users\\/[^\\s/]|', '/'],
  ["/users is noticed only with a capital U", '|\\/var\\/folders\\//i]', '|\\/var\\/folders\\/|\\/Users\\/[^\\s/]/]'],
  ["a /home path is let through", '\\/home\\/[^\\s/]|', ''],
  ["a Windows home path is let through", '[a-z]:[\\\\/]users[\\\\/]|', ''],
  ["the ~ shorthand is let through", '(?<![\\w.])~\\/|', ''],
  ["a computer's temporary folder is let through", '\\/private\\/var\\/|\\/var\\/folders\\//i]', `${OFF.slice(1, -1)}/i]`],
  ["a card number is let through", '(?<![\\w.-])(?:\\d[ -]?){12,18}\\d(?!\\w|\\.\\d)|', ''],
  ["a phone number is let through", '|(?<![\\w.])\\+?\\(?\\d{2,4}\\)?[ -]\\d{3,4}[ -]\\d{3,4}(?!\\w|\\.\\d)/]', '/]'],
  // the scan: passwords, keys and tokens
  ["a password by name is let through", 'pass(?:word|wd|phrase)|', ''],
  ["a passphrase is let through", 'pass(?:word|wd|phrase)|', 'pass(?:word|wd)|'],
  ["pwd is let through", '|pwd|', '|'],
  ["a secret by name is let through", '|secret|', '|'],
  ["a token by name is let through", '|token|', '|'],
  ["an API key by name is let through", '|api[_-]?key|', '|'],
  ["a cloud access key by name is let through", '|access[_-]?key|', '|'],
  ["a session id is let through", '|session(?:id)?|', '|'],
  ["a cookie by name is let through", '|cookie|', '|'],
  ["a credential by name is let through", '|credential)', ')'],
  ["a name with letters before or after it, such as client_secret, is let through", 'const SENSITIVE_NAME = "[A-Za-z0-9_-]*(?:', 'const SENSITIVE_NAME = "\\\\b(?:'],
  ["a secret in a sentence or a table is let through", '(?:[:=]|\\\\bis\\\\b|\\\\|)', '(?:[:=])'],
  ["a secret in quotes is let through", '["\'\\`]?\\\\s*(?:', '\\\\s*(?:'],
  ["a secret whose value is on the next line is let through", 'if (!alreadyFlagged && NAME_THEN_NOTHING.test(line)', 'if (false && NAME_THEN_NOTHING.test(line)'],
  ["a bearer token is let through", '    "\\\\bBearer\\\\s+[A-Za-z0-9._~+/-]{8,}",\n', ''],
  ["a basic sign-in header is let through", '    "authorization[\\"\'`]?\\\\s*[:=]\\\\s*[A-Za-z]+\\\\s+[^\\\\s]{6,}",\n', ''],
  ["a token beginning sk- is let through", '    "\\\\bsk-[A-Za-z0-9_-]{16,}",\n', ''],
  ["a token beginning ghp_ is let through", '    "\\\\bgh[pousr]_[A-Za-z0-9]{16,}",\n', ''],
  ["a token beginning github_pat_ is let through", '    "\\\\bgithub_pat_[A-Za-z0-9_]{16,}",\n', ''],
  ["a cloud key id is let through", '    "\\\\bAKIA[A-Z0-9]{12,}",\n', ''],
  ["a chat token is let through", '    "\\\\bxox[abprs]-[A-Za-z0-9-]{10,}",\n', ''],
  ["a signed web token is let through", '    "\\\\beyJ[A-Za-z0-9_-]{8,}\\\\.eyJ[A-Za-z0-9_-]{8,}\\\\.",\n', ''],
  ["a private key's first line is let through", '    "-----BEGIN [A-Z ]*PRIVATE KEY-----",\n', ''],
  ["a web address carrying a password is let through", '    "[a-z][a-z0-9+.-]*:\\\\/\\\\/[^\\\\s/:@]+:[^\\\\s/@]+@",\n', '    "(?!)",\n'],
];

const record = [];
const say = (line = "") => record.push(line);
say("Faults planted in the workflow's logic, and whether the checks noticed");
say("Written by participant/tests/playwright/tools/defect-planted-faults.mjs");
say();
say("Each fault is one change to a scratch copy of tools/defect-workflow.mjs. The real file is never changed.");
say("The checks in tools/defect-workflow-check.mjs are then run against the copy. CAUGHT means at least one check failed.");
say("No time or date is in this record.");
say();

const scratch = mkdtempSync(join(tmpdir(), "defect-planted-"));
const runChecks = (workflowText) => {
  mkdirSync(join(scratch, "tools"), { recursive: true });
  writeFileSync(join(scratch, "tools", "defect-workflow.mjs"), workflowText, "utf8");
  writeFileSync(join(scratch, "tools", "defect-workflow-check.mjs"), checks, "utf8");
  const ran = spawnSync(process.execPath, ["--test", "tools/defect-workflow-check.mjs"], { cwd: scratch, encoding: "utf8", env: { ...process.env, NODE_NO_WARNINGS: "1" } });
  const lines = ran.stdout.split("\n").filter((line) => /^(not )?ok \d+ - /.test(line));
  return { total: lines.length, failed: lines.filter((line) => line.startsWith("not ok")).map((line) => line.replace(/^not ok \d+ - /, "")) };
};

let caught = 0;
const missed = [];
let problem = "";
try {
  const sound = runChecks(source);
  say(`0. With no fault planted: ${sound.total} checks, ${sound.failed.length} failed.`);
  if (sound.total === 0 || sound.failed.length > 0) problem = "the checks do not all pass before any fault is planted";
  say();
  FAULTS.forEach(([what, find, change], index) => {
    const count = source.split(find).length - 1;
    if (count !== 1) {
      problem = problem || `fault ${index + 1} (${what}) could not be planted: its text is in the workflow ${count} times, not once`;
      say(`${index + 1}. ${what}: COULD NOT BE PLANTED (its text is in the workflow ${count} times, not once)`);
      return;
    }
    console.error(`  ... fault ${index + 1} of ${FAULTS.length}`);
    const result = runChecks(source.replace(find, change));
    const loaded = result.total > 1;
    if (result.failed.length > 0 && loaded) {
      caught += 1;
      say(`${index + 1}. ${what}: CAUGHT by ${result.failed.length} check(s). The first: "${result.failed[0]}"`);
    } else if (!loaded) {
      problem = problem || `fault ${index + 1} (${what}) made the copy unreadable, which proves nothing`;
      say(`${index + 1}. ${what}: THE COPY COULD NOT BE READ AS CODE. That proves nothing about the checks.`);
    } else {
      missed.push(what);
      say(`${index + 1}. ${what}: NOT CAUGHT. All ${result.total} checks passed with this fault in place.`);
    }
  });
} finally {
  rmSync(scratch, { recursive: true, force: true });
}
say();
say(`Faults planted: ${FAULTS.length}   caught: ${caught}   not caught: ${missed.length}`);
if (problem) say(`A PROBLEM WITH THIS RUN: ${problem}`);
const allWell = !problem && missed.length === 0 && caught === FAULTS.length;
say(`RESULT: ${allWell ? "every planted fault was caught by at least one check" : "NOT EVERY PLANTED FAULT WAS CAUGHT, or the run had a problem. The lines above say which"}`);

const text = `${record.join("\n")}\n`.split(REPO).join("[repo]");
const user = userInfo().username.toLowerCase();
if (/\/Users\/|\/home\/|[A-Za-z]:\\Users\\/.test(text.replace(/a \/Users path|a \/home path/g, "")) || (user.length >= 3 && text.toLowerCase().includes(user))) {
  console.error("defect-planted-faults: the record holds a home-folder path or this computer's user name. Nothing was saved.");
  process.exit(1);
}
if (dry) process.stdout.write(text);
else {
  mkdirSync(dirname(RECORD), { recursive: true });
  writeFileSync(RECORD, text, "utf8");
  console.log(`Written: participant/evidence/playwright-defect-ticket/attempt-001/logs/planted-faults.txt (${record.length} lines)`);
  console.log(record[record.length - 1]);
}
process.exit(allWell ? 0 : 2);
