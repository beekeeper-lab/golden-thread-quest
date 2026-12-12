# PROOF: Define and Consistently Apply Valuable-Test Criteria

## 1. What this is

This is my evidence for the quest "Define and Consistently Apply Valuable-Test Criteria".

Two testers can each call a test "high value" and mean different things. The quest asks for a written rubric,
two separate scorings of the same tests with it, and a comparison showing how closely they agree.

**The tests scored.** Eighteen tests of two made-up applications that run only on my own computer: twelve
tests of a customer directory (`DIR-T01` to `DIR-T12`) and six of an order desk (`ORD-2001` to `ORD-2006`).
No real system, login or customer is involved.

**Where things are.**

| What | Where |
|---|---|
| The rubric, with its list of changes | `participant/context/playwright/value-rubric.md` |
| The rubric as the first scorers got it | `participant/context/playwright/value-rubric-v1.md` |
| First and second scoring | `scores-a.md`, `scores-b.md`, same folder |
| Two later rounds of scoring | `scores-c.md` to `scores-f.md`, same folder |
| The comparison's output | `logs/agreement-run.txt`, and `-round-2`, `-round-3` |

The app's numbered folder for this attempt is a copy of `attempt-001`.

**Words used.**

- **Level:** a score from 1 to 4 on one criterion. 4 is best.
- **Agree:** two scorings of a test agree when none of their five pairs of levels is more than one level apart.
- **Large difference:** two levels more than one apart.
- **Tie:** a place where a scorer said two levels both fitted.
- **Fingerprint:** the first 16 characters of a file's sha256, used to show a file has not changed.
- **The assistant:** the AI assistant I worked with. "I" always means me, the participant.

## 2. Who did what

**The first design was the assistant's.** The five criteria, the four levels, the rule for ties, the fact
sheet and the use of separate AI sessions as scorers were all proposed by the assistant. I approved each step,
but I was not following all of it closely, and I said so partway through.

**I started to score five tests myself and stopped.** I gave numbers for one test, then asked what the levels
meant. I needed more context than I had. Those numbers were set aside and are not in this evidence.

**The four changes to the rubric came from my answers.** The assistant put four short cases to me, each with
no scale and no scores, and asked what I thought in my own words. My answers are quoted exactly in the
rubric's list of changes. The wording of each change was the assistant's, and I approved each one as saying
what I meant.

**Everything else was done by the assistant:** building the comparison and its checks, running the six
scoring sessions, and writing the records. An independent AI reader then checked that work, and the assistant
corrected what it found.

**No person other than me took part.** All six scorers are AI sessions.

## 3. What was done, in order

**The rubric.** Five criteria, each with four levels and an example of every level: A what the test protects,
B what it would catch, C whether its result can be trusted, D what a failure tells you, E what it costs.

**The comparison tool.** The assistant wrote its checks first, saw them fail, then wrote the logic. 17 checks
pass. 22 faults were then planted in a copy, one at a time, and all 22 were caught (`logs/planted-faults.txt`).

**Round one: scorers A and B, version 1 of the rubric.**

- 18 of 18 tests agreed. 87 of 90 pairs of levels were identical. No large difference.
- That looked too good. The quest's own hint says a rubric that always agrees may be saying nothing.

**Round two: scorers C and D, one rule changed.** Version 1 told a scorer who was torn between two levels to
take the lower. For this round the rule was to choose the closer one and say so.

- Again 18 of 18, 87 of 90 identical, no large difference.
- But scorer C marked 33 ties and scorer D 31. On 27 scores, both marked a tie on the same test and criterion.
- So the agreement was hiding a lot of doubt.

**The rubric was revised in four places,** each from an answer of mine. See part 2.

**Round three: scorers E and F, the revised rubric.** Before either scored, the assistant wrote down five
things the changes should do (`logs/round-3-predictions.txt`).

- All five held.
- 18 of 18 again, 89 of 90 identical. Ties marked by both scorers fell from 27 to 16.
- Comparing scorers across rounds, two large differences appeared: `DIR-T07` and `DIR-T08` on B, where scorer
  D gave 4 and scorers E and F gave 2.

**An independent read.** A fresh AI session recounted every number with its own script and found none wrong.
It found false sentences in the text around the numbers. Those were corrected: see part 7.

## 4. The seven criteria

Each line shown as a quotation is copied from the file named, and a script confirmed it is there word for word.

**1. Each criterion has stated levels with an example.** The rubric has five tables, one per criterion, each
with four rows. That is 20 levels, each with an example. From `value-rubric.md`:

> | Level | Meaning | Example |

**2. Every test in the sample has a score and a reason.** 18 tests, 5 criteria, 90 scores from each scorer.
The tool refuses a file with a score or reason missing. From `logs/agreement-run.txt`:

> scorer A: 90 scores, each with a reason.   scorer B: 90 scores, each with a reason.

**3. The second scoring was made without seeing the first, and says how.** From the header of `scores-b.md`:

> It was started at the same moment as scorer A, in a folder of its own. The first scoring did not exist yet.

What this does not mean: that scorer B was unaware of scorer A. The rubric it was given says "both scorers".
See part 6.

**4. Agreement is the share of tests whose two scores differ by at most one level.** From
`logs/agreement-run.txt`:

> By test: 18 of 18 (100%) of the tests have two scorings that differ by at most one level on every criterion.

**5. Tests where scorers differ by more than one level are listed.** Between the first and second scoring
there were none. From `logs/agreement-run.txt`:

> Large differences between scorer A and scorer B: 0.

Across rounds there were two, and they are listed. From `logs/agreement-run-round-3.txt`:

> Large differences between scorers of different rounds (criteria 5 and 6): 2.

**6. The rubric is revised, or the disagreement explained, for each large difference.** Both have a note. From
`logs/agreement-run-round-3.txt`:

> THE RUBRIC WAS REVISED: Change 4 in value-rubric.md.

**7. Each level has a worked example a third person can match a new test against.** Every one of the 20
levels has an example. For instance, E level 2 in `value-rubric.md`:

> A test that finds the button as "the third button in the second row".

Two phrases added in version 2 have no example of their own yet. They are listed at the end of the rubric.

## 5. What the disagreements taught me about the rubric

**By the quest's own measure there was almost nothing to learn from.** The two scorers of each round agreed on
18 of 18 tests, three times. Between the first and second scoring there was no large difference at all.

**The lesson was in what the measure could not see.** When scorers were asked to say where two levels both
fitted, they marked about a third of their scores. They agreed with each other even there. So the agreement
came from the scorers being alike, not from the rubric being clear.

**What I saw myself.** The assistant put one of those doubtful cases to me: a clerk sees a total of 100.00
where the real total is 120.00, and nothing wrong is saved. My answer was obvious to me straight away. Asked
why the rubric could not say it, I said:

> the rubric was too focused on stored data

The rubric judged harm by what the application keeps. I judged it by what the person using it would do next.

**What the records show beyond that.**

- A different reader changes more than a second copy of the same reader. Six AI sessions never differed by
  more than one level inside a round. One sentence of mine moved two tests by two levels.
- A fix made from one case does not fit every case. The change to D settled the five tests it was written for
  and left the six order-desk tests in doubt. The change to B's top level does not fit a test that only reads.
- A rubric can agree perfectly and still be saying little. In round one, 35 of 36 scores on B were the same
  level.

**What I would do differently.** Have a person who did not write the rubric try it on a few plain cases before
any scoring, not after.

## 6. Limits

**The scorers.**

- All six are sessions of one AI model. The quest asks for "a different person or a fresh session"; these are
  fresh sessions. They read alike, so their agreement says little about how two people would agree.
- Each scorer could tell another scorer existed. The rubric and the fact sheet it was given say "both
  scorers". Later rounds' rubrics also say which round it is. No scorer saw another's scores.
- Each was told to work only from its own folder. Nothing locked it in.

**What the scorers' folders gave away.**

- One test file says its tests fail under arranged conditions and names a file holding the causes. That file
  was not in the folder, and no scorer's reason shows knowledge of a cause.
- The other test file carries a risk tag on each test and notes on what each test looks at. No scorer's reason
  cites a tag.
- Some rubric examples closely resemble a scored test. Part of the agreement on C may come from that.

**The rubric.**

- Version 2, as it stands, has not been scored. Round three used it with a different rule for ties.
- Eight known problems are listed at the end of the rubric and are not fixed.
- No score here says a test is good or bad. No test was changed or removed because of a score.

**My own part.**

- I did not score the tests. My view of the rubric comes from four cases, not eighteen tests.
- I was not blind: I had seen scores from both early rounds on screen.

**Not checkable from these files.**

- That each scoring file is exactly what came back. Its fingerprint and its text sit in the same file, both
  put there by the assistant.
- That the predictions were written before round three was scored. The file carries no proof of when.
- That the fact sheet's observations are true. They were copied from earlier quests' saved records.
- What was said between me and the assistant. There is no transcript in the evidence.

**Sensitive values.** None. The applications are made up, run only on my computer, and use no real login,
token or session cookie.

## 7. Mistakes made and corrected

All but the last were the assistant's. Each was told to me when found.

**Found by the independent reader.**

- **A false claim about blindness.** The header of every scoring said the scorer "was not told that another
  scorer existed". The rubric and fact sheet given to it say "both scorers". The headers now say what each
  scorer could tell, and that the earlier claim was wrong.
- **Two wrong statements in the rubric's list of changes.** It said every test got level 3 on B from both
  scorers in round one; it was 35 of 36 scores. It said A had more ties than any other criterion; A and D were
  equal. Both are corrected. The first was also in the predictions file, which now carries a correction below
  its original text.
- **A stale sentence.** Each change ended "No scoring was made with this wording", which stopped being true
  after round three. Each now says what round three showed.
- **A claim the rubric made about its own examples,** that none gives away a scored test. Several closely
  resemble one. The rubric now says so.
- **Loose descriptions of what scorers wrote.** Several sentences said "all four wrote" or "two scorers wrote"
  where the notes did not bear that out exactly. They were reworded to what the files show.

**Found by the assistant.**

- **Two predictions that failed.** The assistant expected round one, and then the changed rule in round two,
  to show large differences. Neither did.
- **The comparison tool's first planted-fault run caught 20 of 22.** Two checks were added, and it then caught
  22.
- **A header that gave away the experiment.** The round-two rubric's first draft named the rule that had
  changed. It was replaced before any scorer saw it.
- **A miscount in this document.** Part 6 first said seven known problems are listed in the rubric. There are
  eight.

**Mine.**

- I approved a run of steps without following them, and only said so when asked to score.

## 8. Reflection

*Which criterion do you think is most often mistaken for value?*

C, whether its result can be trusted.

In three of the four cases put to me, I was looking for the same thing. In my words:

> whether the test checked the real thing

That is criterion B, and it is what I think value is. Asked what fools people into thinking a test is valuable
when it does not check the real thing, I chose, from options the assistant offered, "that it passes reliably".

A test that goes green every time looks dependable. But a test that watches a row leave the page will go green
every time whether or not the customer was really removed. Passing reliably tells you the test is steady. It
does not tell you the test is looking at anything that matters.
