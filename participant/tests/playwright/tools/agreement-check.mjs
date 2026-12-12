/*
 * Checks of the logic in tools/agreement.mjs, on made-up scores. They start nothing and write nothing.
 *
 *   node --test tools/agreement-check.mjs
 *
 * The made-up case, and its answers worked out by hand before the logic was written:
 *
 *   T1  A 4/4  B 3/2      T2  A 1/3  B 2/2      T3  A 4/3  B 4/1
 *
 *   by test 1 of 3 (T1)   criterion A 2 of 3   criterion B 2 of 3   all pairs 4 of 6
 *   large differences: T2 on A (1 against 3), T3 on B (4 against 1)
 */
import assert from "node:assert/strict";
import { test } from "node:test";

const load = () => import("./agreement.mjs");

const table = (rows) =>
  ["| Test | Criterion | Level | Reason |", "|---|---|---|---|", ...rows.map((r) => `| ${r[0]} | ${r[1]} | ${r[2]} | ${r[3] ?? "a reason"} |`)].join(
    "\n",
  ) + "\n";

const A = [
  ["T1", "A", 4],
  ["T1", "B", 3],
  ["T2", "A", 1],
  ["T2", "B", 2],
  ["T3", "A", 4],
  ["T3", "B", 4],
];
const B = [
  ["T1", "A", 4],
  ["T1", "B", 2],
  ["T2", "A", 3],
  ["T2", "B", 2],
  ["T3", "A", 3],
  ["T3", "B", 1],
];
const SHAPE = { tests: ["T1", "T2", "T3"], criteria: ["A", "B"] };

const run = async (a = A, b = B, shape = SHAPE) => {
  const { parseScores, compare } = await load();
  return compare(parseScores(table(a), shape), parseScores(table(b), shape), shape);
};
const refused = async (rows, pattern, shape = SHAPE) => {
  const { parseScores } = await load();
  assert.throws(() => parseScores(table(rows), shape), pattern);
};

test("01 by test: 1 of 3 agree, and it is T1", async () => {
  const r = await run();
  assert.deepEqual(r.byTest, { agreed: 1, of: 3 });
  assert.deepEqual(r.testsAgreed, ["T1"]);
});

test("02 by criterion: A 2 of 3, B 2 of 3", async () => {
  const r = await run();
  assert.deepEqual(r.byCriterion, { A: { agreed: 2, of: 3 }, B: { agreed: 2, of: 3 } });
});

test("03 all pairs: 4 of 6 within one level", async () => {
  const r = await run();
  assert.deepEqual(r.byPair, { agreed: 4, of: 6 });
});

test("04 large differences: T2 on A and T3 on B, with both levels and both reasons", async () => {
  const a = A.map((r) => [...r, `reason a ${r[0]}${r[1]}`]);
  const b = B.map((r) => [...r, `reason b ${r[0]}${r[1]}`]);
  const r = await run(a, b);
  assert.deepEqual(r.large, [
    { test: "T2", criterion: "A", a: 1, b: 3, by: 2, reasonA: "reason a T2A", reasonB: "reason b T2A" },
    { test: "T3", criterion: "B", a: 4, b: 1, by: 3, reasonA: "reason a T3B", reasonB: "reason b T3B" },
  ]);
});

test("05 a difference of exactly one level counts as agreeing, and of exactly two does not", async () => {
  const one = await run([["T1", "A", 2]], [["T1", "A", 3]], { tests: ["T1"], criteria: ["A"] });
  assert.deepEqual(one.byTest, { agreed: 1, of: 1 });
  const two = await run([["T1", "A", 2]], [["T1", "A", 4]], { tests: ["T1"], criteria: ["A"] });
  assert.deepEqual(two.byTest, { agreed: 0, of: 1 });
});

test("06 which scorer is higher makes no difference", async () => {
  const r = await run(B, A);
  assert.deepEqual(r.byTest, { agreed: 1, of: 3 });
  assert.deepEqual(r.byPair, { agreed: 4, of: 6 });
});

test("07 two identical scorings agree on everything, with no large difference", async () => {
  const r = await run(A, A);
  assert.deepEqual(r.byTest, { agreed: 3, of: 3 });
  assert.deepEqual(r.large, []);
});

test("08 each test also gets the largest difference among its criteria", async () => {
  const r = await run();
  assert.deepEqual(r.largestByTest, { T1: 1, T2: 2, T3: 3 });
});

test("09 a missing score is refused, naming it", async () => {
  await refused(A.slice(0, 5), /T3.*B.*no score/i);
});

test("10 a score given twice is refused, naming it", async () => {
  await refused([...A, ["T1", "A", 2]], /T1.*A.*twice/i);
});

test("11 a level that is not 1 to 4 is refused", async () => {
  await refused([["T1", "A", 5], ...A.slice(1)], /level/i);
  await refused([["T1", "A", 0], ...A.slice(1)], /level/i);
  await refused([["T1", "A", "3.5"], ...A.slice(1)], /level/i);
  await refused([["T1", "A", "high"], ...A.slice(1)], /level/i);
});

test("12 a test or a criterion that is not expected is refused", async () => {
  await refused([...A, ["T9", "A", 2]], /T9/);
  await refused([...A, ["T1", "Z", 2]], /Z/);
});

test("13 a score with no reason is refused", async () => {
  await refused([["T1", "A", 4, " "], ...A.slice(1)], /reason/i);
});

test("14 text before and after the table is allowed, and a second table of scores is not", async () => {
  const { parseScores } = await load();
  const text = `# A heading\n\nSome words.\n\n${table(A)}\n## Where the rubric was hard to apply\n\n- A note | with a bar.\n`;
  assert.equal(parseScores(text, SHAPE).length, 6);
  assert.throws(() => parseScores(`${table(A)}\ntext\n\n${table(A)}`, SHAPE), /more than one table/i);
});

test("15 a file with no table of scores is refused", async () => {
  const { parseScores } = await load();
  assert.throws(() => parseScores("# Nothing here\n", SHAPE), /no table/i);
});

test("16 a share is written as a count and a whole percentage", async () => {
  const { share } = await load();
  assert.equal(share({ agreed: 1, of: 3 }), "1 of 3 (33%)");
  assert.equal(share({ agreed: 18, of: 18 }), "18 of 18 (100%)");
  assert.equal(share({ agreed: 0, of: 18 }), "0 of 18 (0%)");
  assert.equal(share({ agreed: 2, of: 3 }), "2 of 3 (67%)");
});

test("17 the table of scores ends at the first line that is not a row, and a later table of another kind is not read", async () => {
  const { parseScores } = await load();
  const text = `${table(A)}\n## Where the rubric was hard to apply\n\n| Place | Why |\n|---|---|\n| T1 | A | 9 | unsure |\n`;
  assert.equal(parseScores(text, SHAPE).length, 6);
});
