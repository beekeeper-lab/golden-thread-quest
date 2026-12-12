# First scoring of the eighteen tests (scorer A)

**This header was added by the assistant. Everything below the line is the scorer's own file, unchanged.**
Its fingerprint when it came back, before it was opened or compared: `3ee7b581d55e72e8`.

**Who scored.** A fresh AI session, started for this and nothing else. It is not a person.

**How it was kept blind.**

- It was started at the same moment as scorer B, in a folder of its own. The second scoring did not exist yet.
- Its folder held five things: the rubric, the fact sheet, the two test files and one helper file. Every
  file had the same fingerprint as in scorer B's folder.
- It was not told what another scorer had scored, and no other scoring was in its folder. It could tell that
  there was another scorer: the rubric it was given says "as it was given to both scorers", and the fact sheet
  says "Both scorers were given this same sheet". An earlier form of this header said it was not told that
  another scorer existed. That was wrong.
- It was given the same instructions as scorer B, word for word: `logs/scorer-instructions.txt`.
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

Line numbers are those of `inventoried.spec.ts` for DIR tests and `triage.spec.ts` for ORD tests.

| Test | Criterion | Level | Reason |
|---|---|---|---|
| DIR-T01 | A | 3 | DIR-01 is "must" (ceiling 4), but a customer missing from the page or shown with the wrong plan (lines 86-87) stops the reading task without anything wrong being stored. |
| DIR-T01 | B | 3 | Lines 86-87 check the outcome itself, one row for "Asha Verma" containing "plus", and nothing about any other row. |
| DIR-T01 | C | 3 | Repeats were not known, and line 86 leans on a starting customer "Asha Verma" on plan "plus" that the test did not create. |
| DIR-T01 | D | 3 | Both checks (lines 86-87) give expected against actual, but the test checks two things, that the row is there and that its plan is right. |
| DIR-T01 | E | 3 | Time not known, so by the `@fast` tag (line 76) and the code: one page load and two checks found by role (line 68). |
| DIR-T02 | A | 3 | DIR-01 is "must" (ceiling 4), but a customer returned wrongly or without a field (lines 106-107) breaks what is shown, not what is stored. |
| DIR-T02 | B | 3 | Line 106 compares one starting customer exactly with `toEqual` and line 107 the exact field names of every customer, with no check that anything else is unchanged. |
| DIR-T02 | C | 3 | Repeats were not known, and line 106 leans on a starting customer with the fixed id "seed-2" that the test did not create. |
| DIR-T02 | D | 3 | Each check shows expected against actual, but there are three (status line 104, one customer line 106, field names line 107) and the loop does not say which customer failed. |
| DIR-T02 | E | 4 | Time not known, so by the `@fast` tag (line 94) and the code: one request to the data interface (line 102) and no browser. |
| DIR-T03 | A | 2 | DIR-07 is "should" (ceiling 3), and a lost name label (line 124) leaves the form usable but harder to find, as in the rubric's own level 2 example. |
| DIR-T03 | B | 3 | Lines 124-126 check the things themselves, an editable field labelled "Name", exactly the options "basic" and "plus", and an enabled "Add customer" button, and only those. |
| DIR-T03 | C | 3 | Repeats were not known, which caps the level at 3; the code itself uses no data and waits with page assertions (lines 124-126). |
| DIR-T03 | D | 3 | The options check (line 125) shows expected against actual, but the test checks three separate things (lines 124-126). |
| DIR-T03 | E | 3 | Time not known, so by the `@fast` tag (line 114) and the code: one page load and three checks found by label and role. |
| DIR-T04 | A | 4 | DIR-02 is "must", and a name or plan stored other than the one sent (line 146) is a wrong record the person may not notice. |
| DIR-T04 | B | 3 | Line 146 compares the stored record exactly with what was sent, found by id, and checks no other record. |
| DIR-T04 | C | 3 | Repeats were not known, which caps the level at 3; the code creates its own customer under a unique name (lines 42, 143) and uses no page. |
| DIR-T04 | D | 4 | The test body has one check (line 146), a `toEqual` that shows expected against actual, under a name that states the one rule. |
| DIR-T04 | E | 4 | Time not known, so by the `@fast` tag (line 135) and the code: two requests plus clean-up, and no browser. |
| DIR-T05 | A | 4 | DIR-03 is "must", and a second customer stored under a name in use (line 169) is a wrong record the person may not notice. |
| DIR-T05 | B | 3 | Lines 167 and 169 check exactly that the answer is 409 and that the only record of that name is the original, but no other customer is looked at. |
| DIR-T05 | C | 3 | Repeats were not known, which caps the level at 3; the code creates its own customer under a unique name (line 161) and uses no page. |
| DIR-T05 | D | 3 | Both checks show expected against actual, but the test checks two things, the refusal (line 167) and what is stored (line 169). |
| DIR-T05 | E | 4 | Time not known, so by the `@fast` tag (line 153) and the code: three requests plus clean-up, and no browser. |
| DIR-T06 | A | 4 | DIR-02 is "must", and a form that stores a name or plan other than the one typed (line 201) leaves a wrong record the person may not notice. |
| DIR-T06 | B | 3 | Line 201 compares the stored record exactly and line 198 the row on the page, but nothing checks that no other customer was added or changed. |
| DIR-T06 | C | 3 | Repeats were not known, which caps the level at 3; the code uses a unique name (line 184) and waits for the status to name this customer (line 193). |
| DIR-T06 | D | 3 | The checks show expected against actual, but there are four (lines 193, 195, 198, 201) and the name "is listed" does not cover the stored-record check. |
| DIR-T06 | E | 3 | Time not known, so by the `@fast` tag (line 176) and the code: a form filled by its labels, one click and one read-back request (lines 186-200). |
| DIR-T07 | A | 4 | DIR-04 is "must", and an upgrade that reaches the wrong customer (line 223) changes a stored plan the person may not notice. |
| DIR-T07 | B | 3 | Lines 222-223 check the upgraded row and one other row, but on the page only and with `toContainText`, so it falls short of "nothing else changed". |
| DIR-T07 | C | 3 | Repeats were not known, which caps the level at 3; the code creates both of its customers (lines 216-217) and waits with page assertions. |
| DIR-T07 | D | 3 | Both checks show expected against actual, but the test checks two things, the customer upgraded (line 222) and the other left alone (line 223). |
| DIR-T07 | E | 3 | Time not known, so by the `@fast` tag (line 208) and the code: two set-up requests, one page load and one click on a button found by role and name (line 220). |
| DIR-T08 | A | 4 | DIR-05 is "must", and a removal that takes the wrong customer (line 245) loses a record the person may not notice. |
| DIR-T08 | B | 3 | Lines 244-245 check exact row counts for the removed customer and one other, but on the page only and for one other customer. |
| DIR-T08 | C | 3 | Repeats were not known, which caps the level at 3; the code creates both of its customers (lines 238-239) and waits with page assertions. |
| DIR-T08 | D | 3 | Both checks show expected against actual counts, but the test checks two things, the customer gone (line 244) and the other kept (line 245). |
| DIR-T08 | E | 3 | Time not known, so by the `@fast` tag (line 230) and the code: two set-up requests, one page load and one click on a button found by role and name (line 242). |
| DIR-T09 | A | 1 | DIR-06 is "should" (ceiling 3), and the answer to removing a customer that is not there (line 263) is not something a person meets in ordinary use. |
| DIR-T09 | B | 3 | Line 263 checks the answer itself exactly, status 404, and its own purpose (line 255) says it does not look at what is stored. |
| DIR-T09 | C | 3 | Repeats were not known, which caps the level at 3; the code uses a random id (line 261) and no data of anyone else's. |
| DIR-T09 | D | 4 | One check (line 263) that shows expected 404 against the status received, under a name that states the one rule. |
| DIR-T09 | E | 4 | Time not known, so by the `@fast` tag (line 252) and the code: one request and no browser. |
| DIR-T10 | A | 1 | DIR-08 is "could" (ceiling 2), and sixty customers added one after another (line 282) is a rare limit, like the rubric's own level 1 example. |
| DIR-T10 | B | 3 | Lines 290 and 296 check exactly that every id is new and every name is listed once, but only on the page and, as line 273 says, not the plans. |
| DIR-T10 | C | 3 | Repeats were not known, which caps the level at 3; the code uses unique names (line 283) and waits for the status to name each customer (line 287). |
| DIR-T10 | D | 3 | Each check shows expected against actual, but the loop makes three kinds of check sixty times (lines 287-290) before the listing check (line 296). |
| DIR-T10 | E | 2 | Time not known, so by the `@slow` tag (line 270) and the code: sixty form submissions one at a time (line 282). |
| DIR-T11 | A | 2 | DIR-01 is "must" (ceiling 4), but the test looks only at field names (line 316), so a break here makes the list look wrong and an added field is met by nobody. |
| DIR-T11 | B | 3 | Line 316 checks the exact field names of every customer, which is the thing the test is about, and nothing about their values. |
| DIR-T11 | C | 3 | Repeats were not known, and line 315 leans on at least four customers being there that the test did not create. |
| DIR-T11 | D | 3 | The checks show expected against actual, but there are two (lines 315-316) and the loop does not say which customer failed. |
| DIR-T11 | E | 4 | Time not known, so by the `@fast` tag (line 305) and the code: one request and no browser. |
| DIR-T12 | A | 4 | DIR-03 is "must", and a second customer stored under the same name in other capitals (line 339) is a wrong record the person may not notice. |
| DIR-T12 | B | 3 | Lines 337 and 339 check exactly that the answer is 409 and that the only record of that name in any capitals is the original, but no other customer is looked at. |
| DIR-T12 | C | 3 | Repeats were not known, which caps the level at 3; the code creates its own customer under a unique name (line 331) and uses no page. |
| DIR-T12 | D | 3 | Both checks show expected against actual, but the test checks two things, the refusal (line 337) and what is stored (line 339). |
| DIR-T12 | E | 4 | Time not known, so by the `@fast` tag (line 323) and the code: three requests plus clean-up, and no browser. |
| ORD-2001 | A | 3 | No written requirement; if the page did not show an order's total (line 39) the clerk could not do the main task and would see it. |
| ORD-2001 | B | 3 | Line 39 checks the whole text of the total exactly, "Order total: 120.00", which agrees with the comment on line 38, and checks only that. |
| ORD-2001 | C | 3 | Failed 10 of 10 and again on another day with the same values, but line 37 leans on an order "ord-2001" the test did not create. |
| ORD-2001 | D | 4 | The fact sheet's message shows expected "Order total: 120.00" against received "Order total: 100.00" for a test that checks that one total. |
| ORD-2001 | E | 3 | It never ran to the end, so by steps: sign in by labels, open one order by link, one check (lines 23-31, 39). |
| ORD-2002 | A | 3 | No written requirement; if the page did not show an order's total (line 47) the clerk could not do the main task and would see it. |
| ORD-2002 | B | 3 | Line 47 compares the whole text of the total with "Order total: 37.50", which agrees with the comment on line 45, and checks only that. |
| ORD-2002 | C | 1 | Line 46 reads the text once without waiting, and the fact sheet shows it received "Order total: loading…" after 0.15 s. |
| ORD-2002 | D | 4 | The fact sheet's message shows expected "Order total: 37.50" against received "Order total: loading…" for a test that checks that one total. |
| ORD-2002 | E | 3 | It ran to the end of its code in 0.15 s, through the page in a handful of steps found by label and role (lines 23-31, 46). |
| ORD-2003 | A | 3 | No written requirement; if the page did not show an order's total (line 54) the clerk could not do the main task and would see it. |
| ORD-2003 | B | 3 | Line 54 checks the whole text of the total exactly, "Order total: 67.00", which agrees with the comment on line 53, and checks only that. |
| ORD-2003 | C | 3 | Failed on both attempts and 10 of 10 repeats with the same values, but line 52 leans on an order "ord-2003" the test did not create. |
| ORD-2003 | D | 4 | The fact sheet's message shows expected "Order total: 67.00" against received "Order total: unavailable" for a test that checks that one total. |
| ORD-2003 | E | 3 | It never ran to the end, so by steps: sign in by labels, open one order by link, one check (lines 23-31, 54). |
| ORD-2004 | A | 3 | No written requirement; if the page did not show an order's total (line 61) the clerk could not do the main task and would see it. |
| ORD-2004 | B | 3 | Line 61 checks the whole text of the total exactly, "Order total: 34.60", which agrees with the comment on line 60, and checks only that. |
| ORD-2004 | C | 3 | Failed on both attempts and 10 of 10 repeats with the same values, but line 59 leans on an order "ord-2004" the test did not create. |
| ORD-2004 | D | 4 | The fact sheet's message shows expected "Order total: 34.60" against received "Order total: unavailable" for a test that checks that one total. |
| ORD-2004 | E | 3 | It never ran to the end, so by steps: sign in by labels, open one order by link, one check (lines 23-31, 61). |
| ORD-2005 | A | 3 | No written requirement; if the page did not show an order's total (line 68) the clerk could not do the main task and would see it. |
| ORD-2005 | B | 3 | Line 68 checks the whole text of the total exactly, "Order total: 119.00", and checks only that; the comment on line 67 gives no prices to check the figure against. |
| ORD-2005 | C | 1 | The fact sheet shows it failed, passed on the retry, then failed 3 of 10 repeats with nothing changed. |
| ORD-2005 | D | 4 | The fact sheet's message shows expected "Order total: 119.00" against received "Order total: 0.00" for a test that checks that one total. |
| ORD-2005 | E | 3 | It ran to the end in 0.33 s on the retry, through the page in a handful of steps found by label and role (lines 23-31, 68). |
| ORD-2006 | A | 3 | No written requirement; if the page did not show an order's total (line 75) the clerk could not do the main task and would see it. |
| ORD-2006 | B | 3 | Line 75 checks the whole text of the total exactly, "Order total: 34.00", which agrees with the comment on line 74, and checks only that. |
| ORD-2006 | C | 2 | The fact sheet shows it failed once, passed on the retry, then failed 0 of 10 repeats, as in the rubric's own level 2 example. |
| ORD-2006 | D | 4 | The fact sheet's message shows expected "Order total: 34.00" against received "Order total: loading…" for a test that checks that one total. |
| ORD-2006 | E | 3 | It ran to the end in 0.35 s on the retry, through the page in a handful of steps found by label and role (lines 23-31, 75). |

## Where the rubric was hard to apply

**A. Tests of reading and showing (DIR-T01, DIR-T02, DIR-T11, all six ORD).** Level 4 says "stored, lost or
charged". A wrong plan or a wrong order total that is only *shown* is none of those, yet the person may not
notice it and may act on it, which is the danger level 4 describes. I read level 4 narrowly and gave 3. A scorer
who reads "charged" as covering a wrong total on an order desk would give the ORD tests 4. The rubric does not
say which.

**A. One test, several possible faults (DIR-T03, DIR-T11).** DIR-T03 guards a label (level 2 by the rubric's
own example), a plan option and the button (losing the button is level 3). DIR-T11 would catch a dropped field
(the list breaks, 2 or 3) and an added field (nobody meets it, 1). The rubric does not say whether to score the
worst fault or the mildest. I used "take the lower" loosely and gave both 2. DIR-T02 has the same field-name
check as DIR-T11 but also pins one customer's values, and I gave it 3; that gap of one level between two
near-identical tests is the least defensible thing in the table.

**A. DIR-T09 and DIR-T10 at level 1.** DIR-T10 is close to the rubric's own level 1 example, but if it failed
the consequence would be lost customers, which is level 4 wording; the "could" ceiling of 2 and "no person does
that" pull the other way. DIR-T09 could be 2 if two clerks removing the same customer counts as ordinary use.

**B. "Nothing else changed" has no threshold (DIR-T05, DIR-T07, DIR-T08, DIR-T12).** DIR-T07 and DIR-T08 look
at exactly one other customer, on the page only. DIR-T05 and DIR-T12 check that the original record is unchanged
but no other customer. Each of these does part of what level 4 asks. The rubric's level 4 example checks two
other things; it does not say whether one is enough, or whether the page counts when the store is not read. I
gave 3 to all four under "take the lower". All four could be argued as 4.

**B. Is the page the outcome or a sign of it? (DIR-T07, DIR-T08, DIR-T10).** The rubric's level 3 example says
"shows as lent", which treats what the page shows as the outcome. Line 199 of the code says the page could
differ from what is stored. If the page counts only as a sign, these three drop to 2. The application's code is
not in the folder, so I could not see whether the page re-reads stored data after a change.

**B. `toContainText` is not "exactly" (DIR-T01, DIR-T06 line 198, DIR-T07).** I treated a row containing the
plan word as an exact enough check of the plan. Strictly it is not.

**B. The wrong-expected-value rule could not be applied to the ORD tests.** ORD-2001 fails every time, including
with nothing arranged, expecting 120.00 and receiving 100.00. Either the application is wrong or the test's
expectation is. The code comment (line 38) makes the arithmetic come to 120.00, so I did not apply the level 1
rule, but a comment in the test is the test vouching for itself. What the order really holds is not in the
folder. The same goes for ORD-2005, where the comment gives no prices at all; I relied on it having passed on
the retry. If ORD-2001's expectation is in fact wrong, its B is 1.

**B and C. Faulted-copy results went unused.** DIR-T07 and DIR-T12 failed against the faulted copy and the
other ten passed. "Score the check as written" told me to ignore this, and without knowing what the faults were
it proves nothing about the ten that passed. It is the only direct evidence of catching power on the sheet and
the rubric gives it no place.

**C. The cap makes all twelve DIR tests level 3.** With repeats not known, the criterion cannot tell DIR-T04
(own data, no page) from DIR-T02 (a hard-coded "seed-2"). The scores are the same; only the reasons differ.

**C. Steady failure under arranged conditions (ORD-2001, 2003, 2004, 2002).** The repeats were made straight
after a run "under conditions arranged by a script" that the sheet does not describe. I could not tell whether
those conditions still held for the repeats, so "nothing changed" is partly taken on trust. Only ORD-2001 was
rerun with nothing arranged, and only once. ORD-2002 failed 10 of 10, which is steady, but level 1 also names
"checks before the page is ready" and line 46 does exactly that, so I gave 1; the two halves of the rubric point
in opposite directions for this test. Likewise ORD-2006's single failure happened under the arranged conditions,
so calling it "different results with nothing changed" is an assumption.

**C. Level 3 versus 4 for the ORD tests.** None creates its own order, so 4 was out. That was easy, but it
means a test failing ten of ten gets the same C as most passing DIR tests, which the rubric intends but which
reads oddly.

**D. What counts as "one thing".** I took it to mean one rule, and counted a test as checking several things
when it had separate assertions for separable faults (refused *and* not stored; changed *and* no other). On
that reading only DIR-T04 and DIR-T09 reach 4 among the DIR tests. A scorer who counts "refused and not stored"
as one rule, because the test's name states it as one, would give 4 to DIR-T05, T07, T08 and T12.

**D. The ORD tests at 4.** Their messages show expected against received, and each test has one check of its
own, so level 4 fits the wording. But "received: unavailable" or "loading…" names what broke without saying
why, and the helpers add two more assertions (lines 26 and 31) that could fail under the same test name with a
level 2 style message. I scored the failure the fact sheet shows. I am least sure of ORD-2002, whose message
is true but points at the application when line 46 is the likelier cause.

**D. DIR-T03 line 124 and 126.** If the label or button were missing these would fail by timing out on an
element not found, which is closer to level 2 than to expected-against-actual. I scored 3 on the strength of
line 125.

**E. Support code.** Every ORD test runs an automatic fixture of about 460 lines (`support/triage-evidence.ts`)
that traces, redacts, calls git and reads a server log. It needs `./zip`, which is not in the folder. I did
not count it as "something beyond the application that someone must keep working", since it is part of the
suite, but it is real upkeep and the rubric has no place for it. The ORD tests also find the total by test id
(lines 26, 39), which is neither "label or role" nor clearly fragile; I left them at 3.

**E. Time.** No DIR test has a time, so E rests on a tag the test's author wrote. For ORD-2001, 2003 and 2004
no attempt ever ran to the end, so I counted steps and assumed they would take about as long as ORD-2005 and
2006 did when they passed.

**Missing from the folder.** The application code for both applications, the requirement texts behind DIR-01
to DIR-08 (only their importance is on the sheet), what the two planted faults were, what the arranged
conditions were, and `support/zip`. The comment at line 13 of `triage.spec.ts` names a file of causes outside
the folder; I did not look for it.
