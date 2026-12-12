/*
 * Checks of the labelling logic in tools/coverage.ts, on tiny made-up cases whose answers were agreed by hand.
 *
 *   node --test tools/coverage-logic-check.ts          (from participant/tests/playwright)
 *
 * It starts no application and runs no Playwright test. The requirement and test codes here (R-1, T-1) are
 * invented for the cases and are not the directory's.
 *
 * The file is not named *.spec.ts or *.test.ts, so that no Playwright settings file picks it up as a browser test.
 */

import assert from "node:assert/strict";
import { test } from "node:test";
import { classify, parseData, problems, render, sourceProblems } from "./coverage.ts";
import type { Data, ManualRecord, Part, Result, TestResult } from "./coverage.ts";

// ---------------------------------------------------------------- small builders

const part = (id: string, tests: string[] = [], note = "", samples: string[] = []): Part => ({
  id,
  requirement: id.split(".")[0],
  promise: `promise ${id}`,
  tests,
  samples,
  note,
});
const result = (testCode: string, source: string, outcome: Result): TestResult => ({ test: testCode, source, result: outcome });
const record = (id: string, parts: string[], outcome: Result): ManualRecord => ({ id, parts, result: outcome, account: "what was done" });

function data(parts: Part[], results: TestResult[] = [], manual: ManualRecord[] = []): Data {
  const ids = [...new Set(parts.map((one) => one.requirement))];
  return {
    requirements: ids.map((id) => ({ id, importance: "must", text: `requirement ${id}`, origin: "made up" })),
    parts,
    results,
    manual,
  };
}
const only = (given: Data) => {
  const rows = classify(given);
  assert.equal(rows.length, 1, "this case has one requirement");
  return rows[0];
};

// ---------------------------------------------------------------- the four labels

test("01 every part has a test and every test passed: covered, with no reason", () => {
  const row = only(data([part("R-1.a", ["T-1"]), part("R-1.b", ["T-2"])], [result("T-1", "R-1", "passed"), result("T-2", "R-1", "passed")]));
  assert.equal(row.label, "covered");
  assert.deepEqual(row.reasons, []);
});

test("02 one part has no test: partial, and the reason names that part", () => {
  const row = only(data([part("R-1.a", ["T-1"]), part("R-1.b")], [result("T-1", "R-1", "passed")]));
  assert.equal(row.label, "partial");
  assert.equal(row.reasons.length, 1);
  assert.match(row.reasons[0], /R-1\.b/);
  assert.match(row.reasons[0], /promise R-1\.b/);
});

test("03 no part has a test and no person checked: uncovered, and every part is named", () => {
  const row = only(data([part("R-1.a"), part("R-1.b")]));
  assert.equal(row.label, "uncovered");
  assert.match(row.reasons.join(" "), /R-1\.a/);
  assert.match(row.reasons.join(" "), /R-1\.b/);
});

test("04 no automation, and a person checked every part and it passed: manual, naming the record", () => {
  const row = only(data([part("R-1.a"), part("R-1.b")], [], [record("MAN-1", ["R-1.a", "R-1.b"], "passed")]));
  assert.equal(row.label, "manual");
  assert.deepEqual(row.records, ["MAN-1"]);
});

// ---------------------------------------------------------------- a failing test is never coverage (criterion 6)

test("05 the only test failed: uncovered, and the reason names the failed test", () => {
  const row = only(data([part("R-1.a", ["T-1"])], [result("T-1", "R-1", "failed")]));
  assert.equal(row.label, "uncovered");
  assert.match(row.reasons.join(" "), /T-1/);
  assert.match(row.reasons.join(" "), /failed/);
});

test("06 two parts, the test of one failed: partial, and the reason names the failed test", () => {
  const row = only(data([part("R-1.a", ["T-1"]), part("R-1.b", ["T-2"])], [result("T-1", "R-1", "passed"), result("T-2", "R-1", "failed")]));
  assert.equal(row.label, "partial");
  assert.match(row.reasons.join(" "), /R-1\.b/);
  assert.match(row.reasons.join(" "), /T-2/);
});

test("07 a part has two tests, one passed and one failed: that part does not count", () => {
  const row = only(data([part("R-1.a", ["T-1", "T-2"])], [result("T-1", "R-1", "passed"), result("T-2", "R-1", "failed")]));
  assert.notEqual(row.label, "covered");
  assert.equal(row.label, "uncovered");
  assert.match(row.reasons.join(" "), /T-2/);
});

test("08 a test is listed but has no result: it was not run, and that is not coverage", () => {
  const row = only(data([part("R-1.a", ["T-1"])], []));
  assert.equal(row.label, "uncovered");
  assert.match(row.reasons.join(" "), /T-1/);
  assert.match(row.reasons.join(" "), /not run/);
  assert.deepEqual(row.tests, [{ test: "T-1", result: "not run" }]);
});

// ---------------------------------------------------------------- manual checks

test("09 a person checked only some parts: uncovered, naming the parts nobody checked", () => {
  const row = only(data([part("R-1.a"), part("R-1.b")], [], [record("MAN-1", ["R-1.a"], "passed")]));
  assert.equal(row.label, "uncovered");
  assert.match(row.reasons.join(" "), /R-1\.b/);
});

test("10 a person checked every part and the check failed: uncovered, naming the record", () => {
  const row = only(data([part("R-1.a")], [], [record("MAN-1", ["R-1.a"], "failed")]));
  assert.equal(row.label, "uncovered");
  assert.match(row.reasons.join(" "), /MAN-1/);
});

test("11 one part automated and passing, the other checked by a person: partial, not covered, and the record is shown", () => {
  const row = only(data([part("R-1.a", ["T-1"]), part("R-1.b")], [result("T-1", "R-1", "passed")], [record("MAN-1", ["R-1.b"], "passed")]));
  assert.equal(row.label, "partial");
  assert.deepEqual(row.records, ["MAN-1"]);
  assert.match(row.reasons.join(" "), /R-1\.b/);
});

test("12 a test failed, and a person says every part passed: not manual, because the two disagree", () => {
  const row = only(data([part("R-1.a", ["T-1"])], [result("T-1", "R-1", "failed")], [record("MAN-1", ["R-1.a"], "passed")]));
  assert.equal(row.label, "uncovered");
  assert.match(row.reasons.join(" "), /T-1/);
});

// ---------------------------------------------------------------- one row each, none left out, same every time

test("13 every requirement gets exactly one row, in code order, and none is left out (criteria 1 and 4)", () => {
  const given = data(
    [part("R-10.a"), part("R-2.a", ["T-1"]), part("R-1.a", ["T-2"]), part("R-1.b")],
    [result("T-1", "R-2", "passed"), result("T-2", "R-1", "passed")],
  );
  const rows = classify(given);
  assert.deepEqual(rows.map((row) => row.id), ["R-1", "R-2", "R-10"]);
  assert.deepEqual(rows.map((row) => row.label), ["partial", "covered", "uncovered"]);
});

test("14 the same data gives the same report, character for character, whatever order the data is in (criterion 7)", () => {
  const parts = [part("R-1.a", ["T-1"]), part("R-2.a")];
  const results = [result("T-1", "R-1", "passed")];
  const first = render(data(parts, results), "abc");
  const again = render(data(parts, results), "abc");
  const shuffled = render(data([...parts].reverse(), results), "abc");
  assert.equal(first, again);
  assert.equal(first, shuffled);
  assert.doesNotMatch(first, /\d{4}-\d{2}-\d{2}/, "the report carries no date");
});

test("15 the report names every label's count, and lists the uncovered requirement", () => {
  const text = render(data([part("R-1.a", ["T-1"]), part("R-2.a")], [result("T-1", "R-1", "passed")]), "abc");
  assert.match(text, /\| R-1 \|/);
  assert.match(text, /\| R-2 \|/);
  assert.match(text, /\| covered \| 1 \| R-1 \|/);
  assert.match(text, /\| partial \| 0 \| none \|/);
  assert.match(text, /\| manual \| 0 \| none \|/);
  assert.match(text, /\| uncovered \| 1 \| R-2 \|/);
  assert.match(text, /\| all \| 2 \|/);
  assert.doesNotMatch(text, /%/, "no percentage: a gap must not hide behind one");
});

// ---------------------------------------------------------------- data that must be refused

test("16 a part that belongs to no listed requirement is a problem", () => {
  const given = data([part("R-1.a")]);
  given.parts.push(part("R-9.a"));
  assert.match(problems(given).join(" "), /R-9/);
});

test("17 a requirement with no part is a problem", () => {
  const given = data([part("R-1.a")]);
  given.requirements.push({ id: "R-2", importance: "must", text: "x", origin: "made up" });
  assert.match(problems(given).join(" "), /R-2/);
});

test("18 the same test with two results is a problem", () => {
  const given = data([part("R-1.a", ["T-1"])], [result("T-1", "R-1", "passed"), result("T-1", "R-1", "failed")]);
  assert.match(problems(given).join(" "), /T-1/);
});

test("19 a manual record that names a part that does not exist is a problem", () => {
  const given = data([part("R-1.a")], [], [record("MAN-1", ["R-1.z"], "passed")]);
  assert.match(problems(given).join(" "), /R-1\.z/);
});

test("20 a test listed against one requirement, whose own file names another, is a problem (map by identifier)", () => {
  const given = data([part("R-1.a", ["T-1"])], [result("T-1", "R-2", "passed")]);
  assert.match(problems(given).join(" "), /T-1/);
  assert.match(problems(given).join(" "), /R-2/);
});

test("25 a test that ran, and is listed against no part of the requirement it names, is a problem: a failure cannot be hidden by unlisting it", () => {
  // T-2 failed. Someone has taken it out of the parts table. Without this rule R-1 would come out covered.
  const given = data([part("R-1.a", ["T-1"])], [result("T-1", "R-1", "passed"), result("T-2", "R-1", "failed")]);
  assert.match(problems(given).join(" "), /T-2/);
  assert.match(problems(given).join(" "), /not listed/);
});

test("26 a test that ran and names a requirement that is not listed is a problem", () => {
  const given = data([part("R-1.a", ["T-1"])], [result("T-1", "R-1", "passed"), result("T-9", "R-9", "passed")]);
  assert.match(problems(given).join(" "), /T-9/);
  assert.match(problems(given).join(" "), /R-9/);
});

test("21 sound data has no problem", () => {
  assert.deepEqual(problems(data([part("R-1.a", ["T-1"])], [result("T-1", "R-1", "passed")])), []);
});

// ---------------------------------------------------------------- reading the Markdown

const SAMPLE = `# Sample

## 1. Requirements

| ID | Importance | Requirement | Origin |
|---|---|---|---|
| R-1 | must | First thing | made up |
| R-2 | could | Second thing | made up |

## 2. Parts

| Part | Promise | Tests | Samples | Note |
|---|---|---|---|---|
| R-1.a | Half of the first | T-1, T-2 | none | |
| R-1.b | Other half | none | T-1 | a note |
| R-2.a | All of the second | none | none | |

## 3. Test results

<!-- results:begin -->
| Test | Source | Result |
|---|---|---|
| T-1 | R-1 | passed |
| T-2 | R-1 | failed |
<!-- results:end -->

## 4. Manual check records

| Record | Parts | Result | What was done and seen |
|---|---|---|---|
| MAN-1 | R-2.a | passed | Looked at it |
`;

test("22 the four sections are read out of the Markdown", () => {
  const read = parseData(SAMPLE);
  assert.deepEqual(read.requirements.map((one) => one.id), ["R-1", "R-2"]);
  assert.deepEqual(read.parts.map((one) => [one.id, one.requirement, one.tests, one.samples, one.note]), [
    ["R-1.a", "R-1", ["T-1", "T-2"], [], ""],
    ["R-1.b", "R-1", [], ["T-1"], "a note"],
    ["R-2.a", "R-2", [], [], ""],
  ]);
  assert.deepEqual(read.results, [
    { test: "T-1", source: "R-1", result: "passed" },
    { test: "T-2", source: "R-1", result: "failed" },
  ]);
  assert.deepEqual(read.manual.map((one) => [one.id, one.parts, one.result]), [["MAN-1", ["R-2.a"], "passed"]]);
});

test("23 a result that is neither passed nor failed is refused when read", () => {
  assert.throws(() => parseData(SAMPLE.replace("| T-2 | R-1 | failed |", "| T-2 | R-1 | probably |")), /probably/);
});

test("24 sections with nothing recorded yet read as empty, not as an error", () => {
  const empty = SAMPLE.replace(/<!-- results:begin -->[\s\S]*<!-- results:end -->/, "<!-- results:begin -->\nNo run has been recorded yet.\n<!-- results:end -->")
    .replace(/\| Record[\s\S]*$/, "No manual check has been recorded yet.\n");
  const read = parseData(empty);
  assert.deepEqual(read.results, []);
  assert.deepEqual(read.manual, []);
});

// ---------------------------------------------------------------- the data file is read strictly

test("27 a table with no line of dashes under its headings is refused, not read one row short", () => {
  assert.throws(() => parseData(SAMPLE.replace("| Part | Promise | Tests | Samples | Note |\n|---|---|---|---|---|\n", "| Part | Promise | Tests | Samples | Note |\n")), /dashes/);
});

test("28 a table the script does not know, such as the tail of a table broken by a blank line, is refused", () => {
  assert.throws(() => parseData(SAMPLE.replace("| R-1.b | Other half | none | T-1 | a note |", "\n| R-1.b | Other half | none | T-1 | a note |")), /does not know/);
});

test("29 a code of the wrong shape is refused: a missing comma, or a word other than none", () => {
  assert.throws(() => parseData(SAMPLE.replace("| T-1, T-2 |", "| T-1 T-2 |")), /T-1 T-2/);
  assert.throws(() => parseData(SAMPLE.replace("| R-1.b | Other half | none |", "| R-1.b | Other half | n\/a |")), /n\/a/);
});

test("30 two codes that differ only in their zeros are a problem, for requirements and for tests", () => {
  const twoRequirements = data([part("R-1.a"), part("R-01.a")]);
  assert.match(problems(twoRequirements).join(" "), /R-1.*R-01|R-01.*R-1/);
  const twoTests = data([part("R-1.a", ["T-3"]), part("R-1.b", ["T-03"])], [result("T-03", "R-1", "passed")]);
  assert.match(problems(twoTests).join(" "), /T-3.*T-03|T-03.*T-3/);
});

test("31 data with no requirement at all is a problem, not an empty report", () => {
  assert.match(problems({ requirements: [], parts: [], results: [], manual: [] }).join(" "), /no requirement/i);
});

test("32 a manual record that says nothing about what was done is a problem", () => {
  const given = data([part("R-1.a")], [], [{ id: "MAN-1", parts: ["R-1.a"], result: "passed", account: "" }]);
  assert.match(problems(given).join(" "), /MAN-1/);
});

// ---------------------------------------------------------------- the data against the files it speaks of

const REQUIREMENTS_FILE = `# Requirements

| ID | Importance | Requirement |
|---|---|---|
| R-1 | must | First thing |
| R-2 | could | Second thing |

| ID | Withdrawn because |
|---|---|
| R-3 | Dropped |
`;
const SAMPLE_WITH_FILES = SAMPLE.replace("<!-- results:begin -->\n", "<!-- results:begin -->\n- Run against: `tests/sample-app.mjs` (sha256, first 16 characters: `aaaa`)\n- Test file: `tests/sample.spec.ts` (sha256, first 16 characters: `aaaa`)\n\n")
  .replace("| R-1 | must | First thing | made up |", "| R-1 | must | First thing | the requirements file |")
  .replace("| R-2 | could | Second thing | made up |", "| R-2 | could | Second thing | the requirements file |") + "\n### MAN-1\n\nWhat was done.\n";
const prints = (value: string) => () => value;

test("33 sound data, matching its files, has no problem of this kind", () => {
  assert.deepEqual(sourceProblems(SAMPLE_WITH_FILES, parseData(SAMPLE_WITH_FILES), REQUIREMENTS_FILE, prints("aaaa")), []);
});

test("34 a requirement of the requirements file that the data leaves out, or words differently, is a problem (criterion 4)", () => {
  const without = SAMPLE_WITH_FILES.replace("| R-2 | could | Second thing | the requirements file |\n", "").replace("| R-2.a | All of the second | none | none | |\n", "").replace("| MAN-1 | R-2.a |", "| MAN-1 | R-1.b |");
  assert.match(sourceProblems(without, parseData(without), REQUIREMENTS_FILE, prints("aaaa")).join(" "), /R-2/);
  const reworded = SAMPLE_WITH_FILES.replace("| R-2 | could | Second thing |", "| R-2 | could | A second thing |");
  assert.match(sourceProblems(reworded, parseData(reworded), REQUIREMENTS_FILE, prints("aaaa")).join(" "), /R-2/);
});

test("35 a test file that has changed since the tests were run is a problem: its results are of another file", () => {
  const changed = (path: string) => (path === "tests/sample.spec.ts" ? "bbbb" : "aaaa");
  const found = sourceProblems(SAMPLE_WITH_FILES, parseData(SAMPLE_WITH_FILES), REQUIREMENTS_FILE, changed).join(" ");
  assert.match(found, /tests\/sample\.spec\.ts/);
  assert.match(found, /changed/);
});

test("36 results with no fingerprint of the files they came from are a problem", () => {
  assert.match(sourceProblems(SAMPLE + "\n### MAN-1\n\nWhat was done.\n", parseData(SAMPLE), null, prints("aaaa")).join(" "), /fingerprint/);
});

test("37 a manual record with no heading, or nothing under its heading, is a problem (criterion 5)", () => {
  const noHeading = SAMPLE_WITH_FILES.replace("\n### MAN-1\n\nWhat was done.\n", "");
  assert.match(sourceProblems(noHeading, parseData(noHeading), REQUIREMENTS_FILE, prints("aaaa")).join(" "), /MAN-1/);
  const empty = SAMPLE_WITH_FILES.replace("\n### MAN-1\n\nWhat was done.\n", "\n### MAN-1\n\n");
  assert.match(sourceProblems(empty, parseData(empty), REQUIREMENTS_FILE, prints("aaaa")).join(" "), /MAN-1/);
});

// ---------------------------------------------------------------- a test that tries a sample of a promise

test("38 a part that a test only samples does not count, and the report says sampled, not untested", () => {
  const row = only(data([part("R-1.a", [], "", ["T-1"])], [result("T-1", "R-1", "passed")]));
  assert.equal(row.label, "uncovered");
  assert.match(row.reasons.join(" "), /sample by T-1, which passed/);
  assert.doesNotMatch(row.reasons.join(" "), /has no automated test/);
  assert.deepEqual(row.tests, [{ test: "T-1", result: "passed" }]);
});

test("39 a passing sample never lifts a label: one part proved and one only sampled is partial, not covered", () => {
  const row = only(data([part("R-1.a", ["T-1"]), part("R-1.b", [], "", ["T-1"])], [result("T-1", "R-1", "passed")]));
  assert.equal(row.label, "partial");
});

test("40 a failing sample stops its part counting, even when the part's own tests passed (criterion 6)", () => {
  const row = only(data([part("R-1.a", ["T-1"], "", ["T-2"])], [result("T-1", "R-1", "passed"), result("T-2", "R-1", "failed")]));
  assert.notEqual(row.label, "covered");
  assert.match(row.reasons.join(" "), /T-2, which failed/);
});

test("41 a failing sample blocks manual, as any failing test does", () => {
  const row = only(data([part("R-1.a", [], "", ["T-1"])], [result("T-1", "R-1", "failed")], [record("MAN-1", ["R-1.a"], "passed")]));
  assert.equal(row.label, "uncovered");
});

test("42 a sampling test is held to the same rules: it gives a test that ran a place, and it must name the requirement", () => {
  assert.deepEqual(problems(data([part("R-1.a", [], "", ["T-1"])], [result("T-1", "R-1", "passed")])), []);
  const wrong = data([part("R-1.a", ["T-1"]), part("R-2.a", [], "", ["T-1"])], [result("T-1", "R-1", "passed")]);
  assert.match(problems(wrong).join(" "), /T-1.*R-2\.a/);
  const twice = data([part("R-1.a", ["T-1"], "", ["T-1"])], [result("T-1", "R-1", "passed")]);
  assert.match(problems(twice).join(" "), /both/);
});
