# Where to start in the execution report

The report is one file: `report/index.html`. It has two kinds of reader, and each should start in a different
place.

## If you decide whether to release (product owner, stakeholder)

**Start with the top line, in the large box.** Read all of it, not just the first number.

Why: it is written to answer one thing, in the participant's words: "which tests ran, and which didn't, and
why". It always begins with how many of how many ran. If any test was left out or skipped, the same line says
so and gives the reason.

**Then read "Not run".** It names each test that was left out, with its tags. Look at the risk tag. A test
tagged `@risk-high` that was not run is an area nobody checked.

**Then "Skipped".** A skipped test did not run either. Its reason is beside it.

What the report does not tell you: whether the tests that passed are good tests. A pass means the test found
nothing wrong. It does not mean nothing is wrong.

## If you fix what failed (developer)

**Start with "Jump to the failures", just under the top line.**

Why: in the participant's words, a developer first wants "which test failed and what it expected vs what it
got". Each failure shows that first, in Playwright's own words.

**Then, under the same failure:**

- the picture of the page at the moment it failed;
- "What Playwright tried", Playwright's own summary of what it tried, folded away until you open it;
- the name and fingerprint of the trace. The trace is on the computer that ran the tests, not in this file. A
  fingerprint is the first 16 characters of the file's sha256, so the file can be matched to this report.

**Then "About this run"**, for the commit, the uncommitted files, the browser and the tag selection, before
trying to reproduce it.

## For both

A banner at the very top says when a run was arranged for demonstration. The sample handed in with this quest
is one: its failure and its skip were made on purpose.

Each arranged test is marked "Arranged on purpose". A failure without that mark is real.
