# Third round: second scoring of the eighteen tests (scorer F)

**This header was added by the assistant. Everything below the line is the scorer's own file, unchanged.**
Its fingerprint when it came back, before it was opened or compared: `259fac4474ea08a0`.

**Why there is a third round.** After the first two rounds the rubric was revised in four places. This round
scores the revised rubric once, to see whether the changes did what they were expected to do. The rubric this
scorer was given is `value-rubric-v2-as-scored.md`: version 2 with different heading lines, without its list of
changes, which names tests, and with the second round's rule 3.

**Who scored.** A fresh AI session, started for this and nothing else. It is not a person.

**How it was kept blind.**

- It was started at the same moment as scorer E, in a folder of its own. Scorer E's scoring did not exist yet.
- Its folder held five things: the rubric, the fact sheet, the two test files and one helper file. Every
  file had the same fingerprint as in scorer E's folder. It held no scores from any round.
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
| DIR-T01 | A | 4 | DIR-01 is a "must", and a customer left out or shown with the wrong plan (purpose, line 79) is wrong data shown as if it were right. |
| DIR-T01 | B | 3 | Between 2 and 3: the rule is about what the page shows so the page is the outcome, but line 87 uses toContainText("plus") on the whole row rather than an exact plan cell, and only one starting customer is looked at. |
| DIR-T01 | C | 3 | Repeats were not known, and lines 86-87 lean on the starting customer "Asha Verma" being there with plan plus, which the test does not set up. |
| DIR-T01 | D | 3 | Lines 86 and 87 are two checks (the row is there; it holds "plus"), each of which would show expected against actual. |
| DIR-T01 | E | 3 | Time taken not known; tagged @fast, and the code is one page load and two checks found by role (lines 84-87). |
| DIR-T02 | A | 4 | Between 3 and 4: DIR-01 is a "must", and a starting customer returned wrongly (purpose, line 97) is wrong data handed on as if right, though a dropped field would more likely be seen. |
| DIR-T02 | B | 3 | Line 106 compares one starting record whole and line 107 the exact field names of every record, but the values of the other records are not compared. |
| DIR-T02 | C | 3 | Repeats were not known, and line 106 leans on the starting customer seed-2 "Bo Lindqvist" being as it was. |
| DIR-T02 | D | 3 | Three checks could fail on their own (status line 104, record line 106, field names line 107), and the line 107 failure would not say which customer. |
| DIR-T02 | E | 4 | Time taken not known; tagged @fast, and the code is one request with no browser (line 102). |
| DIR-T03 | A | 3 | Between 2 and 3: DIR-07 is a "should" so 3 is the ceiling, and line 126 checks the button is there and enabled, without which nobody can add a customer, while a lost label alone would be a 2. |
| DIR-T03 | B | 3 | The rule is about what the page shows, and lines 124-126 check the name field is editable, the options are exactly "basic" and "plus", and the button is enabled. |
| DIR-T03 | C | 3 | Repeats were not known so 3 is the most allowed; the code needs no data and uses waiting checks (lines 124-126). |
| DIR-T03 | D | 3 | Three separate checks (lines 124, 125, 126) sit under one name, so a failure has to be traced to one of the three. |
| DIR-T03 | E | 3 | Time taken not known; tagged @fast, one page load and three checks found by label and role. |
| DIR-T04 | A | 4 | DIR-02 is a "must", and a name or plan stored other than the one sent (purpose, line 138) is wrong data kept without anyone noticing. |
| DIR-T04 | B | 3 | Line 146 compares the stored record whole (id, name, plan) as read back from the data interface, but no other record is looked at. |
| DIR-T04 | C | 3 | Repeats were not known so 3 is the most allowed; the test makes its own customer under a unique name (line 143) and has no page to wait for. |
| DIR-T04 | D | 4 | Between 3 and 4: the body has the one check at line 146, which would show the expected record against the stored one under a name that states the rule, though the helper's status check at line 46 could also fail. |
| DIR-T04 | E | 4 | Time taken not known; tagged @fast, and the code is two requests plus clean-up with no browser (lines 143-145). |
| DIR-T05 | A | 4 | DIR-03 is a "must", and a second customer stored under a name in use (purpose, line 156) is wrong data kept. |
| DIR-T05 | B | 3 | Between 3 and 4: line 167 checks the refusal exactly and line 169 that the only stored record of that name is the first one, whole, but no unrelated record is compared. |
| DIR-T05 | C | 3 | Repeats were not known so 3 is the most allowed; the test makes its own customer (line 161) and adopts a wrongly made one for clean-up (line 165). |
| DIR-T05 | D | 3 | Two checks could fail on their own, the status at line 167 and the stored list at line 169, both with expected against actual. |
| DIR-T05 | E | 4 | Time taken not known; tagged @fast, three requests and no browser (lines 161-168). |
| DIR-T06 | A | 4 | DIR-02 is a "must", and a form sending a name or plan other than the one typed (purpose, line 179) stores wrong data. |
| DIR-T06 | B | 3 | Line 201 compares the stored record whole as well as the page (lines 193, 198), but no other record is looked at. |
| DIR-T06 | C | 3 | Repeats were not known so 3 is the most allowed; the test uses a unique name (line 184) and waits for the status to name this customer (line 193) before reading the id. |
| DIR-T06 | D | 3 | Four checks could fail on their own (lines 193, 195, 198, 201), and the name "is listed" covers only one of them. |
| DIR-T06 | E | 3 | Time taken not known; tagged @fast, a form filled by its labels in a handful of steps (lines 186-189) and one request. |
| DIR-T07 | A | 4 | DIR-04 is a "must", and an upgrade reaching the wrong customer or more than one (purpose, line 211) changes stored plans without anyone noticing. |
| DIR-T07 | B | 2 | The rule is about something being changed, and lines 222-223 look at the page alone ("on the page only", line 211), with toContainText on a whole row. |
| DIR-T07 | C | 3 | Repeats were not known so 3 is the most allowed; the test makes both its customers (lines 216-217) and uses waiting checks. |
| DIR-T07 | D | 3 | Two checks (lines 222 and 223), one for the customer upgraded and one for the other, each with expected against actual. |
| DIR-T07 | E | 3 | Time taken not known; tagged @fast, one page load, one click found by role and two checks. |
| DIR-T08 | A | 4 | DIR-05 is a "must", and a removal taking the wrong customer or more than one (purpose, line 233) is data lost. |
| DIR-T08 | B | 2 | The rule is about something being removed, and lines 244-245 count rows on the page alone, never reading what is stored. |
| DIR-T08 | C | 3 | Repeats were not known so 3 is the most allowed; the test makes both its customers (lines 238-239) and waits for the row to go (line 244). |
| DIR-T08 | D | 3 | Two checks (lines 244 and 245), each a row count with expected against actual. |
| DIR-T08 | E | 3 | Time taken not known; tagged @fast, one page load, one click found by role and two checks. |
| DIR-T09 | A | 1 | Between 1 and 2: DIR-06 is a "should", and removing a customer that is not there (line 261) is not something a person meets in ordinary use of the page. |
| DIR-T09 | B | 3 | The rule is about the answer, and line 263 checks the status is exactly 404, but nothing else (purpose, line 255: "the answer only"). |
| DIR-T09 | C | 3 | Repeats were not known so 3 is the most allowed; the code uses a fresh random id (line 261) and depends on no data. |
| DIR-T09 | D | 4 | One check only (line 263), which would show expected 404 against the status received, under a name that states the rule. |
| DIR-T09 | E | 4 | Time taken not known; tagged @fast, one request and no browser. |
| DIR-T10 | A | 2 | Between 1 and 2: DIR-08 is a "could" so 2 is the ceiling, and lost customers would matter though sixty in quick succession is unusual use. |
| DIR-T10 | B | 2 | Between 2 and 3: the purpose (line 273) is customers being lost, which is about what is stored, and lines 287-296 look at the page and the id the page reports, never at what is stored, nor at plans. |
| DIR-T10 | C | 3 | Repeats were not known so 3 is the most allowed; every name is unique (line 283) and the test waits for the status to name each customer (line 287). |
| DIR-T10 | D | 3 | The loop makes some 240 checks (lines 287-296) under one name, each with expected against actual. |
| DIR-T10 | E | 2 | Time taken not known; tagged @slow, and the loop at line 282 submits the form sixty times one at a time. |
| DIR-T11 | A | 3 | Between 3 and 4: DIR-01 is a "must", but this test checks only the field names (line 316), and a dropped field would be seen on the page rather than taken as right. |
| DIR-T11 | B | 3 | Between 2 and 3: line 316 checks the field names of every record exactly, which is the rule in the test's name, but no value is checked and line 315 asks only for four or more. |
| DIR-T11 | C | 3 | Repeats were not known, and line 315 leans on at least four customers being there, which the test does not make. |
| DIR-T11 | D | 3 | Two checks (lines 315 and 316), and a line 316 failure would show the field names without saying which customer. |
| DIR-T11 | E | 4 | Time taken not known; tagged @fast, one request and no browser (line 313). |
| DIR-T12 | A | 4 | DIR-03 is a "must", and a second customer stored under the same name in other capitals (purpose, line 326) is wrong data kept. |
| DIR-T12 | B | 3 | Between 3 and 4: line 337 checks the refusal exactly and line 339 that the only stored record of that name in any capitals is the first, whole, but no unrelated record is compared. |
| DIR-T12 | C | 3 | Repeats were not known so 3 is the most allowed; the test makes its own customer (line 331) and adopts a wrongly made one for clean-up (line 335). |
| DIR-T12 | D | 3 | Two checks could fail on their own, the status at line 337 and the stored list at line 339. |
| DIR-T12 | E | 4 | Time taken not known; tagged @fast, three requests and no browser. |
| ORD-2001 | A | 4 | No written requirement; a wrong order total shown as if right (received "Order total: 100.00") is something a person may act on. |
| ORD-2001 | B | 3 | The rule is about what the page shows, and line 38 checks the exact text "Order total: 120.00", which agrees with the comment at line 37 (8 x 12.50 + 20.00), and nothing else. |
| ORD-2001 | C | 3 | Failed 10 of 10 and again on another day with the same values, which is steady, but the code leans on order ord-2001 already being there (line 36). |
| ORD-2001 | D | 4 | Between 3 and 4: the recorded failure shows expected "Order total: 120.00" against received "Order total: 100.00" from the one check in the body (line 38), though the helpers' checks at lines 26 and 31 could also fail. |
| ORD-2001 | E | 3 | It has never run to the end, so by the steps: sign in by labels, one link, one check (lines 19-38), a handful through the page. |
| ORD-2002 | A | 4 | No written requirement; the test guards the total an order shows, and a wrong total shown as right may be acted on. |
| ORD-2002 | B | 3 | The rule is about what the page shows, and line 46 compares the text exactly with "Order total: 37.50", which agrees with the comment at line 44, and nothing else. |
| ORD-2002 | C | 1 | Line 45 reads textContent() once with no waiting, and the fact sheet shows it received "Order total: loading…" after 0.15 s: it checks before the page is ready, though it failed 10 of 10. |
| ORD-2002 | D | 4 | Between 3 and 4: the recorded failure shows expected "Order total: 37.50" against received "Order total: loading…" from the one check in the body (line 46), though the helpers' checks could also fail. |
| ORD-2002 | E | 3 | It has never run to the end, so by the steps: sign in by labels, one link, one read, one check, a handful through the page. |
| ORD-2003 | A | 4 | No written requirement; the test guards the total an order shows, and a wrong total shown as right may be acted on. |
| ORD-2003 | B | 3 | The rule is about what the page shows, and line 53 checks the exact text "Order total: 67.00", which agrees with the comment at line 52 (8 x 7.25 + 2 x 4.50), and nothing else. |
| ORD-2003 | C | 3 | Failed on both attempts and 10 of 10 with the same values, which is steady, but the code leans on order ord-2003 already being there. |
| ORD-2003 | D | 4 | Between 3 and 4: the recorded failure shows expected "Order total: 67.00" against received "Order total: unavailable" from the one check in the body (line 53), though the helpers' checks could also fail. |
| ORD-2003 | E | 3 | It has never run to the end, so by the steps: sign in by labels, one link, one check, a handful through the page. |
| ORD-2004 | A | 4 | No written requirement; the test guards the total an order shows, and a wrong total shown as right may be acted on. |
| ORD-2004 | B | 3 | The rule is about what the page shows, and line 60 checks the exact text "Order total: 34.60", which agrees with the comment at line 59 (2 x 12.50 + 3 x 3.20), and nothing else. |
| ORD-2004 | C | 3 | Failed on both attempts and 10 of 10 with the same values, which is steady, but the code leans on order ord-2004 already being there. |
| ORD-2004 | D | 4 | Between 3 and 4: the recorded failure shows expected "Order total: 34.60" against received "Order total: unavailable" from the one check in the body (line 60), though the helpers' checks could also fail. |
| ORD-2004 | E | 3 | It has never run to the end, so by the steps: sign in by labels, one link, one check, a handful through the page. |
| ORD-2005 | A | 4 | No written requirement; a wrong total shown as if right (received "Order total: 0.00") is something a person may act on. |
| ORD-2005 | B | 3 | The rule is about what the page shows, and line 67 checks the exact text "Order total: 119.00" and nothing else; the comment at line 66 gives no prices, so the figure could not be worked out, but the retry passed with it. |
| ORD-2005 | C | 1 | Failed on the first attempt, passed on the retry, then failed 3 of 10 repeats with nothing changed, which is often. |
| ORD-2005 | D | 4 | Between 3 and 4: the recorded failure shows expected "Order total: 119.00" against received "Order total: 0.00" from the one check in the body (line 67), though the helpers' checks could also fail. |
| ORD-2005 | E | 3 | The retry ran to the end in 0.33 s, through the page in a handful of steps found by label and role, with the total found by test id. |
| ORD-2006 | A | 4 | No written requirement; the test guards the total an order shows, and a wrong total shown as right may be acted on. |
| ORD-2006 | B | 3 | The rule is about what the page shows, and line 74 checks the exact text "Order total: 34.00", which agrees with the comment at line 73 (20 x 0.80 + 4 x 4.50), and nothing else. |
| ORD-2006 | C | 2 | Failed once on the first attempt, passed on the retry, then failed 0 of 10 repeats: a different result with nothing changed, but only once. |
| ORD-2006 | D | 4 | Between 3 and 4: the recorded failure shows expected "Order total: 34.00" against received "Order total: loading…" from the one check in the body (line 74), though the helpers' checks could also fail. |
| ORD-2006 | E | 3 | The retry ran to the end in 0.35 s, through the page in a handful of steps found by label and role, with the total found by test id. |

## Where the rubric was hard to apply

- **D, "only one check that could fail on its own", when helpers also check.** Every order-desk test has one check in its body, but `signIn` (line 26) and `openOrder` (line 31) each contain a check, and DIR-T04's `own.create` checks the status (line 46). I counted helper and fixture checks as set-up steps and gave 4 to the six ORD tests and DIR-T04. A scorer who counts them as checks would give 3 to all seven. This is the single largest source of doubt in my scores: seven scores turn on it and the rubric does not say.
- **D, the ORD names.** "order ord-2001 shows its total" names which order but not what the total should be. I took that as naming the rule; it is thin.
- **B level 4 for a refusal (DIR-T05, DIR-T12).** Nothing is supposed to change, so "the other fields of the record that was changed" has no clear meaning. Line 169 and line 339 compare the first customer whole, which could be read as either of the two senses, or as both. I gave 3 because no unrelated record is compared; 4 is arguable.
- **B for tests that only read (DIR-T01, T02, T03, T11, and all six ORD).** "Nothing else changed" does not apply when the test changes nothing, so level 4 seems unreachable and 3 becomes the top. I gave 3 throughout and did not treat that as a penalty.
- **B, "exactly" with toContainText (DIR-T01, also T07).** A row that contains "plus" somewhere is not an exact check of the plan. I gave DIR-T01 a 3 as the closer level; 2 is defensible. For DIR-T07 the page-only rule already gives 2.
- **B for DIR-T10.** The name says "are all listed" (the page is the outcome, so 3), the purpose says customers "being lost" (stored is the outcome, so page-only is 2). I went by the purpose and gave 2.
- **B for DIR-T11.** The name's rule is only about field names, and that is checked exactly, so 3; but the purpose line also claims it catches "returning a starting customer wrongly", which this test does not check at all (line 106 of DIR-T02 does). Scored against the purpose it would be 2.
- **B, "the test's own expected value is wrong" (ORD-2001).** It failed the same way with nothing arranged, receiving 100.00 against 120.00. The comment at line 37 supports 120.00, so I took the expected value as right and gave 3. Whether the application or the test is wrong cannot be settled from this folder; if the test is wrong the level is 1. I could not check ORD-2005's 119.00 at all, since line 66 gives no prices; I relied on the retry passing.
- **A for the data-interface tests (DIR-T02, T11) and DIR-T09.** A person does not meet the data interface directly, so "how much would it matter to a person" has to be guessed through the page. I gave T02 a 4 and T11 a 3 for the same requirement, because T11 guards only the field names; that split is a judgement and another scorer could give both the same. DIR-T09 I put at 1 (not met in ordinary use); 2 is arguable.
- **A for DIR-T03.** The rubric's own level 2 example is a missing label, and the test's purpose talks of labels, but line 126 also guards the button being there and enabled, which is level 3. I scored by the worst thing it guards.
- **A for DIR-T10.** By consequence alone (customers lost) it would be 4; by ordinary use it is close to the rubric's level 1 example; the "could" ceiling makes it 2 at most. I gave 2.
- **A for the ORD tests.** All six got 4 because all guard the same kind of thing. The criterion cannot tell them apart, and the received values ("loading…", "unavailable") suggest that in some of them what actually went wrong would be visible to a person, which is nearer 3. I scored what the test checks, not what happened.
- **C when repeats are not known.** All twelve DIR tests got 3, whether they lean on starting data (T01, T02, T11) or set up everything themselves. The cap flattens a real difference in the code.
- **C for steadily failing ORD tests (2001, 2003, 2004).** The run was made under arranged conditions that are not given, so "nothing changed" is taken on trust. I gave 3 for leaning on an order already being there. Only ORD-2001 has a run with nothing arranged.
- **C for ORD-2002.** It gave the same result 12 times out of 12, which reads as level 3, but line 45 checks before the page is ready, which the rubric puts at level 1. I followed the "or" in level 1.
- **C for ORD-2005.** "Often" is not defined; I read 3 of 10 as often because it matches the rubric's own example.
- **E for the ORD tests.** Level 3 says "by their label or role"; the total is found by test id (`getByTestId("total")`). I treated a test id as surviving a redesign and kept 3. Whether the arranged conditions count as "something beyond the application that someone must keep working" (level 1) is not known from this folder.
- **E for DIR-T06.** It goes through the page and also makes a request; I scored it as a page test, 3.
- **Missing from the folder:** the text of the requirements DIR-01 to DIR-08 (only their importance is on the fact sheet), the two planted faults, the conditions the order-desk run was arranged under, and the prices behind ORD-2005's total. `support/triage-evidence.ts` imports `./zip`, which is not here; nothing in the scores depends on it.
