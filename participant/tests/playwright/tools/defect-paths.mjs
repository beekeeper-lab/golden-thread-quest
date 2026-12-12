/*
 * Where the defect workflow's files are, and how they are read. Shared by the preview, approve and reset commands.
 * THIS FILE ONLY READS. It imports nothing that writes a file: tools/defect-check-no-write.mjs checks its imports.
 */
import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { basename, dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const TESTS = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const DRAFTS = resolve(TESTS, "..", "..", "context", "playwright");

// With --trial a command uses a second, scratch tracker, so that a trial run leaves the real one untouched.
const TRACKER_FILE = process.argv.includes("--trial") ? "tracker.trial.json" : "tracker.json";
export const TRACKER = resolve(TESTS, "demo-tracker", TRACKER_FILE);
export const TRACKER_START = resolve(TESTS, "demo-tracker", "tracker.start.json");
export const TRACKER_NAME = `participant/tests/playwright/demo-tracker/${TRACKER_FILE}`;
export const TRACKER_START_NAME = "participant/tests/playwright/demo-tracker/tracker.start.json";

/** The first 16 characters of the sha256 of a text: its fingerprint. */
export const fingerprint = (text) => createHash("sha256").update(text).digest("hex").slice(0, 16);

/** The value given after a flag such as --draft, or undefined. */
export function option(name) {
  const at = process.argv.indexOf(name);
  return at >= 0 ? process.argv[at + 1] : undefined;
}

/** Reads a draft by its file name. Only a .md file in participant/context/playwright can be named: never a path. */
export function readDraft(name = "defect-draft.md") {
  if (name !== basename(name) || !/^[a-z0-9-]+\.md$/.test(name)) stop(`"${name}" is not the name of a draft. Give a file name such as defect-draft.md, with no folder.`);
  const file = resolve(DRAFTS, name);
  if (!existsSync(file)) stop(`There is no draft named ${name} in participant/context/playwright.`);
  return { name: `participant/context/playwright/${name}`, text: readFileSync(file, "utf8") };
}

/** Reads the working tracker. Stops if there is none yet. */
export function readTracker() {
  if (!existsSync(TRACKER)) stop(`There is no tracker yet at ${TRACKER_NAME}. Make one from the starting reports: node tools/defect-reset.mjs`);
  return readFileSync(TRACKER, "utf8");
}

export function stop(message) {
  console.log(`STOPPED. ${message}`);
  process.exit(1);
}
