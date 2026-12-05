# Review of pull request #8 against the acceptance criteria of issue #6, repository `[owner]/gtq-sandbox`

Written by `participant/skills/github-pr-acceptance-review/review.py report` from a local records file and a findings file. Do not edit it: run it again.

**This is advice for a human reviewer. It is not a review on GitHub and it gives no verdict.** Nothing here was posted, commented, labelled or changed, and GitHub was not contacted to write this. No line of the pull request was run: the changed lines were read as text.

- The local copy was taken at `2026-12-02T20:50:58Z`. The pull request was closed, merged, at commit `fc75e58ca6a535659640ba8563c1f5085254840a`.
- Its title or text contains "#6": yes. That is the number being written there, not proof that the pull request is for the issue.
- Review events on it when it was copied: 0, of which approving: 0, asking for changes: 0. These count every review ever left, also one that a later review by the same person replaced, one that was dismissed, and one of an earlier commit. **An approval is not evidence that a criterion is met.** It is a person's decision, and this report is not one.
- Criteria: 1, from whole lines of the issue's text that the findings file names. The issue has no heading "Acceptance criteria". **That choice of lines is the reviewer's.** The issue's text has no other line with words.
- Findings file: `findings-sandbox.json`, sha256 `87375f1032188210`. Reviewer: the AI assistant, at the participant's direction. **The findings are a reviewer's judgement.** This program checked that every criterion has one, and that every line cited is a line this pull request changes. It cannot check that a cited line does what the criterion asks.
- **THE FINDINGS DO NOT SAY WHICH COMMIT AND WHICH TEXT OF THE ISSUE THEY WERE WRITTEN AGAINST** (`head`, `issue_text`). If either changed since the reviewer read them, this report cannot know.
- **The status is worked out by a rule, and the rule works on what the reviewer cites and says.** The first that applies: *cannot tell*, the reviewer says the change cannot settle it; *not addressed*, no changed line of code is cited; *partly*, a changed line is cited and no test line that checks something is, or the reviewer names something left out; *addressed*, a changed line and a checking test line are both cited and nothing is named as left out. **"Addressed" means that, and no more.** It does not mean the code is right or that a test passes.
- Only a test that this pull request changes can be cited: the copy holds changed lines only. A criterion covered by a test that was there already reads as *partly* here.
- **No words of the issue or of the code are written here**, only file names and line numbers.

## Summary

**1 addressed**, **0 partly**, **0 not addressed**, **0 cannot tell**.

| # | Where in issue #6 | Status | Changed lines cited | Tests cited |
|---|---|---|---|---|
| 1 | line 1 | **addressed** | `total.py` lines 1-2 | `test_total.py` lines 6-7 |

Every criterion has a changed line and a checking test line cited for it. That is what the findings say, and is not proof. Whether to accept the pull request is a person's decision, and it is not made here.

## Criterion 1: addressed

- From: issue #6, line 1 of its text.
- Status: **addressed**, because a changed line and a test line that checks something are both cited, and nothing is given as missing.
- Changed lines cited: `total.py` lines 1-2.
- Tests cited: `test_total.py` lines 6-7.
- The reviewer's reason: total takes a discount as a percent and takes that share off the amount, and the test checks that 200 with 10 percent gives 180, which is the figure the issue gives.

## Changes that no criterion cites

Lines the pull request adds or takes out that no finding cites. The change may do more than the issue asked, or these may be the plain parts around what was cited. A reviewer looks.

- `.github/workflows/tests.yml` (added): adds lines 1-13. Cited by a finding: 0 of the 13 lines it adds.
- `evidence/issue-6-test-output.txt` (added): adds lines 1-9. Cited by a finding: 0 of the 9 lines it adds.
- `test_total.py` (added, a test file): adds lines 1-5, 8-14. Cited by a finding: 2 of the 14 lines it adds.

## What this report cannot tell

- Whether a cited line does what the criterion asks. A reviewer said so, and the program checked only that the line is part of the change, is not blank, and is not a comment alone.
- Whether the reviewer was misled. The change and the issue are other people's text. A reviewer who believed a comment in the code would cite as told, and this report would carry it.
- Whether a cited test checks the right thing. It holds a word such as assert. What it asserts was not judged.
- Whether the tests pass. Nothing was run. A test cited here is a test that was written, not a test that was seen to pass.
- Anything about a test that was already there and that this pull request does not change.
- What a criterion means where the issue's words leave room. The criteria are the issue's lines, as written.
- Anything that changed on GitHub after the copy was taken: a new commit, a new review.
