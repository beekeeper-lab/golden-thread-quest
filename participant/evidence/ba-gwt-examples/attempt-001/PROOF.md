# Proof: examples that explain the rules of a story without replacing them

Quest `ba-gwt-examples`, attempt `ba-attempt-011`. Written by an AI assistant (Claude) at my direction. "I" below
is the participant. The seven choices, the decisions on the readers' findings and the reflection are mine. The
assistant wrote the first wording of the story and the rules file, the tool, the tests, the by-hand counts and
the checks, and the proof says "the assistant" for those. "By hand" always means: worked out without the tool.

Everything in the story is made up: an invented library, its members, dates and amounts. No real customer
value was copied, and no real system was read or contacted.

## What was built

| Required file | Where |
|---|---|
| The story with its examples | `participant/context/examples/story-with-examples.md` |
| The rules for adding an example | `participant/context/examples/example-rules.md` |
| The record of the check | `logs/example-check.txt` in this folder |
| This proof | `PROOF.md` in this folder |

The story has 4 numbered rules about borrowing books, then 7 Given/When/Then examples. Each example is named
for its rule ("Example 1.2" is the second example for rule 1) and carries a `Shows:` line that says what it
makes clear.

The check is a small tool, `participant/skills/ba-gwt-examples/examples.py`. It only reads. It reports whether
every rule has an example, every example names a rule that is there, each example has one `When` and one
`Then`, a concrete value, and none of 48 listed vague words. It ends with exit code 0 for a pass, 2 for
problems and 1 when it refuses a file.

## The choices I made

The assistant put each choice to me with a small worked example and a recommendation. I chose:

1. A fresh small made-up story, not an existing one.
2. All rules first, all examples after, so that a reader can stop at the heading "Examples".
3. "Concrete" means two things: none of a list of vague words, and at least one number or quoted value.
4. Exactly one `When` line and one `Then` line. `And` is allowed only after `Given`.
5. Every example has a `Shows:` line with one of three kinds: value, boundary, failure.
6. Removed examples are kept in the rules file as worked cases. The check reads the story only.
7. Both stretch goals.

## One example I removed, and one I added after finding an edge case

**Removed (criterion 5).** The first form of the story had this example for rule 2, "A loan lasts 21 days":

```
Given a member borrows a book
When 21 days pass
Then the loan ends
```

It says the rule again in three lines. It has no date, so it cannot show which day is the last one on time. It
is worked case 1 in the rules file. The two examples that replaced it use dates: borrowed 1 March, returned
22 March is on time (2.1), returned 23 March is 1 day late (2.2).

Four more examples and one table row were removed later, after readers pointed them out. They are in the rules
file too. The one that taught me most had a number and a true `Shows:` line and still only repeated: "a loan
renewed 1 time, renewal refused", for a rule that says "may be renewed once".

**Added after an edge case (criteria 4 and 1).** Rule 1 first said only "at most 5 books". Writing its examples
turned up a question: a member with 4 books asks for 2. Is 1 book lent, or none? The rule did not say. I
decided: none. The rule was changed first, in words: "A request that would take the member over 5 is refused in
full." Then Example 1.2 was added to show it:

```
Given a member has 4 books on loan
When the member asks to borrow 2 more books
Then the member still has 4 books on loan
```

This is the example the quest's hint asks for, the one I would be embarrassed to find missing. A second edge
was found by readers, not by me: when is a loan overdue, and may it then be renewed? Rule 3 now says so in
words, and Example 3.2 is a table of the two sides: renewing on the due date, 22 March, is allowed; on
23 March it is refused.

The order of these events is my word. No file handed in shows the earlier forms of the story.

## The acceptance criteria

| # | Criterion | How it is met | Where |
|---|---|---|---|
| 1 | Each criterion in plain words and numbered | 4 rules, numbered 1 to 4, each one line. The check sees the numbering. Whether the words are plain was judged by readers | story lines 12-15; log checks 4, 25 |
| 2 | Each criterion has an example linked to it | Rules 1, 2 and 3 have two examples each, rule 4 has one. Each heading names its rule | log checks 5, 6, 11 |
| 3 | Concrete values, no placeholders | Every block of steps and every table row holds a number or a date. None of the 48 listed words is there | log checks 10, 14 |
| 4 | At least one boundary or failure | 4 boundaries (1.1, 2.1, 3.2, 4.1) and 2 failures (1.2, 2.2) | log checks 7, 12 |
| 5 | An example that only repeats is removed | Five examples and one table row were removed. The check cannot see this; readers judged it. The fourth reader's verdict was "partly", for a reason that led to a change, below | rules file; log step 4 |
| 6 | One When and one clear outcome | 7 `When` and 7 `Then` lines for 7 examples. Each table row gives one outcome | log checks 8, 13 |
| 7 | A reader finds the rule without the examples | The rules stand first, in their own section, and the story says they are complete without the examples. The check sees only that no step or table stands among the rules | story lines 7-20; log check 27 |

**On criterion 5.** The rules file's test for an example was wrong twice. First it asked for a true sentence;
a repeating example passed that. Then it asked that the sentence "say something the rule's words do not". The
fourth reader showed that this contradicts the file's own first step, "the answer goes into the rule first":
once the rule says it, the example cannot say more. Taken strictly, that test would have removed Examples 1.2
and 3.2. I chose to reword it: the sentence must name something a careful reader could get wrong from the
rule's words alone. Under that test Examples 1.1 and 4.1 stay because they pin a limit ("at most 5", "more
than 10.00"), and "renewed once" has no example because nobody misreads "once". Where that line falls is a
judgement, and another analyst might remove 1.1.

**The stretch goals.** One example as a table of cases: Examples 3.2 and 4.1 are tables of two rows each, and
step 2 of the log writes all four cases out. Marking examples that cover the same rule and keeping the
sharpest: done by reading, and recorded in the rules file as worked case 3 (7 books, then 5 books, both dropped
for Example 1.2). The story itself carries no such marks, because the weaker examples are no longer in it.

## How the check was tested

- **By hand first.** The assistant counted the story by hand and showed me the counts before the tool was run
  on it. This was done three times, because the story changed twice after readers' findings. Each time the
  tool gave the same counts at its first run. The first count was agreed before the tool was written; the
  later two were not, and the log says so.
- **Broken on purpose.** `logs/example-check.txt` runs the check on nine copies of the story, each broken in
  one way. Each fails with a problem that names the right criterion: 2, 2, 3, 6, 3, 3, 1, 4 and 7. The last
  puts three steps among the rules, which is the quest's own scenario in small.
- **What it passes and should not.** Step 4 of the log puts four removed examples back. The check passes all
  four. Only a reader sees that they repeat.
- **Tests.** 178 tests, in `logs/tests.txt`. What each expects was written by hand.
- **Planted bugs.** 171 ways of breaking the tool, one at a time, in `logs/planted-bugs.txt`. For each, a test
  fails. That does not show that no other way exists: the readers reported 43 broken copies of their own
  that the tests had passed. Some of those changed nothing; for the rest a test was added, and the tests grew
  from 131 to 178.

## What the independent readers found

Four further AI sessions read the work, each on its own copy. `logs/independent-read.txt` gives each finding
and what was done. In short:

- **The first** counted the story by hand, got the tool's counts, then tried to break the tool. It found that
  steps placed among the rules passed, that several tricks hid a vague word, and that the tool could print a
  Python error. It also found a table row and an example that added nothing.
- **The second** reviewed strictly. It found two examples that only repeated rule 3, and a meaning ("on time")
  that only an example settled.
- **The third** read the changed story. It found that "overdue" was settled only by an example, that the log
  miscounted the removed examples, and two more tool faults.
- **The fourth** read only the story and the rules file. It found the contradiction in the rules file's test,
  and that four examples took "no fines" or "no reservation" for granted without saying so.

After the second, third and fourth readings I decided each change to the story; the assistant fixed the tool.

## What could not be done, and what cannot be checked from these files

**Not done**

- Questions the four rules leave open. The story lists them under "Not on this page": how a late day becomes a
  fine, the currency, whether a fine or a later reservation changes a renewal, an overdue book and borrowing, a
  reserved book and borrowing, a due date on a closed day, borrowing a returned book again at once. I chose to
  name them and not to answer them.
- Rule 3's refusals for a second renewal and for a reserved book have no example. They were removed on
  purpose, as repeats. A late return against a renewed due date is shown nowhere.
- `Then` lines use two styles: a state ("the member has 5 books on loan") and a decision ("the loan is
  allowed"). Example 1.2 never says the word "refused"; the reader infers it from "still has 4".
- Nothing after the fourth reading has been read by anyone but me and the assistant: the reworded test, the
  sentence under "Examples", the longer "Not on this page", the new sentence in rule 4.
- No person other than me has read the story. A business reader has not been asked whether the rules can be
  found and understood (criteria 1 and 7).

**Limits of the check**

- It checks form. It cannot tell whether an example only repeats its rule, whether a `Shows:` line is true,
  whether one `Then` line hides two outcomes, or whether an example's sums are right.
- A vague word that is not on the list of 48 passes. Any digit counts as a concrete value.
- It passed the earlier 9-example story in which readers then found three repeating examples.
- More limits are listed in the tool's page, `participant/skills/ba-gwt-examples/SKILL.md`.

**Not checkable from these files**

- That the by-hand counts were shown to me before the tool was run on each form of the story. That is my word.
- The earlier forms of the story, and the order in which examples were removed and added.
- What the readers did. Their reports are given in the assistant's words. All four are sessions of the same AI
  model as the assistant, and share its blind spots more than a person would.
- That the checks in the log are independent of the tool's author. The same assistant wrote the tool, the
  tests, the planted bugs and the script that writes the log.

**How the logs were made.** `example-check.txt` and `planted-bugs.txt` are written by the scripts in
`scripts/`. `tests.txt` was saved by hand under two typed command lines, with the run time replaced by "(time
not kept)". `independent-read.txt` was written by hand by the assistant. The README says how to make them again.

## Sensitive values

There are none. The story is invented and holds no name of a person, no address and no credential. The logs
show files by name without their folder, and carry no time of day. `logs/secret-scan.txt` is the scan of every
file handed in for this quest.

## Reflection

*At what point do examples start to replace the criteria rather than explain them?*

I think it happens at the moment an example answers a question the rule does not.

It happened to me three times in a story of four rules. The rule said "at most 5 books", and only an example
would have said what happens when a member asks for two too many. The rule said a loan lasts 21 days, and only
an example said that returning on the last day is on time. The rule said an overdue loan cannot be renewed, and
only an example said when a loan becomes overdue. Each time the example looked helpful, and each time the real
rule was sitting inside it where a business reader would not look for it.

The test I would use now is to cover the examples and ask whether I still know every rule. If taking an example
away loses something, that something belongs in the rule, in words, and the example goes back only to show it.

There is a second point, which I saw less of because the story is small: when there are so many examples that
people read them and skip the rules. Removing five examples from a story this size made the rules easier to
find. I can believe that forty scenarios would bury them.

What surprised me is how hard the opposite test is. Deciding that an example only repeats its rule took four
readers and two rewordings of my own test, and it is still a judgement. I have not tried this on a real story
with a real business owner, so I do not know yet where they would draw that line.
