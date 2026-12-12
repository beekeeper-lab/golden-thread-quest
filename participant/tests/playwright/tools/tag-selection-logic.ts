/*
 * Which tests a tag selection picks, and whether it may run (playwright-multi-tag-run quest).
 *
 * This file opens nothing and runs nothing. It is given the tests with their tags and answers questions about them.
 * Its checks are tools/tag-selection-logic-check.ts.
 *
 * A SELECTION is three lists of tags:
 *   all    the test must have every one of these
 *   any    the test must have at least one of these
 *   none   the test must have none of these
 * written as, for example,   all: @fast @read; none: @risk-high
 *
 * ONLY TAGS ARE LOOKED AT, AND ONLY WHOLE TAGS. A test's name is prose, and prose holds words by accident: the name
 * "a name already in use" holds the letters of "read". Playwright's own filter reads names and tags as one text.
 * This does not use it.
 */

export type Tagged = { title: string; tags: string[] };
export type Selection = { all: string[]; any: string[]; none: string[] };
/** One row of the table of selections: what is asked for, and the tests a person expects it to pick, by title. */
export type Row = { id: string; expression: string; expect: string[]; shared: boolean };

const KEYS = ["all", "any", "none"] as const;
const TAG = /^@[a-z][a-z0-9-]*$/;

/** Reads "all: @fast @read; none: @write". Refuses anything it does not understand: it never guesses. */
export function parseSelection(text: string): Selection {
  const selection: Selection = { all: [], any: [], none: [] };
  const given = new Set<string>();
  for (const part of text.split(";").map((one) => one.trim()).filter((one) => one !== "")) {
    const colon = part.indexOf(":");
    if (colon === -1) throw new Error(`"${part}" must say all, any or none, then a colon, then tags.`);
    const key = part.slice(0, colon).trim();
    if (!KEYS.includes(key as never)) throw new Error(`"${key}" is not one of all, any, none.`);
    if (given.has(key)) throw new Error(`"${key}" is given twice.`);
    given.add(key);
    for (const tag of part.slice(colon + 1).trim().split(/\s+/).filter((one) => one !== "")) {
      if (!TAG.test(tag)) throw new Error(`"${tag}" is not written as a tag. A tag starts with @, such as @fast.`);
      selection[key as (typeof KEYS)[number]].push(tag);
    }
  }
  if (selection.all.length + selection.any.length + selection.none.length === 0) throw new Error("The selection names no tag.");
  return selection;
}

/** The tests the selection picks, in the order given. A tag is compared whole with each of the test's tags. */
export function picks<T extends Tagged>(tests: T[], selection: Selection): T[] {
  return tests.filter(
    (test) =>
      selection.all.every((tag) => test.tags.includes(tag)) &&
      (selection.any.length === 0 || selection.any.some((tag) => test.tags.includes(tag))) &&
      !selection.none.some((tag) => test.tags.includes(tag)),
  );
}

/** The tags of the selection that the vocabulary does not hold. */
export function unknownTags(selection: Selection, vocabulary: string[]): string[] {
  return [...new Set([...selection.all, ...selection.any, ...selection.none])].filter((tag) => !vocabulary.includes(tag));
}

function distance(a: string, b: string): number {
  const row = Array.from({ length: b.length + 1 }, (_, index) => index);
  for (let i = 1; i <= a.length; i += 1) {
    let diagonal = row[0];
    row[0] = i;
    for (let j = 1; j <= b.length; j += 1) {
      const above = row[j];
      row[j] = Math.min(row[j] + 1, row[j - 1] + 1, diagonal + (a[i - 1] === b[j - 1] ? 0 : 1));
      diagonal = above;
    }
  }
  return row[b.length];
}

/** The real tag closest to a mistyped one, when one is within two changed letters. Otherwise null. */
export function nearest(tag: string, vocabulary: string[]): string | null {
  const ranked = vocabulary.map((real) => [real, distance(tag, real)] as const).sort((a, b) => a[1] - b[1]);
  return ranked.length > 0 && ranked[0][1] <= 2 ? ranked[0][0] : null;
}

/** What is listed against what the table expects, by title. The order of either does not matter. */
export function compare(listed: string[], expected: string[]): { extra: string[]; missing: string[] } {
  return { extra: listed.filter((title) => !expected.includes(title)), missing: expected.filter((title) => !listed.includes(title)) };
}

export type Decision<T extends Tagged> = {
  run: boolean;
  /** Why not, when it may not run. */
  kind?: "unknown tag" | "same name" | "no test" | "writes" | "differs";
  message: string;
  /** The tests the selection picks. Empty when a tag is unknown: nothing is worked out from a tag that is not one. */
  tests: T[];
};

const quoted = (titles: string[]) => titles.map((title) => `"${title}"`).join(", ");
const count = (n: number, one: string, many: string) => (n === 1 ? `1 ${one}` : `${n} ${many}`);

/**
 * May this row's selection run? In this order, and the first that applies decides:
 *   1. a tag that is not in the vocabulary: refused, with the nearest real tag;
 *   2. two tests with the same name: refused, because the table tells tests apart by name;
 *   3. no test picked: an error, never a pass, even when the table expects none;
 *   4. marked safe for a shared environment, and a picked test is tagged @write: refused;
 *   5. the picked tests are not exactly the ones the table expects: refused, naming each.
 * Otherwise it may run, and `tests` are the ones to run.
 */
export function decide<T extends Tagged>(row: Row, tests: T[], vocabulary: string[]): Decision<T> {
  const selection = parseSelection(row.expression);
  const unknown = unknownTags(selection, vocabulary);
  if (unknown.length > 0) {
    const hint = unknown.length === 1 ? nearest(unknown[0], vocabulary) : null;
    const said = unknown.length === 1 ? `${unknown[0]} is not a tag.` : `${unknown.join(", ")} are not tags.`;
    return { run: false, kind: "unknown tag", message: `Refused: ${said}${hint ? ` Did you mean ${hint}?` : ""} Nothing was run.`, tests: [] };
  }
  const shared = [...new Set(tests.map((test) => test.title).filter((title, index, titles) => titles.indexOf(title) !== index))];
  if (shared.length > 0) {
    const said = shared.map((title) => `${tests.filter((test) => test.title === title).length} tests share the name "${title}"`).join(", and ");
    return { run: false, kind: "same name", message: `Refused: ${said}, and the table tells tests apart by name. Nothing was run.`, tests: [] };
  }
  const picked = picks(tests, selection);
  if (picked.length === 0) {
    return { run: false, kind: "no test", message: `Error: this selection picks 0 of ${tests.length} tests. Nothing was run.`, tests: [] };
  }
  const writing = picked.filter((test) => test.tags.includes("@write"));
  if (row.shared && writing.length > 0) {
    return {
      run: false,
      kind: "writes",
      message: `Refused: this selection is marked safe for a shared environment, and ${writing.length} of its tests ${writing.length === 1 ? "is" : "are"} tagged @write: ${quoted(writing.map((test) => test.title))}. Nothing was run.`,
      tests: picked,
    };
  }
  const { extra, missing } = compare(picked.map((test) => test.title), row.expect);
  if (extra.length > 0 || missing.length > 0) {
    const parts = [
      extra.length > 0 ? `the selection picks ${count(extra.length, "test", "tests")} the table does not expect: ${quoted(extra)}.` : "",
      missing.length > 0 ? `the table expects ${count(missing.length, "test", "tests")} the selection does not pick: ${quoted(missing)}.` : "",
    ].filter((one) => one !== "");
    const text = parts.join(" Also, ");
    return { run: false, kind: "differs", message: `Refused: ${text} Nothing was run.`, tests: picked };
  }
  return { run: true, message: `May run: the ${count(picked.length, "test", "tests")} listed ${picked.length === 1 ? "is" : "are"} exactly the ${picked.length === 1 ? "one" : "ones"} the table expects.`, tests: picked };
}

// ---------------------------------------------------------------- the table a person wrote

export type TableRow = Row & { kind: string; intent: string };
export type Table = { tests: { number: number; title: string; tags: string[] }[]; rows: TableRow[] };

/** The cells of the rows that follow a table's heading line. The heading is found by its exact column names. */
function rowsUnder(markdown: string, heading: string[]): string[][] | null {
  const lines = markdown.split("\n");
  const cells = (line: string) => line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((cell) => cell.trim());
  const at = lines.findIndex((line) => line.trim().startsWith("|") && cells(line).join("|") === heading.join("|"));
  if (at === -1) return null;
  const found: string[][] = [];
  for (let index = at + 2; index < lines.length && lines[index].trim().startsWith("|"); index += 1) found.push(cells(lines[index]));
  return found;
}

/**
 * Reads the tests table and the selections table of selections.md. The expected tests of a row are written as the
 * numbers of the tests table and are returned as titles. Anything that cannot be read exactly is refused.
 */
export function parseTable(markdown: string): Table {
  const testRows = rowsUnder(markdown, ["No.", "Test", "Tags"]);
  if (!testRows || testRows.length === 0) throw new Error("The file holds no table of tests headed No., Test, Tags.");
  const tests = testRows.map((cells) => {
    if (cells.length !== 3) throw new Error(`A row of the tests table has ${cells.length} cells, not 3.`);
    if (!/^\d+$/.test(cells[0])) throw new Error(`A row of the tests table is numbered "${cells[0]}".`);
    return { number: Number(cells[0]), title: cells[1], tags: cells[2].split(/\s+/).filter((tag) => tag !== "") };
  });
  for (const one of tests) {
    if (tests.filter((other) => other.title === one.title).length > 1) throw new Error(`In the file two tests of the tests table are called "${one.title}".`);
  }
  const selectionRows = rowsUnder(markdown, ["Id", "Kind", "Expression", "Intent", "Shared", "Expected tests"]);
  if (!selectionRows || selectionRows.length === 0) throw new Error("The file holds no table of selections.");
  const rows: TableRow[] = [];
  for (const cells of selectionRows) {
    if (cells.length !== 6) throw new Error(`Row ${cells[0]} of the selections table has ${cells.length} cells, not 6.`);
    const [id, kind, expression, intent, shared, expected] = cells;
    if (rows.some((row) => row.id === id)) throw new Error(`In the selections table two rows are called ${id}.`);
    if (shared !== "yes" && shared !== "no") throw new Error(`In row ${id}: Shared must be yes or no.`);
    if (expected !== "none" && !/^\d+(, \d+)*$/.test(expected)) throw new Error(`In row ${id}: Expected tests must be numbers, or the word none.`);
    const expect = expected === "none" ? [] : expected.split(", ").map((number) => {
      const known = tests.find((one) => one.number === Number(number));
      if (!known) throw new Error(`In the selections table row ${id} expects test ${number}, and the tests table has no test ${number}.`);
      return known.title;
    });
    rows.push({ id, kind, expression: expression.replace(/^`|`$/g, ""), intent, shared: shared === "yes", expect });
  }
  return { tests, rows };
}
