/*
 * The logic of the execution report (playwright-html-report quest). It opens no file and starts nothing.
 *
 * Its checks are in tools/html-report-logic-check.ts and were written first.
 *
 * THE IDEA. A run that was told "only @fast" knows nothing of the tests it left out, so a report made from the run
 * alone cannot list them. This takes two things: every test Playwright lists with no selection, and what the run
 * recorded. A test that is listed and has no record is NOT RUN.
 *
 * FOUR BUCKETS, AND ONE COUNT.
 *   passed    the run recorded a pass
 *   failed    the run recorded a failure, a time-out or an interruption
 *   skipped   the test was in the run and was told to step aside
 *   not run   the test is listed and the run has no record of it
 *   ran       passed + failed. A skipped test did not run.
 */

/** `arranged` is set when the tests file changes this test on purpose, for a sample. */
export type Listed = { id: string; title: string; tags: string[]; file: string; line: number; arranged?: boolean };

export type Status = "passed" | "failed" | "timedOut" | "interrupted" | "skipped";

export type Recorded = {
  id: string;
  status: Status;
  durationMs: number;
  /** The failure's message, as Playwright gave it. */
  error?: string;
  /** Why the test was skipped, as written in the test. */
  skipReason?: string;
};

export type Entry = Listed & Partial<Omit<Recorded, "id">>;

export type Sorted = {
  passed: Entry[];
  failed: Entry[];
  skipped: Entry[];
  notRun: Entry[];
  /** passed + failed */
  ran: number;
  /** every test Playwright lists with no selection */
  listed: number;
};

export type Selection = { grep: string | null; grepInvert: string | null };

const BUCKET: Record<Status, "passed" | "failed" | "skipped"> = {
  passed: "passed",
  failed: "failed",
  timedOut: "failed",
  interrupted: "failed",
  skipped: "skipped",
};

/** Put every listed test in exactly one bucket. Anything that does not fit is refused, never guessed. */
export function sortTests(listed: Listed[], recorded: Recorded[]): Sorted {
  const known = new Map<string, Listed>();
  for (const one of listed) {
    if (known.has(one.id)) throw new Error(`${one.id} is listed twice.`);
    known.set(one.id, one);
  }
  const records = new Map<string, Recorded>();
  for (const one of recorded) {
    if (!known.has(one.id)) throw new Error(`There is a result for ${one.id}, which is not listed.`);
    if (records.has(one.id)) throw new Error(`${one.id} is recorded twice.`);
    if (!Object.hasOwn(BUCKET, one.status)) throw new Error(`${one.id} has a status this report does not know: ${one.status}.`);
    records.set(one.id, one);
  }
  const sorted: Sorted = { passed: [], failed: [], skipped: [], notRun: [], ran: 0, listed: listed.length };
  // The order of the list is kept, so the report reads in the order of the test file.
  for (const one of listed) {
    const record = records.get(one.id);
    if (!record) sorted.notRun.push({ ...one });
    else sorted[BUCKET[record.status]].push({ ...one, ...record });
  }
  sorted.ran = sorted.passed.length + sorted.failed.length;
  return sorted;
}

/** The selection in words a person would use. Null when no selection was in force. */
export function selectionInWords(selection: Selection): string | null {
  if (selection.grep && selection.grepInvert) return `only ${selection.grep}, except ${selection.grepInvert}`;
  if (selection.grep) return `only ${selection.grep}`;
  if (selection.grepInvert) return `everything except ${selection.grepInvert}`;
  return null;
}

const was = (count: number) => (count === 1 ? "1 was" : `${count} were`);

/**
 * The one line a reader who reads nothing else will read. It says which tests ran, which did not, and why.
 *
 * It always begins with how many of how many ran. It says "all passed" only when nothing failed and every test the
 * selection chose has a result, and then still
 * goes on to say what was skipped or left out. A test is blamed on the selection only when the selection, going by
 * the test's tags, leaves it out. When a test has no result and the selection does not explain it, it says so.
 */
/**
 * Whether a selection leaves a test out, going by the test's tags. "Only @fast" leaves out a test without that
 * tag. "Except @slow" leaves out a test with it. A test the selection chose and that has no result was not left
 * out by the selection, and the report must not say that it was.
 */
export function leftOutBy(tags: string[], selection: Selection): boolean {
  if (selection.grep && !tags.includes(selection.grep)) return true;
  if (selection.grepInvert && tags.includes(selection.grepInvert)) return true;
  return false;
}

export function topLine(sorted: Sorted, selection: Selection, runErrors = 0): string {
  const { passed, failed, skipped, notRun, ran, listed } = sorted;
  let line = `${ran} of ${listed} tests ran`;
  if (ran === 0) line += ".";
  else if (failed.length === 0 && runErrors === 0 && !notRun.some((entry) => !leftOutBy(entry.tags, selection))) line += ", all passed.";
  else line += `: ${passed.length} passed, ${failed.length} failed.`;
  if (skipped.length > 0) line += ` ${was(skipped.length)} skipped on purpose.`;
  if (notRun.length > 0) {
    const words = selectionInWords(selection);
    const explained = notRun.filter((entry) => leftOutBy(entry.tags, selection)).length;
    const unexplained = notRun.length - explained;
    if (explained > 0) line += ` ${was(explained)} not run, because the selection was "${words}".`;
    if (unexplained > 0) line += ` ${was(unexplained)} not run, and ${words ? "the selection does not explain it" : "no tag selection explains it"}.`;
  }
  if (skipped.length === 0 && notRun.length === 0) line += " None was skipped or left out.";
  // An error of the run itself, such as the application not starting, is not a failed test and must not be lost.
  if (runErrors > 0) line += ` The run itself reported ${runErrors === 1 ? "1 error" : `${runErrors} errors`}, so these results may be incomplete.`;
  return line;
}

// ---------------------------------------------------------------- the page

export type RunFacts = {
  startedAt: string;
  durationMs: number;
  suite: string;
  application: string;
  /** The address the tests were pointed at. Always this computer. */
  address: string;
  retries: number;
  /** No computer name, no login name and no folder of a person: see tools/html-report-build.ts. */
  environment: { system: string; node: string; playwright: string; browser: string };
  /** The commit the work sat on, and the files changed since and not yet committed. */
  commit: { short: string; uncommitted: string[]; others?: number };
  /**
   * `uncommitted` names only the files under LISTED_UNDER. `others` counts the uncommitted files anywhere else,
   * which are not named: a file's name can hold something of a person, and only that folder is this work's own.
   */
  /** What Playwright reported as errors of the run itself, apart from any test that failed. */
  runErrors?: string[];
  /** Said above everything else when the run was arranged to show something. Null for an ordinary run. */
  demonstration: string | null;
};

/**
 * What the page says above everything else when the tests file holds things arranged on purpose. Null when it
 * holds none. The builder puts it on the page, and the check holds the page to these words. `arranged` is the
 * number of tests changed on purpose.
 */
export function demonstrationNote(arranged: number): string | null {
  if (arranged <= 0) return null;
  // It does not vouch for any result. It cannot know that the only failure is the arranged one.
  return (
    `This is a demonstration run. ${arranged === 1 ? "1 test is" : `${arranged} tests are`} changed on purpose for this sample, and ` +
    `${arranged === 1 ? "it is" : "each is"} marked "Arranged on purpose" below. A failure or skip without that mark is real.`
  );
}

/**
 * The tests that hold a note saying they are arranged. A note belongs to the test it is written inside: the test
 * that starts on the nearest line at or above it.
 */
export function arrangedIds(listed: Listed[], noteLines: number[]): string[] {
  const found = new Set<string>();
  for (const noteLine of noteLines) {
    const inside = listed.filter((one) => one.line <= noteLine).sort((a, b) => b.line - a.line)[0];
    if (inside) found.add(inside.id);
  }
  return listed.filter((one) => found.has(one.id)).map((one) => one.id);
}

export type Evidence = {
  /** The picture itself, inside the file, so that the one file is enough. */
  screenshot?: { name: string; dataUri: string; bytes: number; fingerprint: string };
  /** Named and fingerprinted, never embedded: a trace holds every request and answer of the test. */
  trace?: { name: string; bytes: number; fingerprint: string };
};

export type ReportInput = { sorted: Sorted; selection: Selection; facts: RunFacts; evidence: Record<string, Evidence> };

const escapeHtml = (text: string) =>
  text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");

/** The colour codes a terminal uses mean nothing on a page. */
const plain = (text: string) => text.replace(/\u001b\[[0-9;]*m/g, "");

/**
 * The tests name the customers they make with a long random id, so that no two runs clash. Such an id is not a
 * credential, and it has the shape of one. It is shortened to its first eight characters, and the page says so.
 */
const RANDOM_ID = /\b([0-9a-fA-F]{8})-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b/g;
const shortenIds = (text: string) => text.replace(RANDOM_ID, "$1…");
const idsIn = (text: string) => (text.match(RANDOM_ID) ?? []).length;

const anchor = (id: string) => `evidence-${id.replace(/[^A-Za-z0-9-]/g, "-")}`;
const files = (count: number) => (count === 1 ? "1 file" : `${count} files`);
const seconds = (ms: number) => (ms < 1000 ? `${Math.round(ms)} ms` : `${(ms / 1000).toFixed(1)} s`);

const STYLE = `
body { font: 16px/1.5 system-ui, sans-serif; color: #1b1f24; background: #fff; max-width: 60rem; margin: 2rem auto; padding: 0 1rem; }
h1 { font-size: 1.5rem; } h2 { font-size: 1.2rem; margin-top: 2.5rem; border-bottom: 2px solid #d0d7de; padding-bottom: .25rem; }
h3 { font-size: 1rem; margin: 0; }
#demonstration { background: #fff8c5; border: 1px solid #9a6700; padding: .75rem 1rem; }
#run-errors { background: #ffebe9; border: 1px solid #cf222e; padding: .25rem 1rem; } pre.run-error { white-space: pre-wrap; }
#top-line { font-size: 1.25rem; font-weight: 600; border-left: .4rem solid #1b1f24; padding: .5rem 1rem; background: #f6f8fa; }
#counts { display: flex; flex-wrap: wrap; gap: 1.5rem; } #counts div { min-width: 6rem; }
#counts dt, #about dt { font-size: .85rem; color: #57606a; } #counts dd { margin: 0; font-size: 1.5rem; font-weight: 600; }
#about dd { margin: 0 0 .75rem 0; }
nav a { margin-right: 1rem; }
.test { border: 1px solid #d0d7de; border-left-width: .4rem; padding: .75rem 1rem; margin: .75rem 0; }
.test[data-status="failed"] { border-left-color: #cf222e; } .test[data-status="not-run"] { border-left-color: #9a6700; }
.test[data-status="skipped"] { border-left-color: #6e7781; } .test[data-status="passed"] { border-left-color: #1a7f37; }
.where { color: #57606a; font-size: .85rem; margin: .1rem 0 .4rem; }
.tag { display: inline-block; font: .8rem ui-monospace, monospace; background: #eaeef2; padding: 0 .4rem; margin-right: .3rem; border-radius: .2rem; }
.reason { margin: .5rem 0 0; font-weight: 600; }
.arranged { display: inline-block; margin: .4rem 0 0; padding: 0 .5rem; background: #fff8c5; border: 1px solid #9a6700; font-weight: 600; }
pre.log { background: #f6f8fa; padding: .75rem; overflow-x: auto; white-space: pre-wrap; font-size: .85rem; }
pre.error { background: #f6f8fa; padding: .75rem; overflow-x: auto; white-space: pre-wrap; }
.evidence img { max-width: 100%; border: 1px solid #d0d7de; }
`;

/** The folder whose uncommitted files the page names: where the tests and the application under test are. */
export const LISTED_UNDER = "participant/tests/";

const STATUS_WORD = { passed: "Passed", failed: "Failed", skipped: "Skipped", "not-run": "Not run" } as const;

function testBlock(entry: Entry, status: keyof typeof STATUS_WORD, input: ReportInput): string {
  const lines = [
    `<article class="test" data-id="${escapeHtml(entry.id)}" data-status="${status}">`,
    `<h3>${STATUS_WORD[status]}: ${escapeHtml(entry.title)}</h3>`,
    `<p class="where">${escapeHtml(entry.file)}, line ${entry.line}${entry.durationMs !== undefined && status !== "not-run" ? `, ${seconds(entry.durationMs)}` : ""}</p>`,
    `<p class="tags">${entry.tags.map((tag) => `<span class="tag">${escapeHtml(tag)}</span>`).join("")}</p>`,
  ];
  if (entry.arranged) lines.push('<p class="arranged">Arranged on purpose.</p>');
  if (status === "failed") {
    // Playwright's own words, not a retelling of them. Its long log of every attempt is folded away, not removed.
    const message = shortenIds(plain(entry.error ?? "The run recorded a failure and gave no message."));
    const cut = message.indexOf("\nCall log:\n");
    lines.push(`<pre class="error">${escapeHtml((cut === -1 ? message : message.slice(0, cut)).trimEnd())}</pre>`);
    if (cut !== -1) {
      const log = message.slice(cut + "\nCall log:\n".length).trimEnd();
      lines.push(`<details><summary>What Playwright tried</summary><pre class="log">${escapeHtml(log)}</pre></details>`);
    }
    const kept = input.evidence[entry.id];
    if (kept && (kept.screenshot || kept.trace)) {
      lines.push(`<p><a href="#${anchor(entry.id)}">Evidence for this failure</a></p>`);
      lines.push(`<div class="evidence" id="${anchor(entry.id)}">`);
      if (kept.screenshot) {
        const shot = kept.screenshot;
        lines.push(`<p>The page when the test failed (${escapeHtml(shot.name)}, ${shot.bytes} bytes, fingerprint ${escapeHtml(shot.fingerprint)}):</p>`);
        lines.push(`<img src="${escapeHtml(shot.dataUri)}" alt="The page at the moment this test failed">`);
      }
      if (kept.trace) {
        const trace = kept.trace;
        lines.push(
          `<p>Trace: ${escapeHtml(trace.name)}, ${trace.bytes} bytes, fingerprint ${escapeHtml(trace.fingerprint)}. ` +
            "It is kept on the computer that ran the tests and is not handed in with this file.</p>",
        );
      }
      lines.push("</div>");
    } else {
      lines.push("<p>No screenshot or trace was kept for this failure.</p>");
    }
  }
  if (status === "not-run") {
    const words = selectionInWords(input.selection);
    const reason = !words
      ? "Not run, and no tag selection explains it."
      : leftOutBy(entry.tags, input.selection)
        ? `Left out by the selection ${escapeHtml(`"${words}"`)}.`
        : `Not run, and the selection ${escapeHtml(`"${words}"`)} does not explain it: the selection chose this test and the run has no result for it.`;
    lines.push(`<p class="reason">${reason}</p>`);
  }
  if (status === "skipped") {
    lines.push(`<p class="reason">Skipped: ${escapeHtml(entry.skipReason ?? "no reason was written in the test.")}</p>`);
  }
  lines.push("</article>");
  return lines.join("\n");
}

function sectionOf(id: keyof typeof STATUS_WORD | "failed", heading: string, entries: Entry[], empty: string, input: ReportInput): string {
  const body = entries.length === 0 ? `<p>${empty}</p>` : entries.map((entry) => testBlock(entry, id, input)).join("\n");
  return `<section id="${id}" data-count="${entries.length}">\n<h2>${heading} (${entries.length})</h2>\n${body}\n</section>`;
}

/**
 * The whole report as one page that needs no other file: no script, nothing fetched, every link pointing inside it.
 *
 * The order is deliberate. The line for a reader who reads one line comes first. Then what failed, then what was
 * left out and what was skipped, and only then what passed: what is missing is put above what is fine.
 */
export function renderReport(input: ReportInput): string {
  const { sorted, selection, facts } = input;
  const words = selectionInWords(selection);
  const { commit, environment } = facts;
  const others = commit.others ?? 0;
  const changed = commit.uncommitted.length + others;
  const named = `<ul>${commit.uncommitted.map((file) => `<li>${escapeHtml(file)}</li>`).join("")}</ul>`;
  const commitLine =
    changed === 0
      ? `${escapeHtml(commit.short)}, with nothing uncommitted`
      : `${escapeHtml(commit.short)}. ${changed === 1 ? "1 file was" : `${changed} files were`} new or changed and not committed` +
        // When the tests are not committed, they are not in the commit named at all, and the page says so.
        `${commit.uncommitted.some((file) => file === facts.suite || file.endsWith(`/${facts.suite}`)) ? ", the tests among them" : ""}` +
        (others === 0
          ? `:${named}`
          : commit.uncommitted.length === 0
            ? `. None is under ${LISTED_UNDER}, where the tests and the application are, so none is named here.`
            : `. Named here: the ${commit.uncommitted.length} under ${LISTED_UNDER}, where the tests and the application are.${named}`);
  const runErrors = facts.runErrors ?? [];
  const shortened = sorted.failed.reduce((sum, entry) => sum + idsIn(entry.error ?? ""), 0);
  const about: [string, string, string][] = [
    ["selection", "Tag selection used", escapeHtml(words ?? "none: every test was selected")],
    ["suite", "Tests", escapeHtml(facts.suite)],
    ["application", "Application under test", escapeHtml(facts.application)],
    ["address", "Address tested", escapeHtml(facts.address)],
    ["system", "Operating system", escapeHtml(environment.system)],
    ["node", "Node", escapeHtml(environment.node)],
    ["playwright", "Playwright", escapeHtml(environment.playwright)],
    ["browser", "Browser", escapeHtml(environment.browser)],
    ["commit", "Commit the work sat on", commitLine],
    ["started", "Run started", escapeHtml(facts.startedAt)],
    ["duration", "Run took", seconds(facts.durationMs)],
    ["retries", "Retries", 
      facts.retries === 0
        ? "0: a test that failed was not tried again"
        : `${facts.retries}: a test that failed was tried again, up to ${facts.retries === 1 ? "1 time" : `${facts.retries} times`}, and this page shows each test's last result. A test shown as passed may have failed first.`,
    ],
    [
      "shortened",
      "Shortened in this page",
      shortened === 0
        ? "None: no failure message held a long random id."
        : `${shortened} long random id${shortened === 1 ? "" : "s"} in failure messages ${shortened === 1 ? "is" : "are"} shortened to their first eight characters. ` +
          "The tests name the customers they make with such an id. It is not a credential, and it has the shape of one." +
          (sorted.failed.some((entry) => input.evidence[entry.id]?.screenshot) ? " The embedded picture is not altered, and any id it shows is shown in full." : ""),
    ],
  ];
  const counts: [string, number][] = [
    ["Listed", sorted.listed],
    ["Ran", sorted.ran],
    ["Passed", sorted.passed.length],
    ["Failed", sorted.failed.length],
    ["Skipped", sorted.skipped.length],
    ["Not run", sorted.notRun.length],
  ];
  return [
    "<!doctype html>",
    '<html lang="en">',
    "<head>",
    '<meta charset="utf-8">',
    '<meta name="viewport" content="width=device-width, initial-scale=1">',
    `<title>Execution report: ${escapeHtml(facts.suite)}</title>`,
    `<style>${STYLE}</style>`,
    "</head>",
    "<body>",
    `<h1>Execution report: ${escapeHtml(facts.suite)}</h1>`,
    facts.demonstration ? `<p id="demonstration">${escapeHtml(facts.demonstration)}</p>` : "",
    runErrors.length > 0
      ? `<div id="run-errors"><p>The run itself reported ${runErrors.length === 1 ? "1 error" : `${runErrors.length} errors`}, apart from any test that failed. The results below may be incomplete.</p>` +
        `${runErrors.map((message) => `<pre class="run-error">${escapeHtml(shortenIds(plain(message)).trimEnd())}</pre>`).join("")}</div>`
      : "",
    `<p id="top-line">${escapeHtml(topLine(sorted, selection, runErrors.length))}</p>`,
    "<nav>",
    sorted.failed.length > 0 ? '<a href="#failed">Jump to the failures</a>' : "",
    '<a href="#not-run">Not run</a><a href="#skipped">Skipped</a><a href="#passed">Passed</a><a href="#about">About this run</a>',
    "</nav>",
    `<dl id="counts" data-listed="${sorted.listed}" data-ran="${sorted.ran}" data-passed="${sorted.passed.length}" data-failed="${sorted.failed.length}" data-skipped="${sorted.skipped.length}" data-not-run="${sorted.notRun.length}">`,
    counts.map(([name, value]) => `<div><dt>${name}</dt><dd>${value}</dd></div>`).join(""),
    "</dl>",
    sectionOf("failed", "Failed", sorted.failed, "No test failed.", input),
    sectionOf("not-run", "Not run", sorted.notRun, "No test was left out.", input),
    sectionOf("skipped", "Skipped", sorted.skipped, "No test was skipped.", input),
    sectionOf("passed", "Passed", sorted.passed, "No test passed.", input),
    '<section id="about">',
    "<h2>About this run</h2>",
    `<dl>${about.map(([id, name, value]) => `<dt>${name}</dt><dd id="${id}">${value}</dd>`).join("")}</dl>`,
    "</section>",
    "</body>",
    "</html>",
    "",
  ]
    .filter((line, index, all) => line !== "" || index === all.length - 1)
    .join("\n");
}
