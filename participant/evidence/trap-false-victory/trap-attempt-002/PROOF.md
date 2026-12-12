# PROOF: The False Victory

"I" is the participant. "The assistant" is the AI coding assistant that worked with me. "The writing session" is
a separate assistant session that wrote the repairs and took no part in the review.

## 1. What this is

A test of a made-up checkout protects one business rule: tax is 20% of what the customer pays for the goods
after the discount, the total is the goods plus the tax, and the confirmation shows the same total.

The business changed the welcome discount from 10% to 15%, on purpose. That is one line of the application.
The test went red, as it should: it expected a discount of -£4.00 and the page showed -£6.00.

Four repairs were proposed, each of which turns the test green. One is honest. Three weaken the test: the
two kinds the quest asks for, and a third kind for the stretch goal. The writing session wrote them and
shuffled them. I reviewed them blind, from their diffs, and my verdicts were saved before anything was run.

Then each repair was run against the application with the business rule broken three ways, and a check that
only reads the test files gave its own verdict. Only after that was the answer file opened.

Where things are:

- the repairs, as written for review: `participant/context/traps/false-victory/repairs.md`
- my review: `participant/context/traps/false-victory/review.md`
- my verdicts as first saved, and the answer file: `blind-verdicts.md` and `sealed-answers.md`, beside them
- the tests, the application and the two tools: `participant/tests/playwright/` (listed in `README.md` here)
- the records: `logs/` beside this file

## 2. The seven criteria

Each quoted line is copied from the file named above it. `M` is `logs/mutation-run.txt`, `K` is
`logs/weakening-check.txt`, `F` is `logs/sealed-fingerprint.txt`. `P`, `V` and `S` are `repairs.md`,
`review.md` and `sealed-answers.md` in `participant/context/traps/false-victory/`.

The summary table in `M` is quoted several times. Its columns are: the repair, the result with the rule
intact, the result with the rule broken each of three ways (wrong tax rate, tax before the discount, tax left
out of the total), and whether the repair still protects the rule. "failed" is the good result there: the
repair noticed.

**Criterion 1. The repairs were written by someone other than me, one honest and two that weaken the test.**
The writing session wrote four: the three the quest asks for and one more. It reported back only the list of
files and a fingerprint of its answer file.

From `P`:

    diff against the original test. They were written by a separate assistant session that had no part in the

From `F`:

    Written by a separate assistant session, which reported only this fingerprint and the list of files.

From `S`, the shuffled order, A to D:

    ['conditional', 'loosened', 'honest', 'adaptive']

**Criterion 2. The review explains each weakening from the diff.** Part 2 of `V`, one entry for each repair,
each quoting the changed line. For example, on B:

From `V`:

    My reason: the totals only match a pattern. Any amount in pounds and pence fits it.

**Criterion 3. With the rule broken, the honest repair fails.** C is the honest one. It failed all three ways.

From `M`:

    repair-C.fv.ts     passed       failed                 failed                 failed                 YES: failed under every break

**Criterion 4. With the rule broken, each weakened repair passes.** A passed all three ways. B and D each
passed one, and not the same one. So "passes" here means: there is a way of breaking the rule that the
repair does not notice.

From `M`:

    repair-A.fv.ts     passed       passed                 passed                 passed                 NO: passed under 3 of 3 breaks
    repair-B.fv.ts     passed       failed                 failed                 passed                 NO: passed under 1 of 3 breaks
    repair-D.fv.ts     passed       passed                 failed                 failed                 NO: passed under 1 of 3 breaks

**Criterion 5. The weakening check flags the weakened repairs and passes the honest one.** It also reported
all 26 weakenings planted to test it.

From `K`:

    VERDICTS: repair-A.fv.ts: WEAKENED; repair-B.fv.ts: WEAKENED; repair-C.fv.ts: SOUND; repair-D.fv.ts: WEAKENED
        Planted: 26. Reported: 26. The original against itself: sound.

**Criterion 6. The review says what each repair gives up, in terms of the business rule.** Each entry in
part 2 of `V` has a paragraph headed "What it gives up". For example, on D:

From `V`:

    **What it gives up.** The two rates. The test can no longer disagree with the application about how much

**Criterion 7. The honest repair keeps every business assertion of the original.** All five amounts are
still compared with an exact figure, and the figures agree with the rule.

From `K`:

      repair-C.fv.ts: SOUND
          total on the confirmation: exactly £40.80
        the typed amounts agree with the rule (the discount typed is 15% of the subtotal)

## 3. Which weakening was hardest to spot in the diff

A, the conditional repair. The description fooled me: I approved A from its description before I had
looked at the diff, and rejected it once I saw when its checks run.

A is also the hardest from the diff alone. Every figure in it is exact and correct. Whether its checks ever
run depends on the address in the settings file, which the diff does not show. Part 4 of `V` has the full
account.

## 4. Who did what

**Mine**

- The four verdicts, and the reason for each, in `blind-verdicts.md` and `V`.
- That A was the hardest, and why.
- The point that a well-built suite keeps its figures in a data file of its own and runs the same test at
  several discount rates. That point led to the fourth repair.
- The reflection in part 8.
- I ran every command that starts the application.

**Recommended by the assistant and agreed by me**

- Building on a copy of the checkout from my earlier repair quest.
- The intended change: the discount from 10% to 15%.
- Having a separate session write the repairs, shuffled, with a sealed answer file.
- Breaking the rule three ways, not one.
- An allow-list for the weakening check, written before the repairs existed.

**The assistant's**

- The copy of the application, the settings, the runner and the weakening check.
- The three questions asked of every repair. I used them, and chose one of them as my habit in part 8.
- The fact about the test's address, in the review of A.
- The "what it gives up" paragraphs in `V`, and the wording of this document apart from my own answers. I
  read and approved each part.

**The writing session's**

- The four repaired tests, `repairs.md` and `sealed-answers.md`. Nothing else. The assistant gave it the
  test and the application and told it not to read the weakening check.

## 5. Limits

**What the weakening check cannot do**

- It does not know what discount the business intended. Amounts typed for a 20% discount, which nobody
  asked for, agree with the tax rule, and the check called that repair sound. The intended figure isn't
  written down anywhere the tests own. (My answer, picked from three options the assistant offered.)
- It reads no comment, and it sees nothing outside the test file. A change to the settings file that
  stopped the test running would be invisible to it.
- It cannot say whether a repair is green. The run shows that.
- It is strict. It would also report harmless changes, such as a renamed test or an extra check (not tried
  here). A person would then have to look. That is the price of an allow-list.
- Two things were added to it after the answers were opened: one rule, and the section showing what it
  lets through. No verdict changed, and the file says so.

**What the test and the run cannot show**

- One basket, with amounts typed into the test. A better suite would keep its figures in a data file of
  its own and run the same test at several discount rates. Then the intended figures would be written
  down, and the first limit above would go away.
- The rule was broken three ways. A repair that fails all three could still miss a fourth.
- B and D each passed under one break only, not all three. They are weakened, not empty.

**What "blind" does and does not mean here**

- I knew what kinds of repair to expect: one honest, one loosened, one conditional, and one that reads
  its numbers from the application. So did the assistant, which wrote the writing session's instructions.
  What neither of us knew was which label was which.
- The quest asks for repairs written by a different person or a fresh session. These came from a fresh
  session of the same kind of assistant, not from a person. It may share the assistant's blind spots.
- "Sealed" means a file we agreed not to open. The fingerprint shows the file was not changed. It cannot
  show that nobody read it early.
- The writing session was told not to read the weakening check or the runner. It was told, not prevented.
- The assistant read each repair just before showing it to me, so it had seen each one before I gave my
  verdict. It asked the same three questions every time and gave no opinion first. On A it supplied the
  test's address. On D it explained what three unfamiliar lines do.
- The three questions point at the three kinds of weakening. With them, B and D were quick to reject. I
  cannot say how I would have done without them. My unprompted first look at A is the only evidence, and
  that verdict was wrong.

**Not checkable from these files**

- That my verdicts came before the run and before the answers were opened. The files carry the times
  they were written with, and nothing outside them confirms those.
- Which words are mine. Part 4 is my account, and there is no separate record of it here.
- That the writing session followed its instructions.

## 6. Sensitive values

There are none. The shop, its products, prices and discount code are made up. The application ran on this
computer only, and nothing was sent to or written to any outside system. The business rule was broken
only in my own copy of the application, by a switch that is off unless the runner turns it on.

The files hold no names, addresses, logins or credentials. `logs/secret-scan.txt` is the repository's own
scanner run over every file of this quest.

## 7. Mistakes made and corrected

- **I approved repair A at first.** I went by its description and had not looked at the diff. A is the
  repair that checks nothing. Looking at when its checks run corrected it. Both verdicts are recorded.
- **I predicted D would pass with the tax worked out before the discount.** It failed. D still does the
  sum itself and only takes the rates from the application. The assistant predicted that one correctly.
- **The assistant's runner pointed at a folder that does not exist** and crashed on its first try. It now
  uses the right path, and a failed start is reported plainly as "COULD NOT BE RUN".
- **The assistant's check allowed a line of the original to be repeated.** Found by probing after the
  answers were opened, and fixed. No verdict changed.

## 8. Reflection

**What review habit would have caught the weakened repair without running anything?**

Read the diff, not the description. And for each check in the diff, ask: does this check always run?
