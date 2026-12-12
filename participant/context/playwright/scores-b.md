# Second scoring of the eighteen tests (scorer B)

**This header was added by the assistant. Everything below the line is the scorer's own file, unchanged.**
Its fingerprint when it came back, before it was opened or compared: `de12efcb27b0227c`.

**Who scored.** A fresh AI session, started for this and nothing else. It is not a person.

**How it was kept blind.**

- It was started at the same moment as scorer A, in a folder of its own. The first scoring did not exist yet.
- Its folder held five things: the rubric, the fact sheet, the two test files and one helper file. Every
  file had the same fingerprint as in scorer A's folder.
- It was not told what another scorer had scored, and no other scoring was in its folder. It could tell that
  there was another scorer: the rubric it was given says "as it was given to both scorers", and the fact sheet
  says "Both scorers were given this same sheet". An earlier form of this header said it was not told that
  another scorer existed. That was wrong.
- It was given the same instructions as scorer A, word for word: `logs/scorer-instructions.txt`.
- It saw none of the conversation in which the rubric was written.

**What its folder gave away.** Found afterwards by an independent reading; no reason this scorer wrote shows
use of any of it.

- The test file `triage.spec.ts` says its tests fail under conditions a script arranges, and names a file
  that holds the causes. That file was not in the folder.
- The test file `inventoried.spec.ts` carries a risk tag on each test and says an earlier value score was
  worked out from it. Its notes on each test say what the test looks at.
- Some of the rubric's examples closely resemble a scored test. See the end of `value-rubric.md`.

**What this cannot show.** It was told to work only from its folder. Nothing locked it in.
Both scorers are sessions of the same AI model, so they are not as independent as two people.

---

# Scores

Line numbers are those of `inventoried.spec.ts` for the DIR tests and `triage.spec.ts` for the ORD tests.

| Test | Criterion | Level | Reason |
|---|---|---|---|
| DIR-T01 | A | 3 | If the page left out a customer or showed the wrong plan the person could not rely on the list, their main reading task, but nothing wrong is kept (purpose, line 79); DIR-01 is "must", so the ceiling of 4 does not bind. |
| DIR-T01 | B | 3 | It looks at the row itself and the plan in it (lines 86-87), but for one starting customer only and with a contains-match, so a fault in any other row would pass. |
| DIR-T01 | C | 3 | Repeat runs are not known; from the code it waits properly (lines 86-87) but leans on the starting customer "Asha Verma" being there with plan "plus" (line 86). |
| DIR-T01 | D | 3 | A failure would show expected against actual (count 1, or the text "plus"), but the test makes two checks, presence and plan (lines 86-87). |
| DIR-T01 | E | 3 | Time taken is not known; going by the `@fast` tag (line 76) and the code, it is one page visit and two checks, finding the row by role (line 68). |
| DIR-T02 | A | 3 | If the data interface returned a starting customer wrongly or dropped a field the list could not be read properly, but nothing wrong is kept (purpose, line 97); DIR-01 is "must", so no ceiling binds. |
| DIR-T02 | B | 3 | It compares one starting customer exactly (line 106) and every customer's field names exactly (line 107), but not that the list is complete or that anything else is unchanged. |
| DIR-T02 | C | 3 | Repeat runs are not known; from the code it leans on the starting customer "Bo Lindqvist" with id "seed-2" being there (line 106). |
| DIR-T02 | D | 3 | Failures would show expected against actual, but it checks three things: the status, one customer and every customer's fields (lines 104-107). |
| DIR-T02 | E | 4 | Time taken is not known; going by the `@fast` tag (line 94) and the code, it is one request and no browser (line 102). |
| DIR-T03 | A | 2 | A lost label makes the form harder to find but it can still be used, as in the rubric's own label example (purpose, line 117); DIR-07 is "should", ceiling 3, which does not bind. |
| DIR-T03 | B | 3 | It checks the labelled field, the exact two plan options and the named button themselves (lines 124-126), and only those. |
| DIR-T03 | C | 3 | Repeat runs are not known; from the code it needs no data of its own and waits properly on each check (lines 124-126). |
| DIR-T03 | D | 2 | A lost label or button would fail as a timed-out wait for a field that was never found (lines 124, 126), with no values to compare; only the options check (line 125) would show expected against actual. |
| DIR-T03 | E | 3 | Time taken is not known; going by the `@fast` tag (line 114) and the code, it is one page visit and three checks by label and role. |
| DIR-T04 | A | 4 | If broken, a name or plan other than the one sent is stored and nothing looks amiss (purpose, line 138); DIR-02 is "must", ceiling 4. |
| DIR-T04 | B | 3 | It reads back what was stored and compares it exactly with what was sent (line 146), but checks nothing else. |
| DIR-T04 | C | 3 | Repeat runs are not known, so no higher than 3; from the code it makes its own customer under a unique name and cleans up (lines 42-48, 143). |
| DIR-T04 | D | 4 | The name states the one rule and the single check would fail with the expected record against the one received (line 146). |
| DIR-T04 | E | 4 | Time taken is not known; going by the `@fast` tag (line 135) and the code, it is two requests and no browser (lines 143-145). |
| DIR-T05 | A | 4 | If broken, a second customer is stored under a name already in use and the person may not notice (purpose, line 156); DIR-03 is "must", ceiling 4. |
| DIR-T05 | B | 3 | It checks the refusal exactly (409, line 167) and that only the original is stored under that name (line 169), but it does not look at any other customer. |
| DIR-T05 | C | 3 | Repeat runs are not known, so no higher than 3; from the code it makes its own customer under a unique name and adopts a wrongly created one for clean-up (lines 161-165). |
| DIR-T05 | D | 3 | Both failures would show expected against actual, but the test checks two things, the answer and what is stored (lines 167, 169). |
| DIR-T05 | E | 4 | Time taken is not known; going by the `@fast` tag (line 153) and the code, it is three requests and no browser (lines 161-168). |
| DIR-T06 | A | 4 | If broken, the form stores a name or plan other than the one typed and chosen, which the person may not notice (purpose, line 179); DIR-02 is "must", ceiling 4. |
| DIR-T06 | B | 3 | It checks the row on the page and the stored record exactly (lines 198-201), but not that anything else was left unchanged. |
| DIR-T06 | C | 3 | Repeat runs are not known, so no higher than 3; from the code it uses a unique name and waits for the page to name this customer before reading the id (lines 184, 193-194). |
| DIR-T06 | D | 3 | Failures would show expected against actual, but it checks four things: the message, the id, the row and the stored record (lines 193-201). |
| DIR-T06 | E | 3 | Time taken is not known; going by the `@fast` tag (line 176) and the code, it is a handful of steps through the form by label and role (lines 186-189), plus one request. |
| DIR-T07 | A | 4 | If broken, an upgrade lands on the wrong customer or on several, a wrong plan kept that nobody may notice (purpose, line 211); DIR-04 is "must", ceiling 4. |
| DIR-T07 | B | 3 | It checks the upgraded row and one other row (lines 222-223), but on the page only, with contains-matches, and one other customer is not "nothing else". |
| DIR-T07 | C | 3 | Repeat runs are not known, so no higher than 3; from the code it makes its own two customers and waits for the row to change (lines 216-217, 222). |
| DIR-T07 | D | 3 | A failure would show the expected text against the row's text, but the test checks two things, the customer upgraded and the other left alone (lines 222-223). |
| DIR-T07 | E | 3 | Time taken is not known; going by the `@fast` tag (line 208) and the code, it is two requests, one page visit and one click by role (lines 216-220). |
| DIR-T08 | A | 4 | If broken, a removal takes the wrong customer or more than one, data lost that the person may not notice (purpose, line 233); DIR-05 is "must", ceiling 4. |
| DIR-T08 | B | 3 | It checks that the removed row is gone and one other row remains (lines 244-245), but on the page only, never what is stored. |
| DIR-T08 | C | 3 | Repeat runs are not known, so no higher than 3; from the code it makes its own two customers and waits for the row to go (lines 238-239, 244). |
| DIR-T08 | D | 3 | A failure would show the expected count against the actual, but the test checks two things, the one removed and the other kept (lines 244-245). |
| DIR-T08 | E | 3 | Time taken is not known; going by the `@fast` tag (line 230) and the code, it is two requests, one page visit and one click by role (lines 238-242). |
| DIR-T09 | A | 1 | A removal of a customer that is not there is something a person does not meet in ordinary use of the page (line 261 sends it straight to the data interface); DIR-06 is "should", ceiling 3, which does not bind. |
| DIR-T09 | B | 3 | It checks the answer itself exactly, status 404 (line 263), and only that; the purpose (line 255) says it does not look at what is stored. |
| DIR-T09 | C | 3 | Repeat runs are not known, so no higher than 3; from the code it leans on nothing, sending a fresh random id (line 261). |
| DIR-T09 | D | 4 | The name states the one rule and the single check would fail with 404 expected against the status received (line 263). |
| DIR-T09 | E | 4 | Time taken is not known; going by the `@fast` tag (line 252) and the code, it is one request and no browser (line 261). |
| DIR-T10 | A | 2 | A customer lost while adding many would be kept wrong unnoticed, but DIR-08 is "could" on the fact sheet, which caps the level at 2. |
| DIR-T10 | B | 3 | It checks that each of the sixty has its own id and is listed exactly once (lines 290, 296), but on the page only and without plans (purpose, line 273). |
| DIR-T10 | C | 3 | Repeat runs are not known, so no higher than 3; from the code it uses unique names and waits for the page to name each customer before reading its id (lines 283, 287). |
| DIR-T10 | D | 3 | Failures would show expected against actual, but it makes several kinds of check sixty times over (lines 287-296). |
| DIR-T10 | E | 2 | Time taken is not known; going by the `@slow` tag (line 270) and the code, it adds sixty customers through the form one at a time (line 282), the rubric's own example of level 2. |
| DIR-T11 | A | 2 | It guards only the shape of the data: a dropped field would break the listing but an added one matters to nobody using the application (purpose, line 308), so the lower of 3 and 2; DIR-01 is "must", so no ceiling binds. |
| DIR-T11 | B | 2 | It checks that the field names are present (line 316) and that there are at least four customers (line 315), never a value, so a customer with an empty or wrong name or plan would pass. |
| DIR-T11 | C | 3 | Repeat runs are not known; from the code it leans on at least four customers already being there (line 315). |
| DIR-T11 | D | 3 | Failures would show expected against actual, but it checks two things, the count and the fields (lines 315-316), and a fields failure does not say which customer. |
| DIR-T11 | E | 4 | Time taken is not known; going by the `@fast` tag (line 305) and the code, it is one request and no browser (line 313). |
| DIR-T12 | A | 4 | If broken, a second customer is stored under a name already in use written in other capitals, and the person may not notice (purpose, line 326); DIR-03 is "must", ceiling 4. |
| DIR-T12 | B | 3 | It checks the refusal exactly (409, line 337) and that only the original is stored under that name in any capitals (line 339), but it does not look at any other customer. |
| DIR-T12 | C | 3 | Repeat runs are not known, so no higher than 3; from the code it makes its own customer under a unique name and adopts a wrongly created one for clean-up (lines 331-335). |
| DIR-T12 | D | 3 | Both failures would show expected against actual, but the test checks two things, the answer and what is stored (lines 337, 339). |
| DIR-T12 | E | 4 | Time taken is not known; going by the `@fast` tag (line 323) and the code, it is three requests and no browser (lines 331-338). |
| ORD-2001 | A | 3 | No written requirement; a wrong or missing order total stops the clerk doing the main task with that order, and nothing here shows the total shown is what is stored or charged (line 39), so the lower of 4 and 3. |
| ORD-2001 | B | 3 | It compares the total shown exactly with "Order total: 120.00" (line 39), which agrees with the sum in the comment on line 38, and checks only that. |
| ORD-2001 | C | 3 | It failed on both attempts, 10 of 10 repeats and again on another day (fact sheet), so it is steady, but the code leans on order ord-2001 already being in the application (line 37). |
| ORD-2001 | D | 4 | The recorded failure shows expected "Order total: 120.00" against received "Order total: 100.00" (fact sheet), and the test's one check is the total of the order its name gives (line 39). |
| ORD-2001 | E | 3 | It has never run to the end, so counting steps: sign in, open the order and one check, about eight steps through the page by label and role (lines 22-31, 39). |
| ORD-2002 | A | 3 | No written requirement; a wrong or missing order total stops the clerk doing the main task with that order, and nothing here shows the total shown is what is stored or charged (line 47), so the lower of 4 and 3. |
| ORD-2002 | B | 3 | As written it compares the total's text exactly with "Order total: 37.50" (line 47), which agrees with the sum in the comment on line 45, and checks only that. |
| ORD-2002 | C | 1 | It reads the total once with no wait (line 46) and received "Order total: loading…" after 0.15 s (fact sheet), which is checking before the page is ready. |
| ORD-2002 | D | 4 | The recorded failure shows expected "Order total: 37.50" against received "Order total: loading…" (fact sheet), and the test's one check is the total of the order its name gives (line 47). |
| ORD-2002 | E | 3 | It has never run to the end, so counting steps: sign in, open the order, one read and one check, about nine steps through the page by label and role (lines 22-31, 46-47). |
| ORD-2003 | A | 3 | No written requirement; a wrong or missing order total stops the clerk doing the main task with that order, and nothing here shows the total shown is what is stored or charged (line 54), so the lower of 4 and 3. |
| ORD-2003 | B | 3 | It compares the total shown exactly with "Order total: 67.00" (line 54), which agrees with the sum in the comment on line 53, and checks only that. |
| ORD-2003 | C | 3 | It failed on both attempts and 10 of 10 repeats (fact sheet), so it is steady, but the code leans on order ord-2003 already being in the application (line 52). |
| ORD-2003 | D | 4 | The recorded failure shows expected "Order total: 67.00" against received "Order total: unavailable" (fact sheet), and the test's one check is the total of the order its name gives (line 54). |
| ORD-2003 | E | 3 | It has never run to the end, so counting steps: sign in, open the order and one check, about eight steps through the page by label and role (lines 22-31, 54). |
| ORD-2004 | A | 3 | No written requirement; a wrong or missing order total stops the clerk doing the main task with that order, and nothing here shows the total shown is what is stored or charged (line 61), so the lower of 4 and 3. |
| ORD-2004 | B | 3 | It compares the total shown exactly with "Order total: 34.60" (line 61), which agrees with the sum in the comment on line 60, and checks only that. |
| ORD-2004 | C | 3 | It failed on both attempts and 10 of 10 repeats (fact sheet), so it is steady, but the code leans on order ord-2004 already being in the application (line 59). |
| ORD-2004 | D | 4 | The recorded failure shows expected "Order total: 34.60" against received "Order total: unavailable" (fact sheet), and the test's one check is the total of the order its name gives (line 61). |
| ORD-2004 | E | 3 | It has never run to the end, so counting steps: sign in, open the order and one check, about eight steps through the page by label and role (lines 22-31, 61). |
| ORD-2005 | A | 3 | No written requirement; a wrong or missing order total stops the clerk doing the main task with that order, and nothing here shows the total shown is what is stored or charged (line 68), so the lower of 4 and 3. |
| ORD-2005 | B | 3 | It compares the total shown exactly with "Order total: 119.00" (line 68) and checks only that; the comment on line 67 gives no sum to check the figure against, but the retry passed with it (fact sheet). |
| ORD-2005 | C | 1 | It failed first, passed on the retry, then failed 3 of 10 repeats with nothing changed (fact sheet), the rubric's own example of level 1. |
| ORD-2005 | D | 4 | The recorded failure shows expected "Order total: 119.00" against received "Order total: 0.00" (fact sheet), and the test's one check is the total of the order its name gives (line 68). |
| ORD-2005 | E | 3 | Run to the end it took 0.33 s (the retry, fact sheet), working through the page in about eight steps by label and role (lines 22-31, 68). |
| ORD-2006 | A | 3 | No written requirement; a wrong or missing order total stops the clerk doing the main task with that order, and nothing here shows the total shown is what is stored or charged (line 75), so the lower of 4 and 3. |
| ORD-2006 | B | 3 | It compares the total shown exactly with "Order total: 34.00" (line 75), which agrees with the sum in the comment on line 74, and checks only that. |
| ORD-2006 | C | 2 | It failed once, passed on the retry, then failed 0 of 10 repeats (fact sheet), the rubric's own example of level 2. |
| ORD-2006 | D | 4 | The recorded failure shows expected "Order total: 34.00" against received "Order total: loading…" (fact sheet), and the test's one check is the total of the order its name gives (line 75). |
| ORD-2006 | E | 3 | Run to the end it took 0.35 s (the retry, fact sheet), working through the page in about eight steps by label and role (lines 22-31, 75). |

## Where the rubric was hard to apply

**What was missing from the folder.** The applications' own code, the text of the requirements DIR-01 to DIR-08, and the file of causes that `triage.spec.ts` mentions (line 13) are not here. I did not look for them. Several scores below would be firmer with them.

**A, when the requirement's text is not given.** The fact sheet gives each requirement's importance but not what it says. For the directory I scored the consequence from the test's `purpose` note, which is the test author's own account, not an independent one.

**A for the six order tests (all 3).** This was the least certain call in the whole table. A wrong total is close to the rubric's level 4 example (a wrong fee). I could not tell whether the total shown is what is stored or charged, and three of the six received "loading…" or "unavailable", which a person would see. Both 4 and 3 fitted, so I took 3. A scorer who reads "order total" as money charged would give 4.

**A for DIR-T09 (1) and DIR-T11 (2).** For T09 I judged that removing a customer who is not there is not met in ordinary use, but a stale page with a Remove button could send it, which would be level 2. For T11 the test guards two different things: a dropped field (serious) and an added field (harmless). The rubric does not say whether to score the worst or the mildest thing guarded. DIR-T02 guards the same shape but also a real customer's values, so I left it at 3; the gap between T02 and T11 on A is thin.

**A for DIR-T10 (2).** The ceiling for "could" decided this. Without it the consequence (a customer lost) would point to 4, while the rubric's level 1 example (500 books in a minute) looks very like this test. The ceiling hid a real disagreement.

**B, "nothing else changed".** DIR-T05, T07, T08 and T12 each check one neighbouring thing: one other customer, or that the original record is untouched. The rubric's level 4 example checks two neighbouring things. I could not tell how much is enough for 4, so all four got 3.

**B, page against store.** DIR-T07, T08 and T10 check the page only. The suite's own comment (line 199) says the page could differ from what is stored. Without the application's code I cannot tell whether the table is read again from the store after an action. If it is not, these are level 2 (a sign, not the thing). I gave 3, and a stricter reading of "take the lower" gives 2.

**B, contains-matches.** DIR-T01, T06 and T07 use `toContainText` on a whole row. That is not "exactly" in the strict sense. I treated it as exact enough because the row is picked by the customer's whole name.

**B for ORD-2001 (3).** The application showed 100.00 every time, including on another day with nothing arranged. Either the application is wrong or the test's expected value is. If the expected value is wrong the rubric says level 1. The comment on line 38 supports 120.00, but the comment is the test author's, and the order's real lines are not in the folder. I could not settle this. The same doubt, more weakly, applies to ORD-2005, whose comment gives no sum.

**B for ORD-2002 (3).** The check is exact as written, but the test reads before the page is ready and so fails whatever the application does. A test that always fails catches nothing, yet the rubric says to score the check as written and puts readiness under C. I followed that, and the 3 flatters the test.

**C, the cap of 3 for the directory.** All twelve got 3, because repeats were not known. This hides a real difference: nine make their own data, three (T01, T02, T11) lean on starting customers. The criterion could not tell them apart.

**C for ORD-2002 (1) and the steady failures (3).** ORD-2002 gave the same result twelve times out of twelve, which fits level 3, and it checks before the page is ready, which fits level 1. I took the lower. For ORD-2001, 2003 and 2004 the run was made "under conditions arranged by a script" that the fact sheet does not describe; steadiness under unknown arranged conditions may not be steadiness in ordinary use. Only ORD-2001 was also run with nothing arranged.

**D, "checks only that one thing".** I counted separate assertions, so a test with two checks on one named rule (T01, T05, T07, T08, T12) got 3. Reading "one thing" as "one rule" would lift those to 4. For the order tests I gave 4, because each has one check and a recorded message with both values, but the name "order ord-2001 shows its total" does not state the rule the way the rubric's level 4 example does; a stricter scorer would give 3.

**D for DIR-T03 (2).** Two of its three checks would fail as a timed-out wait for something not found, and the third with values. The rubric does not say how to score a test whose failures are of different kinds. I took the lower.

**E.** Little doubt here. The order tests use `getByTestId` for two things (lines 26, 39 and the like), which is neither label nor role; I did not mark them down for it. Whether the evidence helper in `support/` counts as "something beyond the application that someone must keep working" is arguable; I treated it as suite set-up, not something the tests need in order to pass.
