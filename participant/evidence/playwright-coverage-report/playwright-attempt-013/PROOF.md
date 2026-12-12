# Proof: a coverage report by requirement

Quest: playwright-coverage-report. Attempt 001.

The work was done in `attempt-001`. The app's own folder for this attempt is `playwright-attempt-013`, and
holds a copy of the same `PROOF.md`, `README.md` and `logs`. "This folder" means either.

## 1. What this is

The quest asks for a report that says, for each requirement, whether the tests cover it: covered,
partial, uncovered, or checked by a person. It is coverage of requirements, not of lines of code or pages.

The application is a small made-up customer directory that runs on this computer only. All of its
customers and rules are invented. It has ten requirements, DIR-01 to DIR-09 and DIR-11, and twelve
Playwright tests, DIR-T01 to DIR-T12, which were written for earlier quests and were not changed here.

### The five pieces of evidence

| What | Where |
|---|---|
| The script | `participant/tests/playwright/tools/coverage.ts` |
| The data it reads | `participant/context/playwright/coverage-data.md` |
| The report it makes | `participant/context/playwright/coverage-report.md` |
| The run record | `logs/coverage-run.txt`, in this folder |
| This file | `PROOF.md`, in this folder |

Also in this folder: `logs/independent-read.txt`, an account of an independent read of the work and what
was done about it, and `logs/secret-scan.txt`. `README.md` says how to run everything again.

### Words used here

- **By hand** means worked out without the tool, by reading, before the tool was run.
- **A fingerprint** is the first 16 characters of a file's sha256. If one character of the file changes,
  the fingerprint changes. It is how the record shows which version of a file it is talking about.
- **A part** is one promise a requirement makes in its own words. DIR-05 says removing a customer removes
  that customer "and no other": two promises, so two parts, DIR-05.a and DIR-05.b.
- **A sample** is a test that tries a promise on one case of several, and so does not prove it.
- **The assistant** is the AI assistant that worked with the participant. "I" in this file is the
  participant.

### The result in one table

| Class | How many | Which |
|---|---|---|
| covered | 2 | DIR-03, DIR-07 |
| partial | 6 | DIR-01, DIR-02, DIR-04, DIR-05, DIR-06, DIR-08 |
| manual | 1 | DIR-11 |
| uncovered | 1 | DIR-09 |

There is no single coverage number in the report, on purpose. Part 9 says why.

## 2. Approach

**Requirements, not lines.** The report has one row for each requirement, and each row has exactly one
class. It does not count lines of code, pages or tests.

**Split each requirement into parts.** A requirement often makes more than one promise. Each promise is a
part, written in the requirement's own words. A test is listed against the parts it checks, read line by
line. The splits and the listings are people's judgement, and are written down in section 2 of the data
file.

**Join by code, never by words.** A test names its requirement by code inside its own file. The results
carry that code. The script refuses a test listed against any other requirement, and refuses a test that
ran and is listed nowhere under the requirement it names.

**Results only from a real run.** A script runs the twelve tests with Playwright and writes pass or fail
into the data file. Nobody types a result. With the results it records the fingerprints of the test file
and the application, and the coverage script refuses to make a report if either file has changed since.

**How a class is decided.** A part counts when at least one test is listed against it and every test
listed against it passed. Then, in this order, the first line that fits:

| Rule | Class |
|---|---|
| Every part counts | covered |
| Some parts count and some do not | partial |
| No part counts, no listed test failed, and a person checked every part and it passed | manual |
| Anything else | uncovered |

A failed test, or one that was not run, stops its part counting. A person's check never lifts a
requirement to covered. A sample never makes a part count.

**If the script does not understand the data, it stops.** It says why and makes no report. It does not
guess and carry on.

**The same data gives the same report.** The report holds no date, no time and no percentage, and its
rows are in code order whatever order the data is in.

## 3. Choices

These are the choices I made. The assistant put each one to me with a small worked example, and I chose.

**Before anything was built**

1. **Report on the customer directory.** It already had written requirements and twelve tests from
   earlier quests. I chose to read and run those and not change them.
2. **Split each requirement into parts**, and tie each test to the parts it checks. Without parts there is
   no way to say which half of a requirement is untested.
3. **The order of the classes: covered, partial, manual, uncovered.** The first that fits wins. A check
   done by a person never lifts a requirement to covered.
4. **Results only from a real run**, copied in by a script and never typed. No times or dates in them.
5. **Add one requirement that only a person can check**, DIR-11, about using the page with the keyboard
   alone. I did that check myself, in a browser, and the record of it is MAN-01 in the data file.
6. **Make a broken copy of the application**, with two faults planted, and keep its results apart from
   the real ones. That is how a failing test is shown not to be reported as covered.

**While it was being built**

7. **A part counts only if every test listed against it passed.** One failed test, or one not run, and it
   does not count. And a failed test with a passed manual check is uncovered, not manual.
8. **A part is a promise the sentence makes in its own words.** Something a test could have tried, but
   the sentence does not mention, goes in a note and not in the class.

**After an independent read of the work**

9. **Close the gap that let a failing test be hidden**, and make the script stop on data it does not
   understand.
10. **DIR-01.a: stop counting it.** The requirement says "each" customer and the test looks at one.
11. **Add a way to say a test only samples a promise.** A sample never makes a part count.
12. **DIR-02: change it from covered to partial.** Both of its tests choose the plus plan, one of two.
13. **Write the rule down** for when a test is a sample and when a limit is only a note. Under that rule I
    kept DIR-06.a as a note. It could be argued the other way, and that would make DIR-06 uncovered.

**Not attempted.** The quest's two stretch goals, weighting by risk and five runs, were not attempted.

## 4. How I decided a requirement was partial, and one I refused to call covered

### Partial: DIR-01

The requirement, in its own words:

> The page and the data interface list every customer that exists, each with its name and its plan

I split it into the four promises it makes, and asked of each one whether a test proves it.

| Part | The promise | What the tests do | Counts? |
|---|---|---|---|
| DIR-01.a | The page shows each customer with its name and its plan | DIR-T01 looks at one customer of four | no |
| DIR-01.b | The page leaves no customer out | DIR-T01 looks at one customer of four | no |
| DIR-01.c | The data interface gives each customer a name and a plan | DIR-T02 and DIR-T11 check every customer | yes |
| DIR-01.d | The data interface leaves no customer out | DIR-T11 checks there are at least four, not which | no |

One part counts and three do not. Some but not all: that is partial.

Three tests name DIR-01, and all three passed. Matching tests to the requirement by name would have
called it covered. Splitting it showed that the words "every" and "each" are tested for one customer on
the page. The report says which parts are not proved, for example:

> DIR-01.b (The page leaves no customer out) is tried on a sample by DIR-T01, which passed.

### Refused: DIR-02

The requirement:

> A customer added with a name and a plan is stored with exactly that name and that plan

Two tests name it, DIR-T04 and DIR-T06. Both passed. At first I agreed it was covered, with a note that
only the plus plan was tried.

An independent reader pointed out that both tests choose plus. There are two plans. An application that
stored every new customer as plus, whatever was chosen, would pass both tests. So "exactly that plan" has
been tried for one plan of two, and I had refused to count the same kind of thing for DIR-01.

I changed it. The plan part now lists both tests as samples, and DIR-02 is partial. The report says:

> DIR-02.b (It is stored with exactly that plan) is tried on a sample by DIR-T04, which passed, and by
> DIR-T06, which passed. That does not prove it.

The summary went from three covered to two. It is a less flattering report and a truer one.

### What I would not do

I would not call a requirement covered because a test with the right name passed. Covered here means
every promise in the sentence has a test that proves it, and every one of those tests passed in a real run.

## 5. The seven criteria

Each quoted line is copied word for word from the file named. `logs/coverage-run.txt` is called "the run
record" and `participant/context/playwright/coverage-report.md` "the report".

**1. Each requirement has exactly one coverage class.** Claimed.
From the run record:

> Criterion 1. Each of the 10 requirements has exactly one row and one class: yes

The script gives each requirement one row, and a row has one class. A requirement listed twice is refused.

**2. Covered means at least one passing test mapped by identifier to the requirement.** Claimed.
From the run record:

> Criterion 2. Each covered requirement has at least one test, each passed, each naming that requirement in its own file: yes

The script goes further than "at least one": every part must have a test, and every listed test must
have passed. A test put against a requirement it does not name is refused. From the run record:

> Test DIR-T08 is listed against DIR-04.b, but its own file names DIR-05 as its requirement, not DIR-04.

**3. A partial class states which part is not tested.** Claimed.
From the report, in the row for DIR-06:

> DIR-06.b (It changes nothing) has no automated test.

All six partial rows name their parts in this way. Part 4 above shows DIR-01 and DIR-02.

**4. An uncovered requirement is listed, not omitted.** Claimed.
From the report, in the row for DIR-09:

> DIR-09.a (The data interface gives the number of customers on each plan) has no automated test.

And if it is taken out of the data, the script refuses to make a report. From the run record:

> Requirement DIR-09 is in the requirements file and is left out of the data.

This holds for the nine requirements of the requirements file. DIR-11 was added for this quest and is in
the data file only, so nothing would notice if it were taken out.

**5. A manual class links to the record of the manual check.** Claimed.
From the run record, under DIR-11:

> manual record: [MAN-01](coverage-data.md#man-01)

The script refuses a manual record with no heading of its own, or with nothing written under it. The link
works where headings are turned into links the way GitHub does it. It was not tried anywhere else.

**6. A requirement whose covering test fails is not reported as covered.** Claimed.
The twelve tests were run against a copy of the application with two faults planted. Two tests failed, as
worked out by hand beforehand. From the run record:

> Criterion 6. None of them is reported as covered: yes

DIR-03 was covered and became partial. Its reason, from the run record:

> DIR-03.b (The same name in other capitals is refused) DIR-T12 failed.

A failing test also cannot be hidden by taking it out of the data. From the run record:

> Test DIR-T12 ran and names DIR-03, but it is not listed against any part of DIR-03.

That last protection was missing at first. Part 8 says how it was found.

**7. The report is identical across two runs on the same data.** Claimed.
From the run record:

> Identical, character for character: yes

Both runs gave the fingerprint `9f3c4861c424ce75`, and so did the report saved to disk. This is two runs
on one computer, one after the other. The quest's stretch goal of five runs was not attempted.

## 6. How it was checked

**By hand first.** For each requirement the class was worked out by reading, and agreed, before the tool
was run. The run record puts the two side by side and marks each row "AS AGREED BY HAND" or "NOT AS
AGREED BY HAND". All twenty rows, ten on the working application and ten on the broken copy, are as agreed.
One by-hand answer was changed later, for DIR-02. Part 8 says why.

**Checks of the logic, written before the logic.** `tools/coverage-logic-check.ts` holds 42 small checks
on made-up cases. Each was written before the script could pass it. 40 of the 42 were seen to fail first.
The other two passed from the start, as they should: one says sound data raises no problem, and one says
a passing sample never lifts a class. All 42 pass now.

**A real run.** I ran the twelve tests with Playwright on my own computer. The assistant cannot start an
application where it works, so it never ran them. All twelve passed against the working application, and
the run left the application with the four customers it starts with.

**A broken copy.** `demo-app/directory-server.broken.mjs` is the application with two planted faults: a
name already in use is accepted in other capitals, and "Upgrade" does nothing. By hand, DIR-T12 and
DIR-T07 would fail and the other ten pass. That is what happened. DIR-03 went from covered to partial and
DIR-04 from partial to uncovered. Its results were kept in a temporary file and never written to the data.

**Data that must be refused.** Nine kinds of bad data were given to the script: a hidden failing test, a
test against the wrong requirement, a result typed as "probably", a requirement left out, results of a
test file that has since changed, a table with no line of dashes, a table broken by a blank line, a
mistyped test code, and a manual record naming a part that does not exist. Each was refused, with no
report made, and with a message saying why.

**An independent read.** One AI reader, given the files and none of our views, was asked to find faults.
It reported 34 findings. The assistant checked each against the files before anything was changed.
`logs/independent-read.txt` says what was done about them and what was left.

**What was left alone.** The run record checks that it did not change the data file. The old test file,
the old application and the old requirements file were read and run, and not changed.

## 7. What could not be done, and limits

**The splits and listings are judgement.** Which promises a requirement makes, and whether a test really
checks one, were decided by people reading. The script cannot check that. One call could have gone the
other way: DIR-06.a was kept as counted with a note. Treated as a sample, DIR-06 would be uncovered.

**Covered is covered by these tests, not proved correct.** DIR-03 and DIR-07 are covered. That means every
promise in them has a passing test. It does not mean the application has no fault there.

**One manual check, done once.** MAN-01 was one person, one browser, one customer and one try, with no
screen reader. It does not say which version of the application was checked.

**DIR-09 "not built" is from reading.** The data file notes that the feature does not seem to be built.
That comes from reading the application, not from a run.

**One application, twelve tests, one computer.** Nothing here was tried on a larger set of requirements.

**The report was made twice, not five times.** And both times on the same computer, one after the other.

**Nobody independent has read the work as it is now.** The independent reader saw the files before the
fixes. The changes since are checked by the 42 checks and by the real run, not by a second reader.

**One guard has never been seen to work.** The results script refuses to record anything if Playwright
reports an error outside any one test. That rests on the assistant's memory of how Playwright reports
such errors. It did not trip on the real runs. It has not been tried on a real error of that kind.

### Not checkable from these files

- That the by-hand answers were agreed before the tool was run. The run record shows only that the
  results match the answers held in its script.
- That the manual check MAN-01 was done as written.
- That nobody typed a row between the two marker lines of the data file. A typed row looks the same as one
  a run wrote. The fingerprints tie the results to the files, not to who wrote the rows.
- That the tests were listed against parts by reading them line by line.
- That the application answering the tests was the one the script started. It is inferred from the line
  the application prints on starting.

## 8. Sensitive values, and mistakes made and corrected

### Sensitive values

The application has no login. There is no password, key, token or session cookie anywhere in it, in the
tests, or in the evidence. Every customer is invented. The application ran on this computer only, at a
local address.

The run record shows the folder of this repository as `[repo]`. The script that writes it refuses to
write a record that holds a home-folder path, this computer's user name, or a date or time.
`logs/secret-scan.txt` holds the result of the repository's own secret scan over the evidence files.

### Mistakes made and corrected

1. **The first rule for a part was too loose.** The assistant first said a part counts "if it has a
   passing test". A part with one passing and one failing test would then have counted, against
   criterion 6. It was tightened, before the logic was written, to "every test listed against it passed".

2. **A failing test could be hidden.** The script looked only at tests listed against a part. A failed
   test taken out of the parts table was never looked at again, and its requirement came out covered. The
   assistant built it that way and did not see it. An independent reader did. The assistant then tried
   it, saw DIR-03 reported as covered with DIR-T12 failed, and closed the gap with a check written first.

3. **"Each" was written as "a".** DIR-01 says "each with its name and its plan". Part a was written as
   "a customer" and counted, on a test that looks at one customer of four. The assistant proposed that
   split and I agreed it. The independent reader caught it. The part now says "each" and does not count.

4. **DIR-02 was first called covered.** Both of its tests choose the plus plan. The assistant proposed
   covered with a note and I agreed it. After the independent read I changed it to partial. The by-hand
   answer in the run record's script was changed to match, and a comment beside it says so. It was a
   judgement that changed. No tool had disagreed with the answer.

5. **The script read its data too forgivingly.** A table missing its line of dashes lost a row unseen, and
   a mistyped test code became a test "not run". Neither raised a class, but neither was reported. The
   script now stops on anything it does not understand.

6. **The report said "has no automated test" where a test did try one case.** That was not true of four
   parts. The Samples column was added so the report can say what is so.

7. **A check claimed more than it checked.** Check 15 said it checked every class's count and looked only
   for one word. It checks the counts now. And the run record said it held no time or date, and that a
   temporary folder had been removed, without checking either. Both are checked now.

8. **A hole in the assistant's own new design.** When samples were added, a part could have had its own
   tests pass and a sample fail, and still count. The assistant saw this while writing the checks and
   made a failed sample stop its part counting. It was never in a saved report.

9. **A trial run looked stuck.** The first trial run printed nothing until the end. Progress lines were
   added. They go to the screen only and never into the record.

10. **Small things the assistant told me that were not quite so.** That the results section would have
    "two plain lines": it has three. That a mistyped code would be caught by the rule about a code's
    shape: it was caught by the rule about zeros. A draft of part 6 said every check was seen to fail
    first: 40 of 42 were. And that two important requirements were not fully tested: it is four of the
    five marked "must".

## 9. Reflection

*What would you tell a stakeholder who asks for a single coverage number?*

I would tell them the number matters less than what it leaves out. I would not give just the number,
because the number hides what isn't tested, the risk of releasing at this point.

This report could honestly be given as 20%, 80% or 90%, depending on what is counted:

| What is counted | How many of ten | As a number |
|---|---|---|
| Only fully covered | 2 | 20% |
| Covered or partial | 8 | 80% |
| Covered, partial or checked by a person | 9 | 90% |

None of the three says that four of the five "must" requirements, DIR-01, DIR-02, DIR-04 and DIR-05,
are only partly tested. That is what I would tell them first.
