/*
 * PREVIEW. Scans a draft, searches the SIMULATED tracker for a report of the same defect, and shows what would be
 * filed. It writes nothing.
 *
 *   node tools/defect-preview.mjs                                          the draft defect-draft.md
 *   node tools/defect-preview.mjs --draft defect-draft-ord-2005-demo.md    another draft, by file name
 *
 * THIS COMMAND DOES NOT WRITE. Neither this file nor the two it imports use anything that writes, renames or deletes
 * a file. tools/defect-check-no-write.mjs checks that by reading the three files: exactly which things they import,
 * and that no call known to write, run a program or use the network is in them. That check reads text. It would catch
 * a careless change, not a determined disguise, so the real assurance is that the three files are short enough to read.
 * The tracker's fingerprint is printed before and after as a second sign, for the tracker file only.
 *
 * Exit code: 0 would create a report, or one exists already. 1 stopped or refused.
 */
import { fingerprint, option, readDraft, readTracker, stop, TRACKER_NAME } from "./defect-paths.mjs";
import { preview } from "./defect-workflow.mjs";

const draft = readDraft(option("--draft"));
const before = readTracker();
console.log("PREVIEW of filing a defect in the SIMULATED tracker. Every report in it is made up.");
console.log(`Draft:   ${draft.name}   fingerprint ${fingerprint(draft.text)}`);
console.log(`Tracker: ${TRACKER_NAME}   fingerprint before ${fingerprint(before)}`);
console.log();
let shown;
try {
  shown = preview(draft.text, before);
} catch (error) {
  stop(error.message);
}
console.log(shown.text);
console.log();
const after = readTracker();
console.log(`Tracker fingerprint after ${fingerprint(after)}. Changed by this command: ${after === before ? "no" : "YES"}`);
process.exit(shown.outcome === "refused" || after !== before ? 1 : 0);
