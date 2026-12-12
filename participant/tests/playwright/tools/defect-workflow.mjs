/*
 * The defect workflow of the playwright-defect-ticket quest: search a SIMULATED tracker for an existing report, show
 * a preview of what would be filed, and file it only when the code of that preview is given back.
 *
 * THE TRACKER IS SIMULATED. It is one file of made-up reports on this computer. This file uses no network.
 *
 * WHAT IS WRITTEN. The preview and approve commands write one thing only: a new report, added to the tracker by the
 * approve command, when the search found none and the preview's code was given. (The reset command is separate: it
 * puts the tracker back to its starting reports, with no approval, so that a recorded run can start clean.)
 *
 * IS IT THE SAME DEFECT? A report's KEY is made from three facts and nothing else: the name of the test that failed,
 * what it expected, and what it saw. Not the wording of the summary, not a date, not a run number, not a commit: those
 * change from one rerun of the same failure to the next. Two reports with the same key are the same defect.
 * Before the key is made, each fact is tidied in two ways: capital letters are read as small ones, and any run of
 * spaces is read as one space. Nothing else is forgiven. LIMITS: a fact with a full stop added, or with its label left
 * off, or the same fault reached through another test, gives another key and is not found. And two different faults
 * that show the same three facts give one key, so the second is reported as filed already.
 *
 * THE PREVIEW. preview() is given the tracker's text and gives back words, the report that would be created, and a
 * code. It writes nothing. The pause for a person is not in this file: it is in whatever runs the two commands.
 *
 * THE CODE. 16 characters, worked out from the exact report that would be created and the exact text of the tracker.
 * approve() works the preview out again and writes only if the code it is given is the code of the preview as it is
 * now. WHAT THE CODE IS FOR: it ties an approval to one preview against accident and ordinary change, such as a draft
 * edited since, a tracker that has moved on, or a mistyped or old code. WHAT IT IS NOT: a lock. It is not secret, and
 * whoever writes the draft could, with enough computing, make two different drafts that share a code.
 *
 * THE SCAN. Before any preview the draft is scanned, line by line, for:
 *   - characters that do not show on a screen, or change what a screen shows, and spaces at the end of a line.
 *     These are refused so that what a person reads in the preview is what would be filed;
 *   - the shape of an e-mail address, a home-folder path, a card or phone number;
 *   - the shape of a password, key or token: a name such as password, secret or token followed by a value, and
 *     several well-known token formats.
 * A finding refuses the preview, and names the kind and the line, never the text found.
 * WHAT THE SCAN CANNOT DO. It knows shapes. It cannot recognise a person's name, a customer's name, an address written
 * in words, or a secret written in a form not listed in SHAPES below. A person has to read the draft as well.
 */

import { createHash } from "node:crypto";

const sha = (text) => createHash("sha256").update(text).digest("hex");

// ---------------------------------------------------------------- the draft's three facts, and the key

const FACT_NAMES = ["test", "expected", "actual"];

/** Reads the three facts from the draft's "Facts for the tracker" block. Refuses a draft without all three. */
export function factsOf(draftText) {
  const block = /^```yaml\n([\s\S]*?)\n```$/m.exec(String(draftText));
  if (!block) throw new Error('The draft has no block of facts for the tracker: three lines, test, expected and actual, between ```yaml and ```.');
  const facts = {};
  for (const line of block[1].split("\n")) {
    if (line.trim() === "") continue;
    const read = /^([a-z]+):\s*"(.*)"\s*$/.exec(line);
    if (!read) throw new Error(`A line of the draft's facts cannot be read: it should be a name, a colon and a value in double quotes. The line: ${line}`);
    if (!FACT_NAMES.includes(read[1])) throw new Error(`The draft's facts hold "${read[1]}", which is not one of test, expected and actual.`);
    if (read[1] in facts) throw new Error(`The draft's facts give "${read[1]}" twice.`);
    facts[read[1]] = read[2];
  }
  for (const name of FACT_NAMES) {
    if (!(name in facts) || facts[name].trim() === "") throw new Error(`The draft's facts do not give "${name}". All three of test, expected and actual are needed.`);
  }
  return { test: facts.test, expected: facts.expected, actual: facts.actual };
}

/** A fact as it is compared: runs of spaces as one space, none at the ends, capital letters as small ones. */
const tidy = (fact) => String(fact ?? "").replace(/\s+/g, " ").trim().toLowerCase();

/** The key of a defect: 16 characters worked out from the three facts, tidied. */
export function keyOf(facts) {
  return sha(JSON.stringify(FACT_NAMES.map((name) => tidy(facts[name])))).slice(0, 16);
}

// ---------------------------------------------------------------- the tracker

const FORMAT = "gtq-simulated-tracker/1";
const LAST_NUMBER = 9999;

/** The one form the tracker file is written in. A file in any other form is refused. */
function written(tracker) {
  const reports = tracker.reports.map((one) => ({ id: one.id, state: one.state, key: one.key,
    facts: { test: one.facts.test, expected: one.facts.expected, actual: one.facts.actual }, title: one.title, body: one.body }));
  return `${JSON.stringify({ format: tracker.format, note: tracker.note, reports }, null, 2)}\n`;
}

/** Reads the tracker's text. Anything that is not a sound tracker, in the form this workflow writes, is refused. */
export function parseTracker(trackerText) {
  let read;
  try {
    read = JSON.parse(trackerText);
  } catch {
    throw new Error("The tracker file cannot be read as a tracker. Nothing was done, and it was not written over.");
  }
  if (read === null || typeof read !== "object" || read.format !== FORMAT || typeof read.note !== "string" || !Array.isArray(read.reports)) {
    throw new Error(`The tracker file is not a simulated tracker of the kind "${FORMAT}". Nothing was done, and it was not written over.`);
  }
  const seen = new Set();
  for (const one of read.reports) {
    const id = typeof one?.id === "string" ? one.id : "(a report whose number is not plain text)";
    const sound = one && typeof one.id === "string" && /^DEF-\d{4}$/.test(one.id) && (one.state === "open" || one.state === "closed")
      && typeof one.title === "string" && one.title.trim() !== "" && typeof one.body === "string"
      && one.facts && FACT_NAMES.every((name) => typeof one.facts[name] === "string");
    if (!sound) throw new Error(`Report ${id} in the tracker is not complete: it needs a number like DEF-0001, a state of open or closed, a title, a body and the three facts.`);
    if (one.key !== keyOf(one.facts)) throw new Error(`Report ${id} in the tracker has a key that does not belong to its facts.`);
    if (seen.has(one.id)) throw new Error(`The tracker holds two reports numbered ${id}.`);
    seen.add(one.id);
  }
  if (written(read) !== trackerText) {
    throw new Error("The tracker file is not exactly in the form this workflow writes: something in it is doubled, added, reordered or laid out differently. Nothing was done, and it was not written over.");
  }
  return read;
}

/** Every report in the tracker with this key. Open or closed. */
export function search(tracker, key) {
  return tracker.reports.filter((one) => one.key === key);
}

// ---------------------------------------------------------------- the scan of the draft

const SENSITIVE_NAME = "[A-Za-z0-9_-]*(?:pass(?:word|wd|phrase)|pwd|secret|token|api[_-]?key|access[_-]?key|session(?:id)?|cookie|authorization|credential)[A-Za-z0-9_-]*";
const SHAPES = [
  ["a character that does not show", /[\u0000-\u0009\u000b-\u001f\u007f-\u009f\u00a0\u00ad\u200b-\u200f\u2028-\u202f\u2060-\u206f\ufeff]/],
  ["spaces at the end of a line", / +$/],
  ["e-mail address", /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+/],
  ["home-folder path", /\/users\/[^\s/]|\/home\/[^\s/]|[a-z]:[\\/]users[\\/]|(?<![\w.])~\/|\/private\/var\/|\/var\/folders\//i],
  ["something shaped like a password, key or token", new RegExp([
    `${SENSITIVE_NAME}["'\`]?\\s*(?:[:=]|\\bis\\b|\\|)\\s*["'\`]?\\s*[^\\s"'\`|]{6,}`,
    "\\bBearer\\s+[A-Za-z0-9._~+/-]{8,}",
    "authorization[\"'`]?\\s*[:=]\\s*[A-Za-z]+\\s+[^\\s]{6,}",
    "\\bsk-[A-Za-z0-9_-]{16,}",
    "\\bgh[pousr]_[A-Za-z0-9]{16,}",
    "\\bgithub_pat_[A-Za-z0-9_]{16,}",
    "\\bAKIA[A-Z0-9]{12,}",
    "\\bxox[abprs]-[A-Za-z0-9-]{10,}",
    "\\beyJ[A-Za-z0-9_-]{8,}\\.eyJ[A-Za-z0-9_-]{8,}\\.",
    "-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "[a-z][a-z0-9+.-]*:\\/\\/[^\\s/:@]+:[^\\s/@]+@",
  ].join("|"), "i")],
  ["something shaped like a card or phone number", /(?<![\w.-])(?:\d[ -]?){12,18}\d(?!\w|\.\d)|(?<![\w.])\+?\(?\d{2,4}\)?[ -]\d{3,4}[ -]\d{3,4}(?!\w|\.\d)/],
];
const SECRET_KIND = SHAPES[4][0];
const NAME_THEN_NOTHING = new RegExp(`${SENSITIVE_NAME}["'\`]?\\s*[:=]\\s*$`, "i");

/** What the scan found in the draft: the kind and the line number of each. Never the text that was found. */
export function scan(draftText) {
  const found = [];
  const lines = String(draftText).split("\n");
  lines.forEach((line, index) => {
    for (const [kind, shape] of SHAPES) {
      if (shape.test(line)) found.push({ kind, line: index + 1 });
    }
    // A name such as "password:" with nothing after it, and the value alone on the next line.
    const alreadyFlagged = found.some((one) => one.line === index + 1 && one.kind === SECRET_KIND);
    if (!alreadyFlagged && NAME_THEN_NOTHING.test(line) && /^\s*[^\s]{6,}\s*$/.test(lines[index + 1] ?? "")) found.push({ kind: SECRET_KIND, line: index + 1 });
  });
  return found;
}

// ---------------------------------------------------------------- the preview

const titleOf = (draftText) => (/^#[ ]+(?:Defect draft:)?(.*)$/m.exec(draftText)?.[1] ?? "").trim();
const numberAfter = (tracker) => Math.max(0, ...tracker.reports.map((one) => Number(one.id.slice(4)))) + 1;
const indent = (text) => text.split("\n").map((line) => (line === "" ? "    |" : `    | ${line}`)).join("\n");

/**
 * Works out what would happen, and writes nothing. The outcome is one of:
 *   "refused"       the scan found something in the draft. Nothing can be filed until it is taken out.
 *   "existing"      the tracker already holds a report with these facts. It is pointed to. There is nothing to write.
 *   "would-create"  no such report. The report that would be created is shown, with the code of this preview.
 * It stops with an error if the tracker is not sound, the draft has no heading or facts, or the tracker is full.
 */
export function preview(draftText, trackerText) {
  const tracker = parseTracker(trackerText);
  const lines = [];

  const findings = scan(draftText);
  lines.push(`Scan of the draft for the shapes of a credential or of personal data, and for characters that do not show: ${findings.length === 0 ? "nothing found" : `${findings.length} finding(s)`}`);
  if (findings.length > 0) {
    for (const one of findings) lines.push(`  - ${one.kind}, on line ${one.line} of the draft`);
    lines.push("REFUSED. Nothing has been written. Take these out of the draft, then ask for a preview again.");
    return { outcome: "refused", code: null, key: null, existing: [], report: null, text: lines.join("\n") };
  }

  const title = titleOf(draftText);
  if (title === "") throw new Error("The draft has no heading to use as the report's title: its first heading should be a line such as '# Defect draft: What is wrong'.");
  const facts = factsOf(draftText);
  const key = keyOf(facts);
  const existing = search(tracker, key);
  lines.push(`Searched the tracker's ${tracker.reports.length} report(s) for the key ${key}`);
  lines.push(`  made from   test: "${facts.test}"   expected: "${facts.expected}"   actual: "${facts.actual}"`);
  lines.push(`Found: ${existing.length === 0 ? "none" : existing.map((one) => `${one.id} (${one.state})`).join(", ")}`);

  if (existing.length > 0) {
    for (const one of existing) {
      lines.push(`  ${one.id}  ${one.state}  "${one.title}"`);
      if (one.state === "closed") lines.push(`    ${one.id} is closed. The defect may have come back. A person should decide whether to reopen it. This workflow does not.`);
    }
    if (existing.length > 1) lines.push(`  The tracker holds ${existing.length} reports with these facts. That is a fault in the tracker's own contents, for a person to sort out.`);
    lines.push(`ALREADY FILED. Nothing has been written, and there is nothing to approve. The existing report: ${existing.map((one) => one.id).join(", ")}`);
    return { outcome: "existing", code: null, key, existing: existing.map((one) => one.id), report: null, text: lines.join("\n") };
  }

  const number = numberAfter(tracker);
  if (number > LAST_NUMBER) throw new Error(`The tracker has reached DEF-${LAST_NUMBER}, the last number it can hold. Nothing was done.`);
  const report = { id: `DEF-${String(number).padStart(4, "0")}`, state: "open", key, facts, title, body: draftText };
  const digest = sha(`${JSON.stringify(report)}\n${sha(trackerText)}`);
  const code = [0, 4, 8, 12].map((at) => digest.slice(at, at + 4)).join("-");
  lines.push("PREVIEW. Nothing has been written.");
  lines.push(`  Would create: ${report.id}  open  "${report.title}"`);
  lines.push(`  with the key ${key}, and this body (${draftText.replace(/\n$/, "").split("\n").length} lines, the draft as it is):`);
  lines.push(indent(draftText.replace(/\n$/, "")));
  lines.push(`To approve this preview, give the code: ${code}`);
  return { outcome: "would-create", code, key, existing: [], report, text: lines.join("\n") };
}

// ---------------------------------------------------------------- the approval

/**
 * Files the report, if the code is the code of the preview as it is now. It works the preview out again first, so the
 * search is made again on the tracker text it is given. Gives back the tracker's text: new if a report was written,
 * and the very text it was given if not.
 */
export function approve(draftText, trackerText, code) {
  const shown = preview(draftText, trackerText);
  if (shown.outcome === "refused") return { outcome: "refused", trackerText, text: shown.text };
  if (shown.outcome === "existing") {
    return { outcome: "existing", trackerText, text: `${shown.text}\nNOT WRITTEN AGAIN. The defect is in the tracker already, so the approval had nothing to do.` };
  }
  const given = typeof code === "string" ? code.trim() : "";
  if (given === "") {
    return { outcome: "refused", trackerText, text: "REFUSED. No approval code was given. Nothing has been written. Ask for a preview, read it, and approve with the code it gives." };
  }
  if (given !== shown.code) {
    return {
      outcome: "refused",
      trackerText,
      text: `REFUSED. The code ${given} is not the code of the preview as it is now. Nothing has been written.\nThe draft or the tracker has changed since that code was given, or the code was mistyped. Ask for a new preview and read it again.`,
    };
  }
  const tracker = parseTracker(trackerText);
  return {
    outcome: "written",
    trackerText: written({ ...tracker, reports: [...tracker.reports, shown.report] }),
    id: shown.report.id,
    text: `APPROVED with the code ${given}, which is the code of the preview.\nSearched again before writing: none found.\nWRITTEN: ${shown.report.id}  open  "${shown.report.title}"   key ${shown.key}`,
  };
}
