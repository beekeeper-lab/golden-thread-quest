/*
 * APPROVE. Files the draft in the SIMULATED tracker, if the code given is the code of the preview as it is now.
 *
 *   node tools/defect-approve.mjs --code 1a2b-3c4d-5e6f-7a8b
 *   node tools/defect-approve.mjs --code 1a2b-3c4d-5e6f-7a8b --draft defect-draft.md
 *
 * The code comes from node tools/defect-preview.mjs, and is meant to be typed by a person who has read that preview.
 * This command works the code out for itself in order to compare, and never prints the code it expected.
 *
 * It searches the tracker again before writing. What it writes is the tracker file, with one new report added and
 * the rest as it was, by way of a file named tracker.json.new that it then renames. Just before that it reads the
 * tracker once more, and refuses if it has changed since the search. LIMIT: that narrows the gap in which two
 * approvals at the same moment could overwrite one another. It does not close it: a file has no lock.
 * The tracker's fingerprint is printed before and after.
 *
 * Exit code: 0 written, or already filed. 1 refused or stopped.
 */
import { renameSync, writeFileSync } from "node:fs";

import { fingerprint, option, readDraft, readTracker, stop, TRACKER, TRACKER_NAME } from "./defect-paths.mjs";
import { approve, parseTracker } from "./defect-workflow.mjs";

const draft = readDraft(option("--draft"));
const code = option("--code");
const before = readTracker();
console.log("APPROVAL of filing a defect in the SIMULATED tracker. Every report in it is made up.");
console.log(`Draft:   ${draft.name}   fingerprint ${fingerprint(draft.text)}`);
console.log(`Tracker: ${TRACKER_NAME}   fingerprint before ${fingerprint(before)}   reports ${countOf(before)}`);
console.log(`Code given: ${typeof code === "string" && code.trim() !== "" && !code.startsWith("--") ? code.trim() : "(none)"}`);
console.log();
let done;
try {
  done = approve(draft.text, before, typeof code === "string" && !code.startsWith("--") ? code : "");
} catch (error) {
  stop(error.message);
}
if (done.outcome === "written" && readTracker() !== before) {
  done = { outcome: "refused", text: "REFUSED. The tracker changed while this approval was being worked out. Nothing has been written. Ask for a new preview and read it again." };
}
if (done.outcome === "written") {
  writeFileSync(`${TRACKER}.new`, done.trackerText, "utf8");
  renameSync(`${TRACKER}.new`, TRACKER);
}
console.log(done.text);
console.log();
const after = readTracker();
console.log(`Tracker fingerprint after ${fingerprint(after)}   reports ${countOf(after)}. Changed by this command: ${after === before ? "no" : "yes"}`);
process.exit(done.outcome === "refused" ? 1 : 0);

function countOf(text) {
  try {
    return parseTracker(text).reports.length;
  } catch {
    return "(unreadable)";
  }
}
