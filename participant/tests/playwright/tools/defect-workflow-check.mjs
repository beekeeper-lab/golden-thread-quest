/*
 * Checks of the defect workflow in tools/defect-workflow.mjs, on tiny made-up cases whose answers were agreed by hand.
 *
 *   node --test tools/defect-workflow-check.mjs          (from participant/tests/playwright)
 *
 * It starts no application and touches no file: every tracker here is text held in memory. The test names, reports
 * and facts are invented for the cases.
 *
 * Text that is shaped like an e-mail address, a password or a home folder is put together from pieces below, so that
 * this file itself holds none and no scanner trips on it.
 */

import assert from "node:assert/strict";
import { test } from "node:test";

import { approve, factsOf, keyOf, parseTracker, preview, scan, search } from "./defect-workflow.mjs";

// ---------------------------------------------------------------- small builders

const FACTS = { test: "thing A shows its total", expected: "Total: 3", actual: "Total: 2" };
const OTHER = { test: "thing B shows its total", expected: "Total: 9", actual: "Total: 0" };

const draft = (facts = FACTS, title = "Thing A is added up wrongly", more = "Steps: open thing A and read the total.") => `# Defect draft: ${title}

## 1. Facts for the tracker

\`\`\`yaml
${Object.entries(facts).map(([name, value]) => `${name}: "${value}"`).join("\n")}
\`\`\`

## 2. Summary

${more}
`;

const report = (id, facts, title, state = "open") => ({ id, state, key: keyOf(facts), facts, title, body: `# ${title}\n` });
const tracker = (...reports) => `${JSON.stringify({ format: "gtq-simulated-tracker/1", note: "Made up.", reports }, null, 2)}\n`;
const unrelated = () => report("DEF-0001", { test: "sign-in button lines up", expected: "aligned", actual: "4 px low" }, "Button out of line");
const idsIn = (text) => parseTracker(text).reports.map((one) => one.id);

// ---------------------------------------------------------------- the key: is this the same defect?

test("01 the same three facts give the same key, however the rest of the draft is worded", () => {
  const one = keyOf(factsOf(draft(FACTS, "Thing A is added up wrongly", "Some words.")));
  const two = keyOf(factsOf(draft(FACTS, "Totals are off somewhere", "Quite different words, and more of them.")));
  assert.equal(one, two);
  assert.match(one, /^[0-9a-f]{16}$/);
});

test("02 change any one of the three facts and the key changes", () => {
  const base = keyOf(FACTS);
  assert.notEqual(keyOf({ ...FACTS, test: "thing B shows its total" }), base);
  assert.notEqual(keyOf({ ...FACTS, expected: "Total: 4" }), base);
  assert.notEqual(keyOf({ ...FACTS, actual: "Total: 1" }), base);
});

test("03 a space at the end of a fact does not change the key", () => {
  assert.equal(keyOf({ ...FACTS, actual: "Total: 2  " }), keyOf(FACTS));
});

test("04 a draft missing one of the three facts is refused", () => {
  const { actual: _left, ...two } = FACTS;
  assert.throws(() => factsOf(draft(two)), /actual/);
  assert.throws(() => factsOf("# A draft with no facts at all\n"), /facts/i);
});

// ---------------------------------------------------------------- the search

test("05 among unrelated reports, one of them worded much like ours, it finds none", () => {
  const alike = report("DEF-0002", OTHER, "Thing A is added up wrongly");
  assert.deepEqual(search(parseTracker(tracker(unrelated(), alike)), keyOf(FACTS)), []);
});

test("06 it finds an open report with the same facts, though it is worded quite differently", () => {
  const same = report("DEF-0002", FACTS, "Sums look off on the A screen (seen by someone else)");
  assert.deepEqual(search(parseTracker(tracker(unrelated(), same)), keyOf(FACTS)).map((one) => one.id), ["DEF-0002"]);
});

test("07 a closed report with the same facts is pointed to and flagged, and nothing is offered to write", () => {
  const closed = report("DEF-0002", FACTS, "Thing A total", "closed");
  const shown = preview(draft(), tracker(unrelated(), closed));
  assert.equal(shown.outcome, "existing");
  assert.equal(shown.code, null);
  assert.match(shown.text, /DEF-0002/);
  assert.match(shown.text, /closed/);
  assert.match(shown.text, /come back/);
});

test("08 two reports in the tracker with the same facts: both are named and nothing is written", () => {
  const text = tracker(report("DEF-0001", FACTS, "First"), report("DEF-0002", FACTS, "Second"));
  const shown = preview(draft(), text);
  assert.equal(shown.outcome, "existing");
  assert.match(shown.text, /DEF-0001/);
  assert.match(shown.text, /DEF-0002/);
  assert.equal(shown.code, null);
});

// ---------------------------------------------------------------- the preview

test("09 a preview gives back six named things and no tracker text among them", () => {
  const shown = preview(draft(), tracker(unrelated()));
  assert.equal(shown.outcome, "would-create");
  assert.deepEqual(Object.keys(shown).sort(), ["code", "existing", "key", "outcome", "report", "text"]);
  for (const value of Object.values(shown)) assert.equal(typeof value === "string" && value.includes("gtq-simulated-tracker"), false);
  assert.match(shown.text, /Nothing has been written/);
  assert.match(shown.text, /DEF-0002/, "it shows the number the new report would get");
});

test("10 change one character of what would be created and the code changes", () => {
  const before = preview(draft(FACTS, "Thing A is added up wrongly", "Saw 100."), tracker(unrelated()));
  const after = preview(draft(FACTS, "Thing A is added up wrongly", "Saw 10."), tracker(unrelated()));
  assert.match(before.code, /^[0-9a-f]{4}(-[0-9a-f]{4}){3}$/, "16 characters, in four groups of four");
  assert.notEqual(before.code, after.code);
});

test("11 when an existing report is found there is no code to approve", () => {
  const shown = preview(draft(), tracker(unrelated(), report("DEF-0002", FACTS, "Already here")));
  assert.equal(shown.outcome, "existing");
  assert.equal(shown.code, null);
});

// ---------------------------------------------------------------- the approval

test("12 the right code adds exactly one report, with the next number, and leaves the others as they were", () => {
  const before = tracker(unrelated());
  const { code } = preview(draft(), before);
  const done = approve(draft(), before, code);
  assert.equal(done.outcome, "written");
  assert.deepEqual(idsIn(done.trackerText), ["DEF-0001", "DEF-0002"]);
  const [kept, added] = parseTracker(done.trackerText).reports;
  assert.deepEqual(kept, unrelated());
  assert.equal(added.key, keyOf(FACTS));
  assert.equal(added.state, "open");
  assert.equal(added.body, draft());
  assert.deepEqual(added, preview(draft(), before).report, "what is written is the report the preview showed, whole");
  assert.equal(added.title, "Thing A is added up wrongly");
  assert.equal(done.trackerText, tracker(unrelated(), added), "and the file is in the one form the workflow writes");
});

test("13 a wrong code is refused and nothing is written", () => {
  const before = tracker(unrelated());
  const done = approve(draft(), before, "0000-0000-0000-0000");
  assert.equal(done.outcome, "refused");
  assert.equal(done.trackerText, before);
});

test("14 a code from before the draft was edited is refused", () => {
  const before = tracker(unrelated());
  const { code } = preview(draft(FACTS, "Thing A is added up wrongly", "Saw 100."), before);
  const done = approve(draft(FACTS, "Thing A is added up wrongly", "Saw 10."), before, code);
  assert.equal(done.outcome, "refused");
  assert.equal(done.trackerText, before);
  assert.match(done.text, /new preview/);
});

test("15 no code at all is refused", () => {
  const before = tracker(unrelated());
  for (const none of ["", undefined, null]) {
    const done = approve(draft(), before, none);
    assert.equal(done.outcome, "refused");
    assert.equal(done.trackerText, before);
  }
});

test("16 the same defect filed between the preview and the approval is not duplicated", () => {
  const { code } = preview(draft(), tracker(unrelated()));
  const since = tracker(unrelated(), report("DEF-0002", FACTS, "Someone else got there first"));
  const done = approve(draft(), since, code);
  assert.equal(done.outcome, "existing");
  assert.equal(done.trackerText, since);
  assert.match(done.text, /DEF-0002/);
});

test("17 approving the same thing twice writes once: the second time it points to the first", () => {
  const before = tracker(unrelated());
  const { code } = preview(draft(), before);
  const first = approve(draft(), before, code);
  const second = approve(draft(), first.trackerText, code);
  assert.equal(second.outcome, "existing");
  assert.equal(second.trackerText, first.trackerText);
  assert.deepEqual(idsIn(second.trackerText), ["DEF-0001", "DEF-0002"]);
});

test("18 anything else added to the tracker since the preview: refused, ask for a new preview", () => {
  const { code } = preview(draft(), tracker(unrelated()));
  const since = tracker(unrelated(), report("DEF-0002", OTHER, "Something unrelated, filed meanwhile"));
  const done = approve(draft(), since, code);
  assert.equal(done.outcome, "refused");
  assert.equal(done.trackerText, since);
  assert.match(done.text, /new preview/);
});

// ---------------------------------------------------------------- the scan of the draft

const AT = String.fromCharCode(64);
const address = `some.one${AT}example.test`;
const secretLine = `${"pass"}${"word"}: ${"Xy7".repeat(4)}`;
const homePath = `${"/"}${"Users"}/someone/notes.txt`;

test("19 a draft holding an e-mail address is refused, and the address is not repeated back", () => {
  const text = draft(FACTS, "Thing A", `Ask ${address} about it.`);
  assert.deepEqual(scan(text).map((one) => one.kind), ["e-mail address"]);
  const shown = preview(text, tracker(unrelated()));
  assert.equal(shown.outcome, "refused");
  assert.equal(shown.code, null);
  assert.equal(shown.text.includes(address), false);
});

test("20 a draft holding something shaped like a password, key or token is refused", () => {
  assert.equal(scan(draft(FACTS, "Thing A", `Sign in with ${secretLine}`)).length, 1);
  assert.equal(scan(draft(FACTS, "Thing A", `Send the header ${"Bear"}${"er"} ${"ab12".repeat(5)}`)).length, 1);
  assert.equal(preview(draft(FACTS, "Thing A", `Sign in with ${secretLine}`), tracker(unrelated())).outcome, "refused");
});

test("21 a draft holding a home-folder path is refused", () => {
  assert.deepEqual(scan(draft(FACTS, "Thing A", `See ${homePath}`)).map((one) => one.kind), ["home-folder path"]);
});

test("22 a clean draft passes, and a commit code or a local address is not mistaken for a secret", () => {
  const text = draft(FACTS, "Thing A", "Commit e150b4d92492db01557fd59d5f0f97d05a78fc14. Open http://127.0.0.1:4797/. Type any made-up password.");
  assert.deepEqual(scan(text), []);
  assert.equal(preview(text, tracker(unrelated())).outcome, "would-create");
});

// ---------------------------------------------------------------- the tracker file itself

test("23 a tracker that cannot be read properly is refused, never treated as empty", () => {
  assert.throws(() => parseTracker("this is not a tracker"), /tracker/i);
  assert.throws(() => parseTracker(JSON.stringify({ format: "something-else/9", reports: [] })), /tracker/i);
  assert.throws(() => parseTracker(tracker({ id: "DEF-0001" })), /DEF-0001/);
  assert.throws(() => parseTracker(tracker(unrelated(), unrelated())), /DEF-0001/);
});

// ================================================================ added after the independent read
// Each check below was added because a reviewer showed the logic could be broken, or was too forgiving, with every
// check above still passing. The file tools/defect-planted-faults.mjs breaks the logic on purpose to prove they bite.

const j = (...parts) => parts.join("");
const withLine = (line) => draft(FACTS, "Thing A", line);
const kinds = (text) => scan(text).map((one) => one.kind);
const KIND_OF_FIND = "something shaped like a password, key or token";
const HIDDEN = "a character that does not show";

// ---------------------------------------------------------------- the key forgives capitals and extra spaces only

test("24 capital letters and extra spaces inside a fact do not change the key", () => {
  const base = keyOf(FACTS);
  assert.equal(keyOf({ ...FACTS, test: "Thing A Shows Its TOTAL" }), base);
  assert.equal(keyOf({ ...FACTS, actual: "Total:   2" }), base);
  assert.equal(keyOf({ ...FACTS, actual: `Total:${String.fromCharCode(0xa0)}2` }), base, "a non-breaking space counts as a space");
  assert.equal(keyOf({ ...FACTS, test: "  thing A\tshows its total " }), base);
});

test("25 a full stop, a missing label or a different number does change the key", () => {
  const base = keyOf(FACTS);
  assert.notEqual(keyOf({ ...FACTS, actual: "Total: 2." }), base);
  assert.notEqual(keyOf({ ...FACTS, actual: "2" }), base);
  assert.notEqual(keyOf({ ...FACTS, actual: "Total: 20" }), base);
  assert.notEqual(keyOf({ ...FACTS, actual: "Total:2" }), base, "a space taken out altogether is a different text");
});

test("26 a draft whose facts differ only in capitals and spaces finds the existing report, and nothing is written", () => {
  const before = tracker(unrelated(), report("DEF-0002", FACTS, "Already here"));
  const loud = draft({ test: "Thing A shows its Total", expected: "Total:  3", actual: "total: 2" });
  const shown = preview(loud, before);
  assert.equal(shown.outcome, "existing");
  assert.deepEqual(shown.existing, ["DEF-0002"]);
  assert.equal(approve(loud, before, "0000-0000-0000-0000").trackerText, before);
});

test("27 the draft's facts: a name given twice, or a name that is not one of the three, is refused", () => {
  const block = (lines) => `# Defect draft: T\n\n\`\`\`yaml\n${lines.join("\n")}\n\`\`\`\n`;
  assert.throws(() => factsOf(block(['test: "a"', 'test: "b"', 'expected: "c"', 'actual: "d"'])), /twice/);
  assert.throws(() => factsOf(block(['test: "a"', 'expected: "c"', 'actual: "d"', 'severity: "high"'])), /severity/);
  assert.throws(() => factsOf(block(['test: "a"', 'expected: "c"', 'actual: "   "'])), /actual/);
});

// ---------------------------------------------------------------- the draft may hold only characters that show

const ESC = String.fromCharCode(27);
for (const [name, text] of [
  ["a terminal control sequence that erases a line", `Hidden words${ESC}[2K${ESC}[1A`],
  ["a carriage return", "Hidden words\rShown words"],
  ["a zero-width space", `Shown${String.fromCharCode(0x200b)}words`],
  ["a mark that reverses the direction of text", `Shown ${String.fromCharCode(0x202e)}sdrow`],
  ["a tab", "Shown\twords"],
  ["a non-breaking space", `Shown${String.fromCharCode(0xa0)}words`],
  ["a soft hyphen", `Shown${String.fromCharCode(0xad)}words`],
]) {
  test(`28 a draft holding ${name} is refused`, () => {
    assert.deepEqual(kinds(withLine(text)), [HIDDEN]);
    const shown = preview(withLine(text), tracker(unrelated()));
    assert.equal(shown.outcome, "refused");
    assert.equal(shown.code, null);
    assert.equal(shown.text.includes(ESC), false, "and the refusal does not repeat the character");
  });
}

test("29 a draft with spaces at the end of a line is refused", () => {
  assert.deepEqual(kinds(withLine("It happens every time.   ")), ["spaces at the end of a line"]);
  assert.equal(preview(withLine("It happens every time. "), tracker(unrelated())).outcome, "refused");
});

test("30 the preview shows every line of the draft exactly, and ordinary accents and symbols are allowed", () => {
  const text = withLine("Café: 20 °C — “fine”, 3 × 4 = 12 → ok. £5, €6.");
  assert.deepEqual(scan(text), []);
  const shown = preview(text, tracker(unrelated()));
  const body = shown.text.split("\n").filter((line) => line.startsWith("    |")).map((line) => line.slice(6));
  assert.deepEqual(body, text.replace(/\n$/, "").split("\n"));
});

test("31 a draft with no heading, or an empty one, is refused: no report without a title", () => {
  const headless = draft().replace(/^# .*\n/, "");
  assert.throws(() => preview(headless, tracker(unrelated())), /heading/);
  assert.throws(() => approve(headless, tracker(unrelated()), "0000-0000-0000-0000"), /heading/);
  assert.throws(() => preview(draft().replace(/^# .*\n/, "# Defect draft:\n"), tracker(unrelated())), /heading/);
});

// ---------------------------------------------------------------- the scan, shape by shape

const PW = j("pass", "word");
const VALUE = "Xy7".repeat(4);
for (const [name, line] of [
  ["a password after a colon", `${PW}: ${VALUE}`],
  ["a password in the quoted form of a settings file", `"${PW}": "${VALUE}"`],
  ["a password in a sentence", `The ${PW} is ${VALUE}`],
  ["a password in a table", `| ${PW} | ${VALUE} |`],
  ["a short name for a password", `${j("p", "wd")}=${VALUE}`],
  ["a client secret", `${j("client_", "secret")}=${VALUE}`],
  ["an access token", `${j("access_", "token")}: ${VALUE}`],
  ["a cloud secret key", `${j("aws_", "secret_", "access_key")} = ${VALUE}`],
  ["a session id", `${j("session", "id")}=${"ab12".repeat(4)}`],
  ["another session id", `${j("JSESSION", "ID")}=${"AB12".repeat(4)}`],
  ["the order desk's own cookie", `${j("demo_", "session")}: ${"ab12".repeat(8)}`],
  ["a cookie as a browser sends it", `${j("demo_", "session")}=${"ab12".repeat(8)}`],
  ["a bearer token", `Authorization: ${j("Bear", "er")} ${"ab12".repeat(5)}`],
  ["a token beginning sk-", j("sk", "-ant-api03-", "Ab1".repeat(8))],
  ["a token beginning sk-proj", j("sk", "-proj-", "Ab1".repeat(8))],
  ["a token beginning ghp_", j("gh", "p_", "Ab1".repeat(8))],
  ["a token beginning github_pat_", j("github", "_pat_", "Ab1".repeat(8))],
  ["a cloud key id", j("AK", "IA", "ABCD1234EFGH5678")],
  ["a chat token", j("xo", "xb-", "1234567890-abcdefghij")],
  ["a signed web token", j("ey", "JhbGciOiJIUzI1NiJ9", ".", "ey", "JzdWIiOiIxMjM0In0", ".", "c2lnbmF0dXJl")],
  ["the first line of a private key", j("-----BEGIN RSA ", "PRIVATE ", "KEY-----")],
  ["a web address carrying a password", j("http://admin:", VALUE, "@", "127.0.0.1:4797/")],
  ["an API key", `${j("api_", "key")}=${VALUE}`],
  ["an access key by that name alone", `${j("access_", "key")}=${VALUE}`],
  ["a cookie by that name", `${j("coo", "kie")}: ${VALUE}`],
  ["a credential by that name", `${j("creden", "tial")}=${VALUE}`],
  ["a passphrase", `${j("pass", "phrase")}: ${VALUE}`],
  ["a sign-in header of the basic kind", `${j("Authori", "zation")}: Basic ${"dXNl".repeat(3)}`],
]) {
  test(`32 the scan catches ${name}`, () => {
    assert.ok(kinds(withLine(line)).includes(KIND_OF_FIND), `not caught: ${name}`);
  });
}

test("33 the scan catches a password whose value is on the next line", () => {
  assert.ok(kinds(draft(FACTS, "Thing A", `${PW}:\n${VALUE}`)).includes(KIND_OF_FIND));
});

for (const [name, line] of [
  ["/Users", j("/", "Users", "/someone/notes.txt")],
  ["/users in small letters", j("/", "users", "/someone/notes.txt")],
  ["/home", j("/", "home", "/someone/notes.txt")],
  ["a Windows folder with backslashes", j("C:", "\\", "Users", "\\", "someone")],
  ["a Windows folder with forward slashes", j("C:", "/", "Users", "/", "someone")],
  ["the ~ shorthand", j("~", "/Desktop/notes.txt")],
  ["a computer's own temporary folder", j("/private", "/var/", "folders/ab/cd")],
]) {
  test(`34 the scan catches a home-folder path: ${name}`, () => {
    assert.deepEqual(kinds(withLine(`See ${line}`)), ["home-folder path"]);
  });
}

test("35 the scan catches an address with no dot after the @, a card number and a phone number", () => {
  assert.deepEqual(kinds(withLine(j("Ask clerk", String.fromCharCode(64), "orderdesk-laptop"))), ["e-mail address"]);
  assert.deepEqual(kinds(withLine("Card 4111 1111 1111 1111 was used.")), ["something shaped like a card or phone number"]);
  assert.deepEqual(kinds(withLine("Card 4111111111111111 was used.")), ["something shaped like a card or phone number"]);
  assert.deepEqual(kinds(withLine("Ring 020 7946 0958.")), ["something shaped like a card or phone number"]);
});

test("36 the scan looks at line 1, and at the last line", () => {
  const first = `${PW}: ${VALUE}\n${draft()}`;
  assert.deepEqual(scan(first).map((one) => one.line), [1]);
  const lines = draft().replace(/\n$/, "").split("\n").length;
  assert.deepEqual(scan(`${draft()}${PW}: ${VALUE}\n`).map((one) => one.line), [lines + 1]);
});

test("37 the scan raises no alarm on the things a defect report does hold", () => {
  for (const line of ["Commit e150b4d92492db01557fd59d5f0f97d05a78fc14, fingerprint 5131b1c4a7c99d0d.", "Open http://127.0.0.1:4797/ and type any made-up password. The demo accepts any.",
    "Packages: `@playwright/test` 1.63.0, chromium 153.0.8010.12, Node v22.23.5.", "Set `TRIAGE_PORT` and `TRIAGE_PRICING_PORT`. Ports 4797 and 4798.",
    "8 of widget = 100.00; 1 of toolkit = 20.00. It failed 10 of 10 times, and 3 of 10.", "The order desk has a made-up sign-in: any name and any password are accepted.",
    "| Test file's fingerprint | `5131b1c4a7c99d0d` |", "See `participant/tests/playwright/demo-app/triage-server.mjs`, lines 66 to 72."]) {
    assert.deepEqual(scan(withLine(line)), [], line);
  }
});

// ---------------------------------------------------------------- the code

test("38 a code that is right except for its last character is refused", () => {
  const before = tracker(unrelated());
  const { code } = preview(draft(), before);
  for (const at of [0, 5, 10, 18]) {
    const near = `${code.slice(0, at)}${code[at] === "0" ? "1" : "0"}${code.slice(at + 1)}`;
    const done = approve(draft(), before, near);
    assert.equal(done.outcome, "refused", `a code wrong only at place ${at + 1}`);
    assert.equal(done.trackerText, before);
  }
  assert.equal(approve(draft(), before, code.slice(0, 9)).outcome, "refused", "half of the right code");
});

test("39 the code depends on the whole tracker, not only on the next number", () => {
  const one = tracker(unrelated());
  const other = tracker({ ...unrelated(), title: "Button out of line, a little" });
  const a = preview(draft(), one);
  const b = preview(draft(), other);
  assert.equal(a.report.id, b.report.id);
  assert.notEqual(a.code, b.code);
  const done = approve(draft(), other, a.code);
  assert.equal(done.outcome, "refused");
  assert.equal(done.trackerText, other);
});

// ---------------------------------------------------------------- the tracker file

test("40 the next number follows the highest number, not the count", () => {
  const far = { ...unrelated(), id: "DEF-0007" };
  assert.equal(preview(draft(), tracker(unrelated(), far)).report.id, "DEF-0008");
});

test("41 a tracker that has reached DEF-9999 is refused, not given a number the tracker cannot hold", () => {
  const last = { ...unrelated(), id: "DEF-9999" };
  assert.throws(() => preview(draft(), tracker(last)), /DEF-9999/);
  assert.throws(() => approve(draft(), tracker(last), "0000-0000-0000-0000"), /DEF-9999/);
});

test("42 a report whose key does not belong to its facts, or whose state is not open or closed, is refused", () => {
  assert.throws(() => parseTracker(tracker({ ...unrelated(), key: keyOf(FACTS) })), /key/);
  assert.throws(() => parseTracker(tracker({ ...unrelated(), state: "pending" })), /DEF-0001/);
  assert.throws(() => parseTracker(tracker({ ...unrelated(), id: ["DEF-0001"] })), /number/);
  assert.throws(() => parseTracker(tracker({ ...unrelated(), title: "" })), /DEF-0001/);
});

test("43 a tracker file that is not exactly in the form the workflow writes is refused", () => {
  const good = tracker(unrelated(), report("DEF-0002", FACTS, "Already here"));
  parseTracker(good);
  const doubled = good.replace(/\}\n$/, ',\n  "reports": []\n}\n');
  assert.throws(() => parseTracker(doubled), /form/, "a second, empty list of reports must not hide the first");
  assert.throws(() => preview(draft(), doubled), /form/);
  assert.throws(() => approve(draft(), doubled, "0000-0000-0000-0000"), /form/);
  assert.throws(() => parseTracker(JSON.stringify(JSON.parse(good))), /form/, "the same contents on one line");
  assert.throws(() => parseTracker(good.replace('"note"', '"big": 12345678901234567890,\n  "note"')), /form/, "a number too big to keep exactly");
  assert.throws(() => parseTracker(good.replace('"state": "open",', '"state": "open",\n      "owner": "someone",')), /form|DEF-0001/, "a field the workflow does not write");
  assert.throws(() => parseTracker(`${good}\n`), /form/);
});

test("44 a tracker of another kind is refused, even when it is laid out exactly as the workflow writes", () => {
  const other = tracker(unrelated()).replace("gtq-simulated-tracker/1", "some-other-tracker/9");
  assert.throws(() => parseTracker(other), /kind/);
  assert.throws(() => preview(draft(), other), /kind/);
});
