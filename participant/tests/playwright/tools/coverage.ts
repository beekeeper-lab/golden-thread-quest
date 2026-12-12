/*
 * Makes the coverage report of the made-up customer directory from the coverage data.
 *
 *   node tools/coverage.ts              reads participant/context/playwright/coverage-data.md and writes
 *                                       participant/context/playwright/coverage-report.md
 *   node tools/coverage.ts --print      prints the report and writes nothing
 *   node tools/coverage.ts --data FILE  reads another data file (the run record uses this for the second,
 *                                       separate set of results). With --data, the report is only ever printed.
 *
 * Node 22.18 or later. It runs no test and starts no application: it reads one Markdown file.
 *
 * WHAT IT REPORTS. Requirements, not lines or pages. One row for each, with exactly one class. No percentage.
 *
 * THE RULE, in this order. The first line that fits gives the class.
 *   A PART is one promise a requirement makes. A part COUNTS when at least one test is listed against it and
 *   every test listed against it passed in the latest run. One failed test, or one test that was not run, and
 *   the part does not count.
 *   A SAMPLE is a test that tries a promise on one case of several and so does not prove it. A sample never makes
 *   a part count. A sample that failed, or was not run, stops its part counting, and blocks "manual", like any test.
 *     1. covered     every part counts
 *     2. partial     some parts count and some do not
 *     3. manual      no part counts, no listed test failed, and a person checked every part and it passed
 *     4. uncovered   anything else
 *   A person's check never lifts a requirement to "covered". It is shown beside the part it was made on.
 *
 * MAP BY IDENTIFIER. Everything is joined by codes. The latest results carry, for each test, the requirement
 * code written in the test's own file. A test listed here against any other requirement is refused.
 *
 * WHAT IT REFUSES. If it does not understand the data, it stops, says why, and makes no report. Among others:
 *   a test that ran and is listed against no part of the requirement it names (a failure hidden by unlisting it);
 *   a requirement of the requirements file that the data leaves out or words differently;
 *   results whose recorded fingerprints no longer match the test file or the application on disk;
 *   a table it does not know, a table with no line of dashes, a code of the wrong shape, two codes that differ
 *   only in their zeros, and a manual record with no heading or with nothing written under it.
 *
 * WHAT IT CANNOT KNOW. Whether a requirement was split into the right parts, and whether a test listed against
 * a part really checks it. People decided those, one requirement at a time. The data file records them.
 * Nor who wrote the rows between the two marker lines: rows typed by hand look the same as rows a run wrote.
 */

import { createHash } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";

export type Result = "passed" | "failed";
export type Label = "covered" | "partial" | "manual" | "uncovered";

export interface Requirement { id: string; importance: string; text: string; origin: string }
export interface Part {
  id: string;
  requirement: string;
  promise: string;
  /** Tests that, read line by line, check this promise. Only these can make the part count. */
  tests: string[];
  /** Tests that try the promise on a sample and do not prove it. They never make the part count. */
  samples: string[];
  note: string;
}
const namedBy = (part: Part) => [...part.tests, ...part.samples];
export interface TestResult { test: string; source: string; result: Result }
export interface ManualRecord { id: string; parts: string[]; result: Result; account: string }
export interface Data {
  requirements: Requirement[];
  parts: Part[];
  results: TestResult[];
  manual: ManualRecord[];
  /** What the results section says about the run its results came from. */
  about?: string[];
}
export interface Row {
  id: string;
  label: Label;
  /** The tests listed against this requirement's parts, in code order, each with its result or "not run". */
  tests: { test: string; result: Result | "not run" }[];
  /** Why it is not "covered". Empty for a covered requirement. */
  reasons: string[];
  /** The manual records made on any part of this requirement. */
  records: string[];
  notes: string[];
}

const LABELS: Label[] = ["covered", "partial", "manual", "uncovered"];

/** Code order: DIR-2 before DIR-10, and DIR-01.a before DIR-01.b. Never the order of the file. */
function byCode(a: string, b: string): number {
  const pieces = (code: string) => code.split(/(\d+)/).map((piece) => (/^\d+$/.test(piece) ? Number(piece) : piece));
  const [left, right] = [pieces(a), pieces(b)];
  for (let index = 0; index < Math.max(left.length, right.length); index += 1) {
    const [l, r] = [left[index], right[index]];
    if (l === r) continue;
    if (l === undefined) return -1;
    if (r === undefined) return 1;
    if (typeof l === "number" && typeof r === "number") return l - r;
    return String(l) < String(r) ? -1 : 1;
  }
  return 0;
}
const sorted = (codes: Iterable<string>) => [...new Set(codes)].sort(byCode);
const repeated = (codes: string[]) => sorted(codes.filter((code, index) => codes.indexOf(code) !== index));

/** Every problem with the data, in words. An empty list means the data can be reported on. */
export function problems(data: Data): string[] {
  const found: string[] = [];
  const requirementIds = new Set(data.requirements.map((one) => one.id));
  const partIds = new Set(data.parts.map((one) => one.id));

  for (const id of repeated(data.requirements.map((one) => one.id))) found.push(`Requirement ${id} is listed more than once.`);
  for (const id of repeated(data.parts.map((one) => one.id))) found.push(`Part ${id} is listed more than once.`);
  for (const id of repeated(data.results.map((one) => one.test))) found.push(`Test ${id} has more than one result.`);
  for (const id of repeated(data.manual.map((one) => one.id))) found.push(`Manual record ${id} is listed more than once.`);

  if (data.requirements.length === 0) found.push("The data lists no requirement, so there is nothing to report on.");
  const alike = (kind: string, codes: Iterable<string>) => {
    const seen = new Map<string, string>();
    for (const code of sorted(codes)) {
      const plain = code.replace(/\d+/g, (digits) => String(Number(digits)));
      const other = seen.get(plain);
      if (other !== undefined) found.push(`${kind} ${other} and ${code} differ only in their zeros. One of them is a slip.`);
      else seen.set(plain, code);
    }
  };
  alike("Requirements", data.requirements.map((one) => one.id));
  alike("Parts", data.parts.map((one) => one.id));
  alike("Tests", [...data.parts.flatMap(namedBy), ...data.results.map((one) => one.test)]);
  alike("Manual records", data.manual.map((one) => one.id));

  for (const part of data.parts) {
    if (!requirementIds.has(part.requirement)) found.push(`Part ${part.id} belongs to ${part.requirement}, which is not a listed requirement.`);
    for (const id of repeated(part.tests)) found.push(`Part ${part.id} lists test ${id} more than once.`);
    for (const id of repeated(part.samples)) found.push(`Part ${part.id} lists test ${id} more than once as a sample.`);
    for (const id of sorted(part.tests.filter((test) => part.samples.includes(test)))) found.push(`Part ${part.id} lists test ${id} both as a test and as a sample. It is one or the other.`);
  }
  for (const requirement of data.requirements) {
    if (!data.parts.some((part) => part.requirement === requirement.id)) found.push(`Requirement ${requirement.id} has no part.`);
  }

  const sourceOf = new Map(data.results.map((one) => [one.test, one.source]));
  for (const part of data.parts) {
    for (const test of namedBy(part)) {
      const source = sourceOf.get(test);
      if (source !== undefined && source !== part.requirement) {
        found.push(`Test ${test} is listed against ${part.id}, but its own file names ${source} as its requirement, not ${part.requirement}.`);
      }
    }
  }
  // Every test that ran must be listed somewhere under the requirement it names. Otherwise a failing test could be
  // hidden by taking its code out of the parts table, and its requirement would come out covered.
  for (const one of data.results) {
    if (!requirementIds.has(one.source)) {
      found.push(`Test ${one.test} ran and names ${one.source}, which is not a listed requirement.`);
    } else if (!data.parts.some((part) => part.requirement === one.source && namedBy(part).includes(one.test))) {
      found.push(`Test ${one.test} ran and names ${one.source}, but it is not listed against any part of ${one.source}.`);
    }
  }
  for (const record of data.manual) {
    if (record.parts.length === 0) found.push(`Manual record ${record.id} names no part.`);
    if (record.account.trim() === "") found.push(`Manual record ${record.id} does not say what was done and seen.`);
    for (const part of record.parts) {
      if (!partIds.has(part)) found.push(`Manual record ${record.id} names part ${part}, which does not exist.`);
    }
  }
  return found;
}

/**
 * Problems that show only when the data is held against the files it speaks of:
 *   - the requirements file: each of its requirements that is not withdrawn must be in the data, in the same words;
 *   - the files the results came from: each must still have the fingerprint recorded with the results, so that a
 *     result is never reported for a test file or an application that has changed since the tests were run;
 *   - each manual record must have its own heading, with something written under it, for the report to link to.
 * fingerprintOf gives the fingerprint of a file named from the top of the repository, or null if it is not there.
 */
export function sourceProblems(dataText: string, data: Data, requirementsText: string | null, fingerprintOf: (path: string) => string | null): string[] {
  const found: string[] = [];

  if (requirementsText === null) found.push("The requirements file could not be read, so the data cannot be held against it.");
  else {
    const tables = tablesIn(requirementsText);
    const original = tables.filter((table) => table.header.join("|") === "ID|Importance|Requirement").flatMap((table) => table.lines.slice(2).map(cells));
    const withdrawn = new Set(tables.filter((table) => table.header[0] === "ID" && table.header.length === 2).flatMap((table) => table.lines.slice(2).map((line) => cells(line)[0])));
    if (original.length === 0) found.push("The requirements file has no table of requirements.");
    const inData = new Map(data.requirements.map((one) => [one.id, one]));
    const inFile = new Set(original.map(([id]) => id));
    for (const [id, importance, said] of original) {
      const mine = inData.get(id);
      if (mine === undefined) found.push(`Requirement ${id} is in the requirements file and is left out of the data. An uncovered requirement is listed, not left out.`);
      else if (mine.text !== said || mine.importance !== importance) found.push(`Requirement ${id} is worded or weighted differently here than in the requirements file.`);
    }
    for (const one of data.requirements) {
      if (withdrawn.has(one.id)) found.push(`Requirement ${one.id} is withdrawn in the requirements file and is listed here as if it were not.`);
      else if (!inFile.has(one.id) && one.origin === "the requirements file") found.push(`Requirement ${one.id} gives the requirements file as its origin, and is not in it.`);
    }
  }

  if (data.results.length > 0) {
    const named = new Map<string, { path: string; recorded: string }>();
    for (const line of data.about ?? []) {
      const read = /^- (Run against|Test file): `([^`]+)` \(sha256, first 16 characters: `([0-9a-f]+)`\)$/.exec(line);
      if (read) named.set(read[1], { path: read[2], recorded: read[3] });
    }
    for (const which of ["Run against", "Test file"]) {
      const one = named.get(which);
      if (one === undefined) {
        found.push(`The results carry no fingerprint of the file on their "${which}" line, so nothing shows they are results of the files as they are now.`);
        continue;
      }
      const now = fingerprintOf(one.path);
      if (now === null) found.push(`${one.path}, which the results say they came from, cannot be found.`);
      else if (now !== one.recorded) found.push(`${one.path} has changed since the tests were run (recorded ${one.recorded}, now ${now}). Its results are of another file. Run the tests again.`);
    }
  }

  const lines = dataText.split("\n");
  for (const record of data.manual) {
    const at = lines.findIndex((line) => line.trim() === `### ${record.id}`);
    if (at === -1) {
      found.push(`Manual record ${record.id} has no heading "### ${record.id}" for the report to link to.`);
      continue;
    }
    const next = lines.findIndex((line, index) => index > at && line.startsWith("#"));
    const under = lines.slice(at + 1, next === -1 ? lines.length : next).filter((line) => line.trim() !== "" && !line.trim().startsWith("<!--"));
    if (under.length === 0) found.push(`Manual record ${record.id} has a heading with nothing written under it.`);
  }
  return found;
}

/** One row per requirement, in code order. */
export function classify(data: Data): Row[] {
  const resultOf = new Map<string, Result>(data.results.map((one) => [one.test, one.result]));
  const latest = (test: string): Result | "not run" => resultOf.get(test) ?? "not run";

  return [...data.requirements].sort((a, b) => byCode(a.id, b.id)).map((requirement) => {
    const parts = data.parts.filter((part) => part.requirement === requirement.id).sort((a, b) => byCode(a.id, b.id));
    const records = data.manual.filter((record) => record.parts.some((part) => parts.some((one) => one.id === part))).sort((a, b) => byCode(a.id, b.id));

    // A sampling test can never make a part count. But one that failed, or was not run, stops it counting.
    const counts = (part: Part) => part.tests.length > 0 && namedBy(part).every((test) => latest(test) === "passed");
    const failedTests = (part: Part) => sorted(namedBy(part).filter((test) => latest(test) === "failed"));
    const checksOf = (part: Part, result: Result) => records.filter((record) => record.result === result && record.parts.includes(part.id)).map((record) => record.id);

    const counting = parts.filter(counts);
    const anyTestFailed = parts.some((part) => failedTests(part).length > 0);
    const personPassedAll = parts.length > 0 && parts.every((part) => checksOf(part, "passed").length > 0 && checksOf(part, "failed").length === 0);

    let label: Label;
    if (parts.length > 0 && counting.length === parts.length) label = "covered";
    else if (counting.length > 0) label = "partial";
    else if (!anyTestFailed && personPassedAll) label = "manual";
    else label = "uncovered";

    const reasons: string[] = [];
    for (const part of parts) {
      if (counts(part)) continue;
      const said: string[] = [];
      if (namedBy(part).length === 0) said.push("has no automated test.");
      for (const test of sorted(part.tests)) {
        if (latest(test) === "failed") said.push(`${test} failed.`);
        if (latest(test) === "not run") said.push(`${test} was not run.`);
      }
      if (part.samples.length > 0) {
        const each = sorted(part.samples).map((test) => `${test}, which ${latest(test) === "not run" ? "was not run" : latest(test)}`);
        said.push(`${part.tests.length === 0 ? "is" : "It is also"} tried on a sample by ${each.join(", and by ")}. That does not prove it.`);
      }
      const passed = checksOf(part, "passed");
      const failed = checksOf(part, "failed");
      if (passed.length > 0) said.push(`A person checked it and it passed: ${passed.join(", ")}.`);
      if (failed.length > 0) said.push(`A person checked it and it failed: ${failed.join(", ")}.`);
      reasons.push(`${part.id} (${part.promise}) ${said.join(" ")}`);
    }

    return {
      id: requirement.id,
      label,
      tests: sorted(parts.flatMap(namedBy)).map((test) => ({ test, result: latest(test) })),
      reasons,
      records: records.map((record) => record.id),
      notes: parts.filter((part) => part.note !== "").map((part) => `${part.id}: ${part.note}`),
    };
  });
}

// ---------------------------------------------------------------- reading the Markdown

/** A run of lines that each start with a bar. The first is taken as the headings. */
interface Table { header: string[]; lines: string[] }

const cells = (line: string) => line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((cell) => cell.trim());

function tablesIn(text: string): Table[] {
  const tables: Table[] = [];
  let lines: string[] = [];
  const close = () => {
    if (lines.length > 0) tables.push({ header: cells(lines[0]), lines });
    lines = [];
  };
  for (const line of text.split("\n")) {
    if (line.trim().startsWith("|")) lines.push(line);
    else close();
  }
  close();
  return tables;
}

/** The tables the data file may hold. Anything else that looks like a table is refused, not passed over. */
const KNOWN_TABLES = [
  ["Section", "Who writes it"],
  ["ID", "Importance", "Requirement", "Origin"],
  ["ID", "Why it is not in the table above"],
  ["Part", "Promise", "Tests", "Samples", "Note"],
  ["Test", "Source", "Result"],
  ["Record", "Parts", "Result", "What was done and seen"],
].map((header) => header.join("|"));

/** Every table must be one the script knows, and must have its line of dashes. Otherwise a row is lost unseen. */
function refuseOddTables(text: string): void {
  for (const table of tablesIn(text)) {
    const shown = table.header.join(" | ");
    if (!KNOWN_TABLES.includes(table.header.join("|"))) {
      throw new Error(`There is a table the script does not know, beginning "${shown}". If it is the rest of a table that a blank line has broken in two, take the blank line out.`);
    }
    if (table.lines.length < 2 || !cells(table.lines[1]).every((cell) => /^:?-{3,}:?$/.test(cell))) {
      throw new Error(`The table headed "${shown}" has no line of dashes under its headings.`);
    }
  }
}

function tableWith(text: string, header: string[], needed: boolean): string[][] {
  const fits = tablesIn(text).filter((table) => table.header.join("|") === header.join("|"));
  if (fits.length > 1) throw new Error(`There is more than one table headed "${header.join(" | ")}".`);
  if (fits.length === 0 && needed) throw new Error(`There is no table headed "${header.join(" | ")}".`);
  const rows = (fits[0]?.lines.slice(2) ?? []).map(cells);
  for (const row of rows) {
    if (row.length !== header.length) throw new Error(`A row under "${header.join(" | ")}" has ${row.length} cells, not ${header.length}: ${row.join(" | ")}`);
  }
  return rows;
}

/** The shape of a code: capitals, a dash, then a number, with or without capitals before it. DIR-04, DIR-T07, MAN-01. */
const CODE = /^[A-Z]+-[A-Z]*\d+$/;
const PART_CODE = /^[A-Z]+-[A-Z]*\d+\.[a-z]$/;
function codeOf(word: string, shape: RegExp, where: string): string {
  if (!shape.test(word)) throw new Error(`"${word}", ${where}, does not have the shape of a code.`);
  return word;
}
/** A cell that lists codes with commas between them. A cell that lists nothing says exactly "none". */
function listOf(cell: string, shape: RegExp, where: string, mayBeNone: boolean): string[] {
  if (cell === "none" && mayBeNone) return [];
  return cell.split(",").map((one) => codeOf(one.trim(), shape, where));
}
function resultOf(word: string, where: string): Result {
  if (word !== "passed" && word !== "failed") throw new Error(`${where} has the result "${word}". Only "passed" and "failed" are results.`);
  return word;
}

/** Reads the four sections out of the text of coverage-data.md. */
export function parseData(text: string): Data {
  const begin = "<!-- results:begin -->";
  const end = "<!-- results:end -->";
  const [from, to] = [text.indexOf(begin), text.indexOf(end)];
  if (from === -1 || to === -1 || to < from) throw new Error("The two marker lines of the results section are missing or out of order.");
  if (text.indexOf(begin, from + 1) !== -1 || text.indexOf(end, to + 1) !== -1) throw new Error("A marker line of the results section appears twice.");
  const inside = text.slice(from + begin.length, to);
  const outside = text.slice(0, from) + text.slice(to + end.length);

  refuseOddTables(text);

  const requirements = tableWith(outside, ["ID", "Importance", "Requirement", "Origin"], true).map(([id, importance, said, origin]) => ({
    id: codeOf(id, CODE, "in the ID column of the requirements"),
    importance,
    text: said,
    origin,
  }));
  const parts = tableWith(outside, ["Part", "Promise", "Tests", "Samples", "Note"], true).map(([id, promise, tests, samples, note]) => {
    codeOf(id, PART_CODE, "in the Part column (a requirement's code, a full stop and one small letter)");
    return { id, requirement: id.slice(0, id.lastIndexOf(".")), promise, tests: listOf(tests, CODE, `in the Tests cell of part ${id}`, true), samples: listOf(samples, CODE, `in the Samples cell of part ${id}`, true), note };
  });
  if (tablesIn(outside).some((table) => table.header.join("|") === "Test|Source|Result")) throw new Error("There is a table of results outside the two marker lines.");
  const results = tableWith(inside, ["Test", "Source", "Result"], false).map(([test, source, word]) => ({
    test: codeOf(test, CODE, "in the Test column of the results"),
    source: codeOf(source, CODE, `given as the source of test ${test}`),
    result: resultOf(word, `Test ${test}`),
  }));
  const manual = tableWith(outside, ["Record", "Parts", "Result", "What was done and seen"], false).map(([id, named, word, account]) => ({
    id: codeOf(id, CODE, "in the Record column"),
    parts: listOf(named, PART_CODE, `in the Parts cell of manual record ${id}`, false),
    result: resultOf(word, `Manual record ${id}`),
    account,
  }));
  const about = inside.split("\n").map((line) => line.trim()).filter((line) => line !== "" && !line.startsWith("|"));
  return { requirements, parts, results, manual, about };
}

// ---------------------------------------------------------------- writing the report

const DATA_NAME = "coverage-data.md";
const REQUIREMENTS_NAME = "directory-requirements.md";
const cell = (said: string) => said.replace(/\|/g, "/");

/** The whole report, as Markdown. Nothing in it depends on the day, the clock or the order of the data. */
export function render(data: Data, fingerprint: string, from = `\`participant/context/playwright/${DATA_NAME}\``): string {
  const rows = classify(data);
  const requirement = new Map(data.requirements.map((one) => [one.id, one]));
  const out: string[] = [];

  out.push("# Coverage report: the made-up customer directory", "");
  out.push("**Generated. Do not edit this file.** Change the data, then make the report again with `node tools/coverage.ts`", "in `participant/tests/playwright`.", "");
  out.push(`Made by \`participant/tests/playwright/tools/coverage.ts\` from ${from}`);
  out.push(`(sha256, first 16 characters: \`${fingerprint}\`). It ran no test: it read the latest results recorded in that file.`, "");
  out.push("This is coverage of requirements, not of lines or pages. There is no single number here, on purpose:", "one number would hide which requirement has the gap.", "");

  out.push("## Summary", "");
  out.push("| Class | How many requirements | Which |", "|---|---|---|");
  for (const label of LABELS) {
    const which = rows.filter((row) => row.label === label).map((row) => row.id);
    out.push(`| ${label} | ${which.length} | ${which.join(", ") || "none"} |`);
  }
  out.push(`| all | ${rows.length} | |`, "");

  out.push("## The test results it used", "");
  if (data.results.length === 0) out.push("No test result is recorded in the data. Every listed test counts as not run.", "");
  else {
    for (const line of data.about ?? []) out.push(line);
    const passed = data.results.filter((one) => one.result === "passed").length;
    out.push("", `Results recorded: ${data.results.length}. Passed: ${passed}. Failed: ${data.results.length - passed}.`, "");
  }

  out.push("## One row per requirement", "");
  out.push("| Requirement | Importance | What it says | Class | Tests listed, and the latest result of each | Why it is not covered | Manual record |");
  out.push("|---|---|---|---|---|---|---|");
  for (const row of rows) {
    const about = requirement.get(row.id)!;
    const tests = row.tests.map((one) => `${one.test} ${one.result}`).join(", ") || "none";
    const records = row.records.map((id) => `[${id}](${DATA_NAME}#${id.toLowerCase()})`).join(", ");
    out.push(`| ${row.id} | ${cell(about.importance)} | ${cell(about.text)} | **${row.label}** | ${tests} | ${cell(row.reasons.join(" ")) || ""} | ${records} |`);
  }
  out.push("");

  out.push("## Notes on what the tests do not try", "");
  out.push("A note says what the tests do not try: a gap in a part, or a limit on a test that is listed. It does not change the class.", "");
  const notes = rows.flatMap((row) => row.notes);
  if (notes.length === 0) out.push("None.", "");
  else {
    out.push("| Part | Note |", "|---|---|");
    for (const note of notes) out.push(`| ${note.slice(0, note.indexOf(":"))} | ${cell(note.slice(note.indexOf(":") + 2))} |`);
    out.push("");
  }

  out.push("## How a class is decided", "");
  out.push("A part is one promise a requirement makes. A part counts when at least one test is listed against it and every", "test listed against it passed. A failed test, or a test that was not run, means the part does not count.", "");
  out.push("A test that tries a promise on a sample, one customer of several, say, is shown as a sample. A sample never", "makes a part count. A sample that failed, or was not run, stops its part counting, like any other test.", "");
  out.push("| In this order | Class |", "|---|---|");
  out.push("| Every part counts | covered |");
  out.push("| Some parts count and some do not | partial |");
  out.push("| No part counts, no listed test failed, and a person checked every part and it passed | manual |");
  out.push("| Anything else | uncovered |", "");
  out.push("A test is listed against a requirement only if the test's own file names that requirement by its code.", "");
  return out.join("\n");
}

// ---------------------------------------------------------------- the command

function main(args: string[]): number {
  const context = resolve(dirname(fileURLToPath(import.meta.url)), "../../../context/playwright");
  const dataAt = args.indexOf("--data");
  const dataFile = dataAt === -1 ? resolve(context, DATA_NAME) : resolve(args[dataAt + 1] ?? "");
  const print = args.includes("--print") || dataAt !== -1;
  try {
    const text = readFileSync(dataFile, "utf8");
    const data = parseData(text);
    const repo = resolve(context, "../../..");
    const read = (file: string) => (existsSync(file) ? readFileSync(file) : null);
    const fingerprintOf = (path: string) => {
      const file = resolve(repo, path);
      // Only files of this repository are looked at, whatever path the data file names.
      const bytes = file.startsWith(repo + sep) ? read(file) : null;
      return bytes === null ? null : createHash("sha256").update(bytes).digest("hex").slice(0, 16);
    };
    const found = [...problems(data), ...sourceProblems(text, data, read(resolve(context, REQUIREMENTS_NAME))?.toString("utf8") ?? null, fingerprintOf)];
    if (found.length > 0) {
      console.error(`coverage: the data has ${found.length} problem(s). No report was made.`);
      for (const one of found) console.error(`  - ${one}`);
      return 1;
    }
    const report = render(data, createHash("sha256").update(text).digest("hex").slice(0, 16), dataAt === -1 ? undefined : "another data file, given with --data");
    if (print) process.stdout.write(report);
    else {
      writeFileSync(resolve(context, "coverage-report.md"), report, "utf8");
      console.log(`coverage: wrote participant/context/playwright/coverage-report.md (${classify(data).length} requirements).`);
    }
    return 0;
  } catch (error) {
    console.error(`coverage: ${(error as Error).message} No report was made.`);
    return 1;
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) process.exit(main(process.argv.slice(2)));
