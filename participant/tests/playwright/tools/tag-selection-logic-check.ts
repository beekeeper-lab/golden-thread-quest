/*
 * Checks of the logic that decides which tests a tag selection picks (playwright-multi-tag-run quest).
 *
 *   node --test tools/tag-selection-logic-check.ts        from participant/tests/playwright
 *
 * Each expected answer below was worked out BY HAND, without the tool, before the tool was written. The ten tests
 * and their tags are those of tagged.spec.ts, written out here so the answers can be checked by reading.
 */

import assert from "node:assert/strict";
import { test } from "node:test";
import { compare, decide, nearest, parseSelection, parseTable, picks, unknownTags, type Tagged } from "./tag-selection-logic.ts";

const ten: Tagged[] = [
  { title: "1", tags: ["@feature-list", "@risk-medium", "@read", "@layer-ui", "@fast"] },
  { title: "2", tags: ["@feature-list", "@risk-medium", "@read", "@layer-api", "@fast"] },
  { title: "3", tags: ["@feature-add", "@risk-low", "@read", "@layer-ui", "@fast"] },
  { title: "4", tags: ["@feature-add", "@risk-high", "@write", "@layer-api", "@fast"] },
  { title: "5", tags: ["@feature-add", "@risk-high", "@write", "@layer-api", "@fast"] },
  { title: "6", tags: ["@feature-add", "@risk-high", "@write", "@layer-ui", "@fast"] },
  { title: "7", tags: ["@feature-upgrade", "@risk-high", "@write", "@layer-ui", "@fast"] },
  { title: "8", tags: ["@feature-remove", "@risk-high", "@write", "@layer-ui", "@fast"] },
  { title: "9", tags: ["@feature-remove", "@risk-low", "@write", "@layer-api", "@fast"] },
  { title: "10", tags: ["@feature-add", "@risk-high", "@write", "@layer-ui", "@slow"] },
];
const vocabulary = [...new Set(ten.flatMap((one) => one.tags))];
const numbers = (text: string) => picks(ten, parseSelection(text)).map((one) => one.title).join(" ");

test("1. a single tag picks only the tests with that tag", () => {
  assert.equal(numbers("all: @slow"), "10");
  assert.equal(numbers("all: @layer-api"), "2 4 5 9");
});

test("2. an intersection picks only the tests having every tag named", () => {
  assert.equal(numbers("all: @fast @read"), "1 2 3");
});

test("3. a union picks the tests having any of the tags named", () => {
  assert.equal(numbers("any: @feature-list @feature-upgrade"), "1 2 7");
});

test("4. an exclusion removes the tests having the tag named", () => {
  assert.equal(numbers("none: @slow"), "1 2 3 4 5 6 7 8 9");
  assert.equal(numbers("none: @write"), "1 2 3");
});

test("5. the three lists together: the participant's answer by hand was tests 1 and 8", () => {
  assert.equal(numbers("any: @feature-list @feature-remove; none: @layer-api"), "1 8");
});

test("6. real tags that no test has together pick nothing", () => {
  assert.equal(numbers("all: @slow @read"), "");
});

test("7. a tag is matched whole, and a test's name is never looked at", () => {
  // "already" holds the letters of "read". A test named so, and tagged @write, is not picked by @read.
  const named: Tagged[] = [{ title: "a name already in use", tags: ["@write"] }, { title: "plain", tags: ["@read"] }, { title: "longer", tags: ["@read-only"] }];
  assert.deepEqual(picks(named, parseSelection("all: @read")).map((one) => one.title), ["plain"]);
});

test("8. how a selection is written: three lists, any order, each at most once", () => {
  assert.deepEqual(parseSelection("none: @write; all: @fast @read"), { all: ["@fast", "@read"], any: [], none: ["@write"] });
  assert.throws(() => parseSelection(""), /names no tag/);
  assert.throws(() => parseSelection("all:"), /names no tag/);
  assert.throws(() => parseSelection("all: fast"), /"fast" is not written as a tag/);
  assert.throws(() => parseSelection("some: @fast"), /"some" is not one of all, any, none/);
  assert.throws(() => parseSelection("all: @fast; all: @read"), /"all" is given twice/);
  assert.throws(() => parseSelection("@fast"), /must say all, any or none/);
});

test("9. a tag that is not in the vocabulary is found, with the nearest real tag", () => {
  assert.deepEqual(unknownTags(parseSelection("all: @fats; none: @write"), vocabulary), ["@fats"]);
  assert.equal(nearest("@fats", vocabulary), "@fast");
  assert.equal(nearest("@zzzzzzzzzz", vocabulary), null);
});

test("10. comparing what is listed with what the table expects: extra and missing, by title", () => {
  assert.deepEqual(compare(["1", "2", "3", "11"], ["1", "2", "3"]), { extra: ["11"], missing: [] });
  assert.deepEqual(compare(["1", "2"], ["1", "2", "3"]), { extra: [], missing: ["3"] });
  assert.deepEqual(compare(["3", "1", "2"], ["1", "2", "3"]), { extra: [], missing: [] });
});

// ---- the decision: may this selection run, and if not, why not

const row = (expression: string, expect: string[], shared = false) => ({ id: "X", expression, expect, shared });

test("11. a selection that lists exactly what the table expects may run, and it is those tests", () => {
  const decision = decide(row("all: @fast @read", ["1", "2", "3"]), ten, vocabulary);
  assert.equal(decision.run, true);
  assert.deepEqual(decision.tests.map((one) => one.title), ["1", "2", "3"]);
});

test("12. an unknown tag is refused before anything is listed, and the message names it", () => {
  const decision = decide(row("all: @fats", []), ten, vocabulary);
  assert.equal(decision.run, false);
  assert.equal(decision.kind, "unknown tag");
  assert.equal(decision.message, "Refused: @fats is not a tag. Did you mean @fast? Nothing was run.");
});

test("13. a selection that picks no test is an error, never a pass, even when the table expects none", () => {
  const decision = decide(row("all: @slow @read", []), ten, vocabulary);
  assert.equal(decision.run, false);
  assert.equal(decision.kind, "no test");
  assert.equal(decision.message, "Error: this selection picks 0 of 10 tests. Nothing was run.");
});

test("14. a test the table does not expect stops the run, and the message names it", () => {
  const eleven = [...ten, { title: "11", tags: ["@feature-remove", "@risk-high", "@read", "@layer-api", "@fast"] }];
  const decision = decide(row("all: @fast @read", ["1", "2", "3"]), eleven, vocabulary);
  assert.equal(decision.run, false);
  assert.equal(decision.kind, "differs");
  assert.equal(decision.message, 'Refused: the selection picks 1 test the table does not expect: "11". Nothing was run.');
});

test("15. a test the table expects and the selection does not pick stops the run too", () => {
  const decision = decide(row("all: @fast @read", ["1", "2", "3", "4"]), ten, vocabulary);
  assert.equal(decision.kind, "differs");
  assert.equal(decision.message, 'Refused: the table expects 1 test the selection does not pick: "4". Nothing was run.');
});

test("16. a row marked safe for a shared environment is refused if any of its tests writes, whatever the table expects", () => {
  const decision = decide(row("all: @layer-api", ["2", "4", "5", "9"], true), ten, vocabulary);
  assert.equal(decision.run, false);
  assert.equal(decision.kind, "writes");
  assert.equal(decision.message, 'Refused: this selection is marked safe for a shared environment, and 3 of its tests are tagged @write: "4", "5", "9". Nothing was run.');
  assert.equal(decide(row("all: @fast @read", ["1", "2", "3"], true), ten, vocabulary).run, true);
});

test("17. the order of the refusals: an unknown tag first, then no test, then a write test, then a difference", () => {
  assert.equal(decide(row("all: @fats", ["1"], true), ten, vocabulary).kind, "unknown tag");
  assert.equal(decide(row("all: @slow @read", ["1"], true), ten, vocabulary).kind, "no test");
  assert.equal(decide(row("all: @layer-api", ["1"], true), ten, vocabulary).kind, "writes");
});

// ---- reading the table a person wrote

const tableText = [
  "| No. | Test | Tags |",
  "|---|---|---|",
  "| 1 | first test | @read @fast |",
  "| 2 | second | test | @write @fast |",
  "",
  "| Id | Kind | Expression | Intent | Shared | Expected tests |",
  "|---|---|---|---|---|---|",
  "| A | single tag | `all: @read` | Only looks | yes | 1 |",
  "| B | exclusion | `none: @slow` | Not the long one | no | 1, 2 |",
  "| G | matches nothing | `all: @slow` | Must be an error | no | none |",
].join("\n");

test("18. the table is read: each row's expression, and its expected tests as titles", () => {
  const table = parseTable(tableText.replace("second | test", "second test"));
  assert.deepEqual(table.tests, [{ number: 1, title: "first test", tags: ["@read", "@fast"] }, { number: 2, title: "second test", tags: ["@write", "@fast"] }]);
  assert.deepEqual(table.rows[0], { id: "A", kind: "single tag", expression: "all: @read", intent: "Only looks", shared: true, expect: ["first test"] });
  assert.deepEqual(table.rows[1].expect, ["first test", "second test"]);
  assert.deepEqual(table.rows[2].expect, []);
});

test("19. a table that cannot be read exactly is refused, not read by guess", () => {
  assert.throws(() => parseTable(tableText), /row of the tests table has 4 cells, not 3/);
  const good = tableText.replace("second | test", "second test");
  assert.throws(() => parseTable(good.replace("| no | 1, 2 |", "| no | 1, 3 |")), /row B expects test 3, and the tests table has no test 3/);
  assert.throws(() => parseTable(good.replace("| yes | 1 |", "| maybe | 1 |")), /row A: Shared must be yes or no/);
  assert.throws(() => parseTable(good.replace("| no | none |", "| no |  |")), /row G: Expected tests must be numbers, or the word none/);
  assert.throws(() => parseTable(good.replace("| B | exclusion", "| A | exclusion")), /two rows are called A/);
  assert.throws(() => parseTable("nothing here"), /no table of tests/);
});

// ---- found after the first run: tests are told apart by name, so two tests may not share one

test("20. two tests with the same name are refused: the table could not tell them apart", () => {
  const copied = [...ten, { title: "3", tags: ["@feature-add", "@risk-low", "@read", "@layer-ui", "@fast"] }];
  const decision = decide(row("all: @fast @read", ["1", "2", "3"]), copied, vocabulary);
  assert.equal(decision.run, false);
  assert.equal(decision.kind, "same name");
  assert.equal(decision.message, 'Refused: 2 tests share the name "3", and the table tells tests apart by name. Nothing was run.');
  // Refused even when the selection does not pick the copies: the names must be trusted before anything is compared.
  assert.equal(decide(row("all: @slow", ["10"]), copied, vocabulary).kind, "same name");
  const good = tableText.replace("second | test", "second test");
  assert.throws(() => parseTable(good.replace("| 2 | second test |", "| 2 | first test |")), /two tests of the tests table are called "first test"/);
});
