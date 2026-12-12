# Second round: second scoring of the eighteen tests (scorer D)

**This header was added by the assistant. Everything below the line is the scorer's own file, unchanged.**
Its fingerprint when it came back, before it was opened or compared: `9cb2242d1bb8fa9d`.

**Why there is a second round.** In the first round, scorers A and B agreed on every test. The second round
is an experiment with one rule of the rubric changed, to see whether that rule was the cause. The rubric this
scorer was given is `value-rubric-experiment.md`. It differs from version 1 in rule 3 and in its heading lines.

**Who scored.** A fresh AI session, started for this and nothing else. It is not a person.

**How it was kept blind.**

- It was started at the same moment as scorer C, in a folder of its own. Scorer C's scoring did not exist yet.
- Its folder held five things: the rubric, the fact sheet, the two test files and one helper file. Every
  file had the same fingerprint as in scorer C's folder. It held none of the first round's scores.
- It was not told which rule had changed, and no other scoring was in its folder. It could tell that there was
  another scorer and that this was a second round: the rubric it was given says "as it was given to both
  scorers of the second round", and the fact sheet says "Both scorers were given this same sheet". An earlier
  form of this header said it was not told either thing. That was wrong.
- It was given the same instructions as every other scorer, word for word: `logs/scorer-instructions.txt`.
- It saw none of the conversation in which the rubric was written.

**What its folder gave away.** Found afterwards by an independent reading; no reason this scorer wrote shows
use of any of it.

- The test file `triage.spec.ts` says its tests fail under conditions a script arranges, and names a file
  that holds the causes. That file was not in the folder.
- The test file `inventoried.spec.ts` carries a risk tag on each test and says an earlier value score was
  worked out from it. Its notes on each test say what the test looks at.
- Some of the rubric's examples closely resemble a scored test. See the end of `value-rubric.md`.

**What this cannot show.** It was told to work only from its folder. Nothing locked it in.
All four scorers are sessions of the same AI model, so they are not as independent as four people.

---

# Scores

| Test | Criterion | Level | Reason |
|---|---|---|---|
| DIR-T01 | A | 3 | Guards DIR-01 (must, ceiling 4): if the page left out an existing customer the main task of seeing the list fails visibly, and nothing wrong is stored (lines 86-87). |
| DIR-T01 | B | 3 | Between 2 and 3: line 86 checks exactly one row for the customer and line 87 that the row contains "plus", which is the outcome itself but for one starting customer only and by contained text. |
| DIR-T01 | C | 3 | Repeats were not known; the assertions wait properly (lines 86-87) but the test leans on the starting customer "Asha Verma" being there with plan plus. |
| DIR-T01 | D | 4 | Between 3 and 4: the name states the one rule and both assertions (lines 86-87) are about that one row, failing with an expected count or expected text against the received one. |
| DIR-T01 | E | 3 | Time taken not known, so by the `@fast` tag and the steps: one page visit and two checks, finding the row by role and name (line 68). |
| DIR-T02 | A | 3 | Between 2 and 3: guards DIR-01 (must); a dropped field in the list data would stop the list being shown properly, though an added field (line 107) is nothing a person would meet. |
| DIR-T02 | B | 3 | Line 106 compares one starting customer's whole record exactly and line 107 every record's field names exactly, but nothing checks that the list is complete or the other values right. |
| DIR-T02 | C | 3 | Repeats were not known; line 106 leans on the starting customer "Bo Lindqvist" with id "seed-2" already being there. |
| DIR-T02 | D | 3 | It checks three things (status line 104, one record line 106, every record's fields line 107), each with expected against actual, and the loop's failure would not say which customer. |
| DIR-T02 | E | 4 | Time taken not known, so by the `@fast` tag and the steps: one request to the data interface at line 102, no browser. |
| DIR-T03 | A | 3 | Between 2 and 3: guards DIR-07 (should, ceiling 3); a lost label only makes adding harder, but a missing or disabled button (line 126) stops adding altogether and is seen at once. |
| DIR-T03 | B | 3 | Lines 124-126 check the thing the test is about exactly (name field editable, options exactly "basic" and "plus", button enabled) and nothing beyond it. |
| DIR-T03 | C | 3 | Repeats were not known, so no higher than 3; the code needs no data and uses waiting assertions throughout (lines 124-126). |
| DIR-T03 | D | 3 | Between 2 and 3: it checks three separate things, and only the options check at line 125 would show expected against actual, while lines 124 and 126 would say a field was not editable or a button not enabled. |
| DIR-T03 | E | 3 | Time taken not known, so by the `@fast` tag and the steps: one page visit and three checks, all found by label or role (lines 124-126). |
| DIR-T04 | A | 4 | Guards DIR-02 (must): a name or plan stored other than the one sent is wrong data kept that nobody would notice at the time (line 146). |
| DIR-T04 | B | 3 | Line 146 reads the stored record back and compares it exactly with what was sent (the fixture returns the sent values, lines 49-50), but checks nothing else is unchanged. |
| DIR-T04 | C | 3 | Repeats were not known, so no higher than 3; the code makes its own uniquely named customer and cleans it up (lines 42-62) and leans on nothing outside. |
| DIR-T04 | D | 4 | The name states the one rule and the single assertion at line 146 would fail showing the expected record against the stored one. |
| DIR-T04 | E | 4 | Time taken not known, so by the `@fast` tag and the steps: two requests to the data interface (lines 143 and 145), no browser. |
| DIR-T05 | A | 4 | Between 3 and 4: guards DIR-03 (must); a second customer stored under a name in use is wrong data kept, and the person adding it is told it worked so may not notice. |
| DIR-T05 | B | 4 | Between 3 and 4: line 167 checks the refusal exactly and line 169 that the only record under that name is still the first one with its id and plan unchanged, though no unrelated customer is looked at. |
| DIR-T05 | C | 3 | Repeats were not known, so no higher than 3; the code makes its own uniquely named customer and adopts a wrongly created one for clean-up (line 165). |
| DIR-T05 | D | 4 | Between 3 and 4: the name states one rule, and its two assertions (lines 167 and 169) are the two halves of that rule, each failing with expected against actual (409 against the status, one record against those found). |
| DIR-T05 | E | 4 | Time taken not known, so by the `@fast` tag and the steps: three requests to the data interface (lines 161, 163, 168), no browser. |
| DIR-T06 | A | 4 | Guards DIR-02 (must): the form sending a name or plan other than the one typed and chosen stores wrong data, which line 201 is there to catch. |
| DIR-T06 | B | 3 | Line 198 checks the row on the page and line 201 the stored record exactly, but nothing checks that no other customer was added or changed. |
| DIR-T06 | C | 3 | Repeats were not known, so no higher than 3; the code uses its own unique name (line 184) and waits for the status to name this customer before reading the id (line 193). |
| DIR-T06 | D | 3 | It checks several things (status text line 193, id line 195, row line 198, stored record line 201) under a name that says only "is listed". |
| DIR-T06 | E | 3 | Time taken not known, so by the `@fast` tag and the steps: a page visit, a form filled by its labels, one click and a few checks (lines 186-201). |
| DIR-T07 | A | 4 | Guards DIR-04 (must): an upgrade reaching the wrong customer or more than one stores a wrong plan that nobody asked for and may not be noticed. |
| DIR-T07 | B | 4 | Between 3 and 4: line 222 checks the upgraded customer and line 223 that a second customer is unchanged, which is what failed on the faulted copy, but both on the page only and by contained text. |
| DIR-T07 | C | 3 | Repeats were not known, so no higher than 3; the code makes both of its own customers (lines 216-217) and uses waiting assertions. |
| DIR-T07 | D | 4 | The name states the one rule, and lines 222-223 are its two halves, each failing with the expected plan text against the row's received text. |
| DIR-T07 | E | 3 | Time taken not known, so by the `@fast` tag and the steps: two set-up requests, a page visit, one click on a button found by role and name, two checks. |
| DIR-T08 | A | 4 | Guards DIR-05 (must): a removal taking the wrong customer or more than one loses data and the person may not notice the extra loss. |
| DIR-T08 | B | 4 | Between 3 and 4: line 244 checks the removed customer is gone and line 245 that a second customer is still there, but on the page only and not in what is stored. |
| DIR-T08 | C | 3 | Repeats were not known, so no higher than 3; the code makes both of its own customers (lines 238-239) and uses waiting assertions. |
| DIR-T08 | D | 4 | The name states the one rule, and lines 244-245 are its two halves, each failing with an expected row count against the received count. |
| DIR-T08 | E | 3 | Time taken not known, so by the `@fast` tag and the steps: two set-up requests, a page visit, one click on a button found by role and name, two checks. |
| DIR-T09 | A | 1 | Between 1 and 2: guards DIR-06 (should, ceiling 3); a person using the page can only remove a customer that is listed, so the answer to removing one that is not there (line 261) is not met in ordinary use. |
| DIR-T09 | B | 3 | Line 263 checks the answer's status is exactly 404, which is the outcome the test is about, and nothing else. |
| DIR-T09 | C | 3 | Repeats were not known, so no higher than 3; the code needs no data, sending a fresh random id at line 261. |
| DIR-T09 | D | 4 | The name states the one rule and the single assertion at line 263 would fail with 404 expected against the status received. |
| DIR-T09 | E | 4 | Time taken not known, so by the `@fast` tag and the steps: one request to the data interface, no browser. |
| DIR-T10 | A | 2 | Between 1 and 2: guards DIR-08 (could, ceiling 2); losing customers would be grave, but sixty added in a row through the form (line 282) is not ordinary use. |
| DIR-T10 | B | 3 | Line 296 checks every one of the sixty names is listed exactly once and line 290 that no id repeats, but only on the page, and it does not look at plans. |
| DIR-T10 | C | 3 | Repeats were not known, so no higher than 3; the code uses its own unique names and waits for the status to name each customer before going on (line 287). |
| DIR-T10 | D | 3 | The name is clear, but the loop checks several things (status line 287, id lines 289-290, rows line 296), each with expected against actual, so a reader must work out which. |
| DIR-T10 | E | 2 | Time taken not known, so by the `@slow` tag and the steps: sixty form submissions one at a time (lines 282-294). |
| DIR-T11 | A | 3 | Between 2 and 3: guards DIR-01 (must); a field dropped from the list data would stop the list being shown properly, though an added field is nothing a person would meet. |
| DIR-T11 | B | 3 | Between 2 and 3: line 316 checks every record's field names exactly, which is what the name says, but no value is checked and line 315 only asks for four or more records. |
| DIR-T11 | C | 3 | Repeats were not known; line 315 leans on at least four customers already being there. |
| DIR-T11 | D | 3 | Between 3 and 4: the name states the rule and line 316 would show expected against received field names, but not for which customer, and line 315 is a second check the name does not mention. |
| DIR-T11 | E | 4 | Time taken not known, so by the `@fast` tag and the steps: one request to the data interface at line 313, no browser. |
| DIR-T12 | A | 4 | Between 3 and 4: guards DIR-03 (must); a second customer stored under the same name in other capitals is wrong data kept, and the person adding it is told it worked. |
| DIR-T12 | B | 4 | Between 3 and 4: line 337 checks the refusal exactly and line 339 that the only record under that name in any capitals is still the first one unchanged, which is what failed on the faulted copy, though no unrelated customer is looked at. |
| DIR-T12 | C | 3 | Repeats were not known, so no higher than 3; the code makes its own uniquely named customer and adopts a wrongly created one for clean-up (line 335). |
| DIR-T12 | D | 4 | Between 3 and 4: the name states one rule, and its two assertions (lines 337 and 339) are the two halves of it, each failing with expected against actual. |
| DIR-T12 | E | 4 | Time taken not known, so by the `@fast` tag and the steps: three requests to the data interface (lines 331, 333, 338), no browser. |
| ORD-2001 | A | 4 | Between 3 and 4: no written requirement; a wrong order total shown as a plausible figure (received "Order total: 100.00") could be charged without anyone noticing. |
| ORD-2001 | B | 3 | Line 39 checks the total's whole text exactly and nothing else; the expected 120.00 agrees with the arithmetic in the comment at line 38, and what the order really holds was not in the folder. |
| ORD-2001 | C | 3 | Failed 10 of 10 and again on another day with the same values, and line 39 waits properly, but the test leans on order ord-2001 already being there. |
| ORD-2001 | D | 4 | Between 3 and 4: the fact sheet's message shows expected "Order total: 120.00" against received "Order total: 100.00" and the test checks only the total, though the name does not say what the total should be. |
| ORD-2001 | E | 3 | It has never run to the end, so by the steps in the code: sign in by labels, open the order by its link, one check (lines 36-39). |
| ORD-2002 | A | 4 | Between 3 and 4: no written requirement; a wrong order total shown as a plausible figure could be charged without anyone noticing. |
| ORD-2002 | B | 3 | Line 47 compares the total's whole text exactly with "Order total: 37.50", which agrees with the comment at line 45, and checks nothing else. |
| ORD-2002 | C | 1 | Between 1 and 3: it failed 10 of 10, which is steady, but line 46 reads the text once without waiting and received "Order total: loading…", so it checks before the page is ready. |
| ORD-2002 | D | 4 | Between 3 and 4: the message shows expected "Order total: 37.50" against received "Order total: loading…" and the test checks only the total, though the name does not say what the total should be. |
| ORD-2002 | E | 3 | It has never run to the end, so by the steps in the code: sign in by labels, open the order by its link, one read and one check (lines 43-47). |
| ORD-2003 | A | 4 | Between 3 and 4: no written requirement; a wrong order total shown as a plausible figure could be charged without anyone noticing, though the "unavailable" actually received would be seen. |
| ORD-2003 | B | 3 | Line 54 checks the total's whole text exactly against "Order total: 67.00", which agrees with the comment at line 53, and checks nothing else. |
| ORD-2003 | C | 3 | Failed on both attempts and 10 of 10 repeats, and line 54 waits properly, but the test leans on order ord-2003 already being there and on whatever made the total "unavailable". |
| ORD-2003 | D | 4 | Between 3 and 4: the message shows expected "Order total: 67.00" against received "Order total: unavailable" and the test checks only the total, though the name does not say what the total should be. |
| ORD-2003 | E | 3 | It has never run to the end, so by the steps in the code: sign in by labels, open the order by its link, one check (lines 51-54). |
| ORD-2004 | A | 4 | Between 3 and 4: no written requirement; a wrong order total shown as a plausible figure could be charged without anyone noticing, though the "unavailable" actually received would be seen. |
| ORD-2004 | B | 3 | Line 61 checks the total's whole text exactly against "Order total: 34.60", which agrees with the comment at line 60, and checks nothing else. |
| ORD-2004 | C | 3 | Failed on both attempts and 10 of 10 repeats, and line 61 waits properly, but the test leans on order ord-2004 already being there and on whatever made the total "unavailable". |
| ORD-2004 | D | 4 | Between 3 and 4: the message shows expected "Order total: 34.60" against received "Order total: unavailable" and the test checks only the total, though the name does not say what the total should be. |
| ORD-2004 | E | 3 | It has never run to the end, so by the steps in the code: sign in by labels, open the order by its link, one check (lines 58-61). |
| ORD-2005 | A | 4 | Between 3 and 4: no written requirement; a wrong order total shown as a plausible figure (received "Order total: 0.00") could be charged without anyone noticing. |
| ORD-2005 | B | 3 | Line 68 checks the total's whole text exactly and nothing else; the comment at line 67 gives no figures, so the expected 119.00 could not be checked from the folder. |
| ORD-2005 | C | 1 | It failed the first attempt, passed the retry, and then failed 3 of 10 repeats with nothing changed. |
| ORD-2005 | D | 4 | Between 3 and 4: the message shows expected "Order total: 119.00" against received "Order total: 0.00" and the test checks only the total, though the name does not say what the total should be. |
| ORD-2005 | E | 3 | The retry ran to the end in 0.33 s, through the page in a handful of steps found by label, role and test id (lines 65-68). |
| ORD-2006 | A | 4 | Between 3 and 4: no written requirement; a wrong order total shown as a plausible figure could be charged without anyone noticing. |
| ORD-2006 | B | 3 | Line 75 checks the total's whole text exactly against "Order total: 34.00", which agrees with the comment at line 74, and checks nothing else. |
| ORD-2006 | C | 2 | It failed the first attempt and passed the retry, then failed 0 of 10 repeats: a different result once with nothing changed. |
| ORD-2006 | D | 4 | Between 3 and 4: the message shows expected "Order total: 34.00" against received "Order total: loading…" and the test checks only the total, though the name does not say what the total should be. |
| ORD-2006 | E | 3 | The retry ran to the end in 0.35 s, through the page in a handful of steps found by label, role and test id (lines 72-75). |

## Where the rubric was hard to apply

**A. What it protects**

- **Duplicate names (DIR-T05, DIR-T12).** I gave 4 because a second record is "something wrong stored". But a duplicate customer is not clearly as bad as a wrong charge, and someone looking at the list would see two rows. A scorer could fairly give 2 ("something looks wrong"). The rubric does not say how bad the stored wrong thing has to be.
- **Tests of the data interface (DIR-T02, DIR-T11, DIR-T09).** The question is about "a person using the application", and a person does not use the data interface directly. I had to guess what a broken interface would do to the page. For an added field the honest answer is level 1, for a dropped field level 3, and one test covers both. I chose 3 for both tests, weakly.
- **DIR-T03.** The test covers a lost label (level 2, almost the rubric's own example) and a lost button (level 3) in one test. The level depends on which fault I imagine. I chose 3 because of the button; 2 is just as defensible.
- **DIR-T09.** Level 1 or 2. I could not tell from the folder whether a person can ever reach this case through the page (two people removing the same customer, say). The requirement text for DIR-06 was not in the folder.
- **DIR-T10.** The ceiling of "could" settles it at 2 at most, but by consequence alone lost customers would be 4, and by the rubric's own level 1 example (500 books in a minute) it would be 1. The ceiling and the example pull in different directions.
- **The six order tests.** With no written requirement, I scored the rule "the total shown is right" at 4, since a wrong figure can be charged. But the rule is about what is shown, not stored, and in four of the six runs what was received ("loading…", "unavailable") would be seen at once, which reads like level 3. I scored the rule, not the failure observed. All six get the same A score because they check the same rule; the criterion cannot tell them apart.

**B. What it would catch**

- **"Nothing else changed" is not defined.** DIR-T07 and DIR-T08 look at one other customer; DIR-T05 and DIR-T12 check that the first customer under the name is untouched. I counted all four as level 4, but none looks at every other record, and T07 and T08 look at the page only, not at what is stored. If level 4 needs the stored data, they are 3. This is the place I am least sure of, and it moves four scores.
- **The page as outcome or as sign.** The rubric's level 3 example ("shows as lent") suggests the page counts as the outcome, but the comment at line 199 of the code says the page can differ from what is stored. I treated a table row as the outcome and a status message as a sign.
- **"Is the expected value wrong?" cannot be answered from the folder for the order tests.** ORD-2001 fails steadily, even with nothing arranged, with 100.00 against 120.00. Either the application is wrong or the test's expected value is, and the second would make B a 1. The only evidence is the test's own comment at line 38, which agrees with the test. ORD-2005's comment gives no figures at all. The file of causes named in triage.spec.ts was not in the folder, and I did not look for it. I gave 3 to all six.
- **The faulted-copy results were hard to use.** The rule says to score the check as written, and the faults are not named, so a "passed" on the faulted copy says nothing about a test's strength. I used the two "failed" results only as support for T07 and T12.
- **DIR-T11.** Its name and its purpose annotation disagree: the annotation claims it catches a starting customer being returned wrongly, and the code does not check that. I scored against the name.

**C. Whether its result can be trusted**

- **All twelve directory tests score 3.** The "not known" rule caps them at 3, and the code gave no reason to go lower, so C does not separate tests that make their own data (T04 to T08, T10, T12) from tests that lean on starting customers (T01, T02, T11). The reasons say which is which, but the level does not.
- **ORD-2002.** It failed 10 of 10, which the rule says is steady (level 3 or 4), and it reads the total without waiting, which level 1 names outright. I chose 1 because a result from a check made too early cannot be trusted whichever way it comes out. The rubric does not say which wins.
- **ORD-2003 and ORD-2004.** Steady failures, but under "conditions arranged by a script" that the fact sheet does not describe. I cannot tell whether they would be steady with nothing arranged. I scored 3 on the repeats as given.
- **ORD-2006.** Fits the level 2 example exactly. But the one failure happened under arranged conditions, so it may not be the test's own unsteadiness at all.

**D. What a failure tells you**

- **"Checks only that one thing".** Several tests have two assertions that are two halves of one rule (refused and not stored; this one changed and that one did not). I counted those as one thing and gave 4. Counting assertions instead would make T01, T05, T07, T08 and T12 a 3.
- **The order tests' names.** "order ord-2001 shows its total" says which order and which element but not what the total should be, and all six names are the same but for the number. I gave 4 because the message supplies the values; 3 ("its name does not say which rule") is arguable.
- **DIR-T03.** Checks such as "is editable" and "is enabled" fail without a pair of values, which is nearer level 2, while the options check gives values. A mix inside one test has no level of its own.
- For the tests that have only passed, the failure messages are my reading of what Playwright would print, not something observed.

**E. What it costs**

- **The order tests use a 461-line evidence fixture** (support/triage-evidence.ts) that calls git, rewrites zip files and imports `./zip`, which was not in the folder. That is upkeep, but it is the suite's set-up and not "something beyond the application", so I left it out and gave 3. A scorer who counts it would give 2.
- **Test ids.** `getByTestId("total")` is neither "label or role" (level 3) nor "third button in the second row" (level 2). I treated it as surviving a redesign.
- **Starting data.** T01, T02, T11 and all six order tests need records that are already there. I took that as part of the application, not as level 1's "something beyond the application that someone must keep working", because nothing in the folder says how the starting data gets there.
- **Tests mixing page and data interface** (T06, T07, T08) sit between levels 3 and 4; I scored them by the page, 3.
- Four order tests have never run to the end, so their E score is from counting steps only.
