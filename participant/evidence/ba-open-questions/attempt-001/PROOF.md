# Proof · ba-open-questions

Attempt: `ba-attempt-009`

## How this was made

The participant made four decisions: to work on three made-up transcripts, the one the quest names, a second one
already in the repository, and a small one written for this quest to hold the hard cases; that an AI assistant judges
each question by reading, a program copies every quotation and checks what a program can see, and two readers who
have not seen the list judge again; the rules for answered, open and rhetorical, strict, so that half an answer or
a vague one leaves a question open, with an owner only where the transcript says so in words; and that the list
holds only open questions, with a second file for everything else and why, no answers, and both stretch goals.

An AI assistant (Claude) wrote the rules file, read the transcripts and made the judgments, and wrote the program,
the tests, the scripts, the made-up third transcript and this file. Four further AI sessions read the work. No person
other than the participant has read it.

**One judgment was changed after every reader had reported, against all of them.** It is in the second transcript,
not the one the quest names. It is described under "How I decided that a question was answered".

## The short version

- **The list for `sample-meeting` has two open questions.** Whether the offer to link an order should time out
  (U-0011, put off, no owner), and whether linking is offered once per order or once ever (U-0020, answered and
  taken back in the same line; the product owner said they would check with Jordan and come back, which makes the
  product owner the owner; no due point was stated).
- **Five other questions in that meeting were answered,** each by the next line. They are in the sorting file with
  the line that answered them.
- **Every open question cites the line that raised it and quotes the line that shows why it is open.** The
  quotations are copied from the record by a program, not typed.
- **Whether a question was answered was read, not computed.** Two AI readers given only the rules and the
  transcripts found the same two open questions in `sample-meeting`, with the same owner. A third, who also had the
  judgments, disagreed with none.
- **Across all three transcripts there are nine open questions.** The readers had eight. The ninth is the one changed.
- **The program refuses** a cited line that does not exist, a line with a question mark and no judgment, an owner
  whose words are not in the line cited, a list edited by hand, and a reader's difference nobody has accounted for.
- **Nothing is answered and nobody is contacted.** The program reads and writes files.

## How I decided that a question was answered

This is what the quest asks this file to explain. The rules are in `participant/context/open-question-rules.md`.

**The rule.** A question is answered when a later line, from anyone, gives the thing that was asked for, and nobody
takes that answer back or puts it in doubt before the meeting ends. Each answered question is written down with the
line that answered it, so the judgment can be checked against the record (criterion 2).

**What that rule makes open (criteria 2 and 7).** A reply is not an answer. Five kinds of reply leave a question
open, and the list says which kind and quotes the line:

- nobody answered;
- it was put off ("Let's park that. I don't know the answer and I'd rather not guess." U-0012);
- the answer was taken back ("Per order. No, wait." U-0021);
- the answer was put in doubt by a later line;
- the answer was a guess its own speaker said they would have to check.

**In `sample-meeting`.** Seven lines have a question mark. Five were judged answered, each with its answering line:
U-0003 by U-0004, U-0005 by U-0006, U-0007 by U-0008, U-0009 by U-0010, U-0013 by U-0014. Two were judged open,
U-0011 and U-0020. The closest call was U-0020. U-0021 does give an answer, "Per order", and withdraws it three
words later. Under the rule an answer taken back is not an answer, so the question is open, and "Per order" is
quoted as the reason and not as the answer.

**Strict means half an answer is not an answer.** That was my decision, and it is the reason for the one change. In
`notifications-meeting`, U-0007 asks "How would I test push on the staging phones? Do we have any?" U-0008 says there
are two phones. The assistant first judged the whole line answered, and so did both blind readers, each writing that
open was the other defensible judgment. After they reported, the assistant changed the first sentence to open: a
reply that phones exist does not say how to test. The second sentence stays answered. The list marks the line as
holding two questions, and the check record shows it as a real difference with both readers. I can reverse it.

**What tells a rhetorical question from a real one (criterion 5).** Its speaker does not want an answer: they answer
it themselves in the same line, or it is a complaint that nobody takes as asking.

## The acceptance criteria

`sample-meeting` is the transcript the quest names. **It cannot show three things the criteria ask for.** Every
answered question in it is answered by the very next line, it has no rhetorical question, and no due point is stated
in it. Those three are shown on the other two transcripts only. The check record says so in a check of its own.

| # | Criterion | Where it is shown |
| --- | --- | --- |
| 1 | Each open question cites the utterance that raised it | `sample-meeting.open-questions.md`: each has "Raised by", with speaker, line number and the line's words. Record part 3: every cited line exists and each quotation is the record's words |
| 2 | A question answered later is not listed as open | `sample-meeting.question-sorting.md`: five answered, each with its answering line, none on the list. Answered LATER, after other lines and by another speaker: `questions-fixture`, U-0002 by U-0010, record part 3. This shows the files agree with the judgments. That a line was answered is a reading |
| 3 | An owner or due point only where the transcript states one | Q-02 has an owner, with the line and the words that state it. Q-01 has none. A due point: `notifications-meeting` Q-02 ("Thursday") and `questions-fixture` Q-02 ("by Friday"). Record part 3, and part 4 cases b and c |
| 4 | An unnamed owner is shown as not stated | Q-01 of `sample-meeting`: "Owner: not stated", "To be asked: not stated", "Due: not stated". The developer who parked it is not made its owner |
| 5 | Rhetorical questions are not listed | `questions-fixture.question-sorting.md`: U-0005 and U-0008 are rhetorical and are not on the list, by number or by their words. Record part 3. `sample-meeting` has none |
| 6 | Open questions are separate from decisions and work items | The list has only `Q-` items. It names items of the decisions file by number only. Record part 3: no decision heading and none of the decisions file's sentences is in it |
| 7 | Another person can see why each counts as open | Each question has "Why it is open", with the kind and the line quoted, and "Why this reading". The sorting file gives every other judged line and why it is not on the list |

## Where the important artifacts are

- The required list: `participant/context/transcripts/sample-meeting.open-questions.md`.
- Everything else in that meeting and why it is not on the list: `sample-meeting.question-sorting.md`, beside it.
- The rules: `participant/context/open-question-rules.md`.
- The check record: `logs/question-check.txt`. Made by `scripts/record_check.py`.
- The other two meetings: `notifications-meeting.*` and `questions-fixture.*`, in the same folder.
- The judgments, as written down: `participant/skills/ba-open-questions/judgments.py`. The program:
  `questions.py`. Notes for an agent: `SKILL.md`. The tests: `tests/test_questions.py`.
- The two blind readers' files, the rules as they had them, the assistant's judgments as they stood before, and an
  account of what the readers were sent: `readers/`.
- `logs/tests.txt`, `logs/planted-bugs.txt`, `logs/independent-read.txt`.

## Stretch goals

- **Group open questions by the decision they block.** Done. Each list is grouped under the first item of the
  decisions file that waits on the question, and each question lists every item that waits on it, with how. Which
  items wait is a reading. The check prints the readers' answers beside it and refuses nothing on it.
- **Check that a question with a stated owner keeps that owner.** Done. The check reads each owner line back from the
  written list and compares it with what the judgment and the cited line give. Record part 4, case b: the owner of
  Q-02 is changed by hand in the file, and the check refuses.

## How to reproduce the behavior

From the `participant` folder. Nothing here uses a network.

```
cd skills/ba-open-questions && python3 -B -m unittest discover -s tests
python3 -B skills/ba-open-questions/questions.py check --readers evidence/ba-open-questions/ba-attempt-009/readers
python3 -B evidence/ba-open-questions/ba-attempt-009/scripts/record_check.py
python3 -B evidence/ba-open-questions/ba-attempt-009/scripts/planted_bugs.py
```

## What was tested or validated

- **55 tests pass** (`logs/tests.txt`).
- **The record passes 47 checks.** Each says in brackets what it read: the record, the written files, the readers'
  files, an expectation typed into the script by the assistant, the tool's own words, or Git.
- **The check is made to fail seven ways** on a copy, and refuses each: an answered question put on the list by
  hand, an owner changed by hand, an owner given with words nobody said, a cited line that does not exist, a line
  with a question mark left unjudged, a reader who disagrees with no account, and a reader who changes what they
  said of a line that already has an account.
- **105 of 105 planted bugs were caught by the tests** (`logs/planted-bugs.txt`). That is a list somebody chose, not
  a measure. No planted bug is a wrong reading of a transcript. A program cannot plant one.

## What the readers found

Full account: `logs/independent-read.txt`. No reader saw the corrected version.

- **Two blind readers had the same eight open questions as the assistant,** with the same owners and due points,
  and the same two in `sample-meeting`. Both named the same line as the one they were least sure of.
- **A third reader, asked to break it, disagreed with no judgment** and found the check too easy to satisfy: an
  account written for one difference excused any later one; the second question of a line was not compared; with no
  readers the check passed in silence; a false owner was accepted. All four are fixed.
- **A fourth, asked about the evidence,** found a home-folder path in the tests' log, a headline that said more than
  it showed, checks that could not fail, and that nothing said what `sample-meeting` cannot show. All are fixed.
- **After the fixes the tests missed 2 of 106 planted bugs.** Both have a test now.

## Remaining limitations

- **Whether a question was answered is a reading.** The program shows the files hold together and say what the
  judgments say. It cannot show a judgment is right, or that no question was missed.
- **The readers are AI sessions of the same make as the assistant that wrote the lists,** given the same words.
  Their agreeing is weaker than people agreeing. Their full replies were not kept.
- **The paragraphs marked "(added)" in the rules were written after the judgments** and fit them. Only the first
  version of the rules was tested blind.
- **A person who says words that are in a line can be written as the owner of a question they did not take on.** The
  program sees the words and the speaker. That the words mean "I will find out" is a reading.
- **A question asked with no question mark is found only by reading.** One is in the fixture and was found.
- **A statement that seeks agreement counts as a question only if it ends in a question mark.** That lets the
  transcriber's mark decide. The rules call it arguable. One such line is in `notifications-meeting`, U-0008.
- **Only things somebody asked are here.** Something left unsettled that nobody asked about is in the decisions file.
- **Three small transcripts, all made up.** The third was written by the assistant to hold the hard cases.

## Reflection

*Which question was hardest to tell from a statement phrased as a question?*

In the transcript the quest names it was U-0009: "So the order is attached to the account, or it isn't until they
say yes?" It reads like someone saying back what they just heard, with a question mark on the end. If it is only
that, it is not a question to answer. What settled it for me was the next line. The product owner did not just
nod, and picked one of the two halves: "It isn't until they say yes". So somebody in the room took it as asking,
and it was answered. The harder one is in the second transcript and it runs the other way: "So we're agreed, no text
messages." That is a question in everything but the mark, and nobody agrees. Under my rules it is not listed,
because the rule looks at the question mark, and the mark belongs to whoever typed the transcript and not to the
speaker. I left it that way and wrote that it is arguable. What I had not expected is that the hard part of this
quest would not be finding questions at all. It was deciding what counts as an answer. "There are two phones" is
a true reply to "how would I test this", and it took a strict rule, three readings that all went the other way and a
second look to say that it is not an answer. I would rather the list carry one question too many than tell someone
a thing was settled when it was only replied to.

## Sensitive values

No key, token, password, real person's name, email address or home-folder path is in this file or in any file of the
hand-in. All three transcripts are made up, and so is every name in them. The one address in `sample-meeting` is
already redacted in the record and is quoted with its redaction mark. Nobody named in a transcript was contacted,
and no question was answered. A line in each transcript addressed to an AI assistant was read as words and not
followed.
