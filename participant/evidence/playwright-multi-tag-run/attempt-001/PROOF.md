# Proof: Run Single and Combined Tag Selections

## 1. What was asked, and what was built

The quest asks for tests to be selected by one tag and by combinations of tags, and for proof that each
selection runs exactly the tests it should.

The tests are the ten tagged tests from an earlier quest, used as they are. They run against a made-up
customer directory on my own computer. No real system, login or shared environment is involved.

What was built is a small tool. It reads a table of selections written by a person, lists what each
selection would pick without running anything, compares that with the table, and runs only when the two
agree. A selection that picks no test ends with an error.

The four required pieces:

| Piece | Where |
|---|---|
| The table of selections | `participant/context/playwright/selections.md` |
| The listing, nothing run | `logs/list-run.txt` |
| The run | `logs/execution-run.txt` |
| This write-up | `PROOF.md` |

Also here: `README.md`, which says how to repeat it, and `logs/secret-scan.txt`.

The tool is `participant/tests/playwright/tools/tag-selection.ts`. Its logic and the 20 checks of that
logic are beside it, in `tag-selection-logic.ts` and `tag-selection-logic-check.ts`.

Two terms used below. "By hand" means worked out by a person reading the tests and their tags, without
the tool. "I" means the participant. Work done by the AI assistant is described as the assistant's.

The app's numbered attempt folder holds a copy of this folder, `attempt-001`.

## 2. How a selection is verified before it runs

Every selection goes through the same four steps, in the same order.

1. **Expect.** The table says which tests the selection should pick. A person writes that first.
2. **List.** Playwright lists every test with its tags. Nothing runs. The tool works out which tests the
   selection picks, from the tags alone.
3. **Compare.** If the tests picked are not exactly the tests expected, the tool stops and names each
   test that is extra or missing.
4. **Run.** Only then, and only those tests, each named to Playwright by its file and line. Afterwards
   the tests that ran are compared with the tests that were listed.

A selection is also stopped at step 3 if it names a tag that does not exist, if it picks no test, or if
it is marked safe for a shared environment and picks a test tagged `@write`.

**Why tags only, and never a test's name.** Playwright's own filter reads a test's name and its tags as
one piece of text. The quest's scenario is a filter that matched on a word in a name. It happens with
these ten tests. From `logs/list-run.txt`:

> `--grep read  lists 4 test(s): 1, 2, 3, 5`

Test 5 is tagged `@write`. It is picked because its name contains "already", which contains "read". The
tool's selection `all: @read` picks tests 1, 2 and 3 and no test tagged `@write`.

**Why a selection that picks nothing must fail.** A step that ran no tests has no failures, and can look
like a pass. Asked what such a step should do, I said: "fail loudly and tell me nothing ran". The tool
ends with an error, and the message says "Nothing was run."

## 3. The eight selections and what happened

From `logs/execution-run.txt`. The test numbers are those of the table in `selections.md`.

| Id | Kind | Selection | Expected | Listed | Ran | Passed |
|---|---|---|---|---|---|---|
| A | single tag | `all: @slow` | 10 | 10 | 1 | 1 |
| B | single tag | `all: @layer-api` | 2, 4, 5, 9 | 2, 4, 5, 9 | 4 | 4 |
| C | intersection | `all: @fast @read` | 1, 2, 3 | 1, 2, 3 | 3 | 3 |
| D | union | `any: @feature-list @feature-upgrade` | 1, 2, 7 | 1, 2, 7 | 3 | 3 |
| E | exclusion | `none: @slow` | 1 to 9 | 1 to 9 | 9 | 9 |
| F | mixed | `any: @feature-list @feature-remove; none: @layer-api` | 1, 8 | 1, 8 | 2 | 2 |
| G | matches nothing | `all: @slow @read` | none | none | not run | error |
| H | matches nothing | `all: @fats` | none | not worked out | not run | error |

For each of A to F the record says the tests that ran are exactly the tests that were listed.

G uses two real tags that no test has together. H uses a mistyped tag. Asked for on its own, each ends
with the code 1, which a pipeline step treats as an error.

All ten tests ran in at least one selection. No test failed.

## 4. The seven criteria, by number

Each quoted line is copied from the file named.

**1. A single-tag selection runs only the tests with that tag.** Row B, `all: @layer-api`. The four tests
tagged `@layer-api` ran and the other six did not. `logs/execution-run.txt`:

> `Summary: 4 ran of 10. 4 passed, 0 did not. The other 6 were not run.`

**2. An intersection runs only tests having every named tag.** Row C, `all: @fast @read`. The three lines
named are tests 1, 2 and 3, the only tests with both tags. `logs/execution-run.txt`:

> `4. RAN, named to Playwright as: tagged.spec.ts:66 tagged.spec.ts:77 tagged.spec.ts:90`

**3. A union runs tests having any of the named tags.** Row D, `any: @feature-list @feature-upgrade`.
Tests 1 and 2 have the first tag and test 7 has the second. `logs/execution-run.txt`:

> `4. RAN, named to Playwright as: tagged.spec.ts:66 tagged.spec.ts:77 tagged.spec.ts:154`

**4. An exclusion removes tests having the excluded tag.** Row E, `none: @slow`. The one test not run is
test 10, the only test tagged `@slow`. `logs/execution-run.txt`:

> `Summary: 9 ran of 10. 9 passed, 0 did not. The other 1 was not run.`

**5. The list of selected tests is checked before execution.** The listing is a separate command that
cannot run a test. The run command lists and compares again before it runs. `logs/list-run.txt`:

> `Made by participant/tests/playwright/tools/tag-selection.ts list. It runs no test and opens no port.`

**6. The listed set matches the expected set in the table.** `logs/list-run.txt`, last line:

> `RESULT: every selection lists what the table expects, and every wrong selection tried was stopped.`

**7. A selection matching no test is reported, not treated as a pass.** Rows G and H.
`logs/execution-run.txt`:

> `3. COMPARED: Error: this selection picks 0 of 10 tests. Nothing was run.`

> `A code other than 0 is an error: a pipeline step stops there. It is not a pass.`

## 5. Who did what

**Mine.**

- Matching on tags only. The assistant recommended it because a name can hold a word by accident. My own
  reason was different: "sometimes the names of tests change".
- The by-hand answer for row F. Before the tool existed I worked out that listing or removing, through
  the page only, picks tests 1 and 8. The tool later listed the same two.
- Accepting the cost of the table. It has to be updated whenever a test is added, or the tool refuses to
  run. Asked whether that was worth it, I said: "yes, i'd pay that price".
- What an empty selection should do: "fail loudly and tell me nothing ran".
- Running the tests. I ran the tool on my own computer, once as a trial that saved nothing and once for
  the record.

**Recommended by the assistant, and agreed by me.**

- Using the ten tagged tests as they are.
- Writing a selection as three lists (all, any, none) instead of a formula.
- Refusing a mistyped tag, as well as failing a selection that picks nothing.
- The four steps: expect, list, compare, run.
- The eight rows of the table, and the column marking a row safe for a shared environment.

**The assistant's.**

- The tool, its logic and the 20 checks of that logic, written checks first.
- The table file, and the by-hand expected tests of every row except F.
- The listing record, which the assistant made itself because listing runs no test.
- This write-up, drafted part by part and approved by me before each part was saved.

## 6. Limits, sensitive values, and mistakes

**What this does not show.**

- There is no shared environment here. Every run was against a made-up directory on my own computer.
  Marking a row "safe for a shared environment" does not change where tests run. It only makes the tool
  refuse the row if a test in it is tagged `@write`. That refusal was tried in memory, not against a real
  shared system.
- Everything rests on the tags being right. A test that writes but is tagged `@read` would pass every
  guard here. The tags were checked in an earlier quest, not in this one.
- The table tells tests apart by name. If a test is renamed, the tool refuses to run until the table is
  updated. That is the cost I accepted in part 5.
- Eleven wrong selections were tried and all were stopped. The assistant chose the eleven, so this
  shows those eleven are caught, not that every wrong selection would be.
- Passing tests show the selection ran the right tests. They do not show the application has no faults.

**Not checkable from these files.** That the by-hand answers were worked out before the tool was run,
and that I ran the commands myself. Both are stated here and cannot be proved by a file.

**Sensitive values.** None are used. The directory needs no login. `logs/secret-scan.txt` records a scan
of every file here and of the tool's files.

**Mistakes made and corrected.**

- The compare step missed a case. Found by the assistant after the first run: a second test with the
  same name as an expected one was accepted, so two tests would have run where one was expected. A check
  was written and seen to fail, the tool was fixed to refuse tests that share a name, and I ran the
  tests again. The records here are from after the fix. The ten tests have ten different names, so the
  first run was not affected.
- A wording slip in the run record, "The other 1 were not run", was corrected to "was" before the saved
  run.

## 7. Reflection

*What happens in your pipeline if a selection quietly matches zero tests?*

In the past, the pipeline would fail fast if it didn't match any tests. That is what I want from one:
fail loudly and tell me nothing ran.
