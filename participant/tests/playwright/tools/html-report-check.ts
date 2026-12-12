/*
 * The check of the finished execution report (playwright-html-report quest).
 *
 *   node tools/html-report-check.ts          checks the report, and writes logs/report-check.txt in the attempt folder
 *   node tools/html-report-check.ts --dry    checks and prints, and writes nothing
 *
 * Run from participant/tests/playwright. Node 22.18 or later. It runs no test and opens no port: it reads the report
 * file, asks Playwright to LIST the tests (which runs nothing), and asks git about the commit.
 *
 * IT DOES NOT TRUST THE BUILDER. tools/html-report-build.ts made the page. This reads the page as a reader would
 * have it, one file, and works out again from other sources what the page ought to say:
 *   - how many tests there are: counted in reported.spec.ts, and listed afresh by Playwright with no selection;
 *   - which tests the selection leaves out: listed afresh by Playwright WITH the selection the page says was used.
 *     The tests in the first list and not in the second are the ones the page must show as not run.
 *
 * WHAT IT TESTS, BY THE QUEST'S CRITERIA
 *   1  The page states passed, failed, skipped and not run separately. Each number is the number of tests the page
 *      lists under that heading, and the four add up to the tests Playwright lists.
 *   2  Each failure says what went wrong and links to evidence that is inside the page: a link to a place that
 *      exists, holding a picture that really is a PNG, or a trace named with its fingerprint.
 *   3  The page shows the tag selection, and its top line and its not-run tests agree with that selection.
 *   4  The page states the environment and a commit that exists in this repository, and says what was uncommitted.
 *   5  Every test Playwright lists is on the page exactly once. Each skipped or not-run test is listed with a reason.
 *   6  The page's text holds nothing of this computer or its user, and nothing shaped like a credential.
 *   Also: the page is one file that fetches nothing, and its top line cannot be read as "everything passed".
 *
 * AS BUILT. A page can hold every right fact and still mislead: the facts hidden by a style, a false line put above
 * the true one, a visible number that differs from the one in the code. So the check reads every fact back off the
 * page (each test, its heading, tags, place, time, message, reason and evidence, the selection, the run's facts),
 * makes the page again from those facts with the report's own template (tools/html-report-logic.ts), and requires
 * the two to be the same, character for character. Anything added, hidden, restyled or reworded makes them differ.
 * This part trusts the template, which has its own checks. It does not trust the page.
 *
 * THAT THE CHECK CAN FAIL. The page is copied in memory, one thing is spoiled in the copy, and the same examination
 * is made of it. Each spoiled copy must be reported. Nothing spoiled is written anywhere.
 *
 * WHAT IT CANNOT DO. It reads the page's code. It does not open the page in a browser and look at it. It cannot see
 * what is in the embedded picture. It confirms the commit exists, not that the tests were run on it. It does not
 * run the tests, so it cannot say the page's results, times, versions or failure message are true. Its spoiled
 * copies are the ways of spoiling a page that someone thought of. A way nobody thought of is not among them.
 */

import { execFileSync, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir, hostname, tmpdir, userInfo } from "node:os";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { LISTED_UNDER, arrangedIds, demonstrationNote, renderReport, type Entry, type Evidence, type ReportInput } from "./html-report-logic.ts";

const TESTS = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const PARTICIPANT = resolve(TESTS, "..", "..");
const REPO = resolve(PARTICIPANT, "..");
const CLI = join(PARTICIPANT, "node_modules", "@playwright", "test", "cli.js");
// The lists Playwright is asked for are written to a scratch folder of this run, deleted when the check ends.
const SCRATCH = mkdtempSync(join(tmpdir(), "report-check-"));
process.on("exit", () => rmSync(SCRATCH, { recursive: true, force: true }));
const ATTEMPT = join(PARTICIPANT, "evidence", "playwright-html-report", "attempt-001");
const REPORT = join(ATTEMPT, "report", "index.html");
const RECORD = join(ATTEMPT, "logs", "report-check.txt");
const SUITE = "reported.spec.ts";
const LOGIC_CHECKS = 46;
const fingerprint = (bytes: Buffer) => createHash("sha256").update(bytes).digest("hex").slice(0, 16);
const dry = process.argv.includes("--dry");

const lines: string[] = [];
const say = (text = "") => lines.push(text);
const note = (text: string) => process.stderr.write(`${text}\n`);

// ---------------------------------------------------------------- reading the page

const unescape = (text: string) => text.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, "&");
const stripTags = (text: string) => unescape(text.replace(/<[^>]*>/g, " ")).replace(/\s+/g, " ").trim();
const BUCKETS = ["failed", "not-run", "skipped", "passed"] as const;
type Bucket = (typeof BUCKETS)[number];

type OnPage = { bucket: Bucket; title: string; tags: string[]; body: string };

function sectionOf(html: string, id: string): string | null {
  const from = html.indexOf(`<section id="${id}"`);
  if (from === -1) return null;
  const to = html.indexOf("</section>", from);
  return to === -1 ? null : html.slice(from, to);
}

function testsOn(html: string): OnPage[] {
  const found: OnPage[] = [];
  for (const bucket of BUCKETS) {
    const part = sectionOf(html, bucket) ?? "";
    for (const [body] of part.matchAll(/<article class="test"[^]*?<\/article>/g)) {
      const heading = body.match(/<h3>([^]*?)<\/h3>/)?.[1] ?? "";
      found.push({
        bucket,
        title: unescape(heading.replace(/^(Passed|Failed|Skipped|Not run): /, "")),
        tags: [...body.matchAll(/<span class="tag">([^<]*)<\/span>/g)].map((one) => unescape(one[1])),
        body,
      });
    }
  }
  return found;
}

// ---------------------------------------------------------------- what the page ought to say, from other sources

type Context = {
  /** Every test's title, listed by Playwright with no selection. */
  all: string[];
  /** Each test's tags and line, as Playwright lists them. */
  detail: Map<string, { tags: string[]; line: number }>;
  /** The tests file, as written. A skipped test's reason must be found in it. */
  suiteText: string;
  /** The titles of the tests the tests file changes on purpose: those with a note saying so written inside them. */
  arranged: string[];
  /** The titles Playwright lists with a given selection. Asked afresh for the selection the page shows. */
  selectedBy: (only: string | null, except: string | null) => string[];
  commitExists: (short: string) => boolean;
  personal: [string, string][];
};

/** Everything wrong with the page, in words. An empty list means nothing was found wrong. */
function examine(html: string, context: Context): string[] {
  const wrong: string[] = [];
  const bad = (criterion: string, text: string) => wrong.push(`[${criterion}] ${text}`);
  const on = testsOn(html);
  const under = (bucket: Bucket) => on.filter((one) => one.bucket === bucket);

  // One file that fetches nothing.
  for (const [, target] of html.matchAll(/href="([^"]*)"/g)) if (!target.startsWith("#")) bad("one file", `a link leaves the file: ${target.slice(0, 60)}`);
  for (const [, source] of html.matchAll(/src="([^"]*)"/g)) if (!source.startsWith("data:")) bad("one file", `something is fetched from outside: ${source.slice(0, 60)}`);
  if (/<script|<link|@import|url\(/i.test(html)) bad("one file", "the page has a script, a linked file or a fetched style.");

  // As built: the page is what the template makes of the facts on it, and nothing else.
  const back = readBack(html);
  if (typeof back === "string") bad("as built", `the page cannot be read back: ${back}`);
  else {
    const again = renderReport(back);
    if (again !== html) {
      let at = 0;
      while (at < again.length && at < html.length && again[at] === html[at]) at += 1;
      const near = (text: string) => JSON.stringify(text.slice(Math.max(0, at - 30), at + 50));
      bad("as built", `the page is not what the template makes of the facts on it. They first differ at character ${at}. The page has ${near(html)} where the template gives ${near(again)}.`);
    }
  }
  // Arranged: the mark is on the tests the tests file arranges and on no other, and the note above says how many.
  const banner = html.match(/<p id="demonstration">([^]*?)<\/p>/)?.[1];
  const expectedNote = demonstrationNote(context.arranged.length);
  if ((banner === undefined ? null : unescape(banner)) !== expectedNote) {
    bad("arranged", expectedNote === null ? "the page says the run was arranged, and nothing in the tests file is." : "the tests file changes tests on purpose, and the page does not say so above everything else in the words it should.");
  }
  // Named files: only those where the tests and the application are.
  for (const [, file] of (html.match(/<dd id="commit">[^]*?<\/dd>/)?.[0] ?? "").matchAll(/<li>([^<]*)<\/li>/g)) {
    if (!unescape(file).startsWith(LISTED_UNDER)) bad("6", `the page names an uncommitted file outside ${LISTED_UNDER}: a file's name there could hold anything.`);
  }
  for (const one of on) {
    const marked = one.body.includes('<p class="arranged">Arranged on purpose.</p>');
    const should = context.arranged.includes(one.title);
    if (marked && !should) bad("arranged", `"${one.title}" is marked as arranged on purpose, and the tests file does not arrange it.`);
    if (!marked && should) bad("arranged", `"${one.title}" is arranged on purpose in the tests file, and the page does not mark it.`);
  }

  // Criterion 1: four counts, separately, each matching what is listed under it.
  const counts = html.match(/<dl id="counts" data-listed="(\d+)" data-ran="(\d+)" data-passed="(\d+)" data-failed="(\d+)" data-skipped="(\d+)" data-not-run="(\d+)">/);
  const stated = counts ? { listed: +counts[1], ran: +counts[2], passed: +counts[3], failed: +counts[4], skipped: +counts[5], "not-run": +counts[6] } : null;
  if (!stated) bad("1", "the page does not state the four counts.");
  else {
    for (const bucket of BUCKETS) {
      if (stated[bucket] !== under(bucket).length) bad("1", `the page says ${stated[bucket]} ${bucket} and lists ${under(bucket).length} under that heading.`);
    }
    if (stated.passed + stated.failed + stated.skipped + stated["not-run"] !== context.all.length) {
      bad("1", `the four counts add up to ${stated.passed + stated.failed + stated.skipped + stated["not-run"]}, and Playwright lists ${context.all.length} tests.`);
    }
    if (stated.ran !== stated.passed + stated.failed) bad("1", `the page says ${stated.ran} ran, and passed plus failed is ${stated.passed + stated.failed}.`);
    if (stated.listed !== context.all.length) bad("1", `the page says ${stated.listed} tests are listed, and Playwright lists ${context.all.length}.`);
  }

  // Criterion 5: every test is on the page exactly once, and nothing else is.
  for (const title of context.all) {
    const times = on.filter((one) => one.title === title).length;
    if (times !== 1) bad("5", `"${title}" is on the page ${times} times. A test that exists must be listed once, whatever happened to it.`);
  }
  for (const one of on) if (!context.all.includes(one.title)) bad("5", `the page lists "${one.title}", which Playwright does not list.`);
  for (const one of on) {
    const known = context.detail.get(one.title);
    if (!known) continue;
    if (one.tags.join(" ") !== known.tags.join(" ")) bad("5", `"${one.title}" is shown with the tags ${one.tags.join(" ") || "(none)"}, and Playwright gives it ${known.tags.join(" ")}.`);
    const line = Number(one.body.match(/<p class="where">[^<]*?, line (\d+)/)?.[1]);
    if (line !== known.line) bad("5", `"${one.title}" is shown at line ${line}, and Playwright gives line ${known.line}.`);
  }
  for (const one of under("skipped")) if (!/<p class="reason">Skipped: \S/.test(one.body)) bad("5", `the skipped test "${one.title}" has no reason beside it.`);
  for (const one of under("skipped")) {
    const reason = unescape(one.body.match(/<p class="reason">Skipped: ([^]*?)<\/p>/)?.[1] ?? "");
    if (reason && !context.suiteText.includes(JSON.stringify(reason))) bad("5", `the reason beside the skipped test "${one.title}" is not one written in the tests file.`);
  }
  for (const one of under("not-run")) if (!/<p class="reason">\S/.test(one.body)) bad("5", `the test not run, "${one.title}", has no reason beside it.`);

  // Criterion 3: the selection is shown, and the tests not run are the ones that selection leaves out.
  const shown = html.match(/<dd id="selection">([^<]*)<\/dd>/)?.[1];
  let only: string | null = null;
  let except: string | null = null;
  if (shown === undefined) bad("3", "the page does not show which tag selection was used.");
  else {
    const words = unescape(shown);
    const parsed = words.match(/^(?:only (@[a-z][a-z0-9-]*))?(?:(?:, except |everything except )(@[a-z][a-z0-9-]*))?$/);
    if (words === "none: every test was selected") {
      // no selection
    } else if (!parsed || (!parsed[1] && !parsed[2])) bad("3", `the selection shown, "${words}", is not one this check can read.`);
    else [only, except] = [parsed[1] ?? null, parsed[2] ?? null];
    const selected = context.selectedBy(only, except);
    const leftOut = context.all.filter((title) => !selected.includes(title)).sort();
    const pageLeftOut = under("not-run").map((one) => one.title).sort();
    if (leftOut.join("\n") !== pageLeftOut.join("\n")) {
      bad("3", `with the selection "${words}" Playwright leaves out ${leftOut.length} test(s), and the page shows ${pageLeftOut.length} as not run, or not the same ones.`);
    }
    for (const one of under("not-run")) {
      if (words !== "none: every test was selected" && !unescape(one.body).includes(`"${words}"`)) bad("3", `the test not run, "${one.title}", does not name the selection that left it out.`);
    }
  }

  // The top line.
  const top = html.match(/<p id="top-line">([^<]*)<\/p>/)?.[1];
  if (top === undefined) bad("top line", "the page has no top line.");
  else if (stated) {
    const line = unescape(top);
    if (!line.startsWith(`${stated.ran} of ${stated.listed} tests ran`)) bad("top line", `it does not begin "${stated.ran} of ${stated.listed} tests ran".`);
    if (stated.failed > 0 && /all passed/.test(line)) bad("top line", "it says all passed, and a test failed.");
    if (stated.failed > 0 && !line.includes(`${stated.failed} failed`)) bad("top line", "it does not say how many failed.");
    if (stated["not-run"] > 0 && !/\b(was|were) not run\b/.test(line)) bad("top line", "tests were not run and it does not say so.");
    if (stated.skipped > 0 && !/\b(was|were) skipped\b/.test(line)) bad("top line", "a test was skipped and it does not say so.");
    if (stated["not-run"] > 0 && shown !== undefined && unescape(shown) !== "none: every test was selected" && !line.includes(`"${unescape(shown)}"`)) {
      bad("top line", "it does not give the selection as the reason tests were not run.");
    }
  }

  // Criterion 2: each failure, what went wrong, and evidence inside the page.
  for (const one of under("failed")) {
    const message = one.body.match(/<pre class="error">([^]*?)<\/pre>/)?.[1] ?? "";
    if (stripTags(message).length < 10) bad("2", `the failure "${one.title}" does not say what went wrong.`);
    const target = one.body.match(/<a href="#(evidence-[^"]+)">/)?.[1];
    if (!target) {
      bad("2", `the failure "${one.title}" has no link to its evidence.`);
      continue;
    }
    const at = html.indexOf(`id="${target}"`);
    if (at === -1 || html.indexOf(`id="${target}"`, at + 1) !== -1) {
      bad("2", `the failure "${one.title}" links to #${target}, which is not on the page exactly once.`);
      continue;
    }
    const block = html.slice(at, html.indexOf("</div>", at));
    const picture = block.match(/<img src="data:image\/png;base64,([A-Za-z0-9+/=]+)"/)?.[1];
    const isPng = picture !== undefined && Buffer.from(picture, "base64").subarray(0, 8).toString("hex") === "89504e470d0a1a0a";
    if (picture !== undefined) {
      const bytes = Buffer.from(picture, "base64");
      const said = block.match(/, (\d+) bytes, fingerprint ([0-9a-f]{16})\):<\/p>/);
      if (!said || Number(said[1]) !== bytes.length || said[2] !== fingerprint(bytes)) bad("2", `the picture for "${one.title}" is not the one the page describes: its size or fingerprint differs from what is written beside it.`);
    }
    const trace = /Trace: [^<]*fingerprint [0-9a-f]{16}/.test(block);
    if (picture !== undefined && !isPng) bad("2", `the picture for "${one.title}" is not a PNG.`);
    if (!isPng && !trace) bad("2", `the evidence for "${one.title}" holds neither a picture nor a trace named by its fingerprint.`);
  }

  // Criterion 4: the environment and the commit.
  for (const [id, name] of [["system", "the operating system"], ["node", "the Node version"], ["playwright", "the Playwright version"], ["browser", "the browser"], ["address", "the address tested"], ["started", "when the run started"]]) {
    const value = html.match(new RegExp(`<dd id="${id}">([^<]*)`))?.[1] ?? "";
    if (value.trim().length < 3 || /not recorded/.test(value)) bad("4", `the page does not state ${name}.`);
  }
  const address = html.match(/<dd id="address">([^<]*)/)?.[1] ?? "";
  if (address && !/^http:\/\/(127\.0\.0\.1|localhost|\[::1\]):\d+$/.test(address)) bad("4", "the address tested is not this computer.");
  const commit = html.match(/<dd id="commit">([0-9a-f]{7,40})(, with nothing uncommitted|\. \d+ files? (?:was|were) new or changed and not committed(?:, the tests among them)?)/);
  if (!commit) bad("4", "the page does not state the commit and whether anything was uncommitted.");
  else if (!context.commitExists(commit[1])) bad("4", `the commit stated, ${commit[1]}, is not in this repository.`);

  // Criterion 6: nothing of this computer or its user, nothing shaped like a credential. Pictures are set aside:
  // a picture's letters are not text, and this check cannot see into one.
  const text = html.replace(/data:image\/png;base64,[A-Za-z0-9+/=]+/g, "data:(picture)");
  // Looked for in any mix of capitals, and also after character codes such as &#64; are turned back into characters.
  const decoded = unescape(text.replace(/&#(\d+);/g, (_, code) => String.fromCodePoint(Number(code))).replace(/&#x([0-9a-f]+);/gi, (_, code) => String.fromCodePoint(parseInt(code, 16))));
  const everyWay = `${text}\n${decoded}`;
  for (const [what, value] of context.personal) if (value.length >= 3 && everyWay.toLowerCase().includes(value.toLowerCase())) bad("6", `the page holds ${what}.`);
  const shapes: [string, RegExp][] = [
    ["an email address", /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}/],
    ["a home folder", /\/(Users|home)\/[A-Za-z0-9._-]+/],
    ["something shaped like a bearer credential", /\bBearer\s+[A-Za-z0-9._~+/-]{8,}/i],
    ["something shaped like a cookie or session value", /\b(set-cookie|cookie|session(id)?|authorization)\s*[:=]\s*\S{6,}/i],
    ["something shaped like a key or token", /\b(api[_-]?key|token|passw(or)?d)\s*[:=]\s*\S{6,}/i],
    ["a long run of letters and digits that could be a key", /\b(?=[A-Za-z0-9_-]*\d)(?=[A-Za-z0-9_-]*[A-Za-z])[A-Za-z0-9_-]{40,}\b/],
  ];
  for (const [what, shape] of shapes) if (shape.test(everyWay)) bad("6", `the page holds ${what}.`);

  return wrong;
}

// ---------------------------------------------------------------- reading every fact back off the page

/** "225 ms" or "5.2 s" as milliseconds that the template writes the same way again. */
function milliseconds(shown: string): number | null {
  const parts = shown.match(/^(\d+) ms$|^(\d+\.\d) s$/);
  if (!parts) return null;
  if (parts[1] !== undefined) return Number(parts[1]) === 1000 ? 999.5 : Number(parts[1]);
  return Math.round(Number(parts[2]) * 1000);
}

/** The facts the page states, in the shape the template takes. A string says what could not be read. */
function readBack(html: string): ReportInput | string {
  const dd = (id: string) => html.match(new RegExp(`<dd id="${id}">([^]*?)</dd>`))?.[1];
  const need = (id: string) => {
    const value = dd(id);
    if (value === undefined) throw new Error(`"${id}" is not stated under About this run.`);
    return unescape(value);
  };
  try {
    const words = need("selection");
    const parsed = words.match(/^(?:only (@[a-z][a-z0-9-]*))?(?:(?:, except |everything except )(@[a-z][a-z0-9-]*))?$/);
    if (words !== "none: every test was selected" && (!parsed || (!parsed[1] && !parsed[2]))) return `the selection "${words}" is not one this check can read.`;
    const selection = words === "none: every test was selected" ? { grep: null, grepInvert: null } : { grep: parsed![1] ?? null, grepInvert: parsed![2] ?? null };

    const evidence: Record<string, Evidence> = {};
    const bucketOf = (bucket: Bucket): Entry[] =>
      testsOn(html).filter((one) => one.bucket === bucket).map((one) => {
        const id = unescape(one.body.match(/data-id="([^"]*)"/)?.[1] ?? "");
        const where = unescape(one.body.match(/<p class="where">([^]*?)<\/p>/)?.[1] ?? "").match(/^([^]*), line (\d+)(?:, (\d+ ms|\d+\.\d s))?$/);
        if (!id || !where) throw new Error(`the test "${one.title}" does not say where it is written.`);
        const entry: Entry = { id, title: one.title, tags: one.tags, file: where[1], line: Number(where[2]) };
        if (one.body.includes('<p class="arranged">Arranged on purpose.</p>')) entry.arranged = true;
        if (where[3] !== undefined) entry.durationMs = milliseconds(where[3]) ?? undefined;
        if (bucket === "failed") {
          const head = unescape(one.body.match(/<pre class="error">([^]*?)<\/pre>/)?.[1] ?? "");
          const log = one.body.match(/<details><summary>What Playwright tried<\/summary><pre class="log">([^]*?)<\/pre><\/details>/)?.[1];
          // A shortened id is written out long again, so that the template shortens and counts it as the builder did.
          entry.error = (log === undefined ? head : `${head}\nCall log:\n${unescape(log)}`).replace(/\b([0-9a-fA-F]{8})…/g, "$1-0000-0000-0000-000000000000");
          const shot = one.body.match(/<p>The page when the test failed \(([^]*?), (\d+) bytes, fingerprint ([^]*?)\):<\/p>\n<img src="([^"]*)"/);
          const trace = one.body.match(/<p>Trace: ([^]*?), (\d+) bytes, fingerprint ([^]*?)\. It is kept/);
          if (shot || trace) {
            evidence[id] = {
              ...(shot ? { screenshot: { name: unescape(shot[1]), bytes: Number(shot[2]), fingerprint: unescape(shot[3]), dataUri: unescape(shot[4]) } } : {}),
              ...(trace ? { trace: { name: unescape(trace[1]), bytes: Number(trace[2]), fingerprint: unescape(trace[3]) } } : {}),
            };
          }
        }
        if (bucket === "skipped") entry.skipReason = unescape(one.body.match(/<p class="reason">Skipped: ([^]*?)<\/p>/)?.[1] ?? "");
        return entry;
      });
    const [failed, notRun, skipped, passed] = [bucketOf("failed"), bucketOf("not-run"), bucketOf("skipped"), bucketOf("passed")];

    const commit = (dd("commit") ?? "").match(/^([^,.<]*)(?:, with nothing uncommitted|\. (\d+) files? (?:was|were) new[^<]*(?:<ul>([^]*)<\/ul>)?)$/);
    if (!commit) return "the commit and what was uncommitted are not stated as the template states them.";
    const took = milliseconds(need("duration"));
    if (took === null) return "how long the run took is not stated as the template states it.";
    const banner = html.match(/<p id="demonstration">([^]*?)<\/p>/)?.[1];
    return {
      sorted: { passed, failed, skipped, notRun, ran: passed.length + failed.length, listed: passed.length + failed.length + skipped.length + notRun.length },
      selection,
      evidence,
      facts: {
        startedAt: need("started"),
        durationMs: took,
        suite: need("suite"),
        application: need("application"),
        address: need("address"),
        retries: Number.parseInt(need("retries"), 10),
        environment: { system: need("system"), node: need("node"), playwright: need("playwright"), browser: need("browser") },
        commit: (() => {
          const named = [...(commit[3] ?? "").matchAll(/<li>([^]*?)<\/li>/g)].map((one) => unescape(one[1]));
          return { short: unescape(commit[1]), uncommitted: named, others: Number(commit[2] ?? 0) - named.length };
        })(),
        runErrors: [...(html.match(/<div id="run-errors">[^]*?<\/div>/)?.[0] ?? "").matchAll(/<pre class="run-error">([^]*?)<\/pre>/g)].map((one) =>
          unescape(one[1]).replace(/\b([0-9a-fA-F]{8})…/g, "$1-0000-0000-0000-000000000000"),
        ),
        demonstration: banner === undefined ? null : unescape(banner),
      },
    };
  } catch (error) {
    return (error as Error).message;
  }
}

// ---------------------------------------------------------------- the sources

const DETAIL = new Map<string, { tags: string[]; line: number }>();

function list(only: string | null, except: string | null): string[] {
  const file = join(SCRATCH, "check-list.json");
  rmSync(file, { force: true });
  const env = { ...process.env, PLAYWRIGHT_JSON_OUTPUT_FILE: file, PLAYWRIGHT_JSON_OUTPUT_NAME: file, FORCE_COLOR: "0" } as Record<string, string | undefined>;
  delete env.REPORT_ONLY;
  delete env.REPORT_EXCEPT;
  if (only) env.REPORT_ONLY = only;
  if (except) env.REPORT_EXCEPT = except;
  spawnSync(process.execPath, [CLI, "test", "-c", "report.config.ts", "--list", "--reporter=json"], { cwd: TESTS, env, stdio: "ignore" });
  if (!existsSync(file)) return [];
  const titles: string[] = [];
  const walk = (suite: { specs?: { title: string; tags?: string[]; line?: number }[]; suites?: unknown[] }) => {
    for (const one of suite.specs ?? []) {
      titles.push(one.title);
      DETAIL.set(one.title, { tags: (one.tags ?? []).map((tag) => `@${tag}`), line: one.line ?? 0 });
    }
    for (const inner of (suite.suites ?? []) as never[]) walk(inner);
  };
  for (const suite of JSON.parse(readFileSync(file, "utf8")).suites ?? []) walk(suite);
  return titles;
}

const git = (...command: string[]) => spawnSync("git", command, { cwd: REPO, encoding: "utf8" });
const branch = git("rev-parse", "--abbrev-ref", "HEAD").stdout.trim();
const lists = new Map<string, string[]>();
const context: Context = {
  all: [],
  detail: DETAIL,
  suiteText: readFileSync(join(TESTS, SUITE), "utf8"),
  arranged: [],
  selectedBy: (only, except) => {
    const key = `${only} ${except}`;
    if (!lists.has(key)) lists.set(key, only || except ? list(only, except) : context.all);
    return lists.get(key)!;
  },
  commitExists: (short) => git("cat-file", "-e", `${short}^{commit}`).status === 0,
  personal: [
    ["this computer's name", hostname()],
    ["this computer's name", hostname().split(".")[0]],
    ["the login name", userInfo().username],
    ["a home folder", homedir()],
    ["a scratch folder of this computer", tmpdir()],
    ["the branch name", branch],
  ],
};

// ---------------------------------------------------------------- the record

let problems = 0;
const problem = (text: string) => {
  say(`  PROBLEM: ${text}`);
  problems += 1;
};

say("The check of the execution report");
say("Made by participant/tests/playwright/tools/html-report-check.ts. It runs no test and opens no port.");
say();

say("1. The checks of the report's logic");
note("1 of 5. Running the checks of the logic.");
const logic = spawnSync(process.execPath, ["--test", "tools/html-report-logic-check.ts"], { cwd: TESTS, encoding: "utf8" });
const passed = Number(logic.stdout.match(/^# pass (\d+)/m)?.[1] ?? 0);
const failedChecks = Number(logic.stdout.match(/^# fail (\d+)/m)?.[1] ?? 1);
say(`  ${passed} of ${LOGIC_CHECKS} checks passed (tools/html-report-logic-check.ts).`);
if (passed !== LOGIC_CHECKS || failedChecks !== 0) problem("the logic's checks did not all pass.");
say();

say("2. The sources this check works from, none of them the builder");
note("2 of 5. Asking Playwright to list the tests. Nothing runs.");
context.all = list(null, null);
const noteLines = context.suiteText.split("\n").flatMap((text, index) => (text.includes("// ARRANGED:") ? [index + 1] : []));
context.arranged = arrangedIds([...DETAIL].map(([title, known]) => ({ id: title, title, tags: known.tags, file: SUITE, line: known.line })), noteLines);
const inFile = (readFileSync(join(TESTS, SUITE), "utf8").match(/^test\(/gm) ?? []).length;
say(`  Tests written in ${SUITE}: ${inFile}.`);
say(`  Tests Playwright lists with no selection: ${context.all.length}.`);
say(`  Tests changed on purpose, going by the notes written inside them in ${SUITE}: ${context.arranged.length}.`);
for (const title of context.arranged) say(`    - ${title}`);
if (inFile !== context.all.length || inFile === 0) problem("the two counts of the tests do not agree.");

// The tests file says it is a copy of tagged.spec.ts with only the arranged places changed. That is checked here.
const ORIGINAL = "tagged.spec.ts";
const copyLines = context.suiteText.split("\n");
const left = new Map<string, number>();
for (const text of readFileSync(join(TESTS, ORIGINAL), "utf8").split("\n")) left.set(text, (left.get(text) ?? 0) + 1);
const headerEnds = copyLines.findIndex((text) => text.trim() === "*/");
const added: number[] = [];
copyLines.forEach((text, index) => {
  if ((left.get(text) ?? 0) > 0) left.set(text, left.get(text)! - 1);
  else if (index > headerEnds) added.push(index);
});
const unexplained = added.filter((index) => !copyLines[index].includes("// ARRANGED:") && !(copyLines[index - 1] ?? "").includes("// ARRANGED:"));
const dropped = [...left].filter(([text, count]) => count > 0 && text.trim() !== "" && !/^\s*(\/\*|\*)/.test(text)).reduce((sum, [, count]) => sum + count, 0);
say(`  ${SUITE} against ${ORIGINAL}, below its opening comment: ${added.length} lines are not in ${ORIGINAL}, and ${added.length - unexplained.length} of them are a note of an arranged change or the line under one.`);
say(`  Lines of code ${ORIGINAL} has that ${SUITE} does not: ${dropped}, for ${noteLines.length} arranged changes.`);
if (headerEnds === -1 || unexplained.length > 0 || dropped > noteLines.length) problem(`${SUITE} differs from ${ORIGINAL} somewhere other than at an arranged change.`);
say();

say("3. The report");
note("3 of 5. Reading the report.");
if (!existsSync(REPORT)) {
  say(`  ${relative(REPO, REPORT)} does not exist.`);
  problem("there is no report to check.");
} else {
  const html = readFileSync(REPORT, "utf8");
  const on = testsOn(html);
  const top = unescape(html.match(/<p id="top-line">([^<]*)<\/p>/)?.[1] ?? "(none)");
  const shown = unescape(html.match(/<dd id="selection">([^<]*)<\/dd>/)?.[1] ?? "(not shown)");
  const value = (id: string) => stripTags(html.match(new RegExp(`<dd id="${id}">([^]*?)</dd>`))?.[1] ?? "(not stated)");
  say(`  ${relative(REPO, REPORT)}: ${html.length} characters, one file, fingerprint ${fingerprint(Buffer.from(html))}.`);
  say(`  Its top line: ${top}`);
  say();
  say("  What the page lists under each heading (criteria 1 and 5):");
  for (const bucket of BUCKETS) {
    say(`    ${bucket.replace("-", " ")}: ${on.filter((one) => one.bucket === bucket).length}`);
    for (const one of on.filter((each) => each.bucket === bucket)) {
      const reason = stripTags(one.body.match(/<p class="reason">([^]*?)<\/p>/)?.[1] ?? "");
      say(`      - ${one.title}  ${one.tags.join(" ")}${reason ? `\n          ${reason}` : ""}`);
    }
  }
  say();
  say("  Each failure and its evidence (criterion 2):");
  for (const one of on.filter((each) => each.bucket === "failed")) {
    // Playwright marks what was expected with "- " and what was received with "+ ", under a heading line for each.
    const raw = unescape(one.body.match(/<pre class="error">([^]*?)<\/pre>/)?.[1] ?? "").split("\n");
    const marked = (mark: string, heading: string) =>
      raw.filter((line) => line.startsWith(mark) && !line.startsWith(`${mark} ${heading}`)).map((line) => line.slice(1).trim()).filter((line) => line !== "").join(" | ") || undefined;
    const expected = marked("-", "Expected");
    const received = marked("+", "Received");
    const picture = one.body.match(/<img src="data:image\/png;base64,([A-Za-z0-9+/=]+)"/)?.[1];
    const trace = stripTags(one.body.match(/<p>Trace: [^]*?<\/p>/)?.[0] ?? "");
    say(`    - ${one.title}`);
    say(`        says: expected ${expected ?? "(not found in the message)"}, received ${received ?? "(not found in the message)"}`);
    say(`        the log of what Playwright tried: ${/<details><summary>What Playwright tried<\/summary>/.test(one.body) ? "folded away under the message, not removed" : "none"}`);
    say(`        links to: ${one.body.match(/<a href="(#evidence-[^"]+)">/)?.[1] ?? "(no link)"}`);
    say(`        picture inside the page: ${picture ? `yes, a PNG of ${Buffer.from(picture, "base64").length} bytes` : "no"}`);
    say(`        ${trace || "no trace named"}`);
  }
  if (on.every((each) => each.bucket !== "failed")) say("    The page lists no failure.");
  say();
  say("  The selection, the environment and the commit (criteria 3 and 4):");
  say(`    tag selection used: ${shown}`);
  const runErrors = (html.match(/<div id="run-errors">[^]*?<\/div>/)?.[0] ?? "").split('<pre class="run-error">').length - 1;
  say(`    errors of the run itself, apart from failed tests: ${runErrors === 0 ? "none reported on the page" : runErrors}`);
  for (const [id, name] of [["system", "operating system"], ["node", "Node"], ["playwright", "Playwright"], ["browser", "browser"], ["address", "address tested"], ["started", "run started"], ["retries", "retries"]]) {
    say(`    ${name}: ${value(id)}`);
  }
  const commit = html.match(/<dd id="commit">([0-9a-f]{7,40})(, with nothing uncommitted|\. \d+ files? (?:was|were) new or changed and not committed(?:, the tests among them)?)/);
  say(`    commit the work sat on: ${commit ? `${commit[1]}${commit[2]}` : "(not stated)"}`);
  if (commit) say(`    that commit is in this repository: ${context.commitExists(commit[1]) ? "yes" : "NO"}`);
  say();

  say("4. The examination");
  note("4 of 5. Examining the report against the sources.");
  const wrong = examine(html, context);
  const checked = [
    "as built: the page is exactly what the report's template makes of the facts on it, with nothing added, hidden, restyled or reworded",
    "arranged: the mark is on the tests the tests file changes on purpose and on no other, and the note above says how many",
    "one file: every link points inside the page, nothing is fetched, there is no script",
    "1: the four counts are stated separately, match what is listed, and add up to the tests Playwright lists",
    "2: each failure says what went wrong and links to evidence inside the page, and the picture is the one described beside it",
    "3: the selection is shown, and the tests not run are the ones Playwright leaves out with that selection",
    "4: the environment is stated, the address is this computer, and the commit exists",
    "5: every test Playwright lists is on the page once with Playwright's tags and line, and each skipped or not-run test has its reason, a skip's being the one in the tests file",
    "6: the text holds no computer name, login name, home folder, branch name, email address or credential shape, in any mix of capitals",
    "top line: it begins with how many ran of how many, and cannot be read as everything passed",
  ];
  for (const one of checked) {
    const label = one.split(":")[0];
    const found = wrong.filter((each) => each.startsWith(`[${label}]`));
    say(`  ${found.length === 0 ? "ok     " : "PROBLEM"}  ${one}`);
    for (const each of found) problem(each);
  }
  say();

  say("5. That this check can fail");
  note("5 of 5. Spoiling copies of the report in memory, one thing at a time.");
  say("  One thing is spoiled in a copy of the page, in memory, and the copy is examined. Each must be reported.");
  const first = (bucket: Bucket) => on.find((one) => one.bucket === bucket);
  const swap = (from: string, to: string) => (html.includes(from) ? html.replace(from, to) : null);
  const leftOut = first("not-run");
  const failure = first("failed");
  const skipped = first("skipped");
  const faults: [string, string | null, string][] = [
    ["the test that was not run is taken off the page", leftOut ? swap(leftOut.body, "") : null, "[5]"],
    ["the count of tests not run is changed to 0", html.replace(/data-not-run="\d+"/, 'data-not-run="0"'), "[1]"],
    ["the test that was not run is moved under Passed", leftOut ? html.replace(leftOut.body, "").replace('<section id="passed"', `${"\u0000"}<section id="passed"`).replace(/\u0000(<section id="passed"[^>]*>\n<h2>[^<]*<\/h2>\n)/, `$1${leftOut.body}\n`) : null, "[3]"],
    ["the top line is changed to say all passed", html.replace(/<p id="top-line">[^<]*<\/p>/, '<p id="top-line">8 of 10 tests ran, all passed.</p>'), "[top line]"],
    ["the top line stops saying a test was not run", html.replace(/ \d+ (was|were) not run, because[^<]*?\.(?=<\/p>)/, ""), "[top line]"],
    ["the failure's link to its evidence is removed", failure ? html.replace(/<p><a href="#evidence-[^"]+">[^<]*<\/a><\/p>/, "") : null, "[2]"],
    ["the failure's picture and trace are removed", failure ? html.replace(/<img src="data:image\/png;base64,[^"]*"[^>]*>/, "").replace(/<p>Trace: [^]*?<\/p>/, "") : null, "[2]"],
    ["the failure's message is emptied", failure ? html.replace(/<pre class="error">[^]*?<\/pre>/, '<pre class="error"></pre>') : null, "[2]"],
    ["the tag selection is taken off the page", html.replace(/<dd id="selection">[^<]*<\/dd>/, ""), "[3]"],
    ["the tag selection shown is changed to another", html.replace(/<dd id="selection">[^<]*<\/dd>/, '<dd id="selection">only @write</dd>'), "[3]"],
    ["the commit is taken off the page", html.replace(/<dd id="commit">[^]*?<\/dd>/, '<dd id="commit"></dd>'), "[4]"],
    ["the commit is changed to one that does not exist", html.replace(/<dd id="commit">[0-9a-f]+/, '<dd id="commit">0000000'), "[4]"],
    ["the operating system is taken off the page", html.replace(/<dd id="system">[^<]*<\/dd>/, '<dd id="system"></dd>'), "[4]"],
    ["the skipped test's reason is removed", skipped ? html.replace(/<p class="reason">Skipped: [^<]*<\/p>/, "") : null, "[5]"],
    ["a test is put on the page twice", first("passed") ? html.replace(first("passed")!.body, first("passed")!.body + first("passed")!.body) : null, "[5]"],
    ["this computer's login name is put in the page", html.replace("</body>", `<p>${userInfo().username}</p></body>`), "[6]"],
    ["a home folder is put in the page", html.replace("</body>", "<p>/Users/someone/project</p></body>"), "[6]"],
    ["an email address is put in the page", html.replace("</body>", "<p>someone@example.com</p></body>"), "[6]"],
    // The planted line is put together from pieces, so that this file does not itself hold a line of that shape.
    ["a line shaped like a session cookie is put in the page", html.replace("</body>", `<p>${["coo", "kie"].join("")}: sid=${"abcdef"}${"123456"}</p></body>`), "[6]"],
    ["a link to another site is put in the page", html.replace("</body>", '<a href="https://example.com/">more</a></body>'), "[one file]"],
    ["a script is put in the page", html.replace("</body>", "<script>1</script></body>"), "[one file]"],
    // From here on: ways an independent reader got a spoiled page past an earlier version of this check.
    ["the true top line, the counts and the tests not run are hidden by a style, and a false line is put above", html.replace("</style>", "#top-line, #counts, #failed, #not-run, #skipped, #demonstration, nav { display: none; }</style>").replace('<p id="top-line">', '<p class="headline">10 of 10 tests ran, all passed.</p><p id="top-line">'), "[as built]"],
    ["the test that was not run is given the hidden attribute", leftOut ? swap(leftOut.body, leftOut.body.replace("<article ", "<article hidden ")) : null, "[as built]"],
    ["the number a reader sees beside Not run is changed to 0", html.replace(/(<dt>Not run<\/dt><dd>)\d+(<\/dd>)/, "$10$2"), "[as built]"],
    ["the heading of the tests not run is changed to say there are none", html.replace(/<h2>Not run \(\d+\)<\/h2>/, "<h2>Not run (0)</h2>"), "[as built]"],
    ["the test that was not run is headed Passed where it stands", leftOut ? swap(leftOut.body, leftOut.body.replace("<h3>Not run: ", "<h3>Passed: ").replace('data-status="not-run"', 'data-status="passed"')) : null, "[as built]"],
    ["the reason beside the test not run is changed to a false one", leftOut ? html.replace(/<p class="reason">Left out by the selection ([^<]*)\.<\/p>/, '<p class="reason">Not needed, it is covered by other tests ($1).</p>') : null, "[as built]"],
    ["a tag on the test that was not run is changed", leftOut ? swap(leftOut.body, leftOut.body.replace(/<span class="tag">@risk-[a-z]+<\/span>/, '<span class="tag">@risk-none</span>')) : null, "[5]"],
    ["the top line is reworded to say the failure does not matter", html.replace(/(<p id="top-line">[^<]*?\d+ failed)\./, "$1 (a false alarm, safe to release)."), "[as built]"],
    ["the note that the run was arranged is taken off", context.arranged.length ? html.replace(/<p id="demonstration">[^]*?<\/p>/, "") : null, "[arranged]"],
    ["the note that the run was arranged is reworded", context.arranged.length ? html.replace(/<p id="demonstration">[^]*?<\/p>/, '<p id="demonstration">Certified release report. All results are final.</p>') : null, "[arranged]"],
    ["the mark is taken off a test that is arranged", context.arranged.length ? html.replace('<p class="arranged">Arranged on purpose.</p>\n', "") : null, "[arranged]"],
    ["a test that is not arranged is given the mark, as a real failure might be", first("passed") ? swap(first("passed")!.body, first("passed")!.body.replace('</p>\n</article>', '</p>\n<p class="arranged">Arranged on purpose.</p>\n</article>')) : null, "[arranged]"],
    ["the page is told to remove a part of itself when it opens, with no script tag", html.replace("<body>", "<body onload=\"document.getElementById('not-run').remove()\">"), "[as built]"],
    ["something is fetched from another site through a link written with single quotes", html.replace("</body>", "<img src='https://example.com/p.png'></body>"), "[as built]"],
    ["the failure's message is replaced by another", failure ? html.replace(/<pre class="error">[^]*?<\/pre>/, '<pre class="error">Flaky network, ignore.</pre>') : null, "[as built]"],
    ["the failure's picture is exchanged for another", failure ? html.replace(/(<img src="data:image\/png;base64,[A-Za-z0-9+/=]{400})[A-Za-z0-9+/=]*/, "$1") : null, "[2]"],
    ["the list of uncommitted files is emptied and the count kept", /<dd id="commit">[^<]*<ul>/.test(html) ? html.replace(/(<dd id="commit">[^<]*)<ul>[^]*?<\/ul>/, "$1<ul></ul>") : null, "[as built]"],
    ["the skipped test's reason is changed to one not written in the tests file", skipped ? html.replace(/(<p class="reason">Skipped: )[^<]*/, "$1passed") : null, "[5]"],
    ["an uncommitted file outside the tests' folder is named on the page", /<dd id="commit">[^<]*<ul>/.test(html) ? html.replace(/(<dd id="commit">[^<]*<ul>)/, "$1<li>notes/a-persons-name.md</li>") : null, "[6]"],
    ["the login name is put in the page in capitals", html.replace("</body>", `<p>${userInfo().username.toUpperCase()}</p></body>`), "[6]"],
  ];
  const before = new Set(wrong);
  let caught = 0;
  let planted = 0;
  for (const [what, spoiled, expected] of faults) {
    if (spoiled === null) {
      // The page has no failure, no skip or no test left out to spoil. That is a fact about the run, not a fault.
      say(`  does not apply  ${what}`);
      continue;
    }
    if (spoiled === html) {
      say(`  COULD NOT PLANT  ${what}`);
      problem(`a fault could not be planted: ${what}.`);
      continue;
    }
    planted += 1;
    // Only something the unspoiled page was not already reported for counts as catching the fault.
    const found = examine(spoiled, context).filter((one) => !before.has(one));
    const hit = found.some((one) => one.startsWith(expected));
    if (hit) caught += 1;
    say(`  ${hit ? "caught " : "MISSED "}  ${what}`);
    if (hit) say(`             reported as: ${found.find((one) => one.startsWith(expected))}`);
    else problem(`a spoiled copy was not reported: ${what}.`);
  }
  say(`  Planted: ${planted}. Caught: ${caught}.`);
  say();
}

say("What this check cannot do:");
say("  - Look at the page in a browser. It reads the page's code and holds it to the template, character for character.");
say("  - See into the embedded picture. Its text scan reads text, and a picture's contents are not text.");
say("  - Say the results, times, versions or failure message on the page are true, or what was uncommitted when the");
say("    tests ran. It does not run the tests. A believable fact changed to another believable fact gets past it.");
say("  - Think of every way to spoil a page. Its spoiled copies are the ways someone thought of.");
say("  - Say the tests were run on the commit stated. It confirms only that the commit exists.");
say();
say(problems === 0 ? "RESULT: the report says what it should, and every spoiled copy was reported." : `RESULT: not complete. ${problems} thing(s) above need attention.`);

const out = lines.join("\n") + "\n";
for (const [what, value] of context.personal) {
  if (value.length >= 3 && out.includes(value)) {
    note(`NOT WRITTEN: this record would hold ${what}.`);
    process.exit(1);
  }
}
process.stdout.write(out);
if (dry) note("Dry: nothing was written.");
else {
  mkdirSync(dirname(RECORD), { recursive: true });
  writeFileSync(RECORD, out);
  note(`Written: ${relative(REPO, RECORD)} (${lines.length} lines)`);
}
process.exit(problems === 0 ? 0 : 1);
