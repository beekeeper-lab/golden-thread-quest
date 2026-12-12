# Proof: likely duplicate work across systems

Quest `context-cross-system-duplicates`, attempt `context-attempt-009`. Written by an AI assistant (Claude) at my
direction. "I" below is the participant. The five choices and the reflection are mine. The assistant wrote the
records, the tool, the tests and the hand answers, and the proof says "the assistant" for those. "By hand" always
means: worked out without the tool.

Every record used here is made up. No real system was read or contacted, and nothing was merged anywhere.

## What was built

A small tool, `participant/skills/context-cross-system-duplicates/dupes.py`. It reads a file of work records from
several systems, compares every pair of records from two different systems, and writes one report. For each pair it
says: likely duplicate, worth a look, or rejected, with the signals behind the answer and a confidence that is a
plain sum. It proposes. It has no code that merges, links, closes, changes or deletes a record.

| Required file | Where |
|---|---|
| The scoring rules | `participant/context/duplicates/scoring.md` |
| The made-up records | `participant/context/duplicates/records.md` |
| The report | `participant/context/duplicates/report.md` |
| The record of the run | `logs/duplicate-run.txt` in this folder |
| This proof | `PROOF.md` in this folder |

Beside them: `rules.json` (the numbers), the tuning set and its answers, the independent reader's own records and
the report on them, `logs/tests.txt` (67 tests), `logs/planted-bugs.txt` (57 planted, 57 noticed),
`logs/independent-read.txt` and `logs/secret-scan.txt`.

## The choices I made

1. **The confidence is points that add up.** Each matching signal adds fixed points, and three kinds of clear
   disagreement take points off. The report writes the sum out, as in `30 + 25 + 15 + 10 = 80`. I chose this over
   a formula because a person can redo it with a pencil.
2. **A title counts a little and never alone.** It is worth 10 of 100. A pair is proposed only if at least two
   signals other than the title matched, and one of them is a link or the description.
3. **A missed duplicate is worse than a false one**, because the tool only suggests and a person decides. So the
   threshold is low, with a "worth a look" band under "likely duplicate".
4. **Tune on one set, report on another.** The thresholds were first chosen on `tuning-records.md`. The report is
   made from `records.md`. The rules were then changed twice more, after each independent reading (below).
5. **Groups, and no learned weights.** Three or more records are shown as a group only when every pair among them
   was proposed. Learning the weights from confirmed pairs was left out: there are far too few pairs to learn
   from, and learned weights would no longer be numbers a person chose and can explain.

## The signals and the sum

| Signal | Adds | Takes off |
|---|---|---|
| link: both cite a same link, or one cites the other | 30 | nothing |
| description: share of distinctive words, over the shorter text | 25 at 0.60, 15 at 0.35 | 15 under 0.15 |
| component | 15 if the same | 10 if different |
| reporter | 10 if the same | nothing |
| dates of creation | 10 within 7 days | 5 over 60 days |
| title: share of distinctive words | 10 at 0.60 | nothing |

Proposed at 35 or more. Likely at 60 or more, and only if the descriptions matched: a pair carried by a link alone
is held at "worth a look". `scoring.md` gives every rule in full, with the list of common words that are not counted.

## How the threshold was tuned

**The first round.** The assistant wrote twelve made-up records (`tuning-records.md`) and wrote down what seven of
their pairs are (`tuning-answers.json`): two duplicates, one near duplicate, four that are not. The first weights
tried gave the right answer for all seven, so the weights were not moved. The tool's `tune` command then showed
what each threshold would have done (`tuning.md`, and section K of the run record):

| Proposed at | Duplicates found | Near duplicates found | Not duplicates, proposed |
|---|---|---|---|
| 30 | 2 of 2 | 1 of 1 | 2 |
| 35 | 2 of 2 | 1 of 1 | 0 |
| 40 to 50 | 2 of 2 | 1 of 1 | 0 |
| 55 | 1 of 2 | 0 of 1 | 0 |

Anything from 35 to 50 gave the same result. I first took 40.

**The second round, after the first reader.** The reader wrote 30 records of its own and found pairs the rules got
wrong (below). Because of them:

- The threshold went from 40 to 35. Two records with the same text, a day apart, with nothing else filled in,
  scored 25 + 10 = 35 and were rejected (`jira:M-1` and `trello:m-2`). Since a missed duplicate is the worse error
  for me, the threshold now sits at the least a pair with a strong description and one other signal can score.
- A pair whose descriptions share almost nothing could no longer be called likely. Two different tasks from one
  incident, with the same title, link, component, reporter and week, had been called a likely duplicate at 60.

**The third round, after the second reader.** That cap was too narrow. The second reader got "likely" for two
different tasks whose descriptions were too short to compare, and for two that shared a few words. The cap is now:
a pair is called likely only if its descriptions matched. And a link's part after a `#` is now kept. It had been
dropped, so two issues of one list (`.../issues#12` and `.../issues#99`) counted as one link.

The two false proposals in the tuning set score exactly 30, so any threshold from 31 to 50 does the same on it.
35 was not picked by the tuning set. It was picked by one pair of the first reader's.

**What lowering it cost** is not measured. On the first reader's 30 records the tool now proposes 13 pairs (section
I of the run record lists them). The reader's answer is recorded for 4 of those. The others include pairs a person
would likely turn down, such as a five-word "fix typo" record against a long one that contains those words.

**What the tuning does not show.** Seven answers is very little. The "likely" threshold of 60 was not tuned at all:
one duplicate in the tuning set scores 50, and is only "worth a look". The tuning set has no case of the same work
in different words, so its "2 of 2" says nothing about that kind of miss.

**The records of the report were not tuned on, but they were not unseen.** The same assistant wrote the tuning
records, the report's records, the answers and the tool. The answers in `answers.json` were written before the
tool was run on `records.md`, and that cannot be checked from the files. On those records the tool agrees with 8
of 9 answers (section G of the run record). The count of answers on them was 3 likely, 1 worth a look and 52
rejected before and after each change of the rules. The second reader worked the earlier rules out again and got
the same pairs. The files themselves show only the answers as they are now.

One thing a careful reader will see: the near duplicate in `records.md` scores exactly 40, which was the first
threshold. At 45 it would be lost (section K). The assistant did not adjust that pair to land there, and that too
cannot be checked from the files.

## The pair found hardest

**`jira:CAT-131` and `trello:card-90`.** One says product photos do not load and the picture area stays blank. The
other says new listings show an empty grey box where the thumbnail should be. A person reads these as the same
fault. The tool gives it 0 and rejects it: the two descriptions share no word, the two systems name the component
differently ("catalogue" and "storefront"), and there is no link. Only the dates match.

It is the hardest because no threshold fixes it. At a threshold of 20 it is still missed (section K). The tool
compares words as written, so the same work in different words, with no shared link, cannot be found by it. It
even loses points: 15 for descriptions that share nothing, 10 for the different component names. The pair was left
in the report's records as it was first written, not rewritten until the tool found it.

The second hardest is the opposite error. `trello:card-70` and `github:issue-151` are both titled "Export broken",
with the same component, the same reporter and one day apart, and they are different faults. The pair scores
15 + 10 + 10 + 10, less 15 for descriptions that share nothing: 30. It is rejected for two reasons: it is under
the threshold, and neither a link nor the description matched. The second is the reason the report gives, and it
is the one that matters. If the two descriptions were too short to compare, nothing would be taken off, the sum
would be 45, and only that rule would keep the pair out.

## The acceptance criteria

| # | Criterion | Met? | Where to look |
|---|---|---|---|
| 1 | At least three signals beyond title | Yes | Five: link, description, component, reporter, dates. `scoring.md`; run record check 17 |
| 2 | Each candidate pair lists matched signals and a confidence | Yes | `report.md` sections 3 and 4; run record check 8 |
| 3 | A same-title look-alike is not reported as a duplicate | Yes on these records. Not always: see below | `report.md` section 5; run record checks 20 to 25 |
| 4 | A true duplicate with different titles is found | Yes for one piece of work in three systems. One other is missed | Run record checks 13 to 15 and 26 |
| 5 | No record merged, changed or deleted | Yes | Run record checks 1 to 4 and 35 |
| 6 | Rejected pairs are listed with the reason | Yes | `report.md` section 5: 52 rows; run record checks 6, 7 and 9 |
| 7 | A reviewer can reproduce the confidence | Yes for proposed pairs. For rejected pairs only from the records | Run record checks 10 to 12 |

Notes on the criteria, by number:

- **Criterion 3.** Both look-alikes in `records.md` are rejected and marked "Same title, different substance". But
  the reader built a same-title pair the tool still calls likely: two bug reports for different pages that fill
  in the same form, so the form's words count as shared words (`github:issue-610` and `trello:card-610` in
  `reader-report.md`). That is not corrected. Two same-title records are also still proposed as "worth a look",
  not as likely, when they share a link and one other signal. A title alone has never carried a pair, in either
  reader's attacks or the assistant's tests.
- **Criterion 4.** `jira:PAY-311` and `github:issue-88` have titles with no word in common and are proposed at 80
  on link, description, component and dates. The pair above, `jira:CAT-131` and `trello:card-90`, is a true
  duplicate with different titles that is missed.
- **Criterion 5.** The run was made on a read-only copy of the records. Its checksum is the same before and after,
  and the only new file is the report. That shows the tool did not change a record. That it could not rests on
  reading the code: it opens one file for writing, the one `--out` names, and refuses if that is a file it reads.
- **Criterion 7.** For a proposed pair the report gives each signal, its points, the shared words or the days
  apart, and the sum. For a rejected pair it names the signals and gives the sum, and the shared words and days
  have to be worked out from the records. The first reader did 12 pairs by hand from the rules and the records
  before running the tool, and the second reader did 4 from `scoring.md` and `records.md`: all 16 came out as the
  tool has them. `scoring.md` now also says when a field is not used, which the second reader found missing.

## What the two independent readers found

Each was a further AI session, not a person, with its own copy of the files. `logs/independent-read.txt` gives
every finding and what was done about it. In short:

**The first reader** judged the pairs by hand before running the tool, then wrote 30 records of its own and
attacked.

- **Held.** Every sum by hand matched the tool. It could not make the tool write anywhere but `--out`, propose a
  pair on a title alone, print a confidence that was not the sum of its signals, or break the report's layout
  with text put in a record.
- **Corrected in the tool.** The second round of rule changes above. A missing records file ended in a crash, not
  a refusal. A record whose block was written slightly wrong was passed over in silence. The group search became
  very slow with many matching records. A share of 0.595 was shown as 0.60 beside "the some level". Fields that
  could not be used were not listed for rejected pairs. The "same title" mark was wrong in two cases.
- **Not corrected, and still wrong** (section I of the run record, 7 of the reader's 9 named pairs):
  - the same work in different words with no link is missed;
  - the same text in another alphabet is not compared at all;
  - the same component under two names in two systems takes points off, and that pair is missed;
  - the same title and the same text with nothing else filled in is rejected, because of my own rule that two
    signals besides the title are needed. The rejected list now marks such a pair for a person to look at;
  - two records filling in one form can be called likely;
  - two different tasks sharing a link, a component and a week are still proposed as "worth a look".

**The second reader** reviewed the finished hand-in as a strict reviewer. It ran everything again and got the saved
files, byte for byte. It said it would not pass the hand-in as it then stood.

- **Corrected in the tool.** The third round of rule changes above. An answers file with a broken identifier
  ended in a crash, and an identifier with a line ending in it could put a false line into the tool's output.
  Many matching records with several in each system made a report of over a gigabyte: at most 20 groups are now
  listed. Three more ways of opening a record's block were passed over in silence.
- **Corrected in words.** This proof said "I" for work the assistant did. It named a secret-scan file that was
  not yet there, and a second reading that was not yet written. The run record called the first reader's records
  unseen after the rules had been changed on them. Several checks in the run record said more than they tested.
  `scoring.md` did not say when a field is not used.
- **Not corrected.** Check 33 of the run record cannot tell which of two rules refused. The check called "second
  sum" is weaker than it sounds: see below.

The first reader's records were written to break the tool. They show where it breaks, not how often it would.
**Neither reader has seen the tool or these files as they are now.** After the second reading the assistant alone
ran the tests, the planted bugs and the run record again.

## What could not be done, and what cannot be checked from these files

- No real duplicates were available: the quest asks for made-up records only. How the weights would do on real
  work is not known.
- Stemming, synonyms or any other way to match different words was left out, so that the sum stays something a
  person can redo by hand.
- Duplicates inside one system are not looked for.
- The check the tool makes before it writes is its own count and its own sums done twice. The reader showed it
  catches a pair left out or a sum that is not its parts, and does not catch a wrong rule. The tests are what
  catch a wrong rule: all 57 planted bugs are noticed by them. Three are noticed only because a test stops with
  an error, not because a comparison fails. The planted bugs also showed that five of the assistant's first tests
  checked nothing, through a slip in a helper. That was corrected.
- The second sum in the run record (check 12) was written by the same assistant as the tool. It imports nothing
  from the tool, but it reads its list of common words from `scoring.md`, which the tool wrote. It catches a slip
  that changes a signal, a sum or an answer on these 13 records. The second reader planted the 51 bugs then
  listed and ran it: it failed for 6 of them. It is a check on this report, not on the tool.
- Not checkable from the files: that the answers were written before the tool ran; that the first weights were
  never moved; what the tool said before each change of the rules; that the two attempt folders are the same;
  this proof's account of what the readers said. The readers' own reports are not copied here.
- After each reader's corrections the tool was run again on everything. Every log in this folder is from the
  tool as it is now.

## Sensitive values

There are none. Every record, identifier, component, reporter ("user-07") and incident number is made up. The three
system names, jira, trello and github, are the names of real products, used only as labels for where a made-up
record is said to live. The first reader's records also name a real database and a real browser in passing. No
real project, person, account, address or credential is in any file of this hand-in, and no system was contacted.
The repository's secret scanner was run over the files, and its output is `logs/secret-scan.txt`.

## Reflection

*Which is worse in your setting, a missed duplicate or a false one, and how did that shape the threshold?*

A missed duplicate is worse for me. This tool only suggests. A false suggestion costs a person a minute: read the
two items, say no. A missed one means two people do the same work in two systems and nobody finds out until both
are done. So I put the threshold low, at 35, and added a "worth a look" band so that weaker pairs are still shown
without being called likely.

What I did not expect is how little the threshold could do about the misses. The pair the tool missed in my own
records scores 0. No threshold finds it, because the two records describe one fault in different words. The
independent reader found the same thing from the other side: its misses were about words, alphabets and component
names, not about where the line sits. Lowering the threshold from 40 to 35 rescued exactly one of them.

A false one is not free either. If the list fills up with pairs that are not duplicates, people stop reading it,
and then every duplicate is a missed one. That is why "likely" stays strict, why a title never carries a pair, and
why a pair is never called likely on a shared link when its descriptions do not match. I would tell anyone using
this report that an empty list does not mean there are no duplicates.
