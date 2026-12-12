/*
 * Checks of the logic of the execution report (playwright-html-report quest).
 *
 *   node --test tools/html-report-logic-check.ts
 *
 * These were written before tools/html-report-logic.ts existed, and seen to fail. Every expected answer below was
 * worked out by hand, without the tool, from the small made-up case at the top. They start nothing and open no file.
 *
 * THE MADE-UP CASE. Five tests. The selection was "only @fast".
 *
 *   T1  @fast  passed
 *   T2  @fast  failed
 *   T3  @fast  skipped
 *   T4  @slow  nothing recorded: it is not in the run
 *   T5  @slow  nothing recorded: it is not in the run
 *
 * BY HAND: passed 1, failed 1, skipped 1, not run 2. Two of the five ran: a skipped test did not run.
 */

import assert from "node:assert/strict";
import { test } from "node:test";

import { sortTests, topLine, type Listed, type Recorded, leftOutBy, arrangedIds, demonstrationNote } from "./html-report-logic.ts";

const listed: Listed[] = [
  { id: "T1", title: "one", tags: ["@fast"], file: "made-up.spec.ts", line: 1 },
  { id: "T2", title: "two", tags: ["@fast"], file: "made-up.spec.ts", line: 2 },
  { id: "T3", title: "three", tags: ["@fast"], file: "made-up.spec.ts", line: 3 },
  { id: "T4", title: "four", tags: ["@slow"], file: "made-up.spec.ts", line: 4 },
  { id: "T5", title: "five", tags: ["@slow"], file: "made-up.spec.ts", line: 5 },
];
const recorded: Recorded[] = [
  { id: "T1", status: "passed", durationMs: 10 },
  { id: "T2", status: "failed", durationMs: 20, error: "expected 2, received 3" },
  { id: "T3", status: "skipped", durationMs: 0, skipReason: "made up" },
];
const onlyFast = { grep: "@fast", grepInvert: null };
const everything = { grep: null, grepInvert: null };
const ids = (entries: { id: string }[]) => entries.map((entry) => entry.id).join(" ");

test("1. the made-up case: each test is in the bucket worked out by hand", () => {
  const sorted = sortTests(listed, recorded);
  assert.equal(ids(sorted.passed), "T1");
  assert.equal(ids(sorted.failed), "T2");
  assert.equal(ids(sorted.skipped), "T3");
  assert.equal(ids(sorted.notRun), "T4 T5");
});

test("2. the made-up case: two of the five ran, and the four buckets add up to the five listed", () => {
  const sorted = sortTests(listed, recorded);
  assert.equal(sorted.ran, 2);
  assert.equal(sorted.listed, 5);
  assert.equal(sorted.passed.length + sorted.failed.length + sorted.skipped.length + sorted.notRun.length, 5);
});

test("3. a test that was not run keeps its tags, so the report can show why it was left out", () => {
  const sorted = sortTests(listed, recorded);
  assert.deepEqual(sorted.notRun[0].tags, ["@slow"]);
});

test("4. a test that timed out or was interrupted is a failure, not a pass and not a skip", () => {
  const sorted = sortTests(listed, [
    { id: "T1", status: "timedOut", durationMs: 30000 },
    { id: "T2", status: "interrupted", durationMs: 5 },
  ]);
  assert.equal(ids(sorted.failed), "T1 T2");
  assert.equal(sorted.passed.length, 0);
});

test("5. a result for a test that was never listed is refused, not quietly counted", () => {
  assert.throws(() => sortTests(listed, [{ id: "T9", status: "passed", durationMs: 1 }]), /T9.*not listed/);
});

test("6. the same test listed twice, or recorded twice, is refused", () => {
  assert.throws(() => sortTests([...listed, listed[0]], recorded), /T1.*listed twice/);
  assert.throws(() => sortTests(listed, [...recorded, recorded[0]]), /T1.*recorded twice/);
});

test("7. a status this tool does not know is refused, not put in a bucket by guess", () => {
  // "flaky" stands for any word the tool does not know. Playwright does not give it as the status of a result: it is
  // its word for a test that failed and then passed when tried again, which this check says nothing about.
  assert.throws(() => sortTests(listed, [{ id: "T1", status: "flaky" as never, durationMs: 1 }]), /T1.*flaky/);
});

test("8. the top line of the made-up case, word for word as worked out by hand", () => {
  assert.equal(
    topLine(sortTests(listed, recorded), onlyFast),
    '2 of 5 tests ran: 1 passed, 1 failed. 1 was skipped on purpose. 2 were not run, because the selection was "only @fast".',
  );
});

test("9. nothing failed but one test was left out: the line says so in the same breath", () => {
  const nine = Array.from({ length: 10 }, (_, i) => ({ id: `N${i}`, title: `n${i}`, tags: [i === 9 ? "@slow" : "@fast"], file: "f", line: i }));
  const line = topLine(sortTests(nine, nine.slice(0, 9).map((one) => ({ id: one.id, status: "passed" as const, durationMs: 1 }))), onlyFast);
  assert.equal(line, '9 of 10 tests ran, all passed. 1 was not run, because the selection was "only @fast".');
});

test("10. everything ran and passed: the line says nothing was skipped or left out", () => {
  const line = topLine(sortTests(listed, listed.map((one) => ({ id: one.id, status: "passed" as const, durationMs: 1 }))), everything);
  assert.equal(line, "5 of 5 tests ran, all passed. None was skipped or left out.");
});

test("11. the line always begins with how many of how many ran", () => {
  for (const results of [recorded, [], recorded.slice(0, 1)]) {
    assert.match(topLine(sortTests(listed, results), onlyFast), /^\d+ of 5 tests ran/);
  }
});

test("12. the words 'all passed' never appear when a test failed", () => {
  assert.doesNotMatch(topLine(sortTests(listed, recorded), onlyFast), /all passed/);
});

test("13. whenever a test was skipped or not run, the line says so", () => {
  const skippedOnly = topLine(sortTests(listed.slice(0, 3), recorded), everything);
  assert.equal(skippedOnly, "2 of 3 tests ran: 1 passed, 1 failed. 1 was skipped on purpose.");
  const leftOut = topLine(sortTests(listed, recorded.slice(0, 1)), onlyFast);
  // CORRECTED: this check used to expect "4 were not run", all four blamed on the selection. Two of the four, T2 and
  // T3, are tagged @fast, so the selection chose them. The old expectation held the very mistake check 37 is about.
  assert.match(leftOut, /2 were not run, because the selection was "only @fast"\. 2 were not run, and the selection does not explain it\.$/);
});

test("14. nothing ran at all: the line does not say anything passed", () => {
  const line = topLine(sortTests(listed, []), { grep: "@nothing", grepInvert: null });
  assert.equal(line, '0 of 5 tests ran. 5 were not run, because the selection was "only @nothing".');
});

test("15. a selection that leaves tags out is put in words too", () => {
  // CORRECTED: these two cases used to drop the result of T3, a test both selections choose, and so held the mistake
  // check 37 is about. They now use every result, so the only tests not run are the two the selection leaves out.
  const line = topLine(sortTests(listed, recorded), { grep: null, grepInvert: "@slow" });
  assert.match(line, /because the selection was "everything except @slow"\.$/);
  const both = topLine(sortTests(listed, recorded), { grep: "@fast", grepInvert: "@slow" });
  assert.match(both, /because the selection was "only @fast, except @slow"\.$/);
});

test("16. tests left out with no selection in force: the line does not invent a reason", () => {
  const line = topLine(sortTests(listed, recorded), everything);
  assert.match(line, /2 were not run, and no tag selection explains it\.$/);
});

// ---------------------------------------------------------------- the page
//
// The same made-up case, turned into the page. Written before renderReport existed, and seen to fail.
// BY HAND, the page must hold: the top line of check 8; the counts 1, 1, 1 and 2; five tests, each once; a link from
// T2 to its evidence; T4 and T5 with their tag and the reason they were left out; T3 with its reason.

import { renderReport, type RunFacts } from "./html-report-logic.ts";

const facts: RunFacts = {
  startedAt: "2026-01-02T03:04:05.000Z",
  durationMs: 4200,
  suite: "made-up.spec.ts",
  application: "a made-up application",
  address: "http://127.0.0.1:4793",
  retries: 0,
  environment: { system: "TestOS 1.0", node: "v22.0.0", playwright: "1.63.0", browser: "chromium 140.0" },
  commit: { short: "abc1234", uncommitted: ["participant/tests/playwright/made-up.spec.ts", "participant/tests/playwright/report.config.ts"] },
  demonstration: "This is a demonstration run. One failure and one skip were arranged on purpose.",
};
const PNG = "data:image/png;base64,iVBORw0KGgo=";
const evidence = {
  T2: {
    screenshot: { name: "test-failed-1.png", dataUri: PNG, bytes: 8, fingerprint: "1111111111111111" },
    trace: { name: "trace.zip", bytes: 2048, fingerprint: "2222222222222222" },
  },
};
const page = () => renderReport({ sorted: sortTests(listed, recorded), selection: onlyFast, facts, evidence });
const count = (text: string, piece: string) => text.split(piece).length - 1;
const section = (text: string, id: string) => {
  const from = text.indexOf(`<section id="${id}"`);
  assert.notEqual(from, -1, `the page has no section "${id}"`);
  return text.slice(from, text.indexOf("</section>", from));
};

test("17. the page: the top line is on it, word for word, in the place a reader looks first", () => {
  const html = page();
  assert.match(html, /<p id="top-line">2 of 5 tests ran: 1 passed, 1 failed\. 1 was skipped on purpose\. 2 were not run, because the selection was &quot;only @fast&quot;\.<\/p>/);
  assert.ok(html.indexOf('id="top-line"') < html.indexOf('<section id="failed"'));
});

test("18. the page: the four counts are stated separately, and are the ones worked out by hand", () => {
  assert.match(page(), /<dl id="counts" data-listed="5" data-ran="2" data-passed="1" data-failed="1" data-skipped="1" data-not-run="2">/);
});

test("19. the page: every listed test is on it exactly once, in the section for its bucket", () => {
  const html = page();
  for (const [id, where] of [["T1", "passed"], ["T2", "failed"], ["T3", "skipped"], ["T4", "not-run"], ["T5", "not-run"]]) {
    assert.equal(count(html, `<article class="test" data-id="${id}"`), 1, `${id} should be on the page once`);
    assert.equal(count(section(html, where), `data-id="${id}"`), 1, `${id} should be under ${where}`);
  }
});

test("20. the page: what is missing comes before what is fine", () => {
  const html = page();
  const at = (id: string) => html.indexOf(`<section id="${id}"`);
  assert.ok(at("failed") < at("not-run") && at("not-run") < at("skipped") && at("skipped") < at("passed") && at("passed") < at("about"));
});

test("21. the page: a failure says what was expected and received, and links to its evidence", () => {
  const html = page();
  const failed = section(html, "failed");
  assert.match(failed, /<a href="#evidence-T2">/);
  assert.equal(count(html, 'id="evidence-T2"'), 1);
  assert.match(failed, /<pre class="error">expected 2, received 3<\/pre>/);
});

test("22. the page: the screenshot is inside the file, and the trace is named by its fingerprint and not handed in", () => {
  const failed = section(page(), "failed");
  assert.match(failed, new RegExp(`<img src="${PNG.replace(/[+/=]/g, "\\$&")}" alt="[^"]+">`));
  assert.match(failed, /trace\.zip/);
  assert.match(failed, /2222222222222222/);
  assert.match(failed, /not handed in/);
});

test("23. the page: a failure with no evidence kept says so, and does not link to nothing", () => {
  const html = renderReport({ sorted: sortTests(listed, recorded), selection: onlyFast, facts, evidence: {} });
  assert.match(section(html, "failed"), /No screenshot or trace was kept for this failure\./);
  assert.doesNotMatch(html, /href="#evidence-T2"/);
});

test("24. the page: a test that was not run is listed with its tags and the reason it was left out", () => {
  const notRun = section(page(), "not-run");
  for (const id of ["T4", "T5"]) assert.match(notRun, new RegExp(`data-id="${id}"[^]*?<span class="tag">@slow</span>[^]*?Left out by the selection &quot;only @fast&quot;\\.`));
});

test("25. the page: a skipped test is listed with the reason written in the test", () => {
  assert.match(section(page(), "skipped"), /data-id="T3"[^]*?Skipped: made up/);
});

test("26. the page: it shows the tag selection that was used", () => {
  assert.match(section(page(), "about"), /<dd id="selection">only @fast<\/dd>/);
  const all = renderReport({ sorted: sortTests(listed, recorded), selection: everything, facts, evidence });
  assert.match(section(all, "about"), /<dd id="selection">none: every test was selected<\/dd>/);
});

test("27. the page: it states the environment, and the commit with what was not yet committed", () => {
  const about = section(page(), "about");
  for (const piece of ["TestOS 1.0", "v22.0.0", "1.63.0", "chromium 140.0", "http://127.0.0.1:4793"]) assert.ok(about.includes(piece), piece);
  assert.match(about, /<dt>Commit the work sat on<\/dt><dd id="commit">abc1234\. 2 files were new or changed and not committed, the tests among them:<ul>/);
  // The tests are said to be among them only when they are.
  const others = renderReport({ sorted: sortTests(listed, recorded), selection: onlyFast, facts: { ...facts, commit: { short: "abc1234", uncommitted: ["participant/notes.md"] } }, evidence });
  assert.match(section(others, "about"), /<dd id="commit">abc1234\. 1 file was new or changed and not committed:<ul>/);
  assert.ok(about.includes("participant/tests/playwright/made-up.spec.ts"));
  const clean = renderReport({ sorted: sortTests(listed, recorded), selection: onlyFast, facts: { ...facts, commit: { short: "abc1234", uncommitted: [] } }, evidence });
  assert.match(section(clean, "about"), /<dd id="commit">abc1234, with nothing uncommitted<\/dd>/);
});

test("28. the page: text from a test cannot become part of the page", () => {
  const sly = [{ ...listed[0], title: '<script>alert("x")</script>' }, ...listed.slice(1)];
  const html = renderReport({ sorted: sortTests(sly, recorded), selection: onlyFast, facts, evidence });
  assert.ok(html.includes("&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;"));
  assert.doesNotMatch(html, /<script/i);
});

test("29. the page: it is one file that needs no other, with every link pointing inside itself", () => {
  const html = page();
  for (const [, target] of html.matchAll(/href="([^"]*)"/g)) assert.ok(target.startsWith("#"), `a link leaves the file: ${target}`);
  for (const [, source] of html.matchAll(/src="([^"]*)"/g)) assert.ok(source.startsWith("data:"), `something is fetched from outside: ${source}`);
  assert.doesNotMatch(html, /<link|<script|@import|url\(/i);
  for (const [, target] of html.matchAll(/href="#([^"]*)"/g)) assert.equal(count(html, `id="${target}"`), 1, `a link points at #${target}, which is not there once`);
});

test("30. the page: a developer can jump straight to the failures, and only when there are some", () => {
  assert.match(page(), /<a href="#failed">/);
  const none = renderReport({ sorted: sortTests(listed, recorded.filter((one) => one.status !== "failed")), selection: onlyFast, facts, evidence: {} });
  assert.doesNotMatch(none, /<a href="#failed">/);
  assert.match(section(none, "failed"), /No test failed\./);
});

test("31. the page: a demonstration run says so above everything else", () => {
  const html = page();
  assert.match(html, /<p id="demonstration">This is a demonstration run\. One failure and one skip were arranged on purpose\.<\/p>/);
  assert.ok(html.indexOf('id="demonstration"') < html.indexOf('id="top-line"'));
  assert.doesNotMatch(renderReport({ sorted: sortTests(listed, recorded), selection: onlyFast, facts: { ...facts, demonstration: null }, evidence }), /id="demonstration"/);
});

test("32. the page: colour codes a terminal would use are taken out of a failure's message", () => {
  const coloured = recorded.map((one) => (one.id === "T2" ? { ...one, error: "\u001b[31mexpected\u001b[39m 2" } : one));
  const html = renderReport({ sorted: sortTests(listed, coloured), selection: onlyFast, facts, evidence });
  assert.match(html, /<pre class="error">expected 2<\/pre>/);
});

test("33. the page: every section states its own count, an empty one included", () => {
  const html = renderReport({ sorted: sortTests(listed, listed.map((one) => ({ id: one.id, status: "passed" as const, durationMs: 1 }))), selection: everything, facts, evidence: {} });
  assert.match(section(html, "not-run"), /No test was left out\./);
  assert.match(section(html, "skipped"), /No test was skipped\./);
  assert.match(html, /<section id="passed" data-count="5">/);
});

test("34. the page: a long random id in a failure's message is shortened, and the page says that it was", () => {
  // BY HAND: "Grace tagging-c2271dd9-9dcd-42e5-bbfe-1b98a4da042a" becomes "Grace tagging-c2271dd9…".
  const withId = recorded.map((one) => (one.id === "T2" ? { ...one, error: 'row of "Grace tagging-c2271dd9-9dcd-42e5-bbfe-1b98a4da042a" and data-customer-id="DB00068A-1111-2222-3333-444455556666"' } : one));
  const html = renderReport({ sorted: sortTests(listed, withId), selection: onlyFast, facts, evidence });
  assert.ok(html.includes("Grace tagging-c2271dd9…&quot; and data-customer-id=&quot;DB00068A…&quot;"));
  assert.doesNotMatch(html, /9dcd-42e5|1111-2222/);
  assert.match(section(html, "about"), /<dd id="shortened">2 long random ids in failure messages are shortened to their first eight characters/);
  assert.match(section(page(), "about"), /<dd id="shortened">None: no failure message held a long random id\.<\/dd>/);
});

test("35. the page: the long log of what Playwright tried is folded away under the failure, and nothing is deleted", () => {
  // BY HAND: what comes before "Call log:" stays in view. What comes after is inside a part the reader opens.
  const long = recorded.map((one) => (one.id === "T2" ? { ...one, error: "- premium\n+ plus\n\nCall log:\n  - waiting for the row\n  - 14 × locator resolved" } : one));
  const failed = section(renderReport({ sorted: sortTests(listed, long), selection: onlyFast, facts, evidence }), "failed");
  assert.match(failed, /<pre class="error">- premium\n\+ plus<\/pre>/);
  assert.match(failed, /<details><summary>What Playwright tried<\/summary><pre class="log">  - waiting for the row\n  - 14 × locator resolved<\/pre><\/details>/);
  assert.doesNotMatch(section(page(), "failed"), /<details>/);
});

test("36. the page: when ids are shortened and a picture is embedded, it says the picture is not altered", () => {
  const withId = recorded.map((one) => (one.id === "T2" ? { ...one, error: "Grace tagging-c2271dd9-9dcd-42e5-bbfe-1b98a4da042a" } : one));
  const sentence = /The embedded picture is not altered, and any id it shows is shown in full\./;
  assert.match(section(renderReport({ sorted: sortTests(listed, withId), selection: onlyFast, facts, evidence }), "about"), sentence);
  assert.doesNotMatch(section(renderReport({ sorted: sortTests(listed, withId), selection: onlyFast, facts, evidence: {} }), "about"), sentence);
  assert.doesNotMatch(section(page(), "about"), sentence);
});

test("37. a selected test with no result is not blamed on the selection", () => {
  // BY HAND: T1 is tagged @fast and the selection is "only @fast", so the selection chose it. With no result for
  // it, the selection is not the reason. T4 and T5 are tagged @slow, and for them it is.
  const stopped = sortTests(listed, recorded.filter((one) => one.id !== "T1"));
  assert.equal(
    topLine(stopped, onlyFast),
    '1 of 5 tests ran: 0 passed, 1 failed. 1 was skipped on purpose. 2 were not run, because the selection was "only @fast". 1 was not run, and the selection does not explain it.',
  );
  const notRun = section(renderReport({ sorted: stopped, selection: onlyFast, facts, evidence }), "not-run");
  assert.match(notRun, /data-id="T1"[^]*?<p class="reason">Not run, and the selection &quot;only @fast&quot; does not explain it: the selection chose this test and the run has no result for it\.<\/p>/);
  assert.match(notRun, /data-id="T4"[^]*?<p class="reason">Left out by the selection &quot;only @fast&quot;\.<\/p>/);
});

test("38. which tests a selection leaves out: only, except, and both", () => {
  assert.equal(leftOutBy(["@fast"], onlyFast), false);
  assert.equal(leftOutBy(["@slow"], onlyFast), true);
  assert.equal(leftOutBy(["@slow"], { grep: null, grepInvert: "@slow" }), true);
  assert.equal(leftOutBy(["@fast", "@write"], { grep: "@fast", grepInvert: "@write" }), true);
  assert.equal(leftOutBy(["@fast"], { grep: "@fast", grepInvert: "@write" }), false);
  assert.equal(leftOutBy(["@fast-ish"], onlyFast), true);
  assert.equal(leftOutBy(["@slow"], everything), false);
});

test("39. the line does not say all passed when a test the selection chose has no result", () => {
  const three = listed.slice(0, 3);
  const line = topLine(sortTests(three, [{ id: "T1", status: "passed", durationMs: 1 }]), onlyFast);
  assert.equal(line, "1 of 3 tests ran: 1 passed, 0 failed. 2 were not run, and the selection does not explain it.");
  // Left out by the selection is another matter: nothing went wrong, and "all passed" is true of what was chosen.
  const chosen = topLine(sortTests(listed, [{ id: "T1", status: "passed", durationMs: 1 }, { id: "T2", status: "passed", durationMs: 1 }, { id: "T3", status: "passed", durationMs: 1 }]), onlyFast);
  assert.equal(chosen, '3 of 5 tests ran, all passed. 2 were not run, because the selection was "only @fast".');
});

test("40. which tests are arranged: each note belongs to the test it is written inside", () => {
  // BY HAND: the tests start at lines 1 to 5. A note on line 2 is inside T2. A note on line 9 is inside T5, the last.
  assert.deepEqual(arrangedIds(listed, [2, 9]), ["T2", "T5"]);
  assert.deepEqual(arrangedIds(listed, []), []);
  assert.deepEqual(arrangedIds(listed, [2, 2]), ["T2"]);
});

test("41. the page: an arranged test carries its own mark, and no other test does", () => {
  const marked = listed.map((one) => (one.id === "T2" ? { ...one, arranged: true } : one));
  const html = renderReport({ sorted: sortTests(marked, recorded), selection: onlyFast, facts, evidence });
  assert.match(html, /data-id="T2"[^]*?<p class="arranged">Arranged on purpose\.<\/p>/);
  assert.equal(html.split('<p class="arranged">').length - 1, 1);
});

test("42. the note above the page does not vouch for any failure: it says a test without the mark is real", () => {
  assert.equal(demonstrationNote(0), null);
  assert.equal(demonstrationNote(2), 'This is a demonstration run. 2 tests are changed on purpose for this sample, and each is marked "Arranged on purpose" below. A failure or skip without that mark is real.');
  assert.equal(demonstrationNote(1), 'This is a demonstration run. 1 test is changed on purpose for this sample, and it is marked "Arranged on purpose" below. A failure or skip without that mark is real.');
});

test("43. when the run itself reported an error, the line does not say all passed, and says so", () => {
  const allPassed = sortTests(listed.slice(0, 3), [1, 2, 3].map((n) => ({ id: `T${n}`, status: "passed" as const, durationMs: 1 })));
  assert.equal(topLine(allPassed, everything), "3 of 3 tests ran, all passed. None was skipped or left out.");
  assert.equal(topLine(allPassed, everything, 1), "3 of 3 tests ran: 3 passed, 0 failed. None was skipped or left out. The run itself reported 1 error, so these results may be incomplete.");
});

test("44. the page: errors of the run itself are shown above the top line, in Playwright's words", () => {
  const html = renderReport({ sorted: sortTests(listed, recorded), selection: onlyFast, facts: { ...facts, runErrors: ["Error: the server did not start"] }, evidence });
  assert.match(html, /<div id="run-errors"><p>The run itself reported 1 error, apart from any test that failed\. The results below may be incomplete\.<\/p><pre class="run-error">Error: the server did not start<\/pre><\/div>/);
  assert.ok(html.indexOf('id="run-errors"') < html.indexOf('id="top-line"'));
  assert.match(html, /<p id="top-line">[^<]*The run itself reported 1 error, so these results may be incomplete\.<\/p>/);
  assert.doesNotMatch(page(), /id="run-errors"/);
});

test("45. the page: when failed tests were tried again, it says each test's last result is the one shown", () => {
  const html = renderReport({ sorted: sortTests(listed, recorded), selection: onlyFast, facts: { ...facts, retries: 2 }, evidence });
  assert.match(section(html, "about"), /<dd id="retries">2: a test that failed was tried again, up to 2 times, and this page shows each test's last result\. A test shown as passed may have failed first\.<\/dd>/);
});

test("46. the page: only uncommitted files where the tests and the application are get named, and the rest are counted", () => {
  const some = renderReport({ sorted: sortTests(listed, recorded), selection: onlyFast, facts: { ...facts, commit: { short: "abc1234", uncommitted: ["participant/tests/playwright/made-up.spec.ts"], others: 4 } }, evidence });
  assert.match(section(some, "about"), /<dd id="commit">abc1234\. 5 files were new or changed and not committed, the tests among them\. Named here: the 1 under participant\/tests\/, where the tests and the application are\.<ul><li>participant\/tests\/playwright\/made-up\.spec\.ts<\/li><\/ul><\/dd>/);
  const none = renderReport({ sorted: sortTests(listed, recorded), selection: onlyFast, facts: { ...facts, commit: { short: "abc1234", uncommitted: [], others: 3 } }, evidence });
  assert.match(section(none, "about"), /<dd id="commit">abc1234\. 3 files were new or changed and not committed\. None is under participant\/tests\/, where the tests and the application are, so none is named here\.<\/dd>/);
});
