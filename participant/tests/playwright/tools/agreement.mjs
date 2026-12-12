/*
 * The logic of the comparison of two scorings. It reads text it is given and returns values. It opens no file.
 *
 * A scoring is one table:   | Test | Criterion | Level | Reason |   with one row for each score.
 *
 * Two scores AGREE when they differ by at most one level. A TEST agrees only when every one of its criteria agrees.
 * A LARGE difference is one of more than one level.
 */

const HEADER = /^\|\s*Test\s*\|\s*Criterion\s*\|\s*Level\s*\|\s*Reason\s*\|\s*$/i;
const RULE = /^\|(?:\s*:?-+:?\s*\|)+\s*$/;

/** The rows of the one table of scores in a text, checked against the tests and criteria expected. */
export function parseScores(text, shape) {
  const lines = text.split(/\r?\n/);
  const starts = lines.map((line, index) => (HEADER.test(line.trim()) ? index : -1)).filter((index) => index >= 0);
  if (starts.length === 0) throw new Error("There is no table of scores: no line reading | Test | Criterion | Level | Reason |.");
  if (starts.length > 1) throw new Error(`There is more than one table of scores: at lines ${starts.map((n) => n + 1).join(" and ")}.`);

  const rows = [];
  for (let index = starts[0] + 1; index < lines.length; index += 1) {
    const line = lines[index].trim();
    if (!line.startsWith("|")) break;
    if (RULE.test(line)) continue;
    const cells = line.replace(/^\|/, "").replace(/\|\s*$/, "").split("|");
    if (cells.length < 4) throw new Error(`Line ${index + 1} of the table does not have four columns.`);
    const [test, criterion, level] = cells.slice(0, 3).map((cell) => cell.trim());
    const reason = cells.slice(3).join("|").trim();
    const where = `${test} on ${criterion} (line ${index + 1})`;
    if (!shape.tests.includes(test)) throw new Error(`${where}: "${test}" is not one of the tests expected.`);
    if (!shape.criteria.includes(criterion)) throw new Error(`${where}: "${criterion}" is not one of the criteria expected.`);
    if (!/^[1-4]$/.test(level)) throw new Error(`${where}: the level "${level}" is not 1, 2, 3 or 4.`);
    if (reason === "") throw new Error(`${where}: the score has no reason.`);
    if (rows.some((row) => row.test === test && row.criterion === criterion)) throw new Error(`${test} on ${criterion} is scored twice.`);
    rows.push({ test, criterion, level: Number(level), reason });
  }

  for (const test of shape.tests) {
    for (const criterion of shape.criteria) {
      if (!rows.some((row) => row.test === test && row.criterion === criterion)) throw new Error(`${test} on ${criterion} has no score.`);
    }
  }
  return rows;
}

/** The agreement between two scorings of the same tests on the same criteria. */
export function compare(a, b, shape) {
  const find = (rows, test, criterion) => rows.find((row) => row.test === test && row.criterion === criterion);
  const byCriterion = Object.fromEntries(shape.criteria.map((criterion) => [criterion, { agreed: 0, of: 0 }]));
  const byPair = { agreed: 0, of: 0 };
  const testsAgreed = [];
  const largestByTest = {};
  const large = [];

  for (const test of shape.tests) {
    let largest = 0;
    for (const criterion of shape.criteria) {
      const one = find(a, test, criterion);
      const other = find(b, test, criterion);
      const by = Math.abs(one.level - other.level);
      largest = Math.max(largest, by);
      byCriterion[criterion].of += 1;
      byPair.of += 1;
      if (by <= 1) {
        byCriterion[criterion].agreed += 1;
        byPair.agreed += 1;
      } else {
        large.push({ test, criterion, a: one.level, b: other.level, by, reasonA: one.reason, reasonB: other.reason });
      }
    }
    largestByTest[test] = largest;
    if (largest <= 1) testsAgreed.push(test);
  }

  return { byTest: { agreed: testsAgreed.length, of: shape.tests.length }, testsAgreed, byCriterion, byPair, largestByTest, large };
}

/** A share as a count and a whole percentage: "1 of 3 (33%)". */
export function share({ agreed, of }) {
  return `${agreed} of ${of} (${Math.round((agreed / of) * 100)}%)`;
}
