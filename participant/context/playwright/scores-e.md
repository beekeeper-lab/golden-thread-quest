# Third round: first scoring of the eighteen tests (scorer E)

**This header was added by the assistant. Everything below the line is the scorer's own file, unchanged.**
Its fingerprint when it came back, before it was opened or compared: `d04ff30af6e5fcc8`.

**Why there is a third round.** After the first two rounds the rubric was revised in four places. This round
scores the revised rubric once, to see whether the changes did what they were expected to do. The rubric this
scorer was given is `value-rubric-v2-as-scored.md`: version 2 with different heading lines, without its list of
changes, which names tests, and with the second round's rule 3.

**Who scored.** A fresh AI session, started for this and nothing else. It is not a person.

**How it was kept blind.**

- It was started at the same moment as scorer F, in a folder of its own. Scorer F's scoring did not exist yet.
- Its folder held five things: the rubric, the fact sheet, the two test files and one helper file. Every
  file had the same fingerprint as in scorer F's folder. It held no scores from any round.
- It was not told what had changed, and no other scoring was in its folder. It could tell that there was
  another scorer, that this was a third round and that the rubric had been revised: the rubric it was given is
  headed "Version 2x" and says "as it was given to both scorers of the third round", and the fact sheet says
  "Both scorers were given this same sheet". An earlier form of this header said it was not told. That was
  wrong.
- It was not shown what the changes were expected to do: `logs/round-3-predictions.txt`.
- It was given the same instructions as every other scorer, word for word: `logs/scorer-instructions.txt`.
- It saw none of the conversation in which the rubric was written or revised.

**What its folder gave away.** Found afterwards by an independent reading; no reason this scorer wrote shows
use of any of it.

- The test file `triage.spec.ts` says its tests fail under conditions a script arranges, and names a file
  that holds the causes. That file was not in the folder.
- The test file `inventoried.spec.ts` carries a risk tag on each test and says an earlier value score was
  worked out from it. Its notes on each test say what the test looks at.
- Some of the rubric's examples closely resemble a scored test. See the end of `value-rubric.md`.

**What this cannot show.** It was told to work only from its folder. Nothing locked it in.
All six scorers are sessions of the same AI model, so they are not as independent as six people.

---

# Scores

| Test | Criterion | Level | Reason |
|---|---|---|---|
| DIR-T01 | A | 4 | DIR-01 is "must", and a customer left out of the list or shown with the wrong plan (lines 86-87) is wrong information a person would act on without noticing. |
| DIR-T01 | B | 3 | Between 2 and 3: the rule is about what the page shows and lines 86-87 check the row and its plan on the page, though only by "contains" and for one starting customer. |
| DIR-T01 | C | 3 | Repeats were not known, and line 86 leans on the starting customer "Asha Verma" being there with plan plus. |
| DIR-T01 | D | 3 | Lines 86 and 87 are two checks (the row is there; its plan), each failing with expected against received. |
| DIR-T01 | E | 3 | Time not known, so by the `@fast` tag and the steps: one page load and two checks, found by role (line 68). |
| DIR-T02 | A | 4 | Between 3 and 4: DIR-01 is "must", and line 106 guards a customer being returned with a wrong name or plan, which would be shown as if right. |
| DIR-T02 | B | 3 | Line 106 compares one starting customer whole and exactly and line 107 the field names of every customer, but it is a read, so there is no "nothing else changed" to check. |
| DIR-T02 | C | 3 | Repeats were not known, and line 106 leans on the starting customer "seed-2" Bo Lindqvist being unchanged. |
| DIR-T02 | D | 3 | Three checks (status line 104, one record line 106, field names line 107), and the line 107 failure would not say which customer. |
| DIR-T02 | E | 4 | Time not known, so by the `@fast` tag and the steps: one request at line 102 and no browser. |
| DIR-T03 | A | 3 | Between 2 and 3: DIR-07 is "should" so 3 is the ceiling, and a missing "Add customer" button (line 126) stops adding altogether, while a missing label alone would be 2. |
| DIR-T03 | B | 3 | The rule is about what the page shows, and lines 124-126 check the label, the exact two options and the button on the page. |
| DIR-T03 | C | 3 | Repeats were not known, so no higher than 3; the code needs no data and the checks at lines 124-126 wait for the page. |
| DIR-T03 | D | 3 | Between 2 and 3: three separate checks (lines 124, 125, 126), of which only line 125 gives values to compare and the other two give a state that was not reached. |
| DIR-T03 | E | 3 | Time not known, so by the `@fast` tag and the steps: one page load and three checks, found by label and role. |
| DIR-T04 | A | 4 | DIR-02 is "must", and a name or plan stored other than the one sent is wrong data kept with nothing looking amiss. |
| DIR-T04 | B | 3 | Line 146 compares the stored record whole (id, name, plan) with what was sent, but no other record is compared. |
| DIR-T04 | C | 3 | Repeats were not known, so no higher than 3; it makes its own customer with a unique name (lines 42-45) and cleans it up. |
| DIR-T04 | D | 3 | Between 3 and 4: line 146 is the only check in the test body and shows expected against received, but the creation itself is also checked by the status check at line 46, which can fail on its own. |
| DIR-T04 | E | 4 | Time not known, so by the `@fast` tag and the steps: two requests (lines 45 and 145) and no browser. |
| DIR-T05 | A | 4 | DIR-03 is "must", and a second customer stored under a name already in use is wrong data kept that nobody is told about. |
| DIR-T05 | B | 3 | Between 3 and 4: line 167 checks the refusal exactly and line 169 that the only record of that name is the original, whole, but no record of another name is compared, so a duplicate stored under an altered name would pass. |
| DIR-T05 | C | 3 | Repeats were not known, so no higher than 3; it makes its own customer (line 161) and adopts a wrongly created one for clean-up (line 165). |
| DIR-T05 | D | 3 | Two checks, the refusal at line 167 and what is stored at line 169, which the rubric counts as two things even though the name states them as one rule. |
| DIR-T05 | E | 4 | Time not known, so by the `@fast` tag and the steps: three requests and no browser. |
| DIR-T06 | A | 4 | DIR-02 is "must", and the form sending a name or plan other than the one typed and chosen stores wrong data that looks right. |
| DIR-T06 | B | 3 | Line 201 compares the stored record whole with what was typed and chosen, as well as the page at line 198, but no other record is compared. |
| DIR-T06 | C | 3 | Repeats were not known, so no higher than 3; it uses a unique name (line 184) and waits for the page to name this customer (line 193) before reading the id. |
| DIR-T06 | D | 3 | Four checks (lines 193, 195, 198, 201), each with expected against received, so a failure has to be traced to one of the four. |
| DIR-T06 | E | 3 | Time not known, so by the `@fast` tag and the steps: fill, choose, press and check through the page by label and role (lines 187-189), plus one request. |
| DIR-T07 | A | 4 | DIR-04 is "must", and an upgrade reaching the wrong customer or more than one changes plans wrongly with nothing looking amiss. |
| DIR-T07 | B | 2 | The rule is about a plan being changed, and lines 222-223 look at the page alone, never at what is stored. |
| DIR-T07 | C | 3 | Repeats were not known, so no higher than 3; it makes both its customers (lines 216-217) and the checks wait for the page. |
| DIR-T07 | D | 3 | Two checks, the upgraded customer at line 222 and the other customer at line 223, each showing expected text against received. |
| DIR-T07 | E | 3 | Time not known, so by the `@fast` tag and the steps: two set-up requests, one page load, one press found by role (line 220) and two checks. |
| DIR-T08 | A | 4 | DIR-05 is "must", and a removal taking the wrong customer or more than one loses data. |
| DIR-T08 | B | 2 | The rule is about a customer being removed, and lines 244-245 count rows on the page alone, never reading what is stored. |
| DIR-T08 | C | 3 | Repeats were not known, so no higher than 3; it makes both its customers (lines 238-239) and the checks wait for the page. |
| DIR-T08 | D | 3 | Two checks, the removed row at line 244 and the other row at line 245, each showing an expected count against the received one. |
| DIR-T08 | E | 3 | Time not known, so by the `@fast` tag and the steps: two set-up requests, one page load, one press found by role (line 242) and two checks. |
| DIR-T09 | A | 1 | Between 1 and 2: DIR-06 is "should", and removing a customer that is not there (line 261) is not something a person meets in ordinary use of the page, with nothing wrong kept if it were answered otherwise. |
| DIR-T09 | B | 3 | The rule is about the answer, and line 263 checks the status exactly as 404, but nothing checks that no customer was removed. |
| DIR-T09 | C | 3 | Repeats were not known, so no higher than 3; the code depends on nothing but a fresh random id (line 261). |
| DIR-T09 | D | 4 | One check at line 263, failing with expected 404 against the received status, under a name that states the rule. |
| DIR-T09 | E | 4 | Time not known, so by the `@fast` tag and the steps: one request at line 261 and no browser. |
| DIR-T10 | A | 2 | Between 1 and 2: DIR-08 is "could" so 2 is the ceiling, and although sixty in quick succession is unusual, adding customers one after another is ordinary work and what is guarded is customers being lost. |
| DIR-T10 | B | 2 | The rule is about sixty customers being stored, and the checks at lines 287-296 read the page's message, its id attribute and its rows, never what is stored. |
| DIR-T10 | C | 3 | Repeats were not known, so no higher than 3; it uses unique names (line 283) and waits for the page to name each customer (line 287) before reading its id. |
| DIR-T10 | D | 3 | Several kinds of check repeated sixty times (lines 287, 289, 290, 296), each with expected against received, so a failure has to be traced to a kind and a customer. |
| DIR-T10 | E | 2 | Time not known, so by the `@slow` tag and the steps: sixty customers added through the form one at a time (lines 282-294). |
| DIR-T11 | A | 3 | Between 3 and 4: DIR-01 is "must", but what lines 315-316 guard is fields or customers missing from the list, which a person would see as a broken list rather than be misled by. |
| DIR-T11 | B | 3 | Between 2 and 3: line 316 checks the field names of every customer exactly, which is the rule in the test's name, but no value is checked and line 315 only asks for four or more. |
| DIR-T11 | C | 3 | Repeats were not known, and line 315 leans on at least four customers being there already. |
| DIR-T11 | D | 3 | Two checks (the count at line 315, the field names at line 316), and the line 316 failure would not say which customer. |
| DIR-T11 | E | 4 | Time not known, so by the `@fast` tag and the steps: one request at line 313 and no browser. |
| DIR-T12 | A | 4 | DIR-03 is "must", and a second customer stored under the same name in other capitals is a duplicate kept that nobody is told about. |
| DIR-T12 | B | 3 | Between 3 and 4: line 337 checks the refusal exactly and line 339 that the only record of that name in any capitals is the original, whole, but no record of another name is compared. |
| DIR-T12 | C | 3 | Repeats were not known, so no higher than 3; it makes its own customer (line 331) and adopts a wrongly created one for clean-up (line 335). |
| DIR-T12 | D | 3 | Two checks, the refusal at line 337 and what is stored at line 339, which the rubric counts as two things even though the name states them as one rule. |
| DIR-T12 | E | 4 | Time not known, so by the `@fast` tag and the steps: three requests and no browser. |
| ORD-2001 | A | 4 | No written requirement; a wrong order total shown as if right (the fact sheet has 100.00 received for 120.00 expected) is something a person would act on. |
| ORD-2001 | B | 3 | The rule is about what the page shows, and line 39 checks the total's text exactly, and only that; the expected 120.00 agrees with the sum in the comment at line 38. |
| ORD-2001 | C | 3 | Failed on both attempts, 10 of 10 repeats and again on another day, so it is steady, but line 37 leans on order ord-2001 already being in the application. |
| ORD-2001 | D | 4 | Between 3 and 4: the recorded failure is expected "Order total: 120.00" against received "Order total: 100.00" from the one check at line 39, though the helpers' own checks at lines 26 and 31 could also fail. |
| ORD-2001 | E | 3 | It has never run to the end, so by the steps: sign in, open one order and one check through the page, found by label and role (lines 23-30) and a test id. |
| ORD-2002 | A | 4 | No written requirement; a wrong order total shown as if right is something a person would act on. |
| ORD-2002 | B | 3 | The rule is about what the page shows, and line 47 compares the total's text exactly, and only that; the expected 37.50 agrees with the sum in the comment at line 45. |
| ORD-2002 | C | 1 | Between 1 and 3: it failed the same way 10 of 10, but line 46 reads the text once without waiting and the fact sheet shows it received "Order total: loading…" after 0.15 s, so it checks before the page is ready. |
| ORD-2002 | D | 4 | Between 3 and 4: the recorded failure is expected "Order total: 37.50" against received "Order total: loading…" from the one check at line 47, though the helpers' own checks at lines 26 and 31 could also fail. |
| ORD-2002 | E | 3 | It has never run to the end, so by the steps: sign in, open one order and one check through the page, found by label and role and a test id. |
| ORD-2003 | A | 4 | No written requirement; a wrong order total shown as if right is something a person would act on. |
| ORD-2003 | B | 3 | The rule is about what the page shows, and line 54 checks the total's text exactly, and only that; the expected 67.00 agrees with the sum in the comment at line 53. |
| ORD-2003 | C | 3 | Failed on both attempts and 10 of 10 repeats, so it is steady, but line 52 leans on order ord-2003 already being in the application. |
| ORD-2003 | D | 4 | Between 3 and 4: the recorded failure is expected "Order total: 67.00" against received "Order total: unavailable" from the one check at line 54, though the helpers' own checks at lines 26 and 31 could also fail. |
| ORD-2003 | E | 3 | It has never run to the end, so by the steps: sign in, open one order and one check through the page, found by label and role and a test id. |
| ORD-2004 | A | 4 | No written requirement; a wrong order total shown as if right is something a person would act on. |
| ORD-2004 | B | 3 | The rule is about what the page shows, and line 61 checks the total's text exactly, and only that; the expected 34.60 agrees with the sum in the comment at line 60. |
| ORD-2004 | C | 3 | Failed on both attempts and 10 of 10 repeats, so it is steady, but line 59 leans on order ord-2004 already being in the application. |
| ORD-2004 | D | 4 | Between 3 and 4: the recorded failure is expected "Order total: 34.60" against received "Order total: unavailable" from the one check at line 61, though the helpers' own checks at lines 26 and 31 could also fail. |
| ORD-2004 | E | 3 | It has never run to the end, so by the steps: sign in, open one order and one check through the page, found by label and role and a test id. |
| ORD-2005 | A | 4 | No written requirement; a wrong order total shown as if right (the fact sheet has 0.00 received for 119.00 expected) is something a person would act on. |
| ORD-2005 | B | 3 | The rule is about what the page shows, and line 68 checks the total's text exactly, and only that; the comment at line 67 gives no sum to check 119.00 against, but the retry passed with it. |
| ORD-2005 | C | 1 | It failed, then passed on the retry, then failed 3 of 10 repeats, which is different results often. |
| ORD-2005 | D | 4 | Between 3 and 4: the recorded failure is expected "Order total: 119.00" against received "Order total: 0.00" from the one check at line 68, though the helpers' own checks at lines 26 and 31 could also fail. |
| ORD-2005 | E | 3 | The retry ran to the end in 0.33 s, working through the page in a handful of steps found by label and role and a test id. |
| ORD-2006 | A | 4 | No written requirement; a wrong order total shown as if right is something a person would act on. |
| ORD-2006 | B | 3 | The rule is about what the page shows, and line 75 checks the total's text exactly, and only that; the expected 34.00 agrees with the sum in the comment at line 74. |
| ORD-2006 | C | 2 | It failed once, passed on the retry, then failed 0 of 10 repeats, which is a different result only once. |
| ORD-2006 | D | 4 | Between 3 and 4: the recorded failure is expected "Order total: 34.00" against received "Order total: loading…" from the one check at line 75, though the helpers' own checks at lines 26 and 31 could also fail. |
| ORD-2006 | E | 3 | The retry ran to the end in 0.35 s, working through the page in a handful of steps found by label and role and a test id. |

## Where the rubric was hard to apply

**A, for tests of the data interface (DIR-T02, T04, T05, T09, T11, T12).** The question asks about "a person using
the application". A data interface has no person in front of it. I scored by what a person would meet on the page
if the interface went wrong, which is a guess: the application's code is not in this folder, so I do not know that
the page reads from this interface. DIR-T02 (4) and DIR-T11 (3) differ only because T02 also checks one customer's
values. Another scorer could reasonably give both the same level.

**A, DIR-T09 and DIR-T10.** T09 could be 1 or 2. I chose 1 because I could see no way to meet it through the page
in ordinary use, but I could not read the requirement DIR-06 itself, only its importance. T10 is close to the
rubric's own level 1 example (500 books in a minute). I chose 2 because the harm guarded is lost customers and sixty
is not absurd, but the ceiling of 2 hides the real question. The requirements' wording was not in the folder.

**A, DIR-T03.** One test checks three things of different weight: a label (the rubric's level 2 example), a choice of
plans, and the button (level 3 if missing). I scored the heaviest. The rubric does not say whether to score the
heaviest or the typical thing a test guards.

**B, level 4 for reads and for refusals.** Level 4 is written for a change to one record. For a read (T01, T02, T03,
T11, all six ORD tests) "nothing else changed" has no meaning, so 3 is the most these can get, however good they are.
For a refusal (T05, T12) there is no changed record, so "the other fields of the record that was changed" is empty.
The tests do compare the original record whole. I gave 3 because no record of a different name is compared, but 4 is
defensible, and I marked both.

**B, DIR-T04 and T06: stored where?** Both read "what is stored" back through the same data interface. I took that as
"what the application holds". If the interface could answer differently from the store, these are a sign and not the
thing. Nothing here lets me tell.

**B, DIR-T07 and T08.** The "where the outcome lives" rule makes these 2 plainly. But T07 is one of only two tests
that failed against the faulted copy. A check scored as weak caught a planted fault, and several scored 3 did not. I
followed the rule. It may be worth asking whether the rule undervalues a page check made after the page has redrawn
from the application's answer.

**B, DIR-T11.** Its purpose note (line 308) says it catches "returning a starting customer wrongly". Its code checks
no value at all. I scored the code against the test's name, not the note. It is between 2 and 3: field names are the
outcome the name states, but an interface returning every name empty would pass.

**B, "the test's own expected value is wrong".** I could not check any expected value against the application,
because the application's code and data are not in this folder. For the ORD tests I checked each against the sum in
its own comment, and all that give a sum agree. ORD-2001 is the one that worries me: it fails every time, even on
another day with nothing arranged, and receives 100.00, which is exactly the 8 widgets without the toolkit. Either
the application is wrong, or the test's comment and expected value are both wrong about what the order holds. If the
second, B is 1, not 3. ORD-2005's comment gives no sum, so I leaned on the retry having passed. The seed values in
T01 and T02 I took on trust because the run passed.

**C, the ceiling of 3 flattens the directory tests.** All twelve are 3 because repeats were not known. Tests that make
and clean up their own data (T04 to T10, T12) and tests that lean on starting customers (T01, T02, T11) get the same
level for different reasons. The score does not tell them apart.

**C, ORD-2002.** Two clauses of the rubric disagree. It gave the same result every time (level 3 or 4), and it checks
before the page is ready (level 1). I chose 1 because the code at line 46 has no wait and the received value was
"loading…". Its steadiness looks like an accident of timing.

**C, "with nothing changed" for the ORD tests.** The fact sheet says the run was made under arranged conditions and
does not say what they were, or whether they still held during the ten repeats. I treated the repeats as "nothing
changed". If the arranged conditions themselves vary between runs, ORD-2005 and ORD-2006 are being marked down for
the arrangement, not for the test.

**C, level 4 and "sets up its own data" for the ORD tests.** Each opens an order that is already in the application.
I read that as leaning on something outside the test, so 3 at most for 2001, 2003 and 2004. If starting data that
ships with the application counts as the application, they would be 4.

**D, helper checks.** Every ORD test makes one check of its own but calls helpers with checks at lines 26 and 31. Read
strictly, "only one check that could fail on its own" makes them all 3. I chose 4, since those two guard the way in,
not the rule, and marked every one "Between 3 and 4". For DIR-T04 I went the other way (3), because the helper's
status check at line 46 is a check of the very creation the test is about. That is a judgement another scorer may not
share, and the rubric gives no rule for checks inside helpers or fixtures. The clean-up check at line 62 is the same
question again for every test that uses `own`. I did not count it.

**D, checks whose failure has no values.** `toBeEditable` and `toBeEnabled` (T03) fail with a state, not a pair of
values. That sits between level 2 and level 3, and the rubric's levels do not describe it.

**D, the ORD names.** "order ord-2001 shows its total" names the order and the thing, so I accepted it for level 4.
All six names are the same sentence with a different number, and none says what the total should be.

**E, time for the directory tests.** With no times, `@fast` and a count of steps is all there is. The API tests are 4
and the page tests 3 almost by definition, so E mostly restates the test's layer tag.

**E, the ORD tests' evidence fixture.** Every ORD test runs inside the fixture in `support/triage-evidence.ts`, which
traces every run and reads a server log. I treated that as how the suite is set up, not as a cost of the test. If it
counts, all six are dearer than 3 suggests. Also, 2001 to 2004 have never run to the end, so their 3 rests on step
count alone.

**Missing from the folder.** The requirements' wording (only identifiers and importance are on the fact sheet), the
application's code and starting data, the two planted faults, and the conditions arranged for the ORD run. Each would
have settled at least one of the doubts above.
