# A rubric for what makes a test valuable

**Version 2.** Version 1, the text the scorers of the first round were given, is kept unchanged in
`value-rubric-v1.md`. Every change since then is listed at the end of this file, with its reason.

**Made up.** The examples are about an invented application, a library lending desk. None of them is one of
the tests being scored. Some turned out to resemble a scored test closely, though: see the end of this file.

## How to use it

Each test gets five scores, one for each criterion below, A to E. Each score is a level from 1 to 4. On every
criterion 4 is the best and 1 is the worst.

Three rules apply to every criterion.

1. **No overall score.** Give the five scores and stop. Do not add them up or average them.
2. **Every score has a reason of one sentence that points at something:** a line of the test's code, or a fact
   from the fact sheet. "Seems thorough" is not a reason. "Checks the stored plan as well as the page, line
   190" is.
3. **When two levels both seem to fit, take the lower.**

What a scorer is given for each test: its code, and a fact sheet of what was observed when it was run. Where
nothing was observed the fact sheet says "not known".

## A. What it protects

**The question:** if the thing this test checks were broken, how much would it matter to a person using the
application?

| Level | Meaning | Example |
|---|---|---|
| 4 | The person is given something wrong and may not notice, so they may act on it: wrong data stored, lost, charged, or simply shown as if it were right. | A test that a late fee equals the days late times the daily rate. If broken, members are charged wrong amounts and nothing looks amiss. |
| 3 | A main task cannot be done, but nothing wrong is kept. The person sees it did not work. | A test that pressing "Borrow" lends the book. If broken, nobody can borrow, and everyone knows at once. |
| 2 | A task is harder, or something looks wrong, but it can still be done. | A test that the search box has a visible label. If broken, the box still works; some people struggle to find it. |
| 1 | Nothing a person meets in ordinary use: a rare limit, or wording. | A test that 500 books can be added in one minute. No librarian does that. |

Rules for A:

- **A written importance sets a ceiling.** If the fact sheet names a requirement, its importance caps the
  level: "must" allows up to 4, "should" up to 3, "could" up to 2.
- **No written requirement means no ceiling.** Go by the consequence alone, and say "no written requirement"
  in the reason.

## B. What it would catch

**The question:** if the application went wrong in the thing this test is about, would the test actually
fail?

This is about the strength of the check, not the importance of the rule.

| Level | Meaning | Example |
|---|---|---|
| 4 | It checks the outcome itself, exactly, and also that nothing else changed, in both senses: the other fields of the record that was changed, and at least one other record, compared whole. | Borrow one book, then check, in the lending desk's own records, that the book is lent to that member, that its title, shelf mark and condition are as they were, and that the next book on the shelf is unchanged in every field. |
| 3 | It checks the outcome itself, exactly, but only that, or with only one of the two checks named in level 4. | Borrow one book, then check, in the lending desk's own records, that the book is lent to that member. A fault that also lent a second book, or wiped the book's title, would pass. |
| 2 | It checks a sign that the thing happened, not the thing. | Borrow one book, then check that a message saying "Borrowed" appears. If the message shows but nothing was stored, the test passes. |
| 1 | It would pass almost whatever the application did. | Borrow one book, then check the page is still showing and has no error banner. |

Rules for B:

- **Score the check as written, not the result.** Whether the test is passing or failing now does not change
  this level.
- **If the test's own expected value is wrong, the level is 1.** A test that expects the wrong answer cannot
  catch the right fault, however exact it looks.
- **Where the outcome lives.** If the rule is about something being stored, changed or removed, the outcome is
  what the application holds, and the page is only a sign of it. A test that looks at the page alone is level
  2. If the rule is about what the page shows, the page is the outcome.

## C. Whether its result can be trusted

**The question:** when this test fails, is something really wrong? And when it passes, did it really check?

| Level | Meaning | Example |
|---|---|---|
| 4 | Run again and again with nothing changed, it gives the same result every time, and it sets up its own data and waits for the page properly. | A test that creates its own member and book, borrows, and waits for the loan to appear before checking. Repeated ten times: ten the same. |
| 3 | The same result every time it has been repeated, but the code leans on something outside itself that could change. | A test that borrows a book for "the member called Ana", who it assumes is already there. Repeated ten times: ten the same, as long as nobody removes Ana. |
| 2 | It has given different results with nothing changed, but rarely, or only once. | A test that failed once and passed on the retry, then passed ten of ten when repeated. |
| 1 | It gives different results often with nothing changed, or it checks before the page is ready. | A test that fails three times in ten with nothing changed. Or one that reads the total a fraction of a second after opening the page, without waiting. |

Rules for C:

- **"The same result every time" includes failing every time.** A test that fails ten of ten is steady.
  Whether it should be failing is for criterion B.
- **When repeat runs are "not known",** score from the code alone, no higher than 3, and say in the reason
  that repeats were not known.

## D. What a failure tells you

**The question:** when this test fails, how quickly can someone who did not write it see what broke?

| Level | Meaning | Example |
|---|---|---|
| 4 | The failure names the one thing that broke and shows expected against actual, and the test makes only one check that could fail on its own. Two checks are two things, even when the test's name states them as one rule. | A test called "a late fee is the days late times the daily rate" that fails with: expected "Fee: 1.50", received "Fee: 0.50". |
| 3 | The failure shows expected against actual, but the test checks several things, or its name does not say which rule it is about. | A test called "fees work" that checks the fee, the reminder date and the receipt. It fails with expected against actual, and you have to work out which of the three. |
| 2 | The failure says a step did not happen, with no values to compare. | A test that fails with "timed out waiting for the fee to appear". You know where it stopped, not why. |
| 1 | The failure says only that something was false. | A test that ends by checking `everythingLooksRight` is true, and fails with: expected true, received false. |

Rules for D:

- **Score what the test's own code would produce when it fails.** If the fact sheet shows a real failure
  message, use it. If the test has only ever passed, work out from the code what a failure would say.
- **Files saved about a failure do not count.** A screenshot, a log or a trace kept when a test fails comes
  from how the suite is set up, not from the test. Score the message and the name.

## E. What it costs

**The question:** how much time and upkeep does this test take, each run and over its life?

A higher level means cheaper, so that 4 is still the best.

| Level | Meaning | Example |
|---|---|---|
| 4 | Quick, needs nothing but the application, and reaches things in a way that survives a redesign. | A test that sends one request to the lending desk's data interface and checks the answer. Under a second; no browser. |
| 3 | Works through the page, in a handful of steps, finding things by their label or role. | A test that opens the page, fills the form by its labels, presses "Borrow" and checks the result. A couple of seconds. |
| 2 | Many steps, or noticeably slow, or finds things in a way a redesign would break. | A test that finds the button as "the third button in the second row". Or one that adds 200 books through the form, one at a time. |
| 1 | Needs something beyond the application that someone must keep working, or needs a person to step in. | A test that only passes if yesterday's nightly job loaded the sample members. Or one that waits for someone to type a code. |

Rules for E:

- **When "time taken" is not known,** go by the test's `@fast` or `@slow` tag if it has one and by the number
  of steps in the code, and say so in the reason.
- **Time spent failing does not count.** A test that takes two seconds only because it waited two seconds for
  something that never came is not a slow test. Score the time it takes when it runs to the end. If it has
  never run to the end, count the steps in the code.

## Changes since version 1

Each change below was written before any scoring used it. The third round then scored all four at once, with
the text in `value-rubric-v2-as-scored.md`, and each entry says what that round showed. An earlier form of this
list held sentences that were wrong; they were corrected after an independent reading, and the corrections are
listed in the evidence's PROOF.md.

### 1. Criterion A, level 4: a wrong thing that is only shown counts

- **Was:** "Something wrong is stored, lost or charged, and the person may not notice."
- **Now:** "The person is given something wrong and may not notice, so they may act on it: wrong data stored,
  lost, charged, or simply shown as if it were right."
- **What showed the need.** No two scorers differed by more than one level. But on the six tests of the order
  desk, the two scorers told to take the lower of two levels both gave 3, and the two told to choose the closer
  both gave 4, and all four wrote that they could not tell whether a wrong total that is only shown on a page
  counts as "stored, lost or charged". Criteria A and D had the most such ties in the second round: on each,
  both scorers marked the same eleven scores.
- **What settled it.** The participant was given the case with no scale and no scores: a clerk sees a total of
  100.00 where the real total is 120.00, nothing wrong is saved, and the number looks like any other. Asked how
  bad that is for the clerk, the participant said: "pretty bad, they could charge the customer the wrong
  amount". The harm is in acting on a wrong thing without knowing, whether or not it was saved.
- **What it was meant to change.** The six order-desk tests become level 4 on A with no tie.
- **What the third round showed.** Both scorers gave all six level 4 on A, and neither marked a tie. Three
  other tests moved as well, which was not foreseen: DIR-T01 and DIR-T02 went from 3 to 4, and DIR-T03 from 2
  and 3 to 3. Both scorers marked DIR-T02 as a tie between 3 and 4.

### 2. Criterion B, levels 4 and 3: what "nothing else changed" means

- **Was, level 4:** "It checks the outcome itself, exactly, and also that nothing else changed."
- **Now, level 4:** "It checks the outcome itself, exactly, and also that nothing else changed, in both senses:
  the other fields of the record that was changed, and at least one other record, compared whole."
- **Was, level 3:** "It checks the outcome itself, exactly, but only that."
- **Now, level 3:** "It checks the outcome itself, exactly, but only that, or with only one of the two checks
  named in level 4."
- The examples of both levels were changed to match.
- **What showed the need.** In the first round 35 of the 36 scores on B were level 3: scorer A gave it to all
  eighteen tests and scorer B to seventeen. The criterion told almost no test from another. The notes of all
  four scorers of the first two rounds raise tests that look at one neighbouring thing, where the rubric does
  not say how much is enough for level 4. They counted other records only.
- **What settled it.** The participant was given a case with no scale and no scores: a test upgrades one
  customer, checks that customer's plan, and checks that one other customer's plan is unchanged. Asked whether
  it had checked that nothing else changed, the participant said: "we checked if the membership status changed
  but not that other properties for each user did not change. like dob and other identifying info". That is a
  second sense of "nothing else", the rest of the same record, which no scorer had raised.
- **A line drawn by the assistant, not by the participant:** "at least one other record". No test can look at
  every record. One, compared whole, is the least that shows a change did not spread.
- **What it was meant to change.** A test that checks one field of one neighbour becomes level 3 with no tie.
- **What the third round showed.** It did not remove the tie. The two tests of a refusal that compare a
  neighbour, DIR-T05 and DIR-T12, were given 3 by both scorers, and both marked each "Between 3 and 4". Both
  wrote that the new level 4 has no clear meaning for a refusal, where no record is changed, and that a test
  which only reads cannot reach level 4 at all. That is ten of the eighteen tests.

### 3. Criterion D, level 4: what "one thing" means

- **Was:** "The failure names the one thing that broke and shows expected against actual, and the test checks
  only that one thing."
- **Now:** "The failure names the one thing that broke and shows expected against actual, and the test makes
  only one check that could fail on its own. Two checks are two things, even when the test's name states them
  as one rule."
- **What showed the need.** Criterion D had as many ties as criterion A. Scorers told to take the lower level
  counted separate checks and gave 3. Scorers told to choose the closer read a rule such as "refused and not
  stored" as one thing and gave 4 to five tests of the directory.
- **What settled it.** The participant was given a case with no scale and no scores: a test named "a second
  customer with a name already in use is refused and not stored", which checks that the answer was a refusal
  and that nothing was saved. Asked whether it checks one thing or two, the participant said: "two things,
  refused and not stored are separate checks".
- **What it changes.** Only a test with a single check can reach level 4 on D. A test that looks at a rule from
  two sides is level 3 here, and may be higher on B for the same reason.
- **What the third round showed.** Both scorers gave level 3 to those five tests. But D still had more ties
  than any other criterion, seven marked by both scorers, and they had moved: both scorers marked all six
  order-desk tests "Between 3 and 4", because the new wording does not say whether a check inside a helper
  counts. The round's one difference between its two scorers comes from the same doubt: DIR-T04, 3 against 4.

### 4. Criterion B, a new rule: where the outcome lives

- **Added to the rules for B:** "Where the outcome lives. If the rule is about something being stored, changed
  or removed, the outcome is what the application holds, and the page is only a sign of it. A test that looks
  at the page alone is level 2. If the rule is about what the page shows, the page is the outcome."
- The examples of levels 4 and 3 said a book "shows as lent". They now say the test checks "in the lending
  desk's own records".
- **What showed the need.** Three tests of the directory look only at the page after a change: DIR-T07,
  DIR-T08 and DIR-T10. Scorers gave them 3 or 4 on B. Scorers' notes say that if the page is only a sign these
  would be level 2, and two of them point out that the rubric's own example ("shows as lent") treated the page
  as the outcome. A comment in the test file, on another test, says what the page shows could differ from what
  was stored.
- **What settled it.** The participant was given a case with no scale and no scores: a test presses "Remove"
  beside a customer, then checks that the customer's row is gone from the page, and does not ask what is
  stored. Asked whether it had checked that the customer was really removed, the participant said: "no, it
  only checked the page, not the stored data".
- **How this sits with change 1.** Change 1 says a wrong thing that is only shown can matter as much as a wrong
  thing stored. That is about how much a fault matters (A). This is about whether a test would see the fault
  (B). When the rule is itself about what the page shows, as for the order desk's totals, the page is the
  outcome and both changes agree.
- **What it was meant to change.** DIR-T07, DIR-T08 and DIR-T10 become level 2 on B. Two of them guard rules
  of importance "must". No test was changed or removed because of it.
- **What the third round showed.** Both scorers gave all three level 2. For DIR-T07 and DIR-T08 neither marked
  a tie. For DIR-T10 one scorer marked "Between 2 and 3": that test's name is about what is listed, so by the
  rule's own last sentence the page could be the outcome.

## Known and not resolved in version 2

Found by the scorers of the third round and by an independent reading. None of these is fixed here.

- **This version has not been scored as it stands.** Its rule 3 is "take the lower". The third round used the
  other rule 3, so that ties would be marked. Seven of that round's level 4 scores are marked "Between 3 and
  4" by both scorers; under this file's rule 3 they would be 3.
- **C, level 1 against the first rule for C.** Level 1 includes "it checks before the page is ready". The rule
  says failing every time is "the same result every time". ORD-2002 fits both. Raised in all three rounds.
- **D, level 4: checks inside helpers.** "Only one check that could fail on its own" does not say whether a
  check made by a helper the test calls is counted.
- **B, level 4: reads and refusals.** As change 2 above records, it is written for a change to one record.
- **B, the rule on the page:** "is level 2" should read as "is at most level 2". A test that looks at the page
  alone and expects the wrong value is level 1 by the rule before it.
- **A, level 3** still says "but nothing wrong is kept", which was the old line between 3 and 4.
- **Two new clauses have no example:** "simply shown as if it were right" in A level 4, and "only one of the
  two checks named in level 4" in B level 3.
- **Some examples resemble a scored test closely.** The example of C level 2 matches what the fact sheet says
  of ORD-2006. The examples of C level 1 match ORD-2005 and ORD-2002. The examples of A level 1 and E level 2
  are close to DIR-T10, and that of A level 2 to DIR-T03. Two scorers said so in their reasons. So part of the
  agreement on C, where all six scorers gave every test the same level, may come from the examples.
