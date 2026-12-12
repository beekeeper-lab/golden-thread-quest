# PROOF: Produce a Useful Execution Report

## 1. What this is

This is my evidence for the quest "Produce a Useful Execution Report".

A report of a test run can be all green and still mislead, because green describes only the tests that ran.
The quest asks for a report that also says what was never run, and why.

**The application tested.** A made-up customer directory that runs only on my own computer. No real system,
login or customer is involved.

**The tests.** Ten tests carrying tags, from an earlier quest, used through a copy. In the copy one test is
made to fail and one is skipped, on purpose, so the sample report has something in each of its four groups.

**Where things are.**

| What | Where |
|---|---|
| The report, one file | `report/index.html` |
| The settings that make it | `participant/tests/playwright/report.config.ts` |
| The check's output | `logs/report-check.txt` |
| The check's script | `participant/tests/playwright/tools/html-report-check.ts` |
| The note for the two readers | `participant/context/playwright/report-readers.md` |

The app's numbered folder for this attempt is a copy of `attempt-001`.

**Words used.**

- **Passed, failed:** the test ran, and did or did not find what it expected.
- **Skipped:** the test was in the run and was told to step aside.
- **Not run:** the test exists and was never in the run, because the tag selection left it out.
- **Ran:** passed plus failed. A skipped test did not run.
- **Tag selection:** the rule that picks tests by tag, such as "only `@fast`".
- **Top line:** the one sentence at the head of the report.
- **Fingerprint:** the first 16 characters of a file's sha256, used to show a file has not changed.
- **By hand:** worked out without the tool, before the tool was run.
- **The assistant:** the AI assistant I worked with. "I" always means me, the participant.

## 2. Who did what

**What came from me.**

- **The top line.** Asked what the head of a report should say when nothing failed and one test was never
  run, I said: "it should say which tests ran, and which didn't, and why". The report's first sentence is
  built to do those three things.
- **Where a developer starts.** Asked what a developer wants to see first, I said: "which test failed and what
  it expected vs what it got". Each failure on the page leads with that.
- **A by-hand answer.** For a made-up case of five tests I worked out that two ran and two were not run. The
  tool was held to that.
- **The runs.** I ran the builder on my computer five times: once as a trial that wrote nothing, and four
  times that wrote the report. The assistant cannot run tests from where it works.
- **Choices** where the assistant gave me options: to shorten long random ids and keep the check strict; to
  fold the long log away; to have the page say its picture is unaltered; to drop "all passed" when a chosen
  test has no result; and the banner's new wording.

**What came from the assistant.**

- The design: which tests to use, how to find the tests that were not run, the arranged failure and skip, what
  to state about the environment, and the order of the page. It proposed each, with its reason, and I agreed.
- All of the code and its checks.
- The wording of the reader note, built on my two answers above.

**What I did not do.** I did not read the code. I looked at the finished report and found it clear.

## 3. What was done, in order

1. **The design, one decision at a time.** Which tests, how to find a test that was not run, what to arrange,
   what the top line says, what evidence a failure carries, what to state about the run, and the order of the
   page.
2. **The logic, checks first.** Each check was written and seen to fail before the code that satisfies it. The
   made-up case was worked out by hand first.
3. **A copy of the tests,** `reported.spec.ts`, with one test made to fail and one skipped. The approved
   original was not touched.
4. **The settings,** `report.config.ts`, which take the tag selection and write it into the run's record.
5. **The builder.** It lists every test with no selection, runs with the selection, and treats a listed test
   with no result as not run.
6. **The first real report,** from a run on my computer with "only `@fast`".
7. **The check, and what it found.** It flagged a long random id in the failure message as shaped like a key.
   The report was changed to shorten such ids, and to say so. The check was left as strict as it was.
8. **An independent read.** A second AI reader, given a copy and the run's own records, was asked to find
   faults. It found the report faithful to the records. It also beat the check with 41 of its 52 spoiled pages.
9. **The check rebuilt.** It now reads every fact back off the page, makes the page again from them, and
   requires the two to match. Of the same 52 spoiled pages, 3 now get through. Part 6 says which, and why.
10. **The report corrected** where the reader showed it said more than was true: the banner, the commit line,
    and the reason given for a test with no result.
11. **The final report and the check's record,** from a last run.

## 4. The seven criteria

Quoted lines are from `logs/report-check.txt` unless another file is named.

**1. The report counts passed, failed, skipped and not-run tests separately.**

> ok       1: the four counts are stated separately, match what is listed, and add up to the tests Playwright lists

The four counts are 7, 1, 1 and 1, of 10 tests.

**2. Each failure links to its evidence.**

> links to: #evidence-reported-spec-ts-167

The link leads to a place inside the same file. It holds a picture of the page when the test failed, and the
name, size and fingerprint of the trace. The trace is not handed in.

**3. The report shows which tag selection was used.**

> tag selection used: only @fast

The check does not take the page's word for it. It asks Playwright which tests that selection leaves out, and
requires the page's not-run tests to be the same ones.

**4. The report states the environment and the commit under test.**

> commit the work sat on: 56fc87b. 14 files were new or changed and not committed, the tests among them

The page says "the commit the work sat on", not "the commit under test", because the tests were not yet
committed. The page also states the operating system, Node, Playwright, the browser, the address and the start
time.

**5. A skipped or excluded test is listed, not hidden.**

> Left out by the selection "only @fast".

Part 5 covers this in full. "Not hidden" is checked literally: the page must match what the report's template
writes, character for character, so nothing on it can be hidden by a style.

**6. The report contains no credential or personal data.**

> ok       6: the text holds no computer name, login name, home folder, branch name, email address or credential shape, in any mix of capitals

The repository's own secret scan of every file handed in is in `logs/secret-scan.txt`. The check cannot see
into the embedded picture. The assistant looked at it: it shows the made-up directory and nothing else.

**7. The reader note says where each reader should start.**

From `participant/context/playwright/report-readers.md`:

> **Start with the top line, in the large box.** Read all of it, not just the first number.

> **Start with "Jump to the failures", just under the top line.**

## 5. What the report says about an excluded test, and why

**What it says.** In the sample run the selection was "only `@fast`". One of the ten tests is tagged `@slow`,
so it was left out. It is a high-risk test: "sixty customers added one after another through the form are all
listed".

The report does four things with it.

- **It counts it,** under "Not run", in a count of its own. It is not folded into "skipped".
- **It lists it by name,** with all five of its tags, so a reader can see it is tagged `@risk-high`.
- **It gives the reason beside it.** From `logs/report-check.txt`:

  > Left out by the selection "only @fast".

- **It says so in the top line,** which is the one sentence everyone reads. From the same file:

  > 8 of 10 tests ran: 7 passed, 1 failed. 1 was skipped on purpose. 1 was not run, because the selection was "only @fast".

The section "Not run" comes above "Passed" on the page. What is missing is put before what is fine.

**Why.** In my words:

> so the product owner or release manager or whoever is responsible for signing off can see the full picture of what was tested and what was not, and why

A report made from the run alone cannot do this. The run was told "only `@fast`", so it never heard of the
slow test. The usual report would show nine tests and no sign that a tenth exists.

**How it knows.** The builder asks Playwright twice: once to list every test with no selection, and once to
run with the selection. A test in the list with no result in the run is not run. The check then works this
out again on its own, from Playwright, and compares it with the page.

**If no selection explains it.** When a test is missing and no tag selection accounts for it, the report says
"no tag selection explains it". It does not make up a reason. The same holds when a selection is in force and
chose the test: the report says the selection does not explain it.

## 6. Limits, and mistakes made and corrected

**What the check cannot do**

- **Look at the page in a browser.** It reads the page's code and holds it to the template.
- **Say the facts on the page are true.** Of the reader's 52 spoiled pages, 3 still pass: the failure's message
  changed to another believable one; "with nothing uncommitted" in place of the real count; and the versions
  and start time changed. Each swaps one believable fact for another. Only the run's records could tell, and
  they are not handed in. `logs/reader-spoiled-pages.txt` lists all 52.
- **See into the embedded picture.**
- **Think of every way to spoil a page.** It catches the ways someone thought of.

**What the report does not do**

- **It is a demonstration.** Its failure and its skip are arranged. Nothing here shows a real fault in the
  application.
- **It names a commit the tests are not in.** The tests were not committed when they ran. The page says so.
- **It reads one browser.** If the settings ran several, only the first would be read.
- **A test marked "expected to fail"** would be shown as plainly failed.
- **A failure gives the test's first line,** not the exact line that failed.
- **Every trace is named `trace.zip`.** Its fingerprint identifies it; its name does not.
- **The page does not give the command to rerun.**
- **The stretch goal** of comparing this run with the previous one was not done.

**Not checkable from these files**

- That the run happened as the page says. I ran it; the run's records stay on my computer.
- That the second reader was independent. It was another AI, started by the assistant, with no part in the
  work.
- My own words quoted in parts 2, 5 and 7. They were said in conversation.

**Sensitive values**

None is in these files. The application and its customers are made up. The page leaves out the computer's
name, the login name, home folders and the branch name. Uncommitted files are named only where the tests are;
the rest are counted.

**Mistakes made and corrected.** All were the assistant's.

1. **The check's first run said Playwright listed 0 tests.** It wrote its scratch list where it could not
   write, and read a missing file as an empty list. The scratch folder was moved.
2. **The check flagged a made-up customer's random id as a possible key.** The report was changed, not the
   check.
3. **The shortening left out the picture.** The page said ids were shortened; the screenshot showed them in
   full. The page now says so.
4. **The check could be beaten.** An independent reader got 41 of 52 spoiled pages past it, among them one
   showing "all passed" with the truth hidden. The check was rebuilt.
5. **"21 of 21 spoiled copies caught" sounded stronger than it was.** The assistant had chosen all 21.
6. **The report gave a false reason.** A test the selection chose, with no result, was said to be left out by
   the selection. Fixed.
7. **Two of the logic's checks held that same mistake,** and so had been confirming it. Corrected, with a note
   in each.
8. **The banner vouched for a failure it could not know about.** Reworded; each arranged test now carries its
   own mark.
9. **A comment in the tests copy claimed a check that did not exist.** The check was written.
10. **A new check was too loose when first written,** matching a word in the page's styling. Tightened.
11. **The assistant miscounted my runs of the builder** in a draft of part 2, and corrected it before it was
    written.

## 7. Reflection

*What could a reader wrongly conclude from your report?*

That seven passes mean the application works. In my words:

> tests like these are basically change detection. if something hasn't been fully explored in terms of testing, no amount of automation can ensure no bugs

This report is careful about one kind of gap: a test that exists and was not run. It lists that test and says
why. It can say nothing about the other kind: something nobody explored, so no test was ever written for it.
Ten of ten passing would look complete on this page, and would only mean that the ten things someone thought
to check have not changed.

I would go further than that. Also in my words:

> even tons of exploration can't ensure no bugs, but i maintain that most changes should have human verification and oversight

So the wrong conclusion is not only "seven passes mean it works". It is that a report, however honest, can
take the place of a person looking. This one is written for the person who signs off. It is what they look
at, not a reason for them not to look.
