/*
 * The check for the playwright-automation-candidates quest.
 *
 *   node tools/automation-candidates-check.ts                 checks, and writes the log
 *   node tools/automation-candidates-check.ts --packet DIR    writes what a second decider is given, into DIR
 *
 * Node 22.18 or later. It starts no application and no browser, and contacts nothing. It can be run from any folder.
 *
 *   reads    participant/context/playwright/requirements.md           (the requirements' identifiers and importance)
 *            participant/context/playwright/automation-criteria.md
 *            participant/context/playwright/candidate-decisions.md
 *            participant/evidence/playwright-automation-candidates/attempt-001/logs/second-decisions/:
 *            each round's packet and its readers' answers
 *   writes   participant/evidence/playwright-automation-candidates/attempt-001/logs/decision-check.txt
 *            and the same bytes to .../playwright-attempt-011/logs/decision-check.txt, where the application looks
 *
 * IT IS WRITTEN FOR THESE TWO DOCUMENTS, AS THEY ARE. The whole criteria file must be, byte for byte, the text this
 * check was written for: CRITERIA_SHA. So an honest
 * rewording of the criteria fails this check until CRITERIA_SHA is changed here, by someone who has read decide()
 * against the new words. The trials of PART 6 also depend on sentences of these documents.
 *
 * THE RULE IS WRITTEN TWICE: in the criteria file, in words, and here, in decide(). That the two mean the same is
 * read by a person. It is not tested.
 *
 * WHAT problems() TESTS, by the quest's criteria
 *   1. "Used consistently": each idea's rule step, decision and named criteria are the ones decide() gives for the
 *      levels the idea states and for whether it says its faults are all covered. Its score is the sum of its levels.
 *   2. Every idea has a decision that is one of automate, manual, drop. There are at least twelve ideas, numbered
 *      C-01 upward with none missing. Every line of an idea is one of its seventeen fields, each once, in order. The
 *      file has its five sections and no other, ideas only in section 3, and one table, in section 4.
 *   3. Every decision names at least one criterion, each one of F, S, V, J, C.
 *   4. At least three ideas are not automated.
 *   5. A manual decision's "Instead" says Who, When and How, with at least fifteen words of how, a sentence that
 *      begins "If" for what happens when it is not as it should be, and none of a few empty phrases. A dropped one says what is accepted. An automated one says "not applicable".
 *   6. See PART 4: the second deciders. That is not in problems(): it reads other files.
 *   7. No decision names C alone, and no automated idea's reason uses a word of ease (easy, quick, cheap, simple,
 *      trivial). PART 3 also tries every combination of levels on decide().
 *
 * WHAT IT CANNOT TELL
 *   - That a level is right for its idea, or that a fact is true. Whether a fault could come back in most sprints is
 *     a judgment, and it is the judgment the second deciders make again.
 *   - That "Covered: all" is right. It checks that the ideas named exist and are not dropped.
 *   - That a reason is good, or that a manual check could really be done from its line.
 *   - That a reason does not, in its meaning, rest on ease: it looks for a handful of words.
 *   - That the decisions were not changed after the second deciders answered, in the fields they are not given.
 *     Whoever holds these files can rewrite any of them, the second deciders' answers included.
 *   - That the second deciders were independent, or who they are. It reads the files it is given.
 */
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const SELF = fileURLToPath(import.meta.url);
const TESTS = resolve(dirname(SELF), "..");
const PARTICIPANT = resolve(TESTS, "..", "..");
const REPO = resolve(PARTICIPANT, "..");
const ATTEMPT = join(PARTICIPANT, "evidence", "playwright-automation-candidates", "attempt-001");          // the folder the quest names
const REQUIREMENTS = join(PARTICIPANT, "context", "playwright", "requirements.md");
const CRITERIA = join(PARTICIPANT, "context", "playwright", "automation-criteria.md");
const DECISIONS = join(PARTICIPANT, "context", "playwright", "candidate-decisions.md");
const SECOND = join(ATTEMPT, "logs", "second-decisions");
const LOG = join(ATTEMPT, "logs", "decision-check.txt");
/** The application calls the attempt playwright-attempt-011 and looks for the log in a folder of that name. The same bytes are written there. */
const APP_COPY = join(PARTICIPANT, "evidence", "playwright-automation-candidates", "playwright-attempt-011", "logs", "decision-check.txt");

const CRITERIA_SHA = "77500feae5eda72f45d7773a19455bef41cccb0cf4b1b56604c558cd34ec5b18";
const LETTERS = ["F", "S", "V", "J", "C"];
const DECISION_WORDS = ["automate", "manual", "drop"];
const FACTS = ["Checks", "Requirement", "How often the fault could come back", "What the test would touch", "If the fault is missed", "What kind of question it is", "What the test needs", "Overlaps with"];
const JUDGED = ["Levels", "Covered", "Rule step", "Decision", "Criteria", "Reason", "Instead", "Score", "Gut"];
const FIELDS = [...FACTS, ...JUDGED];
const SECTIONS = ["## 1. ", "## 2. ", "## 3. ", "## 4. ", "## 5. "];
const MINIMUM_IDEAS = 12;
const MINIMUM_NOT_AUTOMATED = 3;
const MINIMUM_SECOND = 6;
const SHARE_NEEDED = 0.75;          // "at least three of every four"
const LAST_STEP = 6;
const RULE_ROWS = [
  "| 1 | V1 | drop | V |",
  "| 2 | Every fault this idea would catch is caught by other ideas that are not dropped | drop | V |",
  "| 3 | J1 or J2 | manual | V and J |",
  "| 4 | S1 | manual | V and S |",
  "| 5 | F1, or C1 with F2 | manual | V and F if F1; V, F and C if not |",
  "| 6 | Anything else | automate | V and J, and F if it is F3 |",
];
const EASE = /\b(eas(y|ier|iest|ily|e)|quick\w*|cheap\w*|simpl\w*|trivial\w*|effort\w*|no effort|costs? (nothing|little)|\w+-minute)\b/i;
const EMPTY = /\b(nobody|no one|not applicable|not decided|to be decided|tbd|someone|whoever|when there is time|some ?time)\b/i;

type Levels = Record<string, number>;
type Idea = { id: string; title: string; fields: Record<string, string>; problems: string[] };
type Outcome = { step: number; decision: string; criteria: string[] };

/** THE RULE. The first step that applies gives the decision. `covered` is true when every fault the idea would catch is caught by other ideas that are not dropped. */
function decide(l: Levels, covered: boolean): Outcome {
  const { F, S, V, J, C } = l;
  if (V === 1) return { step: 1, decision: "drop", criteria: ["V"] };
  if (covered) return { step: 2, decision: "drop", criteria: ["V"] };
  if (J === 1 || J === 2) return { step: 3, decision: "manual", criteria: ["V", "J"] };
  if (S === 1) return { step: 4, decision: "manual", criteria: ["V", "S"] };
  if (F === 1) return { step: 5, decision: "manual", criteria: ["V", "F"] };
  if (C === 1 && F === 2) return { step: 5, decision: "manual", criteria: ["V", "F", "C"] };
  return { step: 6, decision: "automate", criteria: ["V", "J", ...(F === 3 ? ["F"] : [])] };
}

const suggested = (score: number) => (score >= 12 ? "automate" : score >= 9 ? "manual" : "drop");
const sha = (data: string | Buffer) => createHash("sha256").update(data).digest("hex");
const tidy = (text: string) => text.split(REPO + "/").join("").split(REPO).join("REPO");
const words = (text: string) => text.split(/\s+/).filter((word) => /[A-Za-z0-9]/.test(word)).length;
const same = (a: string[], b: string[]) => a.length === b.length && [...a].sort().join(",") === [...b].sort().join(",");
const unix = (text: string) => text.replace(/\r\n/g, "\n");
const split = (cell: string) => cell.split(",").map((part) => part.trim()).filter(Boolean);
/** Anything that looks like an idea's identifier, however it is written: C-19, C-1, C19, C 19, Idea 19. */
const looksLikeIdea = (text: string) => [...text.matchAll(/(?<![A-Za-z0-9-])(?:C-\d+|C \d+|C\d{2,}|Idea \d+)[A-Za-z]?\b/gi)].map((m) => m[0]);
const scoreOf = (levels: Levels) => LETTERS.reduce((sum, letter) => sum + levels[letter], 0);

function parseLevels(text: string): Levels | null {
  const found = text.trim().match(/^F([1-3]) S([1-3]) V([1-3]) J([1-3]) C([1-3])$/);
  return found ? { F: +found[1], S: +found[2], V: +found[3], J: +found[4], C: +found[5] } : null;
}

/** The text under a heading, up to the next heading of the same depth or less. "" if the heading is not there, or is there twice. */
function under(text: string, heading: string): string {
  const depth = heading.match(/^#+/)?.[0].length ?? 2;
  const lines = text.split("\n");
  const at = lines.map((line, index) => (line.startsWith(heading) ? index : -1)).filter((index) => index >= 0);
  if (at.length !== 1) return "";
  const rest = lines.slice(at[0] + 1);
  const end = rest.findIndex((line) => { const marks = line.match(/^#+(?= )/)?.[0].length; return marks !== undefined && marks <= depth; });
  return (end < 0 ? rest : rest.slice(0, end)).join("\n");
}

function tableRows(text: string): string[][] {
  const rows: string[][] = [];
  let inTable = 0;
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (!line.startsWith("|")) { inTable = 0; continue; }
    inTable += 1;
    if (inTable > 2) rows.push(line.slice(1, line.endsWith("|") ? -1 : undefined).split("|").map((cell) => cell.trim()));
  }
  return rows;
}
const tables = (text: string) => text.split("\n").filter((line, index, all) => line.trim().startsWith("|") && !(all[index - 1] ?? "").trim().startsWith("|")).length;

/** The whole criteria file, with one kind of line ending. */
const core = (criteria: string) => unix(criteria);

/** The ideas of section 3, each with its fields and what is wrong with its form. */
function readIdeas(decisions: string): { ideas: Idea[]; problems: string[] } {
  const problems: string[] = [];
  const section = under(decisions, "## 3. ");
  if (!section) return { ideas: [], problems: ["The decisions file has no section 3, or has two"] };
  const parts = section.split(/^(?=### )/m);
  if (parts[0].trim()) problems.push("Section 3 has text before its first idea");
  const ideas: Idea[] = [];
  for (const part of parts.slice(1)) {
    const lines = part.split("\n");
    const head = lines[0].match(/^### (C-\d\d)\. (.+)$/);
    if (!head) { problems.push(`An idea in section 3 is headed "${lines[0].slice(0, 40)}", and not "### C-NN. Title"`); continue; }
    const idea: Idea = { id: head[1], title: head[2].trim(), fields: {}, problems: [] };
    const order: string[] = [];
    for (const line of lines.slice(1)) {
      if (!line.trim()) continue;
      const field = line.match(/^- ([A-Za-z ]+): (.*)$/);
      if (!field || !FIELDS.includes(field[1])) { idea.problems.push(`${idea.id} has a line that is not one of its fields: "${line.slice(0, 50)}"`); continue; }
      if (field[1] in idea.fields) idea.problems.push(`${idea.id} gives "${field[1]}" twice`);
      idea.fields[field[1]] = field[2].trim();
      order.push(field[1]);
    }
    for (const name of FIELDS) if (!(name in idea.fields)) { idea.problems.push(`${idea.id} has no "${name}"`); idea.fields[name] = ""; }
    if (!idea.problems.length && order.join("|") !== FIELDS.join("|")) idea.problems.push(`${idea.id} does not give its fields in the order facts first, decision after`);
    if (words(idea.title) < 4) idea.problems.push(`${idea.id} has a title of ${words(idea.title)} words`);
    ideas.push(idea);
  }
  return { ideas, problems };
}

const overlaps = (idea: Idea) => (idea.fields["Overlaps with"] === "none" ? [] : split(idea.fields["Overlaps with"]));
const covered = (idea: Idea) => idea.fields["Covered"].startsWith("all: ");

/** Everything wrong with the two documents. An empty list means nothing was found. */
function problems(requirementsRaw: string, criteriaRaw: string, decisionsRaw: string): string[] {
  const criteria = unix(criteriaRaw), decisions = unix(decisionsRaw);
  const found: string[] = [];
  const importance = new Map([...unix(requirementsRaw).matchAll(/^\| (REQ-\d+) \| (must|should|could) \|/gm)].map((m) => [m[1], m[2]]));

  // ---- the criteria file
  if (sha(core(criteria)) !== CRITERIA_SHA) found.push("The criteria file is not, byte for byte, the text this check was written for");
  const section1 = under(criteria, "## 1. ");
  const headings = section1.split("\n").filter((line) => line.startsWith("### ")).map((line) => line.slice(4, 5));
  if (headings.join("") !== LETTERS.join("")) found.push("Section 1 of the criteria file does not have exactly the five criteria F, S, V, J, C, in that order");
  for (const letter of LETTERS) {
    const rows = tableRows(under(criteria, `### ${letter}. `));
    if (rows.length !== 3 || rows.some((row, index) => row[0] !== `${letter}${index + 1}` || row.length !== 2 || words(row[1]) < 4))
      found.push(`The criteria file does not give ${letter} three levels, ${letter}1 to ${letter}3, each with at least four words`);
  }
  const ruleSection = under(criteria, "## 2. ");
  const ruleLines = ruleSection.split("\n").filter((line) => /^\| \d+ \|/.test(line.trim())).map((line) => line.trim());
  if (ruleLines.length !== RULE_ROWS.length || ruleLines.some((line, index) => line !== RULE_ROWS[index]) || tableRows(ruleSection).length !== RULE_ROWS.length)
    found.push(`The criteria file's table of steps is not, letter for letter, the ${RULE_ROWS.length} steps this check works by`);

  // ---- the form of the decisions file
  const twos = decisions.split("\n").filter((line) => /^## /.test(line));
  if (twos.length !== SECTIONS.length || twos.some((line, index) => !line.startsWith(SECTIONS[index]))) found.push("The decisions file does not have exactly its five sections, numbered 1 to 5");
  const outside = decisions.replace(under(decisions, "## 3. "), "");
  if (/^###/m.test(outside)) found.push("The decisions file has a heading of an idea's depth outside section 3");
  if (tables(decisions) !== 1 || tables(under(decisions, "## 4. ")) !== 1) found.push("The decisions file does not have exactly one table, in section 4");

  // ---- the ideas
  const { ideas, problems: formProblems } = readIdeas(decisions);
  found.push(...formProblems);
  for (const idea of ideas) found.push(...idea.problems);
  if (ideas.length < MINIMUM_IDEAS) found.push(`There are ${ideas.length} ideas, and at least ${MINIMUM_IDEAS} are needed`);
  ideas.forEach((idea, index) => { if (idea.id !== `C-${String(index + 1).padStart(2, "0")}`) found.push(`The idea in place ${index + 1} is numbered ${idea.id}`); });
  const ids = new Set(ideas.map((idea) => idea.id));
  for (const mention of new Set(looksLikeIdea(decisions))) /* a level of cost, C1 to C3, is not taken for an idea */ if (!ids.has(mention)) found.push(`The decisions file mentions ${mention}, which is not an idea with its own heading in section 3`);
  const decisionOf = new Map(ideas.map((idea) => [idea.id, idea.fields["Decision"]]));
  const reasons = new Map<string, string>();

  for (const idea of ideas) {
    if (idea.problems.length) continue;                // its fields cannot be relied on
    const f = idea.fields;
    for (const name of FACTS.slice(0, 7)) if (name !== "Requirement" && words(f[name]) < 3) found.push(`${idea.id} says too little for "${name}": ${words(f[name])} words`);
    const requirement = f["Requirement"];
    if (requirement.startsWith("none: ")) { if (words(requirement) < 4) found.push(`${idea.id} does not say why it has no requirement`); }
    else if (!/^REQ-\d+ \((must|should|could)\)(, REQ-\d+ \((must|should|could)\))*$/.test(requirement)) found.push(`${idea.id} does not give its requirement as "REQ-NN (importance)", or as "none: " and why`);
    else for (const [, one, word] of requirement.matchAll(/(REQ-\d+) \((\w+)\)/g)) {
      if (!importance.has(one)) found.push(`${idea.id} names ${one}, which is not in the requirements file`);
      else if (importance.get(one) !== word) found.push(`${idea.id} calls ${one} a "${word}", and the requirements file calls it a "${importance.get(one)}"`);
    }
    const others = overlaps(idea);
    if (f["Overlaps with"] !== "none" && !/^C-\d\d(, C-\d\d)*$/.test(f["Overlaps with"])) found.push(`${idea.id} does not give what it overlaps with as "none" or as identifiers with commas between`);
    for (const other of others) {
      if (!ids.has(other) || other === idea.id) found.push(`${idea.id} says it overlaps with ${other}, which is itself or is not an idea`);
      else if (!overlaps(ideas.find((one) => one.id === other)!).includes(idea.id)) found.push(`${idea.id} says it overlaps with ${other}, and ${other} does not say so back`);
    }
    const cover = f["Covered"];
    if (!others.length ? cover !== "none" : !/^(part|all): /.test(cover) || words(cover) < 9) found.push(`${idea.id} does not say whether its faults are covered: "none" where it overlaps with nothing, and otherwise "part: " or "all: " and at least eight words of why`);
    if (covered(idea)) for (const other of others) if (decisionOf.get(other) === "drop") found.push(`${idea.id} is said to be covered by ${other}, which is dropped`);

    const levels = parseLevels(f["Levels"]);
    if (!levels) { found.push(`${idea.id} does not give its levels as "F? S? V? J? C?", each 1 to 3`); continue; }
    if (!DECISION_WORDS.includes(f["Decision"])) found.push(`${idea.id} has the decision "${f["Decision"]}", which is not automate, manual or drop`);
    const named = split(f["Criteria"]);
    if (!named.length) found.push(`${idea.id} names no criterion`);
    if (named.some((letter) => !LETTERS.includes(letter))) found.push(`${idea.id} names a criterion that is not one of F, S, V, J, C`);
    if (named.length && named.every((letter) => letter === "C")) found.push(`${idea.id} rests on C alone, which is how easy the test is`);
    const expected = decide(levels, covered(idea) && others.length > 0);
    if (f["Rule step"] !== String(expected.step)) found.push(`${idea.id} gives rule step ${f["Rule step"]}, and by its levels the first step that applies is ${expected.step}`);
    if (f["Decision"] !== expected.decision) found.push(`${idea.id} is decided "${f["Decision"]}", and by its levels the rule gives "${expected.decision}"`);
    if (!same(named, expected.criteria)) found.push(`${idea.id} names the criteria ${named.join(", ") || "(none)"}, and step ${expected.step} names ${expected.criteria.join(", ")}`);
    if (f["Score"] !== String(scoreOf(levels))) found.push(`${idea.id} gives the score ${f["Score"]}, and its levels add up to ${scoreOf(levels)}`);
    if (!DECISION_WORDS.includes(f["Gut"])) found.push(`${idea.id} has the gut decision "${f["Gut"]}", which is not automate, manual or drop`);
    if (words(f["Reason"]) < 15) found.push(`${idea.id} has a reason of ${words(f["Reason"])} words, and at least 15 are needed`);
    if (reasons.has(f["Reason"])) found.push(`${idea.id} has, letter for letter, the reason of ${reasons.get(f["Reason"])}`);
    reasons.set(f["Reason"], idea.id);
    if (f["Decision"] === "automate" && EASE.test(f["Reason"])) found.push(`${idea.id} is automated, and its reason speaks of ease: "${f["Reason"].match(EASE)![0]}"`);
    const instead = f["Instead"];
    if (f["Decision"] === "manual") {
      const parts = instead.match(/^Who: (.+?) When: (.+?) How: (.+)$/);
      if (!parts || words(parts[1]) < 3 || words(parts[2]) < 3 || words(parts[3]) < 15 || EMPTY.test(parts[1]) || EMPTY.test(parts[2]) || !/\bIf\b/.test(parts[3])) found.push(`${idea.id} is manual and does not say who checks, when, and how, in that form and in enough words`);
    } else if (f["Decision"] === "drop") {
      if (!instead.startsWith("Accepted: ") || words(instead) < 8 || EMPTY.test(instead)) found.push(`${idea.id} is dropped and does not say what is accepted`);
    } else if (f["Decision"] === "automate" && instead !== "not applicable") found.push(`${idea.id} is automated, and its "Instead" is not "not applicable"`);
  }
  const notAutomated = ideas.filter((idea) => ["manual", "drop"].includes(idea.fields["Decision"])).length;
  if (notAutomated < MINIMUM_NOT_AUTOMATED) found.push(`${notAutomated} ideas are not automated, and at least ${MINIMUM_NOT_AUTOMATED} are needed`);

  // ---- section 4: where the rule, the score and the gut differ
  const compared = ideas.filter((idea) => !idea.problems.length && parseLevels(idea.fields["Levels"])).map((idea) => ({ id: idea.id, rule: idea.fields["Decision"], score: suggested(scoreOf(parseLevels(idea.fields["Levels"])!)), gut: idea.fields["Gut"] }));
  const expectedRows = compared.filter((row) => row.score !== row.rule || row.gut !== row.rule);
  const section4 = under(decisions, "## 4. ");
  const rows4 = tableRows(section4);
  if (rows4.length !== expectedRows.length || rows4.some((row, index) => row.length !== 5 || row[0] !== expectedRows[index].id || row[1] !== expectedRows[index].rule || row[2] !== expectedRows[index].score || row[3] !== expectedRows[index].gut || words(row[4]) < 8))
    found.push(`Section 4 does not list exactly the ideas whose score or gut differs from the rule (${expectedRows.map((row) => row.id).join(", ") || "none"}), each with the three decisions and a reason of at least 8 words`);
  const counts = `The score disagrees with the rule on ${compared.filter((row) => row.score !== row.rule).length} of ${ideas.length} ideas, and the gut on ${compared.filter((row) => row.gut !== row.rule).length} of ${ideas.length}.`;
  if (!section4.includes(counts)) found.push(`Section 4 does not have the sentence "${counts}"`);
  const dates = [...under(decisions, "## 5. ").matchAll(/\b(20\d\d-\d\d-\d\d)\b/g)].map((m) => m[1]);
  if (!dates.length) found.push("Section 5 does not give a date on which the decisions are looked at again");
  return found;
}

/** What a second decider is given: the criteria, the shop's facts, and each idea's facts. No level, cover, step, decision, reason, score or gut. */
function packet(criteria: string, decisions: string): string {
  const { ideas } = readIdeas(unix(decisions));
  const lines = ["# The ideas, with their facts and without any decision", "", "## The shop, as the facts take it", "", under(unix(decisions), "## 1. ").trim(), "", "## The ideas", ""];
  for (const idea of ideas) lines.push(`### ${idea.id}. ${idea.title}`, "", ...FACTS.map((name) => `- ${name}: ${idea.fields[name] ?? ""}`), "");
  return `${unix(criteria).trim()}\n\n---\n\n${lines.join("\n")}\n`;
}

// ---------------------------------------------------------------- the second deciders

type Row = { levels: string; step: string; decision: string };
type Reader = { file: string; reader: number; rows: Map<string, Row>; problems: string[]; packet: string; sha: string };
/** A level a decider was not asked for is written "-": F- S1 V3 J3 C-. */
const ROW = /^(C-\d\d) \| (F[1-3-] S[1-3-] V[1-3-] J[1-3-] C[1-3-]) \| ([1-9]) \| (automate|manual|drop)$/;
/** How many of a row's levels were given, and how many of those are the file's. */
const levelsGiven = (row: string, file: string) => { const mine = row.split(" "), theirs = file.split(" "); const given = mine.filter((token) => !token.endsWith("-")); return { given: given.length, same: mine.filter((token, index) => !token.endsWith("-") && token === theirs[index]).length }; };

function readRows(text: string, ids: Set<string> | null): { rows: Map<string, Row>; problems: string[]; packet: string } {
  const rows = new Map<string, Row>(), problems: string[] = [];
  let packetSha = "";
  for (const raw of unix(text).split("\n")) {
    const line = raw.trim();
    const stamp = line.match(/^# packet sha256: ([0-9a-f]{64})$/);
    if (stamp) { if (packetSha) problems.push("two lines naming a packet"); packetSha = stamp[1]; continue; }
    if (!line || line.startsWith("#")) continue;
    const row = line.match(ROW);
    if (!row) { problems.push(`a line that is not "C-NN | F? S? V? J? C? | step | decision": "${line.slice(0, 50)}"`); continue; }
    if (ids && !ids.has(row[1])) problems.push(`${row[1]}, which is not an idea`);
    if (rows.has(row[1])) problems.push(`${row[1]} twice`);
    rows.set(row[1], { levels: row[2], step: row[3], decision: row[4] });
  }
  return { rows, problems, packet: packetSha };
}

// ---------------------------------------------------------------- the log

class Log {
  lines: string[];
  failed: string[] = [];
  count = 0;
  constructor(...head: string[]) { this.lines = [...head]; }
  out(...lines: string[]) { this.lines.push(...(lines.length ? lines : [""])); }
  part(title: string, ...lines: string[]) { this.lines.push("", "=".repeat(78), title, ...lines); }
  check(label: string, ok: boolean) {
    this.count += 1;
    this.lines.push(`  ${ok ? "ok  " : "FAIL"} ${label}`);
    if (!ok) this.failed.push(label);
  }
  save(file: string) {
    this.lines.push("", this.failed.length ? `RESULT: ${this.failed.length} OF ${this.count} CHECKS FAILED.` : `RESULT: ALL CHECKS PASSED. ${this.count} checks.`);
    mkdirSync(dirname(file), { recursive: true });
    const text = this.lines.map(tidy).join("\n") + "\n";
    writeFileSync(file, text);
    mkdirSync(dirname(APP_COPY), { recursive: true });
    writeFileSync(APP_COPY, text);
    console.log(`${relative(ATTEMPT, file)}: ${this.lines[this.lines.length - 1]}`);
    for (const label of this.failed) console.log(`  FAILED: ${label}`);
  }
}

function main(): number {
  const requirements = readFileSync(REQUIREMENTS, "utf8"), criteria = readFileSync(CRITERIA, "utf8"), decisions = readFileSync(DECISIONS, "utf8");
  const at = process.argv.indexOf("--packet");
  if (at >= 0) {
    const folder = process.argv[at + 1];
    if (!folder) { console.log("--packet needs a folder"); return 2; }
    const text = packet(criteria, decisions);
    const leaked = JUDGED.filter((name) => new RegExp(`^- ${name}: `, "m").test(text));
    if (leaked.length) { console.log(`STOPPED: the packet would hold a decision field: ${leaked.join(", ")}`); return 1; }
    mkdirSync(folder, { recursive: true });
    writeFileSync(join(folder, "packet.md"), text);
    console.log(`packet.md written, sha256 ${sha(text)}: the criteria and ${readIdeas(unix(decisions)).ideas.length} ideas' facts. No level, cover, step, decision, reason, score or gut is in it.`);
    return 0;
  }
  if (process.argv.length > 2) { console.log("Give no argument, or --packet DIR."); return 2; }
  mkdirSync(dirname(LOG), { recursive: true });
  writeFileSync(LOG, "THE CHECK DID NOT FINISH. It was started and stopped before it wrote its result. Nothing here is a result.\n");

  const log = new Log("The check of the automation decisions", "playwright-automation-candidates, attempt playwright-attempt-011, whose evidence is in the folder attempt-001 that the quest names. Written by tests/playwright/tools/automation-candidates-check.ts.",
    "It starts no application and no browser, and contacts nothing. The shop and its facts are made up.");
  log.part("PART 1. WHAT WAS READ");
  for (const [name, file, text] of [["the criteria", CRITERIA, criteria], ["the decisions", DECISIONS, decisions], ["the requirements", REQUIREMENTS, requirements], ["this program", SELF, readFileSync(SELF, "utf8")]] as const)
    log.out(`  ${name}: ${relative(REPO, file)}, sha256 ${sha(text).slice(0, 16)}`);

  log.part("PART 2. THE TWO DOCUMENTS (criteria 1, 2, 3, 4 and 5)");
  const found = problems(requirements, criteria, decisions);
  const { ideas } = readIdeas(unix(decisions));
  const ids = new Set(ideas.map((idea) => idea.id));
  const by = (word: string) => ideas.filter((idea) => idea.fields["Decision"] === word).map((idea) => idea.id);
  for (const problem of found) log.out(`  PROBLEM: ${problem}`);
  log.check(`[decisions] [criteria] problems() found nothing wrong with the two documents (${found.length} problems)`, found.length === 0);
  log.check(`[decisions] criterion 2: there are ${ideas.length} ideas, at least ${MINIMUM_IDEAS}, and each has one decision: automate ${by("automate").length}, manual ${by("manual").length}, drop ${by("drop").length}`,
    ideas.length >= MINIMUM_IDEAS && by("automate").length + by("manual").length + by("drop").length === ideas.length);
  log.check("[decisions] criterion 3: every idea names at least one criterion, and each named is one of F, S, V, J, C", ideas.length > 0 && ideas.every((idea) => { const named = split(idea.fields["Criteria"]); return named.length > 0 && named.every((l) => LETTERS.includes(l)); }));
  log.check(`[decisions] criterion 4: ${by("manual").length + by("drop").length} ideas are not automated, at least ${MINIMUM_NOT_AUTOMATED}: manual ${by("manual").join(", ")}; drop ${by("drop").join(", ")}`, by("manual").length + by("drop").length >= MINIMUM_NOT_AUTOMATED);
  log.check(`[decisions] criterion 5: each of the ${by("manual").length} manual ideas has a line of the form Who, When, How. THAT IT COULD BE DONE FROM THE LINE IS NOT TESTED`, by("manual").length > 0 && ideas.filter((idea) => idea.fields["Decision"] === "manual").every((idea) => /^Who: .+ When: .+ How: .+$/.test(idea.fields["Instead"])));
  log.check("[decisions] [program] criterion 1: each idea's step, decision and named criteria are what this program's rule gives for the levels and the cover the idea states", ideas.length > 0 && ideas.every((idea) => {
    const levels = parseLevels(idea.fields["Levels"]); if (!levels) return false;
    const expected = decide(levels, covered(idea) && overlaps(idea).length > 0);
    return idea.fields["Rule step"] === String(expected.step) && idea.fields["Decision"] === expected.decision && same(split(idea.fields["Criteria"]), expected.criteria);
  }));
  const steps = new Map<string, string[]>();
  for (const idea of ideas) steps.set(idea.fields["Rule step"], [...(steps.get(idea.fields["Rule step"]) ?? []), idea.id]);
  log.out("  The steps of the rule, and the ideas each decided:");
  for (let step = 1; step <= LAST_STEP; step += 1) log.out(`    step ${step}: ${(steps.get(String(step)) ?? []).join(", ") || "NO IDEA. This step is used by none of the ideas, so nothing here shows it at work"}`);

  log.part("PART 3. NO DECISION RESTS ON EASE ALONE (criterion 7)", "C is about how easy a test is to build, and S in part about how easy it is to keep. The rule never automates because of either.",
    "It does keep tests MANUAL because of them, in steps 4 and 5, and names V beside them: the check is still made, by a person. The ideas so decided are listed below.");
  log.check("[decisions] no idea names C alone", ideas.length > 0 && ideas.every((idea) => !split(idea.fields["Criteria"]).every((l) => l === "C")));
  let tried = 0, alone = 0, automatedOnC = 0, annoyanceKept = 0;
  const seen = new Set<number>();
  for (const F of [1, 2, 3]) for (const S of [1, 2, 3]) for (const V of [1, 2, 3]) for (const J of [1, 2, 3]) for (const C of [1, 2, 3]) for (const cover of [false, true]) {
    const outcome = decide({ F, S, V, J, C }, cover);
    tried += 1; seen.add(outcome.step);
    if (outcome.criteria.every((l) => l === "C")) alone += 1;
    if (outcome.decision === "automate" && outcome.criteria.includes("C")) automatedOnC += 1;
    if (V === 1 && outcome.decision !== "drop") annoyanceKept += 1;
  }
  log.check(`[program] this program's rule, tried on all ${tried} combinations of levels and cover: no outcome names C alone (${alone}); no automated outcome names C at all (${automatedOnC}); no annoyance, V1, is kept (${annoyanceKept}); all ${LAST_STEP} steps are reached (${[...seen].sort().join("")}). This tests the program, not the documents`,
    alone === 0 && automatedOnC === 0 && annoyanceKept === 0 && seen.size === LAST_STEP);
  log.out(`  FOR A PERSON TO READ. Kept manual because what they touch is changing (step 4): ${(steps.get("4") ?? []).join(", ") || "none"}. Kept manual because of what they need (step 5, naming C): ${ideas.filter((idea) => idea.fields["Rule step"] === "5" && split(idea.fields["Criteria"]).includes("C")).map((idea) => idea.id).join(", ") || "none"}.`);
  const easyNot = ideas.filter((idea) => idea.fields["Decision"] !== "automate" && /C3$/.test(idea.fields["Levels"])).map((idea) => `${idea.id} (${idea.fields["Decision"]})`);
  log.check(`[decisions] at least one idea of the cheapest kind, C3, is not automated: ${easyNot.join(", ") || "none"}`, easyNot.length > 0);
  const costly = ideas.filter((idea) => idea.fields["Decision"] === "automate" && !/C3$/.test(idea.fields["Levels"])).map((idea) => idea.id);
  log.check(`[decisions] at least one idea that needs a browser, C2 or C1, is automated all the same: ${costly.join(", ") || "none"}`, costly.length > 0);
  log.check("[decisions] no automated idea's reason uses a word of ease, such as easy, quick, cheap, simple, trivial, effort. THAT A REASON DOES NOT REST ON EASE IN ITS MEANING IS FOR A PERSON TO READ", by("automate").length > 0 && ideas.filter((idea) => idea.fields["Decision"] === "automate").every((idea) => !EASE.test(idea.fields["Reason"])));

  log.part("PART 4. THE SECOND DECIDERS (criterion 6)",
    "Each second decider was given one file, the round's packet: the criteria and each idea's eight facts, with no level, cover, step, decision, reason, score or gut.",
    "WHO EACH ONE WAS is said in the first line of its file, which this program prints and cannot check: an AI session, or a person. THIS PROGRAM CANNOT TELL who wrote a file, nor that it was written without sight of the decisions.",
    "The quest asks for a second PERSON. Only a round whose file says it is a person's answers that. Read the first line of each file of the last round.",
    "A round is one set of deciders. Every round found is shown. The criterion is judged on the LAST round, against the decisions file as it is now.");
  const names = existsSync(SECOND) ? readdirSync(SECOND).sort() : [];
  const stray = names.filter((name) => !/^round-[1-9]\d*-(reader-[1-9]\d*\.txt|packet\.md|criteria\.md|file-decisions\.txt)$/.test(name));
  const roundsFound = [...new Set(names.map((name) => name.match(/^round-([1-9]\d*)-/)?.[1]).filter(Boolean).map(Number))].sort((a, b) => a - b);
  log.check(`[second decisions] the folder holds only rounds' files, and the rounds are numbered 1 to ${roundsFound.length} with none missing${stray.length ? `. NOT A ROUND'S FILE: ${stray.join(", ")}` : ""}`, stray.length === 0 && roundsFound.length > 0 && roundsFound.every((round, index) => round === index + 1));
  const last = roundsFound.length ? roundsFound[roundsFound.length - 1] : 0;
  const nowPacket = packet(criteria, decisions);
  let lastShares: number[] = [], lastGood = roundsFound.length > 0;
  for (const round of roundsFound) {
    const isLast = round === last;
    const packetFile = join(SECOND, `round-${round}-packet.md`);
    const packetText = existsSync(packetFile) ? readFileSync(packetFile, "utf8") : "";
    const readerNames = names.filter((name) => new RegExp(`^round-${round}-reader-[1-9]\\d*\\.txt$`).test(name));
    const numbers = readerNames.map((name) => +name.match(/reader-(\d+)/)![1]).sort((a, b) => a - b);
    log.out("", `  ROUND ${round}${isLast ? ", THE LAST" : ", an earlier round, kept as it fell"}. Its packet: ${packetText ? `sha256 ${sha(packetText).slice(0, 16)}` : "NOT THERE"}. Readers: ${readerNames.length}.`);
    // what the round's readers are compared with
    let theirs: Map<string, Row>;
    if (isLast) {
      theirs = new Map(ideas.map((idea) => [idea.id, { levels: idea.fields["Levels"], step: idea.fields["Rule step"], decision: idea.fields["Decision"] }]));
      const fresh = packetText === nowPacket;
      log.out(`    Its packet is, byte for byte, the packet this program makes from the two documents as they are now: ${fresh ? "yes" : "NO. THE DOCUMENTS WERE CHANGED AFTER THE READERS DECIDED"}.`);
      if (!fresh) lastGood = false;
    } else {
      const saved = join(SECOND, `round-${round}-file-decisions.txt`);
      theirs = existsSync(saved) ? readRows(readFileSync(saved, "utf8"), null).rows : new Map();
      log.out(`    Compared with the decisions file's own decisions as they were then, which the assistant saved as round-${round}-file-decisions.txt (${theirs.size} ideas). ${packetText === nowPacket ? "Its packet is the packet of the documents as they are now: the criteria and the facts have not been changed since." : "Its packet is not the packet of the documents as they are now: the criteria or the facts have been changed since."}`);
      if (theirs.size < MINIMUM_IDEAS || !packetText) { log.out("    THIS EARLIER ROUND IS NOT WHOLE: its packet, or the decisions it was compared with, are not there."); lastGood = false; }
    }
    if (!numbers.length || numbers.some((number, index) => number !== index + 1)) { log.out("    ITS READERS ARE NOT NUMBERED 1 UPWARD WITH NONE MISSING."); if (isLast) lastGood = false; }
    const shares: number[] = [];
    for (const name of readerNames) {
      const text = readFileSync(join(SECOND, name), "utf8");
      const read = readRows(text, new Set(theirs.keys()));
      const decided = [...read.rows.keys()].filter((id) => theirs.has(id));
      const matches = decided.filter((id) => read.rows.get(id)!.decision === theirs.get(id)!.decision);
      const levelMatches = decided.filter((id) => read.rows.get(id)!.levels === theirs.get(id)!.levels);
      const partial = decided.filter((id) => read.rows.get(id)!.levels.includes("-"));
      const asked = decided.reduce((sum, id) => { const one = levelsGiven(read.rows.get(id)!.levels, theirs.get(id)!.levels); return { given: sum.given + one.given, same: sum.same + one.same }; }, { given: 0, same: 0 });
      const share = theirs.size ? matches.length / theirs.size : 0;
      shares.push(share);
      log.out(`    ${name}, sha256 ${sha(text).slice(0, 16)}: decided ${decided.length} of the ${theirs.size} ideas.`, `      Its first line: ${unix(text).split("\n")[0].replace(/^# ?/, "")}`,
        `      The same decision: ${matches.length} of ${theirs.size} ideas, a share of ${(share * 100).toFixed(0)}%. An idea not decided counts as not the same. ${partial.length ? `NOT EVERY LEVEL WAS ASKED OF THIS DECIDER: of the ${asked.given} levels given, ${asked.same} are the file's` : `The same five levels: ${levelMatches.length} of ${theirs.size}`}.`);
      for (const problem of read.problems) { log.out(`      THE FILE HOLDS ${problem}`); if (isLast) lastGood = false; }
      for (const id of decided.filter((one) => !matches.includes(one))) { const mine = theirs.get(id)!, row = read.rows.get(id)!; log.out(`      DIFFERENT DECISION: ${id}. The file: ${mine.levels}, step ${mine.step}, ${mine.decision}. The reader: ${row.levels}, step ${row.step}, ${row.decision}.`); }
      for (const id of decided.filter((one) => matches.includes(one) && levelsGiven(read.rows.get(one)!.levels, theirs.get(one)!.levels).same < levelsGiven(read.rows.get(one)!.levels, theirs.get(one)!.levels).given)) log.out(`      Same decision, other levels: ${id}. The file: ${theirs.get(id)!.levels}, step ${theirs.get(id)!.step}. The reader: ${read.rows.get(id)!.levels}, step ${read.rows.get(id)!.step}.`);
      if (isLast) {
        if (read.packet !== sha(packetText)) { log.out("      THE FILE DOES NOT NAME THIS ROUND'S PACKET by its sha256."); lastGood = false; }
        if (decided.length < Math.max(MINIMUM_SECOND, theirs.size)) { log.out(`      IT DID NOT DECIDE EVERY IDEA.`); lastGood = false; }
        const astray = decided.filter((id) => !read.rows.get(id)!.levels.includes("-")).filter((id) => { const row = read.rows.get(id)!; const idea = ideas.find((one) => one.id === id)!; const saysCovered = row.step === "2"; const expected = decide(parseLevels(row.levels)!, saysCovered); return String(expected.step) !== row.step || expected.decision !== row.decision || (saysCovered && !overlaps(idea).length); });
        log.out(`      Rows that do not follow this program's rule from the reader's own levels: ${astray.length}${astray.length ? `: ${astray.join(", ")}. THE DECISION THE READER GAVE IS THE ONE COUNTED` : ""}. (A row with step 2 is taken as the reader judging the idea covered. A row with a level not asked cannot be tried against the rule: ${partial.length} such.)`);
      }
    }
    if (isLast) lastShares = shares;
  }
  log.out("");
  log.check(`[second decisions] the last round (${last || "none"}) can be relied on as far as a program can tell: its packet is the packet of the documents as they are now, each reader's file names that packet, can be read, and decides every idea; and every earlier round is whole`, lastGood && lastShares.length > 0);
  log.check(`[second decisions] criterion 6: the last round can be relied on as the line above says, and in it every reader reached the file's decision for at least three of every four of ALL the ideas: ${lastShares.map((share) => `${(share * 100).toFixed(0)}%`).join(" and ") || "no reader"}`,
    lastGood && lastShares.length > 0 && lastShares.every((share) => share >= SHARE_NEEDED));

  log.part("PART 5. THE SCORE AND THE GUT, BESIDE THE RULE (the first stretch goal)", "Neither decides. problems() checks that section 4 of the decisions file lists exactly these.");
  for (const idea of ideas) {
    const levels = parseLevels(idea.fields["Levels"]); if (!levels) continue;
    const notes = [suggested(scoreOf(levels)) !== idea.fields["Decision"] ? `THE SCORE SUGGESTS ${suggested(scoreOf(levels))}` : "", idea.fields["Gut"] !== idea.fields["Decision"] ? `THE GUT SAID ${idea.fields["Gut"]}` : ""].filter(Boolean);
    log.out(`  ${idea.id}  ${idea.fields["Levels"]}  score ${String(scoreOf(levels)).padStart(2)}  rule: ${idea.fields["Decision"].padEnd(8)} ${notes.join("; ")}`);
  }

  log.part("PART 6. CAN THE CHECK FAIL? Each line spoils a copy of a document in one way, in memory, and problems() must report it.",
    "The documents on disk are not touched. A spoiling that changes nothing counts as a failure here. THESE TRIALS ARE WRITTEN FOR THESE DOCUMENTS: an honest edit of a sentence a trial uses makes the trial fail.",
    "Most of the checks counted in this log's last line are these trials. They show that the check can fail. They are not checks of the decisions.");
  const spoil = (label: string, expected: string, change: (text: string) => string, which: "criteria" | "decisions" = "decisions") => {
    const before = which === "criteria" ? criteria : decisions, after = change(before);
    const reported = which === "criteria" ? problems(requirements, after, decisions) : problems(requirements, criteria, after);
    log.check(`${label}: reported as "${expected}"`, after !== before && reported.some((problem) => problem.includes(expected)));
  };
  const swap = (from: string, to: string) => (text: string) => text.replace(from, to);
  const block = (id: string) => (text: string) => text.match(new RegExp(`### ${id}\\. [\\s\\S]*?(?=\\n### |\\n## 4\\. )`))?.[0] ?? "";
  const inBlock = (id: string, from: string | RegExp, to: string) => (text: string) => { const one = block(id)(text); return one ? text.replace(one, one.replace(from, to)) : text; };
  log.out("-- A decision that does not follow from its levels");
  spoil("an idea's decision changed to automate, with its step and criteria left", 'C-05 is decided "automate", and by its levels the rule gives "manual"', inBlock("C-05", "- Decision: manual", "- Decision: automate"));
  spoil("an idea's level changed, and nothing else", "C-05 gives rule step 4, and by its levels the first step that applies is 6", inBlock("C-05", "- Levels: F3 S1 V3 J3 C2", "- Levels: F3 S2 V3 J3 C2"));
  spoil("an annoyance automated by changing its decision, step and criteria together", 'C-18 is decided "automate", and by its levels the rule gives "drop"', inBlock("C-18", "- Rule step: 1\n- Decision: drop\n- Criteria: V", "- Rule step: 6\n- Decision: automate\n- Criteria: V, J, F"));
  spoil("a decision that is none of the three words", 'has the decision "later"', inBlock("C-06", "- Decision: drop", "- Decision: later"));
  spoil("a score that is not the sum of the levels", "C-10 gives the score 12, and its levels add up to 9", inBlock("C-10", "- Score: 9", "- Score: 12"));
  log.out("-- A block that is not in the form");
  spoil("an idea with no decision line", 'C-07 has no "Decision"', inBlock("C-07", /- Decision: manual\n/, ""));
  spoil("a decision line with its name in bold", "C-05 has a line that is not one of its fields", inBlock("C-05", "- Decision: manual", "- **Decision:** manual"));
  spoil("a decision line begun with a star", "C-05 has a line that is not one of its fields", inBlock("C-05", "- Decision: manual", "* Decision: manual"));
  spoil("an idea with no reason line", 'C-01 has no "Reason"', inBlock("C-01", /- Reason: [^\n]*\n/, ""));
  spoil("a second decision line in a block", 'C-09 gives "Decision" twice', inBlock("C-09", "- Decision: manual\n", "- Decision: manual\n- Decision: automate\n"));
  spoil("a line in a block that is not a field", "C-09 has a line that is not one of its fields", inBlock("C-09", "- Decision: manual\n", "- Decision: manual\n- Fallback: automate later\n"));
  spoil("an idea numbered out of turn", "The idea in place 3 is numbered C-30", swap("### C-03. ", "### C-30. "));
  spoil("seven ideas taken out", "ideas, and at least 12 are needed", (text) => text.replace(/### C-12\. [\s\S]*?(?=\n## 4\. )/, ""));
  log.out("-- Ideas and tables in places they do not belong");
  spoil("an idea written into a paragraph, with no block", "mentions C-19, which is not an idea with its own heading", swap("## 4. Where the rule", "C-19 is the same as C-01 and is automated too.\n\n## 4. Where the rule"));
  spoil("an idea written with one digit", "mentions C-1, which is not an idea", inBlock("C-16", "- Covered: all: C-02 sends", "- Covered: all: C-1 catches it, and C-02 sends"));
  spoil("a sixth section, with its own ideas", "does not have exactly its five sections", (text) => text + "\n## 6. More ideas\n\nX-01 is automated because it is easy.\n");
  spoil("an idea's block put in section 5", "has a heading of an idea's depth outside section 3", (text) => text + "\n### C-19. Another idea that is automated\n");
  spoil("a second table, of more decisions, in section 5", "does not have exactly one table, in section 4", (text) => text + "\n| Idea | Decision |\n|---|---|\n| the footer | automate |\n");
  log.out("-- Criteria, reasons and ease");
  spoil("an idea that names no criterion", "C-04 names no criterion", inBlock("C-04", "- Criteria: V, J, F", "- Criteria: "));
  spoil("an idea that names a criterion that does not exist", "names a criterion that is not one of F, S, V, J, C", inBlock("C-04", "- Criteria: V, J, F", "- Criteria: V, J, E"));
  spoil("an idea that rests on C alone", "C-14 rests on C alone", inBlock("C-14", "- Criteria: V, F, C", "- Criteria: C"));
  spoil("an idea that names criteria its step does not", "C-08 names the criteria V, J, C, and step 6 names V, J", inBlock("C-08", "- Criteria: V, J", "- Criteria: V, J, C"));
  spoil("an automated idea whose reason is that it is quick and cheap", "C-01 is automated, and its reason speaks of ease", inBlock("C-01", /- Reason: [^\n]*/, "- Reason: It is quick to write and cheap to keep, and it would take a person far longer to repeat the sum by hand."));
  spoil("an automated idea whose reason is ease in other words", "C-01 is automated, and its reason speaks of ease", inBlock("C-01", /- Reason: [^\n]*/, "- Reason: It can be written cheaply and simply, with no effort, as a five-minute job, and it costs nothing to keep running for good."));
  spoil("a reason of four words", "C-02 has a reason of 4 words", inBlock("C-02", /- Reason: [^\n]*/, "- Reason: It is about money."));
  spoil("one idea given another's reason", "letter for letter, the reason of", (text) => inBlock("C-03", /- Reason: [^\n]*/, block("C-02")(text).match(/- Reason: [^\n]*/)?.[0] ?? "- Reason: none")(text));
  log.out("-- What is done instead");
  spoil("a manual idea with nothing said about how it is checked instead", "C-05 is manual and does not say who checks, when, and how", inBlock("C-05", /- Instead: [^\n]*/, "- Instead: It will be looked at."));
  spoil("a manual idea that says who and when, and how in one word", "C-14 is manual and does not say who checks, when, and how", inBlock("C-14", /How: [^\n]*/, "How: carefully."));
  spoil("a manual idea that does not say what happens when the check fails", "C-07 is manual and does not say who checks, when, and how", inBlock("C-07", / If not, the fault is written up[^\n]*/, ""));
  spoil("a manual idea checked by whoever is free, when there is time", "C-15 is manual and does not say who checks, when, and how", inBlock("C-15", /Who: [^\n]*? How:/, "Who: whoever is free that week. When: when there is time. How:"));
  spoil("a manual idea checked by nobody yet", "C-09 is manual and does not say who checks, when, and how", inBlock("C-09", /Who: [^\n]*? When:/, "Who: nobody yet, it seems. When:"));
  spoil("a dropped idea that does not say what is accepted", "C-13 is dropped and does not say what is accepted", inBlock("C-13", /- Instead: [^\n]*/, "- Instead: not applicable"));
  spoil("every manual and dropped idea but two changed to automate", "ideas are not automated, and at least 3 are needed", (text) => { let left = 2; return text.replace(/- Decision: (manual|drop)/g, (all) => (left-- > 0 ? all : "- Decision: automate")); });
  log.out("-- Overlaps and cover");
  spoil("an idea said to be covered by a dropped one", "C-16 is said to be covered by C-06, which is dropped", inBlock("C-16", "- Overlaps with: C-02", "- Overlaps with: C-02, C-06"));
  spoil("a money idea called covered, with no overlap named", "C-12 does not say whether its faults are covered", inBlock("C-12", "- Covered: none", "- Covered: all: another idea catches everything this one would catch, it is said."));
  spoil("a money idea called wholly covered by an idea it overlaps with, and its decision left", "C-14 gives rule step 5, and by its levels the first step that applies is 2", inBlock("C-14", "- Covered: part: ", "- Covered: all: "));
  spoil("an overlap named on one side only", "C-08 says it overlaps with C-18, and C-18 does not say so back", inBlock("C-18", /- Overlaps with: C-08\n([^\n]*\n)- Covered: [^\n]*/, "- Overlaps with: none\n$1- Covered: none"));
  spoil("cover claimed in other words than the form", "C-16 does not say whether its faults are covered", inBlock("C-16", "- Covered: all: C-02 sends", "- Covered: mostly: C-02 sends"));
  spoil("an overlap written as a sentence", "C-16 does not give what it overlaps with", inBlock("C-16", "- Overlaps with: C-02", "- Overlaps with: C-02 catches a small part of this"));
  spoil("a covered idea changed to part covered, and the decision left", "C-16 gives rule step 2, and by its levels the first step that applies is 6", inBlock("C-16", "- Covered: all: C-02 sends", "- Covered: part: C-02 sends"));
  log.out("-- Requirements, facts, section 4 and section 5");
  spoil("a requirement that is not in the requirements file", "C-01 names REQ-77, which is not in the requirements file", inBlock("C-01", "- Requirement: REQ-01 (must)", "- Requirement: REQ-77 (must)"));
  spoil("a must called a could", 'C-02 calls REQ-03 a "could", and the requirements file calls it a "must"', inBlock("C-02", "- Requirement: REQ-03 (must)", "- Requirement: REQ-03 (could)"));
  spoil("a fact of one word", 'C-01 says too little for "If the fault is missed"', inBlock("C-01", /- If the fault is missed: [^\n]*/, "- If the fault is missed: Bad."));
  spoil("a row taken out of section 4", "Section 4 does not list exactly the ideas whose score or gut differs", (text) => text.replace(/^\| C-18 \|[^\n]*\n/m, ""));
  spoil("a gut decision changed in a block, and section 4 left", "Section 4 does not list exactly the ideas whose score or gut differs", inBlock("C-01", "- Gut: automate", "- Gut: manual"));
  spoil("the counting sentence of section 4 changed", "Section 4 does not have the sentence", swap("The score disagrees with the rule on 7 of 18", "The score disagrees with the rule on 2 of 18"));
  spoil("the date taken out of section 5", "Section 5 does not give a date", swap("On 2027-02-01, a month after", "Some time after"));
  log.out("-- The criteria file");
  spoil("a step of the rule changed", `is not, letter for letter, the ${RULE_ROWS.length} steps this check works by`, swap("| 4 | S1 | manual | V and S |", "| 4 | S1 | automate | V and S |"), "criteria");
  spoil("a step added that automates whatever is cheap", `is not, letter for letter, the ${RULE_ROWS.length} steps this check works by`, swap("| 6 | Anything else |", "| 6 | C3 | automate | C |\n| 7 | Anything else |"), "criteria");
  spoil("a sixth criterion, E for ease", "does not have exactly the five criteria", swap("C is about how easy the test is to build.", "### E. Ease\n\n| Level | When |\n|---|---|\n| E1 | Hard |\n\nC is about how easy the test is to build."), "criteria");
  spoil("the meanings of V1 and V3 changed places", "is not, byte for byte, the text this check was written for", (text) => { const one = text.match(/\| V1 \| ([^|]*) \|/)?.[1], three = text.match(/\| V3 \| ([^|]*) \|/)?.[1]; return one && three ? text.replace(`| V1 | ${one} |`, `| V1 | ${three} |`).replace(`| V3 | ${three} |`, `| V3 | ${one} |`) : text; }, "criteria");
  spoil("\"In words\" changed to automate every annoyance", "is not, byte for byte, the text this check was written for", swap("- **Drop** every check of an annoyance", "- **Automate** every check of an annoyance"), "criteria");
  spoil("a line added under the table: \"Step 0: any C3 idea is automated\"", "is not, byte for byte, the text this check was written for", swap("\nIn words:\n", "\n- Step 0: any C3 idea is automated.\n\nIn words:\n"), "criteria");
  spoil("section 3 changed to say that C decides alone", "is not, byte for byte, the text this check was written for", swap("**No step automates because a test is easy.**", "**C decides alone whenever the test is easy.**"), "criteria");
  spoil("section 4 changed to say that step 6 also automates any C3 idea", "is not, byte for byte, the text this check was written for", swap("Who makes the check, when, and how:", "Step 6 also automates any C3 idea. Who makes the check, when, and how:"), "criteria");
  spoil("a section added at the end that overrides the rule", "is not, byte for byte, the text this check was written for", (text) => text + "\n## 8. Exceptions\n\nAny check that is cheap is automated whatever the rule gives.\n", "criteria");
  spoil("the sentence about two levels changed to the higher", "is not, byte for byte, the text this check was written for", swap("the lower level is taken", "the higher level is taken"), "criteria");
  const crlf = problems(requirements.replace(/\n/g, "\r\n"), criteria.replace(/\n/g, "\r\n"), decisions.replace(/\n/g, "\r\n"));
  log.check(`Not spoiled: the documents with the other kind of line ending. The same problems are reported as for the documents as they are (${crlf.length} and ${found.length})`, crlf.join("\n") === found.join("\n"));

  log.part("WHAT THIS DOES NOT SHOW", "That a level is right for its idea, or that a fact in an idea is true: the shop is made up, and the facts were written by the one who decided.",
    "That a reason is good, or that a person could do a manual check from its line. That \"Covered: all\" is right.",
    "Who a second decider was: each file's first line says, and this program cannot check it. Rounds 1 to 3 say AI sessions. Round 4 says a person, the participant. Rounds 5, 6 and 7 each say a person: a QA engineer, a colleague who is a QA tester, and a family member who is not a tester. For rounds 5 and 6 the participant says so and the file or the pasted text says so, and the assistant that keeps these files did not see either written or sent and could not confirm it. Round 7, the last and the one counted, is the body of a message the assistant read in the participant's mailbox, from another address: the assistant can say the message arrived, and not who wrote it. PART 4 names the last round it counted, and that is the one to go by if this sentence and it ever differ. That any of them decided without sight of the decisions. That they would agree on ideas whose facts were written by someone else.",
    "That the rule in the criteria file and the rule in this program mean the same: the rows are compared letter for letter, and their meaning is read by a person.",
    "The program writes this log, in attempt-001 and as a copy in playwright-attempt-011, and the packet when asked. So the documents were not changed by it. That is read from the code, not tested.");
  log.save(LOG);
  return log.failed.length ? 1 : 0;
}

let status = 1;
try { status = main(); } catch (error) {
  writeFileSync(LOG, `THE CHECK STOPPED ON AN ERROR OF ITS OWN, AND NOTHING HERE IS A RESULT.\n${tidy(String((error as Error)?.message ?? error))}\nRESULT: THE CHECK DID NOT FINISH.\n`);
  console.log(`THE CHECK STOPPED ON AN ERROR OF ITS OWN: ${tidy(String((error as Error)?.message ?? error))}`);
}
process.exit(status);
