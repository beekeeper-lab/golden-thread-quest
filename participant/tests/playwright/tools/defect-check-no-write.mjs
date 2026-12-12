/*
 * Checks that the preview command does not write: that it and the two files it imports import exactly the things
 * listed here, and hold no call known to write, rename, copy or delete a file, run a program, or use the network.
 *
 *   node --test tools/defect-check-no-write.mjs
 *
 * It reads the three files' text, comments and all. WHAT IT CANNOT DO: prove that code cannot write. It looks for
 * known forms. It was tightened after a reviewer got past an earlier version four ways (an import in single quotes
 * under another name; a built-in module fetched by name at run time; code hidden between comment marks held in text;
 * a network module named without its "node:" prefix), and each of those is planted below. Someone determined could
 * find a fifth. The three files are short, and reading them is the real assurance.
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const CALLS = "writeFile\\w*|appendFile\\w*|rename\\w*|copyFile\\w*|rm\\w*|unlink\\w*|mkdir\\w*|createWriteStream|open\\w*|truncate\\w*|spawn\\w*|exec\\w*|fetch|eval|Function";
// A call by one of those names; any way of reaching a module or a hidden function by a worked-out name; a computed call.
const FORBIDDEN = new RegExp(`\\b(${CALLS})\\s*\\(|getBuiltinModule|process\\s*\\.\\s*binding|\\bglobalThis\\b|\\bReflect\\b|\\brequire\\b|\\bimport\\s*\\(|\\bimport\\s*\\*|\\]\\s*\\(|child_process|worker_threads`);
const read = (name) => readFileSync(new URL(name, import.meta.url), "utf8");
// Matching text against a pattern is written ".exec(": that is not running a program, so that one form is set aside.
const matching = (text) => text.replace(/\/[a-z]*\.exec\(/g, "/.match(");
/** Every import in a text, as "names from module", whatever quotes it uses. */
const importsOf = (text) => [...text.matchAll(/^\s*import\s+([^;]*?)\s+from\s+["'`]([^"'`]+)["'`]|^\s*import\s+["'`]([^"'`]+)["'`]/gm)].map((found) => (found[3] ? `(nothing) from ${found[3]}` : `${found[1].replace(/\s+/g, " ")} from ${found[2]}`));
const forbiddenIn = (text) => FORBIDDEN.exec(matching(text))?.[0] ?? null;

const ALLOWED = {
  "./defect-preview.mjs": ['{ fingerprint, option, readDraft, readTracker, stop, TRACKER_NAME } from ./defect-paths.mjs', '{ preview } from ./defect-workflow.mjs'],
  "./defect-paths.mjs": ['{ createHash } from node:crypto', '{ existsSync, readFileSync } from node:fs', '{ basename, dirname, resolve } from node:path', '{ fileURLToPath } from node:url'],
  "./defect-workflow.mjs": ['{ createHash } from node:crypto'],
};

for (const [name, allowed] of Object.entries(ALLOWED)) {
  test(`${name} imports exactly what is listed for it, and nothing else`, () => {
    const text = read(name);
    assert.deepEqual(importsOf(text), allowed);
    assert.equal((text.match(/\bimport\b/g) ?? []).filter(Boolean).length >= allowed.length, true);
    assert.equal(text.split("\n").filter((line) => /^\s*import\b/.test(line)).length, allowed.length, "no import line that the list above does not account for");
  });
  test(`${name} holds no call known to write, run a program or use the network`, () => {
    assert.equal(forbiddenIn(read(name)), null);
  });
}

test("the check notices each planted write, including the four ways a reviewer got past an earlier version", () => {
  const sound = read("./defect-workflow.mjs");
  assert.equal(forbiddenIn(sound), null);
  for (const [name, planted] of [
    ["a plain write", 'writeFileSync(file, text);'],
    ["a module brought in whole, in single quotes, and used under another name", "import * as f from 'node:fs'; const save = f.writeFileSync;"],
    ["a built-in module fetched by name at run time", "process.getBuiltinModule('fs')['write' + 'FileSync'](file, text);"],
    ["a computed call", "tools['wr' + 'ite'](file, text);"],
    ["a module loaded at run time", 'const fs = await import("node:fs");'],
    ["a program run", 'spawnSync("some-program");'],
    ["a network request", 'await fetch("http://example.test/");'],
  ]) {
    assert.notEqual(forbiddenIn(`${sound}\n${planted}\n`), null, `not noticed: ${name}`);
  }
  // Code hidden between comment marks that are held in text: the files are read whole, so it is seen.
  assert.notEqual(forbiddenIn(`${sound}\nconst a = '/*'; writeFileSync(file, text); const b = '*/';\n`), null);
  // An import the list does not allow, however it is quoted.
  assert.deepEqual(importsOf("import { writeFileSync } from 'node:fs';"), ["{ writeFileSync } from node:fs"]);
  assert.deepEqual(importsOf('import * as web from "http";'), ["* as web from http"]);
  assert.deepEqual(importsOf("import 'node:fs';"), ["(nothing) from node:fs"]);
  // And it raises no alarm on a report's state, or on matching text against a pattern.
  assert.equal(forbiddenIn('const report = { state: "open" }; const found = /a/.exec(line);'), null);
});
