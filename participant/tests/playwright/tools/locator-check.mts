// The record for the playwright-stable-locators quest.
//
//   node tools/locator-check.mts          run everything and write logs/layout-change.txt
//   node tools/locator-check.mts --dry    run everything, print, write nothing
//
// Five parts:
//   A. The four promises of participant/context/playwright/locator-promises.md, looked for in the
//      text of the page in both layouts. Starts nothing.
//   B. brittle.spec.ts and stable.spec.ts, each run whole against each layout: four runs.
//   C. Each of the ten ways of finding something, tried on its own against each layout, and checked
//      for whether it found the RIGHT element, not merely an element.
//   D. A search of stable.spec.ts for the fragile kinds, with the same search of brittle.spec.ts
//      beside it to show the search can find them.
//   E. Whether both tests make the same claim: the same title, the same steps, the same checks.
//
// This tool has no list of locators of its own. For part C it reads each one out of the two test
// files, from the line under its "BRITTLE n" or "STABLE n" comment, so what is tried is what the
// tests use.
//
// It starts this quest's copy of the made-up directory on this computer and a browser. It writes
// only the record, and only when every part came out as the quest needs.

import { execFileSync, spawn, spawnSync } from "node:child_process";
import { randomUUID } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { homedir, hostname, tmpdir, userInfo } from "node:os";
import { join, relative, resolve } from "node:path";

import { chromium, type Locator, type Page } from "@playwright/test";

import { LAYOUTS, page as renderPage, seedCustomers } from "../demo-app/directory-for-locators.mjs";

const dry = process.argv.includes("--dry");
const project = resolve(import.meta.dirname, "..");
const repoRoot = execFileSync("git", ["rev-parse", "--show-toplevel"], { cwd: project, encoding: "utf8" }).trim();
const branch = execFileSync("git", ["rev-parse", "--abbrev-ref", "HEAD"], { cwd: project, encoding: "utf8" }).trim();
const recordPath = join(repoRoot, "participant/evidence/playwright-stable-locators/attempt-001/logs/layout-change.txt");
const port = Number(process.env.DEMO_PORT ?? 4793);
const base = `http://127.0.0.1:${port}`;

const lines: string[] = [];
const say = (text = "") => lines.push(text);
const progress = (text: string) => console.error(`[locator-check] ${text}`);
const problems: string[] = [];
const tidy = (text: string) =>
  text
    .replace(/\u001b\[[0-9;]*m/g, "")
    .replaceAll(repoRoot, "<repository>")
    .replaceAll(tmpdir(), "<tmp>")
    .replaceAll(homedir(), "~");

// ---- Reading the two tests ---------------------------------------------------------------------
type Way = { file: string; label: string; n: number; kind: string; expr: string; step: string };
const SHAPES: [RegExp, string][] = [
  [/^await (.+)\.fill\(name\);$/, "fill(name)"],
  [/^await (.+)\.selectOption\("plus"\);$/, 'selectOption("plus")'],
  [/^await (.+)\.click\(\);$/, "click()"],
  [/^const row = (.+);$/, "const row = ..."],
  [/^await expect\((.+)\)\.toHaveText\("plus"\);$/, 'expect(...).toHaveText("plus")'],
];
function readWays(file: string, word: string): Way[] {
  const source = readFileSync(join(project, file), "utf8").split("\n");
  const ways: Way[] = [];
  source.forEach((line, at) => {
    const head = line.match(new RegExp(`^\\s*// ${word} (\\d), kind: ([^.]+)\\.`));
    if (!head) return;
    let next = at + 1;
    while (source[next].trim().startsWith("//")) next += 1;
    const code = source[next].trim();
    const shape = SHAPES.find(([pattern]) => pattern.test(code));
    if (!shape) throw new Error(`${file}: the line under "${word} ${head[1]}" is not one this tool can read: ${code}`);
    ways.push({ file, label: `${word.toLowerCase()} ${head[1]}`, n: Number(head[1]), kind: head[2], expr: code.match(shape[0])![1], step: shape[1] });
  });
  if (ways.length !== 5) throw new Error(`${file}: expected five labelled ways, found ${ways.length}.`);
  return ways;
}
const brittle = readWays("brittle.spec.ts", "BRITTLE");
const stable = readWays("stable.spec.ts", "STABLE");

say("Layout change: the brittle test and the stable test, before and after");
say();
say("The application: this quest's copy of a made-up customer directory, on this computer only.");
say("Its two layouts do the same things for a user. \"after\" moves the form above the table, adds a");
say("line of help to the form, adds an initials column and lists the newest customer first, and");
say("changes every made-up class name.");
say();

// ---- A. The promises ------------------------------------------------------------------------------
progress("A: the promises, in the text of both layouts");
say("PART A. The four promises, looked for in the page's text in both layouts");
const note = readFileSync(join(repoRoot, "participant/context/playwright/locator-promises.md"), "utf8");
const promised = [...note.matchAll(/^\| (\d) \| (.+?) \| (STABLE \d) \|$/gm)].map((row) => ({ n: Number(row[1]), text: row[2], by: row[3] }));
if (promised.length !== 4) problems.push(`the note should hold four promises, found ${promised.length}`);
const customers = seedCustomers();
for (const one of promised) {
  const word = one.text.match(/"([^"]+)"|`([^`]+)`/);
  const value = word?.[1] ?? word?.[2] ?? "";
  const needle = [`<label>${value} <input`, `<label>${value} <select`, `>${value}</button>`, `data-testid="${value}"`][one.n - 1];
  const wanted = one.n === 4 ? customers.size : 1;
  const counts = LAYOUTS.map((layout: string) => renderPage(layout, customers).split(needle).length - 1);
  const kept = value !== "" && counts.every((count: number) => count === wanted);
  if (!kept) problems.push(`promise ${one.n} is not kept in both layouts`);
  say(`  ${kept ? "kept  " : "BROKEN"}  ${one.n}. ${one.text}  (${one.by})   before: ${counts[0]} of ${wanted}   after: ${counts[1]} of ${wanted}`);
}
say();

// ---- B. The whole tests ---------------------------------------------------------------------------
say("PART B. Each test run whole against each layout");
const outcome: Record<string, string> = {};
for (const layout of LAYOUTS as string[]) {
  for (const file of ["brittle.spec.ts", "stable.spec.ts"]) {
    progress(`B: ${file} against "${layout}"`);
    const env = { ...process.env, DEMO_LAYOUT: layout, DEMO_PORT: String(port) };
    delete env.NO_COLOR;
    delete env.FORCE_COLOR;
    const run = spawnSync("npx", ["playwright", "test", "-c", "locators.config.ts", file], { cwd: project, env, encoding: "utf8" });
    const text = tidy(`${run.stdout}${run.stderr}`).trim().split("\n").filter((line) => !line.includes("trust settings"));
    outcome[`${file}/${layout}`] = run.status === 0 ? "passed" : "failed";
    say();
    say(`  $ DEMO_LAYOUT=${layout} npx playwright test -c locators.config.ts ${file}`);
    for (const line of text) say(`    ${line}`);
    say(`  exit code: ${run.status}`);
  }
}
say();
say("                     before    after");
for (const file of ["brittle.spec.ts", "stable.spec.ts"]) say(`  ${file.padEnd(17)}  ${outcome[`${file}/before`].padEnd(8)}  ${outcome[`${file}/after`]}`);
const wantedOutcome: Record<string, string> = { "brittle.spec.ts/before": "passed", "brittle.spec.ts/after": "failed", "stable.spec.ts/before": "passed", "stable.spec.ts/after": "passed" };
for (const [key, want] of Object.entries(wantedOutcome)) if (outcome[key] !== want) problems.push(`${key} should have ${want}, but it ${outcome[key]}`);
say();

// ---- C. One by one ----------------------------------------------------------------------------------
say("PART C. Each way of finding something, tried on its own against each layout");
say("  A test stops at its first failure, so part B shows only the first brittle way to fail.");
say("  Here each of the ten is tried alone. First a customer is added, by a request, with a name no");
say("  other row has. Then the five right elements are marked, by facts that neither test uses:");
say("    1 and 2  the form's fields that are sent to the application as \"name\" and \"plan\"");
say("    3        the button of the form that adds a customer");
say("    4        the row with a cell whose whole text is the new customer's name");
say("    5        in that row, the cell under the column headed \"Plan\"");
say("  A way is \"right\" only if what it finds is the marked element. Way 5 is tried inside the");
say("  right row, so that it is judged on its own and not by way 4's mistake.");
say();
const found: Record<string, string> = {};
async function waitForApp() {
  for (let tries = 0; tries < 50; tries += 1) {
    try {
      if ((await fetch(`${base}/healthz`)).ok) return;
    } catch {}
    await new Promise((done) => setTimeout(done, 100));
  }
  throw new Error("the application did not start");
}
const browser = await chromium.launch();
for (const layout of LAYOUTS as string[]) {
  progress(`C: ten ways against "${layout}"`);
  const app = spawn("node", ["demo-app/directory-for-locators.mjs"], { cwd: project, env: { ...process.env, DEMO_LAYOUT: layout, DEMO_PORT: String(port) }, stdio: "ignore" });
  try {
    await waitForApp();
    const name = `Locator Probe ${randomUUID()}`;
    const added = await fetch(`${base}/customers`, { method: "POST", body: new URLSearchParams({ name, plan: "plus" }), redirect: "manual" });
    if (added.status !== 303) throw new Error(`adding the customer gave status ${added.status}`);
    const page: Page = await browser.newPage();
    await page.goto(base);
    const marked = await page.evaluate((customer) => {
      const form = document.querySelector('form[action="/customers"]')!;
      const row = [...document.querySelectorAll("tbody tr")].find((tr) => [...(tr as HTMLTableRowElement).cells].some((td) => td.textContent!.trim() === customer)) as HTMLTableRowElement;
      const column = [...document.querySelectorAll("thead th")].findIndex((th) => th.textContent!.trim() === "Plan");
      const targets = [form.querySelector('[name="name"]'), form.querySelector('[name="plan"]'), form.querySelector("button"), row, row?.cells[column]];
      targets.forEach((element, at) => element?.setAttribute("data-right", String(at + 1)));
      return targets.filter(Boolean).length;
    }, name);
    if (marked !== 5) throw new Error(`only ${marked} of the 5 right elements could be marked in "${layout}"`);
    const rightRow = page.locator('[data-right="4"]');
    for (const way of [...brittle, ...stable]) {
      const locator = new Function("page", "row", "name", `return (${way.expr});`)(page, rightRow, name) as Locator;
      const count = await locator.count();
      let result = "nothing found";
      if (count > 0) {
        const first = locator.first();
        if ((await first.getAttribute("data-right")) === String(way.n)) result = count === 1 ? "right" : `right, but ${count} matches`;
        else {
          const what = await first.evaluate(
            (element, customer) => `<${element.tagName.toLowerCase()}> "${(element.textContent ?? "").replace(/\s+/g, " ").trim().replace(customer, "(the new customer's name)").slice(0, 28)}"`,
            name,
          );
          result = `WRONG: ${what}`;
        }
      }
      found[`${way.label}/${layout}`] = result;
    }
    await page.close();
  } finally {
    app.kill();
    await new Promise((done) => app.once("exit", done));
  }
}
await browser.close();
say(`  ${"".padEnd(10)}  ${"kind".padEnd(44)}  ${"before".padEnd(8)}  after`);
for (const way of [...brittle, ...stable]) {
  say(`  ${way.label.padEnd(10)}  ${way.kind.padEnd(44)}  ${found[`${way.label}/before`].padEnd(8)}  ${found[`${way.label}/after`]}`);
  if (way.n === 5 && way.file === "brittle.spec.ts") say();
}
say();
for (const way of [...brittle, ...stable]) say(`  ${way.label.padEnd(10)}  ${way.expr}`);
say();
const rightCount = (ways: Way[], layout: string) => ways.filter((way) => found[`${way.label}/${layout}`] === "right").length;
say(`  Right element found:   brittle  before ${rightCount(brittle, "before")} of 5, after ${rightCount(brittle, "after")} of 5`);
say(`                         stable   before ${rightCount(stable, "before")} of 5, after ${rightCount(stable, "after")} of 5`);
say(`  Ways that would need rewriting after this layout change: brittle ${5 - rightCount(brittle, "after")}, stable ${5 - rightCount(stable, "after")}`);
if (rightCount(brittle, "before") !== 5) problems.push("a brittle way does not find the right element even before the change");
if (rightCount(stable, "before") !== 5 || rightCount(stable, "after") !== 5) problems.push("a stable way does not find the right element in both layouts");
say();

// ---- D. The search ----------------------------------------------------------------------------------
progress("D: the search of the stable test");
say("PART D. A search of stable.spec.ts for the fragile kinds");
say("  Every line of the file is searched, comments included. brittle.spec.ts is searched the same");
say("  way beside it, and so is one made-up line per pattern, to show each pattern can find something.");
say();
const SEARCH: [string, RegExp, string][] = [
  ["a generated class name", /css-[0-9a-f]{4,}/, 'locator(".css-0a1b2c")'],
  ["nth-child, nth-of-type", /nth-(last-)?(child|of-type)/, 'locator("li:nth-child(2)")'],
  ["first-child, last-child", /(first|last)-(child|of-type)/, 'locator("tr:last-child")'],
  [".nth( .first( .last(", /\.(nth|first|last)\(/, "page.getByRole(\"row\").nth(3)"],
  ["a number in square brackets", /\[\s*-?\d+\s*\]/, 'locator("xpath=//div[2]")'],
  ["an XPath", /xpath=|locator\(\s*["'`]\(?\//, 'locator("//table/tbody/tr")'],
  [":nth-match, >> nth=", /:nth-match|nth=/, 'locator("button >> nth=1")'],
  [".all() .at( $( $$(", /\.all\(\)|\.at\(|\.\$\$?\(/, 'page.$$("tr")'],
];
// The second, stricter check. A list of bad patterns can never be complete: every toolkit makes up
// class names in its own style. So this asks the opposite question: does the test find things ONLY
// with Playwright's getBy... commands? The general-purpose locator( command is the door every class
// name, id and path has to come through, so it is not allowed in the stable test at all.
const GENERAL = /\.locator\(/;
const PROBES = [
  'page.locator(".sc-bdVaJa")',
  'page.locator(".MuiButton-root-123")',
  'page.locator("._3xK9q")',
  'page.locator(".jss42")',
  `page.locator("[class*='Button_primary__']")`,
  'page.locator("#input-4821")',
  'page.locator("#:r1:")',
  'page.locator("div > div > form > button")',
  'page.locator("body > div + div form button")',
  'page.locator("td:nth-child( 2 )")',
  'page.locator("tr").nth(3)',
  'page.locator("tr").first()',
  '(await page.locator("tr").all())[3]',
  'page.locator("tr").all().then(a => a.at(-1))',
  'page.locator("td:eq(1)")',
  'page.locator("tr:has(td) >> nth=-1")',
  'page.locator("//form//select")',
  'page.locator("xpath=(//td)[last()]")',
  'page.locator("xpath=//td[position()=2]")',
  'page.locator("tr > td + td")',
  'page.getByText("Customers: 5")',
  `page.locator("td:right-of(:text('Name'))")`,
  'page.locator("button:below(select)")',
  'page.$$("tr")',
  'page.getByRole("row").nth(2)',
  'page.getByRole("cell").last()',
];
const hits = (path: string, pattern: RegExp) => readFileSync(join(project, path), "utf8").split("\n").filter((line) => pattern.test(line)).length;
say(`  ${"pattern".padEnd(30)}  stable.spec.ts  brittle.spec.ts  made-up line`);
let stableHits = 0;
for (const [label, pattern, sample] of SEARCH) {
  const inStable = hits("stable.spec.ts", pattern);
  stableHits += inStable;
  const sampleFound = pattern.test(sample);
  if (!sampleFound) problems.push(`the search pattern for "${label}" does not find its own made-up line`);
  say(`  ${label.padEnd(30)}  ${String(inStable).padEnd(14)}  ${String(hits("brittle.spec.ts", pattern)).padEnd(15)}  ${sampleFound ? "found" : "NOT FOUND"}`);
}
say();
say(`  Lines of stable.spec.ts with any fragile kind: ${stableHits}`);
if (stableHits !== 0) problems.push("stable.spec.ts still holds a fragile kind");
say();
say("  A stricter check. A list of patterns cannot know every style of made-up name, so this asks the");
say("  opposite: does the test find things only with Playwright's getBy... commands, and never with");
say("  the general-purpose locator( command, which takes any class name, id or path?");
const generalStable = hits("stable.spec.ts", GENERAL);
const commands = (path: string) => [...new Set(readFileSync(join(project, path), "utf8").match(/\.(getBy[A-Za-z]+|locator|filter)\(/g) ?? [])].map((one) => one.slice(1, -1)).sort().join(", ");
say(`    Lines using locator( :   stable.spec.ts ${generalStable}   brittle.spec.ts ${hits("brittle.spec.ts", GENERAL)}`);
say(`    Commands used to find things:   stable.spec.ts: ${commands("stable.spec.ts")}`);
say(`                                    brittle.spec.ts: ${commands("brittle.spec.ts")}`);
if (generalStable !== 0) problems.push("stable.spec.ts uses the general-purpose locator( command");
say();
say(`  How good are the two checks? ${PROBES.length} fragile lines that are in neither test, tried against both:`);
let byPatterns = 0;
let byEither = 0;
for (const probe of PROBES) {
  const first = SEARCH.some(([, pattern]) => pattern.test(probe));
  const second = GENERAL.test(probe);
  if (first) byPatterns += 1;
  if (first || second) byEither += 1;
  say(`    ${first ? "caught" : "missed"}  ${second ? "caught" : "missed"}  ${probe}`);
}
say("    (first column: the pattern search. second column: the stricter check.)");
say(`  Caught by the pattern search: ${byPatterns} of ${PROBES.length}. Caught by one or the other: ${byEither} of ${PROBES.length}.`);
say();

// ---- E. The same claim ------------------------------------------------------------------------------
say("PART E. Do both tests make the same claim?");
const title = (file: string) => readFileSync(join(project, file), "utf8").match(/^test\("([^"]+)"/m)?.[1] ?? "(no title)";
const sameTitle = title("brittle.spec.ts") === title("stable.spec.ts");
say(`  Title:  ${sameTitle ? "same" : "DIFFERENT"}   "${title("stable.spec.ts")}"`);
const shape = (file: string) =>
  readFileSync(join(project, file), "utf8")
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => /^(await|const row)/.test(line))
    .map((line) => {
      if (line.startsWith("const row")) return "const row = ...";
      if (line.startsWith("await expect(")) return `expect(found)${line.slice(line.lastIndexOf(").") + 1)}`;
      return line.startsWith("await page.goto") ? line : `(found)${line.slice(line.lastIndexOf("."))}`;
    });
const a = shape("brittle.spec.ts");
const b = shape("stable.spec.ts");
const sameSteps = a.length === b.length && a.every((step, at) => step === b[at]);
say("  Steps and checks, with the way of finding each thing left out:");
for (let at = 0; at < Math.max(a.length, b.length); at += 1) say(`    ${a[at] === b[at] ? "same     " : "DIFFERENT"}  ${b[at] ?? "(missing)"}${a[at] === b[at] ? "" : `   brittle: ${a[at] ?? "(missing)"}`}`);
if (!sameTitle || !sameSteps) problems.push("the two tests do not make the same claim");
say();

say(
  problems.length === 0
    ? "RESULT: after the layout change the brittle test fails and the stable test passes, every stable way finds the right element in both layouts, and the search of the stable test finds nothing."
    : `RESULT: not complete. ${problems.join("; ")}.`,
);

const text = lines.join("\n") + "\n";
process.stdout.write(text);
if ([hostname(), userInfo().username, homedir(), branch].some((one) => one.length > 2 && text.includes(one))) {
  console.error("locator-check: the output names this computer, its user or the branch, so nothing was written.");
  process.exit(1);
}
if (dry) console.error("Dry: nothing was written.");
else if (problems.length > 0) console.error("Nothing was written: the record is kept only when every part comes out as the quest needs.");
else {
  mkdirSync(join(recordPath, ".."), { recursive: true });
  writeFileSync(recordPath, text);
  console.error(`Written: ${relative(repoRoot, recordPath)} (${lines.length} lines)`);
}
if (problems.length > 0) process.exit(1);
