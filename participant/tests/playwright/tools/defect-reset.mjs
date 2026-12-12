/*
 * RESET. Puts the SIMULATED tracker back to its three made-up starting reports, so that a run can start clean.
 *
 *   node tools/defect-reset.mjs
 *
 * It copies demo-tracker/tracker.start.json over demo-tracker/tracker.json. It files nothing and approves nothing.
 */
import { copyFileSync, readFileSync } from "node:fs";

import { fingerprint, TRACKER, TRACKER_NAME, TRACKER_START, TRACKER_START_NAME } from "./defect-paths.mjs";
import { parseTracker } from "./defect-workflow.mjs";

const start = readFileSync(TRACKER_START, "utf8");
const reports = parseTracker(start).reports;
copyFileSync(TRACKER_START, TRACKER);
console.log(`RESET of the SIMULATED tracker: ${TRACKER_NAME} is now a copy of ${TRACKER_START_NAME}`);
console.log(`Fingerprint ${fingerprint(readFileSync(TRACKER, "utf8"))}   reports ${reports.length}: ${reports.map((one) => `${one.id} (${one.state})`).join(", ")}`);
