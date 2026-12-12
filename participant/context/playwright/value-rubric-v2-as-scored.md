# A rubric for what makes a test valuable

**Version 2x.** This is the rubric as it was given to both scorers of the third round.

**Made up.** The examples are about an invented application, a library lending desk. None of them is one of
the tests being scored, so no example gives a scorer the answer for a test.

## How to use it

Each test gets five scores, one for each criterion below, A to E. Each score is a level from 1 to 4. On every
criterion 4 is the best and 1 is the worst.

Three rules apply to every criterion.

1. **No overall score.** Give the five scores and stop. Do not add them up or average them.
2. **Every score has a reason of one sentence that points at something:** a line of the test's code, or a fact
   from the fact sheet. "Seems thorough" is not a reason. "Checks the stored plan as well as the page, line
   190" is.
3. **When two levels both seem to fit, choose the one you judge closer,** and begin the reason with
   "Between 2 and 3:", naming the two levels.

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
