/*
 * Compares the two scorings and writes the record of the comparison.
 *
 *   node tools/agreement-run.mjs --dry    prints the record and saves nothing
 *   node tools/agreement-run.mjs          saves it as logs/agreement-run.txt
 *
 * It reads four files and changes none of them: the rubric, the fact sheet and the two scorings. It also reads
 * agreement-notes.md, which holds one note for each large difference, if that file exists.
 * It starts no application. The logic is in agreement.mjs, and its checks are run first.
 */
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { compare, parseScores, share } from "./agreement.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const CONTEXT = resolve(HERE, "../../../context/playwright");
const DRY = process.argv.includes("--dry");
// --round 2 compares the second round's two scorings, made with rule 3 of the rubric changed.
const ROUND = process.argv.includes("--round") ? Number(process.argv[process.argv.indexOf("--round") + 1]) : 1;
if (![1, 2, 3].includes(ROUND)) {
  console.error("Usage: node tools/agreement-run.mjs [--round 1|2|3] [--dry]");
  process.exit(2);
}
const [X, Y] = [["a", "b"], ["c", "d"], ["e", "f"]][ROUND - 1];
const [XU, YU] = [X.toUpperCase(), Y.toUpperCase()];
// Version 1 is kept as value-rubric-v1.md. value-rubric.md is the rubric as since revised.
const RUBRIC = ["value-rubric-v1.md", "value-rubric-experiment.md", "value-rubric-v2-as-scored.md"][ROUND - 1];
const RECORD_NAME = ["agreement-run.txt", "agreement-run-round-2.txt", "agreement-run-round-3.txt"][ROUND - 1];
const RECORD = resolve(HERE, "../../../evidence/playwright-high-value-rubric/attempt-001/logs", RECORD_NAME);
const CHECKS = 17;

const TESTS = [
  ...Array.from({ length: 12 }, (_, i) => `DIR-T${String(i + 1).padStart(2, "0")}`),
  ...[1, 2, 3, 4, 5, 6].map((n) => `ORD-200${n}`),
];
const CRITERIA = { A: "what it protects", B: "what it would catch", C: "whether its result can be trusted", D: "what a failure tells you", E: "what it costs" };
const SHAPE = { tests: TESTS, criteria: Object.keys(CRITERIA) };

// Worked out by hand from the two files before this script existed, for three tests chosen before any score was read.
const BY_HAND =
  ROUND === 1
    ? {
        "DIR-T10": { pairs: "A 1/2  B 3/3  C 3/3  D 3/3  E 2/2", largest: 1 },
        "ORD-2002": { pairs: "A 3/3  B 3/3  C 1/1  D 4/4  E 3/3", largest: 0 },
        "ORD-2005": { pairs: "A 3/3  B 3/3  C 1/1  D 4/4  E 3/3", largest: 0 },
      }
    : ROUND === 3
      ? {}
      : {
        "DIR-T10": { pairs: "A 2/2  B 3/3  C 3/3  D 3/3  E 2/2", largest: 0 },
        "ORD-2002": { pairs: "A 4/4  B 3/3  C 1/1  D 4/4  E 3/3", largest: 0 },
        "ORD-2005": { pairs: "A 4/4  B 3/3  C 1/1  D 4/4  E 3/3", largest: 0 },
      };

const print16 = (data) => createHash("sha256").update(data).digest("hex").slice(0, 16);
const lines = [];
const say = (line = "") => lines.push(line);
let problems = 0;
const problem = (text) => {
  problems += 1;
  say(`  PROBLEM: ${text}`);
};

say(["The comparison of two scorings of eighteen tests against the rubric", "Second round: the comparison of two more scorings, made with one rule of the rubric changed", "Third round: the comparison of two scorings made with the revised rubric"][ROUND - 1]);
say();
say("Made up: both applications are invented. The two scorers are AI sessions, not people.");
say("TWO SCORES AGREE when they differ by at most one level. A TEST AGREES only when all five of its criteria agree.");
say("A LARGE DIFFERENCE is one of more than one level.");
if (ROUND === 3) {
  say();
  say("Why there is a third round. After the first two rounds the rubric was revised in four places, each listed with");
  say("its reason at the end of participant/context/playwright/value-rubric.md. This round scores the revised rubric");
  say("once. It does not ask whether the two scorers agree: every pairing so far has. It asks whether the changes did");
  say("what was written down beforehand, in logs/round-3-predictions.txt. See part 11.");
  say("  The scorers were given the revised rubric without its list of changes, which names tests, and with the");
  say("  second round's rule 3, so that a scorer says when two levels both fit. Its heading lines say \"Version 2x\"");
  say("  and \"both scorers of the third round\", so a scorer could tell there was another scorer and earlier rounds.");
}
if (ROUND === 2) {
  say();
  say("Why there is a second round. In the first round the two scorers agreed on every test, and their own notes said");
  say("that where two levels fitted they had both taken the lower, as rule 3 of the rubric told them to. This round");
  say("changes that one rule, to see how much of the agreement it had made. The first round's record is");
  say("logs/agreement-run.txt and is left as it was.");
  say("  Rule 3 in the first round:  When two levels both seem to fit, take the lower.");
  say("  Rule 3 in this round:       When two levels both seem to fit, choose the one you judge closer, and begin the");
  say("                              reason with \"Between 2 and 3:\", naming the two levels.");
  say("  The rubric's heading lines also differ. They do not say what was being tried, but they do say \"both scorers");
  say("  of the second round\", so a scorer could tell there was another scorer and an earlier round. Nothing else differs.");
}
say();

// ---------------------------------------------------------------- 1. the checks
say("1. The checks of the comparison's logic");
process.stderr.write("  ... running the checks of the logic\n");
const ran = spawnSync(process.execPath, ["--test", join(HERE, "agreement-check.mjs")], { encoding: "utf8" });
const out = `${ran.stdout}\n${ran.stderr}`;
const count = (word) => Number((out.match(new RegExp(`^# ${word} (\\d+)`, "m")) ?? [0, -1])[1]);
say(`  $ node --test tools/agreement-check.mjs`);
say(`  checks ${count("tests")}, passed ${count("pass")}, failed ${count("fail")}. Expected: ${CHECKS} checks, all passing.`);
if (count("tests") !== CHECKS || count("fail") !== 0) problem("the checks did not come out as expected.");
say("  That the checks fail when the logic is broken is shown in logs/planted-faults.txt.");
say();

// ---------------------------------------------------------------- 2. the files
say("2. The files read, each with its fingerprint (the first 16 characters of its sha256)");
const read = (name) => readFileSync(join(CONTEXT, name));
const files = [RUBRIC, "value-facts.md", `scores-${X}.md`, `scores-${Y}.md`];
for (const name of files) say(`  participant/context/playwright/${name}   ${print16(read(name))}`);
say();
say("  Each scoring has a header added by the assistant, then a line of three dashes, then the scorer's own file.");
say("  The header gives the fingerprint the scorer's file had when it came back, before it was opened or compared.");
const scorings = {};
for (const which of [X, Y]) {
  const text = read(`scores-${which}.md`).toString("utf8");
  const cut = text.indexOf("\n---\n\n");
  const claimed = (text.match(/before it was opened or compared: `([0-9a-f]{16})`/) ?? [])[1];
  const body = cut < 0 ? "" : text.slice(cut + 6);
  const now = print16(Buffer.from(body, "utf8"));
  say(`  scorer ${which.toUpperCase()}: header says ${claimed}   the part below the line is now ${now}   the same: ${claimed === now ? "yes" : "NO"}`);
  if (claimed !== now) problem(`scorer ${which.toUpperCase()}'s scores are not the file that came back.`);
  scorings[which] = { body };
}
say();

// ---------------------------------------------------------------- 3. the reading
say("3. Each scoring read: one score and one reason for every test on every criterion");
let a;
let b;
try {
  a = parseScores(scorings[X].body, SHAPE);
  b = parseScores(scorings[Y].body, SHAPE);
} catch (error) {
  say(`  REFUSED: ${error.message}`);
  say();
  say("RESULT: no comparison was made");
  process.stdout.write(`${lines.join("\n")}\n`);
  process.exit(1);
}
say(`  tests ${TESTS.length}, criteria ${SHAPE.criteria.length}, so ${TESTS.length * SHAPE.criteria.length} scores each.`);
say(`  scorer ${XU}: ${a.length} scores, each with a reason.   scorer ${YU}: ${b.length} scores, each with a reason.`);
say("  A file with a score missing, given twice, not 1 to 4, or without a reason would have been refused here.");
say();

const result = compare(a, b, SHAPE);
const level = (rows, test, criterion) => rows.find((row) => row.test === test && row.criterion === criterion).level;

// ---------------------------------------------------------------- 4. agreement
say("4. Agreement (criterion 4)");
say(`  By test: ${share(result.byTest)} of the tests have two scorings that differ by at most one level on every criterion.`);
say(`  By pair of scores: ${share(result.byPair)} differ by at most one level.`);
const same = TESTS.flatMap((t) => SHAPE.criteria.map((c) => level(a, t, c) === level(b, t, c))).filter(Boolean).length;
say(`  Of those, the same level exactly: ${share({ agreed: same, of: result.byPair.of })}.`);
say();
say("  By criterion, of the 18 tests:");
for (const [letter, name] of Object.entries(CRITERIA)) {
  const exact = TESTS.filter((t) => level(a, t, letter) === level(b, t, letter)).length;
  say(`    ${letter}  ${name.padEnd(34)} within one level ${share(result.byCriterion[letter]).padEnd(16)} the same level ${share({ agreed: exact, of: TESTS.length })}`);
}
say();

// ---------------------------------------------------------------- 5. every test
say(`5. Every test: scorer ${XU}'s level / scorer ${YU}'s level on each criterion (criterion 2)`);
say("  test       A     B     C     D     E     largest difference");
for (const test of TESTS) {
  const cells = SHAPE.criteria.map((c) => `${level(a, test, c)}/${level(b, test, c)}`).join("   ");
  const largest = result.largestByTest[test];
  say(`  ${test.padEnd(10)} ${cells}   ${largest}${largest > 1 ? "   LARGE" : ""}`);
}
say("  The reason for each score is in the two scorings, beside the score.");
say();

// ---------------------------------------------------------------- 6. how the levels were used
say("6. How often each scorer gave each level, by criterion");
say("  A rubric whose scorers put every test on the same level would agree and say nothing. This shows the spread.");
say(`              scorer ${XU}: level 1  2  3  4      scorer ${YU}: level 1  2  3  4`);
for (const letter of SHAPE.criteria) {
  const spread = (rows) => [1, 2, 3, 4].map((n) => String(TESTS.filter((t) => level(rows, t, letter) === n).length).padStart(2)).join(" ");
  say(`    ${letter}                     ${spread(a)}                     ${spread(b)}`);
}
say();

// ---------------------------------------------------------------- 7. by hand
say("7. Three tests worked out by hand first");
if (ROUND === 3) say("  Not done in this round. What was written down beforehand is the five predictions, checked in part 11.");
else {
  say("  Chosen before any score was read. Their rows were read from the two files and compared by hand before this");
  say("  script existed.");
}
for (const [test, hand] of Object.entries(BY_HAND)) {
  const pairs = SHAPE.criteria.map((c) => `${c} ${level(a, test, c)}/${level(b, test, c)}`).join("  ");
  const ok = pairs === hand.pairs && result.largestByTest[test] === hand.largest;
  say(`  ${test.padEnd(9)} by hand: ${hand.pairs}, largest ${hand.largest}   script: ${pairs}, largest ${result.largestByTest[test]}   ${ok ? "AS AGREED BY HAND" : "DIFFERENT"}`);
  if (!ok) problem(`${test} did not come out as worked out by hand.`);
}
say();

// ---------------------------------------------------------------- 8. large differences
say("8. Each difference of more than one level, with both reasons and a note (criteria 5 and 6)");
const NOTES_NAME = ["agreement-notes.md", "agreement-notes-round-2.md", "agreement-notes-round-3.md"][ROUND - 1];
const notesPath = join(CONTEXT, NOTES_NAME);
const notes = {};
if (existsSync(notesPath)) {
  say(`  Notes read from participant/context/playwright/${NOTES_NAME}   ${print16(readFileSync(notesPath))}`);
  for (const line of readFileSync(notesPath, "utf8").split(/\r?\n/)) {
    const cells = line.split("|").map((cell) => cell.trim());
    if (cells.length >= 6 && TESTS.includes(cells[1]) && SHAPE.criteria.includes(cells[2])) notes[`${cells[1]} ${cells[2]}`] = { decision: cells[3], note: cells.slice(4, -1).join("|").trim() };
  }
} else {
  say("  There is no file of notes.");
}
say(`  Large differences between scorer ${XU} and scorer ${YU}: ${result.large.length}.`);
if (result.large.length === 0) say(`  None. No test has scorer ${XU} and scorer ${YU} more than one level apart on any criterion.${ROUND >= 2 ? " Scorers of different rounds are compared in part 10." : ""}`);
const used = new Set();
for (const one of result.large) {
  const key = `${one.test} ${one.criterion}`;
  used.add(key);
  say();
  say(`  ${one.test} on ${one.criterion} (${CRITERIA[one.criterion]}): scorer ${XU} ${one.a}, scorer ${YU} ${one.b}, apart by ${one.by}`);
  say(`    ${XU}'s reason: ${one.reasonA}`);
  say(`    ${YU}'s reason: ${one.reasonB}`);
  const note = notes[key];
  if (!note || !["revised", "stands"].includes(note.decision) || note.note === "") {
    say("    NOTE MISSING: nothing yet says whether the rubric was revised or why the disagreement stands.");
    problems += 1;
  } else {
    say(`    ${note.decision === "revised" ? "THE RUBRIC WAS REVISED" : "THE DISAGREEMENT STANDS"}: ${note.note}`);
  }
}
if (ROUND !== 3) for (const key of Object.keys(notes)) if (!used.has(key)) problem(`there is a note for ${key}, which is not a large difference.`);
say();

// ---------------------------------------------------------------- 9 and 10. the second round only
if (ROUND >= 2) {
  say("9. Where two levels both fitted: reasons that begin \"Between\"");
  say("  The changed rule asks a scorer to say so when two levels both fit. Each is a place the rubric did not decide.");
  const tie = (row) => row.reason.match(/^Between ([1-4]) and ([1-4])/);
  say(`                 scorer ${XU}   scorer ${YU}   both on the same test`);
  let bothAll = 0;
  for (const letter of SHAPE.criteria) {
    const of = (rows) => rows.filter((row) => row.criterion === letter && tie(row));
    const both = of(a).filter((row) => of(b).some((other) => other.test === row.test)).length;
    bothAll += both;
    say(`    ${letter}                ${String(of(a).length).padStart(2)}         ${String(of(b).length).padStart(2)}         ${String(both).padStart(2)}`);
  }
  const all = (rows) => rows.filter(tie);
  say(`    all 90           ${String(all(a).length).padStart(2)}         ${String(all(b).length).padStart(2)}         ${String(bothAll).padStart(2)}`);
  const wide = [...a.map((row) => [XU, row]), ...b.map((row) => [YU, row])].filter(([, row]) => tie(row) && Math.abs(Number(tie(row)[1]) - Number(tie(row)[2])) > 1);
  say(`  Ties across more than one level: ${wide.length}.`);
  for (const [who, row] of wide) say(`    scorer ${who}, ${row.test} on ${row.criterion}, gave ${row.level}: ${row.reason}`);
  say();

  say(ROUND === 3 ? "10. The three rounds side by side" : "10. The two rounds side by side");
  const first = Object.fromEntries(
    ["a", "b"].map((which) => {
      const text = read(`scores-${which}.md`).toString("utf8");
      return [which, parseScores(text.slice(text.indexOf("\n---\n\n") + 6), SHAPE)];
    }),
  );
  const earlier = ROUND === 3 ? ["a", "b", "c", "d"] : ["a", "b"];
  for (const which of earlier.slice(2)) {
    const text = read(`scores-${which}.md`).toString("utf8");
    first[which] = parseScores(text.slice(text.indexOf("\n---\n\n") + 6), SHAPE);
  }
  const four = { ...Object.fromEntries(earlier.map((which) => [which.toUpperCase(), first[which]])), [XU]: a, [YU]: b };
  say(
    ROUND === 3
      ? "  Every pairing of the six scorers. A and B: version 1. C and D: version 1 with rule 3 changed. E and F: version 2."
      : "  Every pairing of the four scorers. A and B had the first rule 3; C and D had the changed one.",
  );
  say("  pairing   tests agreeing      pairs within one level   pairs the same level   large differences");
  const names = Object.keys(four);
  const across = new Map();
  for (let i = 0; i < names.length; i += 1) {
    for (let j = i + 1; j < names.length; j += 1) {
      const r = compare(four[names[i]], four[names[j]], SHAPE);
      for (const one of r.large) {
        const key = `${one.test} ${one.criterion}`;
        across.set(key, [...(across.get(key) ?? []), `${names[i]} and ${names[j]}`]);
      }
      const exact = four[names[i]].filter((row) => level(four[names[j]], row.test, row.criterion) === row.level).length;
      say(`  ${names[i]} and ${names[j]}   ${share(r.byTest).padEnd(18)}  ${share(r.byPair).padEnd(23)}  ${share({ agreed: exact, of: 90 }).padEnd(21)}  ${r.large.length}`);
    }
  }
  say();
  say(`  Large differences between scorers of different rounds (criteria 5 and 6): ${across.size}.`);
  if (across.size === 0) say("  None.");
  for (const [key, pairs] of across) {
    const [t, c] = key.split(" ");
    used.add(key);
    say();
    say(`  ${t} on ${c} (${CRITERIA[c]}): ${names.map((n) => `${n} ${level(four[n], t, c)}`).join(", ")}. More than one level apart: ${pairs.join("; ")}.`);
    for (const n of new Set(pairs.flatMap((pair) => pair.split(" and ")))) say(`    ${n}'s reason: ${four[n].find((row) => row.test === t && row.criterion === c).reason}`);
    const note = notes[key];
    if (!note || !["revised", "stands"].includes(note.decision) || note.note === "") {
      say("    NOTE MISSING: nothing yet says whether the rubric was revised or why the disagreement stands.");
      problems += 1;
    } else {
      say(`    ${note.decision === "revised" ? "THE RUBRIC WAS REVISED" : "THE DISAGREEMENT STANDS"}: ${note.note}`);
    }
  }
  for (const key of Object.keys(notes)) if (!used.has(key)) problem(`there is a note for ${key}, which is not a large difference.`);
  say();
  const [P, Q] = ROUND === 3 ? ["c", "d"] : ["a", "b"];
  say(
    ROUND === 3
      ? "  Where the revision moved a score. For each criterion, of the 18 tests: how many both scorers of this round"
      : "  Where the changed rule moved a score. For each criterion, of the 18 tests: how many both round-two scorers",
  );
  say(ROUND === 3 ? "  put higher than both scorers of the second round (C and D, who had the same rule 3), and how many lower." : "  put higher than both round-one scorers, and how many lower.");
  for (const letter of SHAPE.criteria) {
    const up = TESTS.filter((t) => Math.min(level(a, t, letter), level(b, t, letter)) > Math.max(level(first[P], t, letter), level(first[Q], t, letter)));
    const down = TESTS.filter((t) => Math.max(level(a, t, letter), level(b, t, letter)) < Math.min(level(first[P], t, letter), level(first[Q], t, letter)));
    say(`    ${letter}  higher: ${up.length}${up.length ? ` (${up.join(", ")})` : ""}   lower: ${down.length}${down.length ? ` (${down.join(", ")})` : ""}`);
  }
  say();
}

// ---------------------------------------------------------------- 11. the third round only
if (ROUND === 3) {
  say("11. The predictions, written down before either scorer answered");
  say(`  From logs/round-3-predictions.txt. A prediction HELD only if it is true of both scorers.`);
  const tie = (rows, t, c) => /^Between [1-4] and [1-4]/.test(rows.find((row) => row.test === t && row.criterion === c).reason);
  const both = (tests, c, want) => tests.every((t) => level(a, t, c) === want && level(b, t, c) === want);
  const shown = (tests, c) => tests.map((t) => `${t} ${level(a, t, c)}/${level(b, t, c)}`).join(", ");
  const ord = TESTS.filter((t) => t.startsWith("ORD-"));
  const p1 = ["DIR-T07", "DIR-T08", "DIR-T10"];
  const p3 = ["DIR-T01", "DIR-T05", "DIR-T07", "DIR-T08", "DIR-T12"];
  const used = (rows) => new Set(TESTS.map((t) => level(rows, t, "B"))).size;
  const tiesBoth = TESTS.flatMap((t) => SHAPE.criteria.map((c) => tie(a, t, c) && tie(b, t, c))).filter(Boolean).length;
  const ordTies = ord.filter((t) => tie(a, t, "A") || tie(b, t, "A"));
  const report = (name, held, detail) => say(`  ${name} ${held ? "HELD" : "DID NOT HOLD"}. ${detail}`);
  report("P1", both(p1, "B", 2), `Level 2 on B expected. ${XU}/${YU}: ${shown(p1, "B")}`);
  report("P2", both(ord, "A", 4) && ordTies.length === 0, `Level 4 on A and no tie expected. ${XU}/${YU}: ${shown(ord, "A")}. Marked as a tie by either scorer: ${ordTies.length ? ordTies.join(", ") : "none"}`);
  report("P3", both(p3, "D", 3), `Level 3 on D expected. ${XU}/${YU}: ${shown(p3, "D")}`);
  report("P4", used(a) >= 2 && used(b) >= 2, `At least two levels used on B expected. Scorer ${XU} used ${used(a)}, scorer ${YU} used ${used(b)}.`);
  report("P5", tiesBoth < 27, `Fewer than 27 ties marked by both scorers expected. There were ${tiesBoth}.`);
  say("  A prediction that did not hold is a finding about the rubric, not a fault in this record.");
  say();
}

// ---------------------------------------------------------------- the end
say("What this record does not show:");
say("  - That either score is right. It compares two scorings with each other, not with the truth.");
say("  - That two people would agree as much. Both scorers are sessions of one AI model and read alike.");
say(`  - That the second scorer could not have seen the first. How that was arranged is in scores-${Y}.md.`);
say("  - That a scorer did not know another scorer existed. The rubric and the fact sheet each say \"both scorers\".");
say("  - That each scoring is the file that came back. Its fingerprint and its text are in one file, both put there");
say("    by the assistant. The check in part 2 shows only that they still agree.");
if (ROUND === 3) say("  - When the predictions were written. This script holds them as its own copy and does not read that file.");
say();
const anyLarge = result.large.length > 0 || used.size > 0;
const done = anyLarge ? "RESULT: the comparison is complete, and every large difference has its note" : "RESULT: the comparison is complete. There was no large difference, so no note was needed";
say(problems === 0 ? done : `RESULT: not complete. ${problems} thing(s) above need attention.`);

const text = `${lines.join("\n")}\n`;
if (/\/Users\/|\/home\/|\/private\/tmp/.test(text)) {
  console.error("Refused: the record holds a home-folder or temporary path.");
  process.exit(2);
}
process.stdout.write(text);
if (!DRY) {
  writeFileSync(RECORD, text);
  process.stderr.write(`Written: participant/evidence/playwright-high-value-rubric/attempt-001/logs/${RECORD_NAME} (${lines.length} lines)\n`);
}
process.exit(problems === 0 ? 0 : 1);
