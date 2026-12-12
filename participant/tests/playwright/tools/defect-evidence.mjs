/*
 * Runs the defect workflow from start to finish and records it, for the playwright-defect-ticket quest.
 *
 *   node tools/defect-evidence.mjs --dry    a trial: uses a scratch tracker, prints the records, saves nothing
 *   node tools/defect-evidence.mjs          uses the simulated tracker and saves the records under
 *                                           participant/evidence/playwright-defect-ticket/attempt-001/logs/
 *
 * THE APPROVAL IS NOT SKIPPED, in a trial or otherwise. Part-way through, this script shows the preview and stops
 * until the preview's code is entered. It never reads the code out of the preview for itself, and it does not go on
 * unless its input is a terminal. LIMIT: it cannot tell who is at that terminal, or whether a program is imitating
 * one. That a person read the preview and typed the code is something only that person can say.
 *
 * It runs the three commands as anyone would, and records what each printed and its exit code. Beside each it sets
 * what was worked out by hand beforehand ("by hand" means without the tool), and says whether they agree. "Agree"
 * means the exit code is the one expected and certain lines are in the output: the lines are listed in this file.
 * Two things could not be worked out by hand and are marked "Expected" instead: the number of checks, and the old
 * code of step 4b. After the write it also reads the tracker file for itself and compares it with the starting file.
 *
 * Nothing here can reach a real tracker. No time or date goes into a record.
 */
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { userInfo } from "node:os";
import { dirname, resolve } from "node:path";
import { createInterface } from "node:readline/promises";
import { fileURLToPath } from "node:url";

import { keyOf, parseTracker } from "./defect-workflow.mjs";

const TESTS = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const REPO = resolve(TESTS, "..", "..", "..");
const LOGS = resolve(REPO, "participant/evidence/playwright-defect-ticket/attempt-001/logs");
const LOGS_NAME = "participant/evidence/playwright-defect-ticket/attempt-001/logs";
const dry = process.argv.includes("--dry");
const trial = dry ? ["--trial"] : [];
const TRACKER = resolve(TESTS, "demo-tracker", dry ? "tracker.trial.json" : "tracker.json");
const START = resolve(TESTS, "demo-tracker", "tracker.start.json");
const DEMO = "defect-draft-ord-2005-demo.md";
const FACTS = { test: "order ord-2001 shows its total", expected: "Order total: 120.00", actual: "Order total: 100.00" };
const OLD_CODE = "5a09-0e53"; // the 8-character code that approved an earlier version of this report and workflow
const CHECKS = 90;

const tell = (line = "") => console.error(line);
let allWell = true;
const steps = [];

/** Runs one command, and sets what it printed beside what was agreed by hand. */
function run(title, tool, args, byHand, expectExit, mustHold, label = "By hand") {
  const ran = spawnSync(process.execPath, [`tools/${tool}`, ...args, ...trial], { cwd: TESTS, encoding: "utf8", env: { ...process.env, NODE_NO_WARNINGS: "1" } });
  const output = `${ran.stdout}${ran.stderr}`.replace(/\n+$/, "");
  const missing = mustHold.filter((needed) => !output.includes(needed));
  const ok = ran.status === expectExit && missing.length === 0;
  if (!ok) allWell = false;
  const lines = [title, "", `  $ node tools/${tool}${[...args, ...trial].map((one) => ` ${one}`).join("")}`, ...output.split("\n").map((line) => `  ${line}`.trimEnd()), `  exit code ${ran.status}`, "",
    `  ${label}: ${byHand}`, `  ${ok ? (label === "By hand" ? "AS AGREED BY HAND" : "AS EXPECTED") : `NOT AS AGREED BY HAND${ran.status !== expectExit ? `: exit code ${expectExit} was expected` : ""}${missing.length ? `: not found in the output: ${missing.join(" / ")}` : ""}`}`];
  const step = { title, output, ok, lines };
  steps.push(step);
  tell(`  ... ${title}: ${ok ? "as agreed by hand" : "NOT AS AGREED BY HAND"}`);
  return step;
}
/** A check this script makes for itself, by reading the tracker file. */
const own = (list, what, ok) => {
  if (!ok) allWell = false;
  list.push(`  ${what}: ${ok ? "yes" : "NO"}`);
};
const UNCHANGED = "Changed by this command: no";

// ---------------------------------------------------------------- the checks of the workflow's logic

tell("  ... running the checks of the workflow's logic");
const tests = spawnSync(process.execPath, ["--test", "tools/defect-workflow-check.mjs", "tools/defect-check-no-write.mjs"], { cwd: TESTS, encoding: "utf8", env: { ...process.env, NODE_NO_WARNINGS: "1" } });
const results = tests.stdout.split("\n").filter((line) => /^(not )?ok \d+ - /.test(line));
const failed = results.filter((line) => line.startsWith("not ok")).length;
if (results.length !== CHECKS || failed !== 0) allWell = false;
const checks = ["The checks of the workflow's logic", "", "  $ node --test tools/defect-workflow-check.mjs tools/defect-check-no-write.mjs", ...results.map((line) => `  ${line}`), "",
  `  Checks: ${results.length}   passed: ${results.length - failed}   failed: ${failed}`, `  Expected: ${CHECKS} checks, all passing. (Not worked out by hand: it is the number the files hold.)`, `  ${results.length === CHECKS && failed === 0 ? "AS EXPECTED" : "NOT AS EXPECTED"}`];

// ---------------------------------------------------------------- the scans of the two drafts

tell("  ... scanning the two drafts");
const { scan } = await import("./defect-workflow.mjs");
const scans = ["Two scanners were run on each draft. They look for different things, and neither sees everything.", ""];
const DRAFTS = ["defect-draft.md", DEMO].map((name) => `participant/context/playwright/${name}`);
scans.push("A. The workflow's own scan (tools/defect-workflow.mjs). It refuses a preview if it finds anything.", "");
for (const name of DRAFTS) {
  const draftLines = readFileSync(resolve(REPO, name), "utf8");
  const findings = scan(draftLines);
  if (findings.length > 0) allWell = false;
  scans.push(`  ${name}   ${draftLines.replace(/\n$/, "").split("\n").length} lines   findings: ${findings.length}${findings.map((one) => `\n    - ${one.kind}, on line ${one.line}`).join("")}`);
}
scans.push("", "  It looks, line by line, for: characters that do not show and spaces at a line's end; the shape of an e-mail",
  "  address, a home-folder path, a card or phone number; a name such as password, secret, token, key, session or",
  "  cookie followed by a value; and several well-known token formats.", "",
  "B. The repository's own secret scanner (tools/secret_scan.py), run from the repository's top folder.", "",
  `  $ .venv/bin/python -B tools/secret_scan.py -- ${DRAFTS.join(" ")}`);
const repoScan = spawnSync(resolve(REPO, ".venv/bin/python"), ["-B", "tools/secret_scan.py", "--", ...DRAFTS], { cwd: REPO, encoding: "utf8" });
const repoOut = `${repoScan.stdout}${repoScan.stderr}`.replace(/\n+$/, "");
scans.push(...repoOut.split("\n").map((line) => `  ${line}`), `  exit code ${repoScan.status}`, "");
const repoClean = repoScan.status === 0 && repoOut.includes("2 files scanned, 0 finding(s)");
if (!repoClean) allWell = false;
scans.push("  By hand: both drafts were read through and hold no credential and no personal data, so each scanner finds nothing.",
  `  ${repoClean && allWell ? "AS AGREED BY HAND" : "NOT AS AGREED BY HAND"}`, "",
  "WHAT NEITHER SCAN CAN DO. Both know shapes. Neither can recognise a person's name, a customer's name, an address",
  "written in words, or a secret written in a form it has no rule for. Finding nothing is not proof that nothing is",
  "there. The main draft is shown in full in the preview, for a person to read before approving.");

// ---------------------------------------------------------------- 1 to 4: reset, the two searches, the refusals

const reset = run("1. The tracker is put back to its three starting reports", "defect-reset.mjs", [],
  "three reports: DEF-0001 and DEF-0002 open, DEF-0003 closed.", 0, ["reports 3: DEF-0001 (open), DEF-0002 (open), DEF-0003 (closed)"]);
const found = run("2. A search that finds an existing report: the short draft about order ord-2005", "defect-preview.mjs", ["--draft", DEMO],
  "it finds DEF-0002, whose title is worded differently from the draft's. It points to it. There is no code and nothing to approve. The tracker is unchanged.",
  0, ["Found: DEF-0002 (open)", "ALREADY FILED. Nothing has been written, and there is nothing to approve. The existing report: DEF-0002", UNCHANGED]);
const preview = run("3. A search that finds none, and the preview: the draft about order ord-2001", "defect-preview.mjs", [],
  "it finds none. It shows the report it would create, DEF-0004, with the whole draft as its body, and a code. It stops there. The tracker is unchanged.",
  0, ["Found: none", "PREVIEW. Nothing has been written.", "Would create: DEF-0004  open", "To approve this preview, give the code: ", UNCHANGED]);
const wrong = run("4a. An approval with a code that is not the preview's", "defect-approve.mjs", ["--code", "0000-0000-0000-0000"],
  "refused. Nothing written. The tracker is unchanged.", 1, ["REFUSED. The code 0000-0000-0000-0000 is not the code of the preview as it is now. Nothing has been written.", "reports 3. " + UNCHANGED]);
const stale = run("4b. An approval with a code that did approve an earlier version of this report", "defect-approve.mjs", ["--code", OLD_CODE],
  `refused. ${OLD_CODE} is the code that was entered to approve an earlier version of this report, before the report and the workflow were corrected. The tool gives it the same refusal as any wrong code: it cannot tell an old code from a mistyped one. So this step shows nothing that step 4a does not, except that the code was once a real one.`,
  1, [`REFUSED. The code ${OLD_CODE} is not the code of the preview as it is now. Nothing has been written.`, "reports 3. " + UNCHANGED], "Expected");
const none = run("4c. An approval with no code at all", "defect-approve.mjs", [],
  "refused. Nothing written. The tracker is unchanged.", 1, ["REFUSED. No approval code was given. Nothing has been written.", "reports 3. " + UNCHANGED]);

const untouched = [];
own(untouched, "After steps 2 to 4 the tracker file is, character for character, the starting file", readFileSync(TRACKER, "utf8") === readFileSync(START, "utf8"));

// ---------------------------------------------------------------- 5: a person approves

const person = ["5. The preview is shown, and the script waits for its code", ""];
const approvals = [];
let code = "";
if (!allWell) {
  person.push("  NOT ASKED. Something above did not come out as agreed by hand, so no approval was asked for and nothing was written.");
} else if (!process.stdin.isTTY) {
  allWell = false;
  person.push("  NOT ASKED. This script was not run at a terminal, so no code could be entered. Nothing was written.");
} else {
  tell();
  tell(preview.output);
  tell();
  tell("That is the preview. Nothing has been written. Read it. If it is what you want filed in the SIMULATED tracker,");
  tell("type the code from its last lines and press Return. To stop without filing, press Return with nothing typed.");
  tell("(If the preview has scrolled off the screen, scroll up: it starts at the line beginning PREVIEW of filing.)");
  const keyboard = createInterface({ input: process.stdin, output: process.stderr });
  for (let tries = 1; tries <= 3 && code === ""; tries += 1) {
    const typed = (await keyboard.question("Code: ")).trim();
    if (typed === "") break;
    if (!/^[0-9a-f]{4}(-[0-9a-f]{4}){3}$/.test(typed)) {
      tell("That is not shaped like a code: four groups of four characters, with dashes between.");
      person.push(`  Try ${tries}: what was typed was not shaped like a code. It was not used and is not recorded.`);
      continue;
    }
    const tried = run(`6. The approval, with the code that was entered${tries > 1 ? ` (try ${tries})` : ""}`, "defect-approve.mjs", ["--code", typed],
      "the code fits. It searches again and finds none. It writes DEF-0004. The tracker changes, from 3 reports to 4.", 0,
      ["Searched again before writing: none found.", "WRITTEN: DEF-0004  open", "reports 4. Changed by this command: yes"]);
    if (tried.ok) code = typed;
    else {
      steps.pop();
      allWell = true; // a mistyped code is refused and tried again: the refusal is recorded, and is not a failure of the run
      person.push(`  Try ${tries}: the code typed was ${typed}. It was refused, and nothing was written:`, ...tried.output.split("\n").map((line) => `    ${line}`.trimEnd()));
      if (!tried.output.includes("REFUSED.") || !tried.output.includes(UNCHANGED)) allWell = false;
      tell("That code was refused. Nothing was written.");
    }
    if (tried.ok) approvals.push(tried);
  }
  keyboard.close();
  if (code === "") {
    allWell = false;
    person.push("  NO APPROVAL WAS GIVEN. Nothing was written. The run stops here.");
  } else {
    person.push("  The preview of step 3 was shown on the screen, and the script waited.", `  The code ${code} was entered at a terminal. The script does not read the code out of the preview for itself.`,
      "  The script cannot tell who was at the terminal. That is for the person who ran it to say.");
  }
}

// ---------------------------------------------------------------- 6 to 8: the write, and no duplicate

const after = [];
if (code !== "") {
  run("7. The same approval a second time", "defect-approve.mjs", ["--code", code],
    "it searches first and finds DEF-0004, so it writes nothing. The tracker still has 4 reports and is unchanged.", 0,
    ["Found: DEF-0004 (open)", "NOT WRITTEN AGAIN.", "reports 4. " + UNCHANGED]);
  run("8. The preview a second time", "defect-preview.mjs", [],
    "it finds DEF-0004 and points to it. There is no code and nothing to approve. The tracker is unchanged.", 0,
    ["Found: DEF-0004 (open)", "ALREADY FILED. Nothing has been written, and there is nothing to approve. The existing report: DEF-0004", UNCHANGED]);
  const start = parseTracker(readFileSync(START, "utf8")).reports;
  const now = parseTracker(readFileSync(TRACKER, "utf8")).reports;
  const draft = readFileSync(resolve(REPO, "participant/context/playwright/defect-draft.md"), "utf8");
  after.push("9. The tracker file, read by this script for itself after step 8", "");
  own(after, `It holds ${now.length} reports, one more than the starting file's ${start.length}`, now.length === start.length + 1);
  own(after, "Its first three reports are exactly the starting file's three", JSON.stringify(now.slice(0, 3)) === JSON.stringify(start));
  own(after, "The fourth is DEF-0004, open", now[3]?.id === "DEF-0004" && now[3]?.state === "open");
  own(after, "Its body is the draft, character for character", now[3]?.body === draft);
  own(after, `Reports whose key is that of this defect (${keyOf(FACTS)}): ${now.filter((one) => one.key === keyOf(FACTS)).length}. That is exactly 1`, now.filter((one) => one.key === keyOf(FACTS)).length === 1);
}
if (dry && existsSync(TRACKER)) rmSync(TRACKER);

// ---------------------------------------------------------------- the three records

const head = (title) => [title, "Written by participant/tests/playwright/tools/defect-evidence.mjs", "",
  "The tracker is SIMULATED: a file of made-up reports on this computer, connected to nothing. The order desk is made up.",
  "'By hand' means worked out without the tool, before it was run. 'Expected' marks what could not be worked out by hand.",
  "'AS AGREED' means the exit code was the one expected and the lines looked for were in the output. A fingerprint is the first 16 characters of a sha256.",
  ...(dry ? ["THIS IS A TRIAL. It used the scratch tracker tracker.trial.json and saved nothing."] : []), "No time or date is in this record.", ""];
const result = `RESULT: ${allWell ? "everything came out as agreed by hand" : "SOMETHING DID NOT COME OUT AS AGREED BY HAND, or no approval was given. The lines above say what"}`;
const body = (step) => [...step.lines, ""];
const short = preview.lines.filter((line) => !line.startsWith("      |"));
const left = preview.lines.length - short.length;

const records = {
  "duplicate-search.txt": [...head("The search of the simulated tracker: once finding an existing report, once finding none"), ...body(reset), ...body(found), ...short, "",
    `  (${left} lines of step 3 are left out here: the body of the report that would be created. They are in preview.txt in full.)`, ""],
  "preview.txt": [...head("The workflow stopping at the preview with nothing written, and approvals that do not match it being refused"), ...body(reset), ...body(preview),
    ...body(wrong), ...body(stale), ...body(none), ...untouched, ""],
  "approved-run.txt": [...head("The approved write to the simulated tracker, and a second run that creates no duplicate"),
    "Steps 1 to 4 are in duplicate-search.txt and preview.txt. They left the tracker as the starting file:", ...untouched, "", ...person, "",
    ...steps.filter((step) => /^[678]\. /.test(step.title)).flatMap(body), ...after, ""],
  "workflow-checks.txt": [...head(`The ${CHECKS} checks: 83 of the workflow's logic, and 7 that the preview command's files hold nothing that writes`), ...checks, ""],
  "draft-scan.txt": [...head("The scan of the draft for a credential or personal data"), ...scans, ""],
};

const user = userInfo().username.toLowerCase();
for (const [name, lines] of Object.entries(records)) {
  lines.push(result);
  const text = `${lines.join("\n")}\n`.split(REPO).join("[repo]");
  if (/\/Users\/|\/home\/|[A-Za-z]:\\Users\\/.test(text) || (user.length >= 3 && text.toLowerCase().includes(user))) {
    console.error(`defect-evidence: ${name} holds a home-folder path or this computer's user name. Nothing was saved.`);
    process.exit(1);
  }
  records[name] = text;
}
if (dry) {
  for (const [name, text] of Object.entries(records)) process.stdout.write(`\n=============== ${name} (trial: not saved) ===============\n${text}`);
} else if (code === "") {
  console.log("Nothing was saved: the run did not reach an approval.");
} else {
  mkdirSync(LOGS, { recursive: true });
  for (const [name, text] of Object.entries(records)) {
    writeFileSync(resolve(LOGS, name), text, "utf8");
    console.log(`Written: ${LOGS_NAME}/${name} (${text.split("\n").length - 1} lines)`);
  }
}
console.log(result);
process.exit(allWell ? 0 : 2);
