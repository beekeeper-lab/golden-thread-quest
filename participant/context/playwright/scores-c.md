# Second round: first scoring of the eighteen tests (scorer C)

**This header was added by the assistant. Everything below the line is the scorer's own file, unchanged.**
Its fingerprint when it came back, before it was opened or compared: `59c491a9aad4738c`.

**Why there is a second round.** In the first round, scorers A and B agreed on every test. The second round
is an experiment with one rule of the rubric changed, to see whether that rule was the cause. The rubric this
scorer was given is `value-rubric-experiment.md`. It differs from version 1 in rule 3 and in its heading lines.

**Who scored.** A fresh AI session, started for this and nothing else. It is not a person.

**How it was kept blind.**

- It was started at the same moment as scorer D, in a folder of its own. Scorer D's scoring did not exist yet.
- Its folder held five things: the rubric, the fact sheet, the two test files and one helper file. Every
  file had the same fingerprint as in scorer D's folder. It held none of the first round's scores.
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

# Scores for the eighteen tests

Scored against `value-rubric.md` version 1x, from `value-facts.md`, `inventoried.spec.ts`, `triage.spec.ts` and `support/` only.

| Test | Criterion | Level | Reason |
|---|---|---|---|
| DIR-T01 | A | 3 | DIR-01 is "must" (ceiling 4), and if the page left out an existing customer or showed the wrong plan (lines 86-87) the main task of reading the list fails in view, with nothing wrong stored. |
| DIR-T01 | B | 3 | Lines 86-87 check that the row for "Asha Verma" is there exactly once and contains "plus", which is the outcome itself for one customer and nothing beyond it. |
| DIR-T01 | C | 3 | Repeats were not known, so from the code alone: the checks wait properly (lines 86-87) but lean on the starting customer "Asha Verma" being there with plan "plus". |
| DIR-T01 | D | 4 | Between 3 and 4: the name states the one rule and both checks (lines 86-87) belong to it, failing with expected count 1 or expected text "plus" against what was received. |
| DIR-T01 | E | 3 | Time was not known, so by the `@fast` tag and the steps: one page load and two checks, found by role and name (line 68). |
| DIR-T02 | A | 3 | Between 2 and 3: DIR-01 is "must" (ceiling 4), and a dropped field or a wrongly returned customer (lines 106-107) would break the list a person reads, though an added field alone would be met by nobody. |
| DIR-T02 | B | 3 | Between 3 and 4: line 106 checks one starting customer exactly and line 107 checks every record's set of fields exactly, but no other customer's values are checked. |
| DIR-T02 | C | 3 | Repeats were not known, so from the code alone: line 106 leans on the starting record `seed-2` "Bo Lindqvist" staying as it is. |
| DIR-T02 | D | 3 | It checks three things (status line 104, one record line 106, every record's fields line 107), each with expected against actual, and the loop at line 107 would not say which customer was wrong. |
| DIR-T02 | E | 4 | Time was not known, so by the `@fast` tag and the steps: one request to the data interface (line 102) and no browser. |
| DIR-T03 | A | 2 | Between 2 and 3: DIR-07 is "should" (ceiling 3), and a lost label or plan option (lines 124-125) makes adding harder rather than impossible, though a lost button (line 126) would stop it. |
| DIR-T03 | B | 3 | Lines 124-126 check the labelled name field is editable, the plan options are exactly "basic" and "plus", and the button is enabled, which is the outcome itself and only that. |
| DIR-T03 | C | 3 | Repeats were not known, so capped at 3 from the code alone, which needs no data and uses waiting checks (lines 124-126). |
| DIR-T03 | D | 3 | Between 2 and 3: it checks three things, and only line 125 would show expected against actual, while a missing label or button (lines 124, 126) would fail as an element not found. |
| DIR-T03 | E | 3 | Time was not known, so by the `@fast` tag and the steps: one page load and three checks found by label and role (lines 124-126). |
| DIR-T04 | A | 4 | DIR-02 is "must", and a name or plan stored other than the one sent (line 146) is wrong data kept that a person may not notice. |
| DIR-T04 | B | 3 | Line 146 reads the stored record back by id and compares id, name and plan exactly, but looks at no other customer. |
| DIR-T04 | C | 3 | Repeats were not known, so capped at 3 from the code alone, which makes its own customer with a unique name (line 143) and removes it afterwards (lines 58-62). |
| DIR-T04 | D | 4 | The name states the one rule and the single check at line 146 would fail showing the expected record against the stored one. |
| DIR-T04 | E | 4 | Time was not known, so by the `@fast` tag and the steps: two requests to the data interface (lines 143, 145) and no browser. |
| DIR-T05 | A | 4 | DIR-03 is "must", and a second customer stored under a name already in use (line 169) is wrong data kept that a person may not notice. |
| DIR-T05 | B | 4 | Between 3 and 4: line 167 checks the refusal exactly and line 169 checks that the only record under that name is the original with its plan still "basic", so the first customer is shown unchanged, though no other customer is looked at. |
| DIR-T05 | C | 3 | Repeats were not known, so capped at 3 from the code alone, which makes its own customer (line 161) and adopts a wrongly made one for clean-up (line 165). |
| DIR-T05 | D | 4 | Between 3 and 4: the name says "refused and not stored" and the two checks (lines 167, 169) are those two halves, each failing with expected against actual. |
| DIR-T05 | E | 4 | Time was not known, so by the `@fast` tag and the steps: three requests to the data interface (lines 161, 163, 168) and no browser. |
| DIR-T06 | A | 4 | DIR-02 is "must", and a form that sends a name or plan other than the one typed (line 201) stores wrong data a person may not notice. |
| DIR-T06 | B | 3 | Lines 198 and 201 check the row on the page and the stored record exactly, but nothing checks that no other customer changed. |
| DIR-T06 | C | 3 | Repeats were not known, so capped at 3 from the code alone, which uses a unique name (line 184) and waits for the page to name this customer before reading its id (line 193). |
| DIR-T06 | D | 3 | It checks four things (status text line 193, id line 195, row line 198, stored record line 201) and the name "is listed" does not mention the stored record. |
| DIR-T06 | E | 3 | Between 2 and 3: time was not known, so by the `@fast` tag and the steps, a handful through the form by label and role, though the id comes from a `data-customer-id` attribute (line 194) that a redesign could drop. |
| DIR-T07 | A | 4 | DIR-04 is "must", and an upgrade reaching the wrong customer or more than one (lines 222-223) changes a stored plan that a person may not notice. |
| DIR-T07 | B | 3 | Between 3 and 4: line 222 checks the upgraded row and line 223 checks one other row is still "basic", but both are loose "contains" checks on the page only, and what was stored is never read. |
| DIR-T07 | C | 3 | Repeats were not known, so capped at 3 from the code alone, which makes both its customers (lines 216-217) and uses waiting checks. |
| DIR-T07 | D | 4 | Between 3 and 4: the name states the rule and its two checks (lines 222-223) are its two halves, each failing with the expected plan against the row's text. |
| DIR-T07 | E | 3 | Time was not known, so by the `@fast` tag and the steps: two set-up requests, one page load, one click by role and name (line 220) and two checks. |
| DIR-T08 | A | 4 | DIR-05 is "must", and a removal that takes the wrong customer or more than one (lines 244-245) loses data a person may not notice. |
| DIR-T08 | B | 3 | Between 3 and 4: lines 244-245 check exactly that the removed row is gone and one other row remains, but on the page only, so a row hidden yet still stored would pass. |
| DIR-T08 | C | 3 | Repeats were not known, so capped at 3 from the code alone, which makes both its customers (lines 238-239) and uses waiting checks. |
| DIR-T08 | D | 4 | Between 3 and 4: the name states the rule and its two checks (lines 244-245) are its two halves, each failing with an expected row count against the received one. |
| DIR-T08 | E | 3 | Time was not known, so by the `@fast` tag and the steps: two set-up requests, one page load, one click by role and name (line 242) and two checks. |
| DIR-T09 | A | 1 | Between 1 and 2: DIR-06 is "should" (ceiling 3), but the page only offers removal of customers it lists, so a removal of one that is not there (line 261) is met only in a rare stale-page case. |
| DIR-T09 | B | 3 | Line 263 checks the answer is exactly 404, which is the outcome the test is named for, and nothing else. |
| DIR-T09 | C | 3 | Repeats were not known, so capped at 3 from the code alone, which needs no data and sends a fresh random id each time (line 261). |
| DIR-T09 | D | 4 | The name states the one rule and the single check at line 263 would fail with expected 404 against the status received. |
| DIR-T09 | E | 4 | Time was not known, so by the `@fast` tag and the steps: one request to the data interface (line 261) and no browser. |
| DIR-T10 | A | 2 | Between 1 and 2: DIR-08 is "could" so the ceiling is 2, and losing customers added one after another would be serious, while sixty in a row (line 282) is an unusual but possible session. |
| DIR-T10 | B | 3 | Line 290 checks each id is new and line 296 checks each of the sixty names is listed exactly once, but on the page only and, as its purpose says, not the plans. |
| DIR-T10 | C | 3 | Repeats were not known, so capped at 3 from the code alone, which uses unique names (line 283) and waits for the page to name each customer before reading its id (line 287). |
| DIR-T10 | D | 3 | Between 3 and 4: failures show expected against actual, but it checks the status text, a truthy id, id uniqueness and the final listing (lines 287-296), and the name speaks only of the listing. |
| DIR-T10 | E | 2 | Time was not known, so by the `@slow` tag and the steps: sixty customers added through the form one at a time (lines 282-294). |
| DIR-T11 | A | 3 | Between 2 and 3: DIR-01 is "must" (ceiling 4), and a dropped field (line 316) would break the list a person reads, though an added field alone would be met by nobody. |
| DIR-T11 | B | 3 | Between 2 and 3: line 316 checks every record's set of fields exactly, which is what the name claims, but no value is checked and line 315 only asks for four or more records. |
| DIR-T11 | C | 3 | Repeats were not known, so from the code alone: line 315 leans on at least four customers already being there. |
| DIR-T11 | D | 3 | Between 3 and 4: failures show expected against actual, but there are two checks (lines 315-316) and the loop at line 316 would not say which customer had the wrong fields. |
| DIR-T11 | E | 4 | Time was not known, so by the `@fast` tag and the steps: one request to the data interface (line 313) and no browser. |
| DIR-T12 | A | 4 | DIR-03 is "must", and a second customer stored under the same name in other capitals (line 339) is wrong data kept that a person may not notice. |
| DIR-T12 | B | 4 | Between 3 and 4: line 337 checks the refusal exactly and line 339 checks that the only record matching the name in any capitals is the original, unchanged, though no other customer is looked at. |
| DIR-T12 | C | 3 | Repeats were not known, so capped at 3 from the code alone, which makes its own customer (line 331) and adopts a wrongly made one for clean-up (line 335). |
| DIR-T12 | D | 4 | Between 3 and 4: the name says "refused and not stored" and the two checks (lines 337, 339) are those two halves, each failing with expected against actual. |
| DIR-T12 | E | 4 | Time was not known, so by the `@fast` tag and the steps: three requests to the data interface (lines 331, 333, 338) and no browser. |
| ORD-2001 | A | 4 | Between 3 and 4: no written requirement, and a wrong total such as the "Order total: 100.00" received looks like any other total, so a clerk could charge it without noticing. |
| ORD-2001 | B | 3 | Between 1 and 3: line 39 checks the total's text exactly and only that, and the expected 120.00 agrees with the sum in the comment at line 38, though nothing here confirms what the order really holds. |
| ORD-2001 | C | 3 | It failed on both attempts, 10 of 10 repeats and again on another day, and the code waits properly (line 39) but leans on order ord-2001 already being there. |
| ORD-2001 | D | 4 | Between 3 and 4: it has one final check and failed with expected "Order total: 120.00" against received "Order total: 100.00", though the name says only "shows its total". |
| ORD-2001 | E | 3 | It has never run to the end, so by the steps: sign in, open the order and one check (lines 36-39), a handful through the page by label, role and test id. |
| ORD-2002 | A | 4 | Between 3 and 4: no written requirement, and a wrong total on an order looks like any other total, so a clerk could charge it without noticing. |
| ORD-2002 | B | 3 | Line 47 compares the total's text exactly with 37.50, which agrees with the sum in the comment at line 45, and checks nothing else. |
| ORD-2002 | C | 1 | Line 46 reads the total once with `textContent()` and no wait, and it received "Order total: loading…" at 0.15 s, so it checks before the page is ready although it failed 10 of 10. |
| ORD-2002 | D | 4 | Between 3 and 4: it has one final check and failed with expected "Order total: 37.50" against received "Order total: loading…", though the name says only "shows its total". |
| ORD-2002 | E | 3 | It has never run to the end, so by the steps: sign in, open the order and one check (lines 43-47), a handful through the page by label, role and test id. |
| ORD-2003 | A | 4 | Between 3 and 4: no written requirement, and a wrong total on an order looks like any other total, though the "unavailable" received here is a failure the clerk would see. |
| ORD-2003 | B | 3 | Line 54 checks the total's text exactly against 67.00, which agrees with the sum in the comment at line 53, and checks nothing else. |
| ORD-2003 | C | 3 | It failed on both attempts and 10 of 10 repeats, and the code waits properly (line 54) but leans on order ord-2003 already being there. |
| ORD-2003 | D | 4 | Between 3 and 4: it has one final check and failed with expected "Order total: 67.00" against received "Order total: unavailable", though the name says only "shows its total". |
| ORD-2003 | E | 3 | It has never run to the end, so by the steps: sign in, open the order and one check (lines 51-54), a handful through the page by label, role and test id. |
| ORD-2004 | A | 4 | Between 3 and 4: no written requirement, and a wrong total on an order looks like any other total, though the "unavailable" received here is a failure the clerk would see. |
| ORD-2004 | B | 3 | Line 61 checks the total's text exactly against 34.60, which agrees with the sum in the comment at line 60, and checks nothing else. |
| ORD-2004 | C | 3 | It failed on both attempts and 10 of 10 repeats, and the code waits properly (line 61) but leans on order ord-2004 already being there. |
| ORD-2004 | D | 4 | Between 3 and 4: it has one final check and failed with expected "Order total: 34.60" against received "Order total: unavailable", though the name says only "shows its total". |
| ORD-2004 | E | 3 | It has never run to the end, so by the steps: sign in, open the order and one check (lines 58-61), a handful through the page by label, role and test id. |
| ORD-2005 | A | 4 | Between 3 and 4: no written requirement, and a wrong total such as the "Order total: 0.00" received could be charged by a clerk without noticing. |
| ORD-2005 | B | 3 | Line 68 checks the total's text exactly against 119.00 and nothing else, and the comment at line 67 gives no prices to check that figure against, though the retry passed with it. |
| ORD-2005 | C | 1 | It failed the first attempt, passed the retry, and failed 3 of 10 repeats with nothing changed. |
| ORD-2005 | D | 4 | Between 3 and 4: it has one final check and failed with expected "Order total: 119.00" against received "Order total: 0.00", though the name says only "shows its total". |
| ORD-2005 | E | 3 | It ran to the end in 0.33 s on the retry, through the page in a handful of steps (lines 65-68) by label, role and test id. |
| ORD-2006 | A | 4 | Between 3 and 4: no written requirement, and a wrong total on an order looks like any other total, so a clerk could charge it without noticing. |
| ORD-2006 | B | 3 | Line 75 checks the total's text exactly against 34.00, which agrees with the sum in the comment at line 74, and checks nothing else. |
| ORD-2006 | C | 2 | It failed the first attempt, passed the retry, and then failed 0 of 10 repeats, so it has differed once with nothing changed. |
| ORD-2006 | D | 4 | Between 3 and 4: it has one final check and failed with expected "Order total: 34.00" against received "Order total: loading…", though the name says only "shows its total". |
| ORD-2006 | E | 3 | It ran to the end in 0.35 s on the retry, through the page in a handful of steps (lines 72-75) by label, role and test id. |

## Where the rubric was hard to apply

**A. What it protects**

- **The six order tests (3 or 4).** A broken "shows its total" could mean a wrong figure, which a clerk might charge without noticing (4), or no figure at all, which the clerk sees (3). The rubric's level 4 speaks of something "stored, lost or charged"; a wrong figure merely displayed is not clearly any of those. I chose 4 for all six because the test is the same check on six orders, and I did not let the received value ("unavailable" against "100.00") move the level, since A asks about the rule and not about this failure. Another scorer could fairly give 3 to all six, or split them by what was received.
- **DIR-T02 and DIR-T11 (2 or 3).** These guard the shape of the data interface, which no person uses directly. I scored by the knock-on effect on the page, which I had to assume: nothing in the folder shows how the page uses the data. An added field would harm nobody (1), a dropped one could break the list (3).
- **DIR-T03 (2 or 3).** The test covers a label, the plan options and the button. Losing the label is the rubric's own level 2 example; losing the button would stop adding altogether (3). One test, two consequences of different weight.
- **DIR-T09 (1 or 2).** I had to guess how often a person removes a customer that is already gone. The requirement's text is not in the folder, only its importance.
- **DIR-T10 (1 or 2).** The consequence, customers lost, would be a 4 without the "could" ceiling. Whether sixty in a row counts as "ordinary use" or as the rubric's "rare limit" example (500 books in a minute) is a judgement. I took the ceiling of 2.
- **The ceiling rule generally.** For "must" tests the ceiling does nothing and the level still has to be chosen by consequence. The text of the requirements (DIR-01 to DIR-08) was not in the folder, so I could not check that each test really guards what it names.

**B. What it would catch**

- **"Is the expected value wrong?" could not be settled for ORD-2001.** The test expects 120.00 and the application showed 100.00 every time, including on another day with nothing arranged. The comment at line 38 supports 120.00, but the comment is the test author's and nothing in the folder says what the order really holds. If the expected value is wrong the rubric demands 1; if it is right, 3. There is no middle, so this score rests on trusting a comment. For ORD-2005 the comment gives no prices at all, so its expected value could only be supported by the retry having passed.
- **Page-only checks (DIR-T07, DIR-T08, DIR-T10).** These check that another customer was untouched, which is the wording of level 4, but they look at the page and never at what was stored. The rubric does not say whether a row on the page is "the outcome itself" or "a sign that the thing happened". I gave 3; a case can be made for 4 (the "nothing else changed" part is there) and for 2 (the page is only a sign). DIR-T07 also uses a loose "contains" where level 3 and 4 say "exactly".
- **DIR-T05 and DIR-T12 (3 or 4).** They show the first customer is unchanged and no duplicate exists, but look at no unrelated customer. Whether that is enough for "nothing else changed" is unclear. I gave 4, so these two score above DIR-T07 and DIR-T08, which do look at a second customer. I am not confident that ordering is right.
- **The faulted-copy column.** The fact sheet says DIR-T07 and DIR-T12 failed against the copy with two faults and the other ten passed. The rule "score the check as written, not the result" seemed to tell me not to use this, and the faults are not described, so I did not. It felt like evidence being left on the table.
- **DIR-T11 duplicates part of DIR-T02.** Its purpose line is word for word the same as DIR-T02's, but it checks less (no values). The rubric has no place to record that a test adds nothing over another.

**C. Whether its result can be trusted**

- **ORD-2002 fits two levels that are not neighbours.** It failed 10 of 10, which is "the same result every time" (3), and it reads the total without waiting, which the rubric puts at 1. I followed the explicit wording of level 1. The "Between" rule assumes adjacent levels and did not help.
- **All twelve directory tests land on 3.** With repeats not known the cap is 3, and none looked bad enough from the code for less, so C does not separate a test that builds its own data (DIR-T04) from one that leans on starting data (DIR-T01, T02, T11). The reasons differ; the numbers do not.
- **The arranged conditions.** The order tests ran under conditions "arranged by a script" that the sheet does not describe. I could not tell whether the steady failures of ORD-2003 and ORD-2004 ("unavailable") came from the application or from the arrangement. Only ORD-2001 was rerun with nothing arranged.

**D. What a failure tells you**

- **When is a test checking "only one thing"?** Many tests make two assertions that are the two halves of the rule in the name (DIR-T05, T07, T08, T12). I counted those as one thing and gave 4. Read strictly, any second assertion makes it 3. This choice moves six or more scores.
- **The six order tests' names.** "order ord-2001 shows its total" names the order but not the rule or the figure, and all six names are the same but for the id. I gave 4 because the message shows expected against actual and there is one final check; 3 is defensible on the grounds that the name "does not say which rule".
- **Helpers with their own checks.** The order tests' `signIn` and `openOrder` (lines 26, 31) and the directory fixture (lines 46, 62) contain assertions that could fail first. I scored only the test's own final check.
- **Tests that have only passed.** For the twelve directory tests I worked out the message from the code. For "element not found" cases (DIR-T03 lines 124, 126) I was unsure whether that counts as level 2 or 3.

**E. What it costs**

- **Test ids.** The order tests find things by label and role but read the total by `getByTestId("total")`. The rubric names "label or role" for 3 and "third button in the second row" for 2, and says nothing of test ids. I treated them as surviving a redesign.
- **Four of six order tests never ran to the end,** so their time is unknown and I counted steps. ORD-2005 and ORD-2006 took about a third of a second when they passed, which is "quick" in level 4's sense, but they use a browser, so I kept all six at 3.
- **Reliance on starting data** (DIR-T01, T02, T11, and every order test) is not quite "needs nothing but the application" (4) nor "something beyond the application that someone must keep working" (1). I did not lower E for it, since C already carries it.
- **The evidence fixture** in `support/triage-evidence.ts` runs for every order test and does a good deal of work on failure. I treated it as suite set-up and did not count it. It also imports `./zip`, which is not in the folder; this did not affect a score.
