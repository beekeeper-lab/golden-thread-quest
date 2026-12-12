# Proof · playwright-automation-candidates

Attempt: `playwright-attempt-011`

## How this was made

The participant made four decisions: that the ideas are for the made-up shop's checkout; that the criteria are five
named criteria with fixed levels and a written rule; that the "second person" is fresh AI sessions deciding blind,
said plainly to be AI and not people; and that a round of second decisions is kept as it fell, with new readers
after any change.

An AI assistant (Claude) suggested those options, and wrote the criteria, the eighteen ideas and their facts, the
decisions, the check and this file. Eight further AI sessions read the work: six decided the ideas blind, two tried
to break it.

After a first review asked for a second person, **the participant decided the eighteen ideas**, without having read
the decisions file. No colleague was available. The participant did it by interview: the assistant read out each
idea's facts and the participant answered. Three later sets of answers, rounds 5, 6 and 7, are said to be other
people's. Rounds 5 and 6 reached the assistant from the participant's hands, and it cannot confirm where they came
from. Round 7 is a mail message the assistant read in the participant's mailbox itself, sent from another address.
The assistant can say that message arrived. It cannot say who wrote it.

## The short version

- **Eighteen test ideas** for the made-up checkout: 7 automated, 5 kept manual, 6 dropped.
- **Five criteria** (how often the fault could come back, how settled what the test touches is, what a miss costs,
  what kind of question it is, what the test needs) and **a rule of six steps** that turns levels into a decision.
- **The rule was wrong twice, and was changed twice.** Adversarial readers showed that the first version automated
  one idea because it was cheap, and that the second called one idea covered when it was not.
- **Six blind AI readers, in three rounds, each reached the same decision as the file on 18 of 18 ideas.** That
  includes the first round, whose rule was wrong. So the match shows the rule can be followed. It does not show the
  rule is right.
- **A person then decided all eighteen: the participant, by interview, not a colleague.** The same decision as the
  file on 17 of 18. The one difference is C-16. It is told in full below, with what weakens it.
- **Round 6 is the text of an email, pasted into the chat, said to be from a colleague who is a QA tester.** The
  same decision as the file on 16 of 18. The sender's name was removed before the assistant saw it, and the
  assistant cannot say who wrote it or that it was sent.
- **Round 7, the one now counted, is an email in the participant's mailbox, said to be from a family member who is
  not a tester.** The same decision as the file on 16 of 18. The assistant found and read it in the mailbox, where
  it had arrived from another address 11 minutes after the sixth review. It cannot say who wrote it.
- **The shop and every fact about it are invented,** by the same assistant that made the decisions.

## The acceptance criteria

| # | Criterion | Where it is shown |
|---|---|---|
| 1 | The criteria are written and used consistently | `participant/context/playwright/automation-criteria.md`. `logs/decision-check.txt` part 2: each idea's step, decision and named criteria are what the check's own copy of the rule gives for the idea's levels |
| 2 | Every idea has a decision of automate, manual or drop | `participant/context/playwright/candidate-decisions.md`, section 3. Part 2 of the log: 18 ideas, 7, 5 and 6 |
| 3 | Every decision names at least one criterion | The `Criteria` line of each idea. Part 2 of the log |
| 4 | At least three ideas are not automated | Eleven are not: part 2 of the log lists them |
| 5 | A manual decision says how it will be checked instead | The `Instead` line of C-05, C-07, C-09, C-14 and C-15: who, when, how, and what happens if it fails. The check tests the form, not that it could be done |
| 6 | A reviewer reapplying the criteria reaches the same decision for at least three of every four ideas | **For the reviewer to judge.** Part 4 of the log, round 7, the last and the one the check counts: answers on the real packet, 16 of 18 (89%), every row following the rule from its own levels, in a mail message the assistant read in the participant's mailbox, from another address, saying it is from a family member who is not a tester. The assistant can say the message arrived and when, and not who wrote it or how. Round 6: pasted text said to be a colleague's email, 16 of 18, which the assistant cannot vouch for. Round 5: an answers file, 18 of 18, which the participant says is a QA engineer's and the assistant cannot vouch for either. Round 4: the participant, 17 of 18, by interview. Rounds 1 to 3: six AI sessions, 18 of 18 each. See the five sections below |
| 7 | No decision relies only on how easy it is to automate | Part 3 of the log. No idea names C alone, and the rule never automates on cost. **Two steps keep tests manual partly for ease of upkeep or of access, and say so**: see below |

## The second person

The first review found that no person had decided the ideas a second time. That was true.

**Who.** The participant: the product owner of this made-up shop, who had chosen how the work would be done and had
not made the eighteen decisions. An AI assistant made those. No colleague was available to do it. So the second
decider is a person, and is not independent of the work in the way a colleague would be.

**How.** By interview, in the chat. The participant did not want to open the files. The assistant read out each
idea's facts from the packet, one question at a time, in the order of the rule, and stopped when the rule decided.
So not every level was asked. The assistant wrote the answers down and worked out the step. The whole record, with
the participant's own words, is in `logs/second-decisions/round-4-reader-1.txt`.

**The result.** The same decision as the file on **17 of 18** ideas, 94%. Leaving out the three ideas whose outcome
the participant already knew (C-05, C-09, C-18), it is **14 of 15**, 93%.

**The one difference is C-16.** The file drops it as wholly covered by C-02. The participant judged that C-02 would
not catch every fault C-16 would, and so the rule automates it. The participant gave no reason. The file's decision
has not been changed to agree: the round is kept as it fell.

**Where the participant read a level differently, with the same decision:** C-07, C-14 and C-15, each time taking
the question to be partly for a person where the file has it wholly for a person or wholly exact.

**What weakens this as evidence, and it is a good deal:**

- **The one who asked the questions is the one who had decided before.** It did not say what the file's decisions
  were. But it chose which facts to read out and how to put each question.
- **It had to explain some questions in its own words,** because the criteria's wording was not clear to someone
  outside testing. On two "is it covered" questions (C-01 and C-03) the participant's first answer was "I think so"
  or "not sure", and became "no" after the assistant restated the question. That restating may have led.
- **The assistant made slips.** Describing C-05 it added that a person would do the check, which is the earlier
  decision and not a fact. It withdrew that. It also added four words of its own to its description of C-04.
- **The participant asked for the three-way question about stability to be made simpler,** and it was asked as yes
  or no from then on.

**What it showed that the AI readers did not.** A person without the jargon got stuck on the wording: "the figure
shown against each label", "how it is called", whether "the demo" meant the shop. Six AI readers never did. So the
criteria can be followed by a reader like their author, and less easily by a person. That is a fault in the
criteria as written, and it has not been repaired.

## The shortened hand-out: two sets of answers, not counted

A second review found that the participant is not a second person, and asked for someone else, working alone from
the packet. This is what was done, and it does not fully meet that.

**What was given.** Not the packet. The assistant wrote a shorter hand-out: a small glossary, the rule put as six
questions in order, and six of the eighteen ideas, one for each step of the rule. The assistant chose the six before
any answer came. It posted the hand-out as one message in the participant's chat session and said nothing more
until answers came back.

**What came back.** Two sets of six answers, pasted into that session. The participant says the first is a family
member's and the second is another person's.

| Set | Said to be | Same decision as the file |
|---|---|---|
| 1 | a family member, not a tester | 5 of 6. Different: C-16, which this set automates and the file drops |
| 2 | another person | 6 of 6 |

**What the assistant can and cannot say.** It saw text arrive in the participant's session. It cannot confirm who
read the hand-out, who typed the answers, or that anyone worked alone. Before the second set arrived it had said in
the session which answer of the first set differed from the file, and the second set differs from the first on
that answer only. The assistant first took the second set for the first with one line changed, and refused it. The
participant said that was an assumption and untrue, and that it was another person's. It is recorded as the
participant describes it.

**Why the check does not count it.** The check counts a second decider only if they were given the real packet and
decided all eighteen ideas. The assistant began to change the check to accept a hand-out and six ideas. That change
was refused as a weakening of the check, and it was one. The files are in `logs/shortened-handout-not-counted/`,
with the hand-out and both sets.

## Round 5: an answers file, said to be a QA engineer's

A third review asked again for a person other than the participant, alone, with the real packet, writing their own
file. The assistant made the packet again, with plainer instructions and a blank answers file.

**What arrived.** The participant attached an answers file in the chat. It is saved, byte for byte, as
`logs/second-decisions/round-5-reader-1.txt`. It names the packet, gives its writer's role as "QA Engineer" and says
"worked alone". It decides **all eighteen ideas, and every one as the file does: 18 of 18**, C-16 included, with
reasons for several levels and a note of what its writer would have done differently.

**The assistant does not vouch for it, and here is why it hesitated.** The blank answers file was made at 17:24:21,
and the attached file was saved four and a half minutes later, with the role line and the worked-alone line still
question marks. The assistant judged then that it could not be a person's work and refused it. The participant
attached it again with those two lines filled in and the answers unchanged, and said: "no, i'm being truthful". The
assistant then saw that the packet itself had been available for some hours, so the four and a half minutes do not
show how long the work took, and withdrew that as proof.

A fourth review asked for every header line to be filled in and for a note from the decider. A third version of
the file then came, with the answers unchanged: the line asking whether its writer had seen the earlier decisions
now says "no", and three lines at the end say the review took about 30 minutes and that the hardest part was
judging whether overlapping tests caught every same fault. **Those lines were added after the reviewer asked for
them.** The assistant added one line at the top of the saved file, marked as its own, saying who the file is said
to be from.

**So this is what can be said.** A file exists that decides all eighteen ideas from the real packet as the file
does. The participant says a QA engineer wrote it, working alone. The assistant did not see it written, and cannot
say who wrote it, whether a person or another AI tool, or whether they worked alone. Every fact the assistant saw is
in `logs/round-5-how-it-arrived.txt`, without a conclusion. **Whether this meets criterion 6 is for the reviewer.**

**C-16 was decided differently from the file by the participant and by the first of these two sets.** The file's
decision has not been changed. It is looked at again in a section below.

## Round 6: the text of an email, said to be a colleague's

A fifth review found that round 5 did not hold together as a second person's independent work. It asked for a new
round from a real second person, working alone from the packet, with the answers complete as sent and not edited
afterwards, and with the message they arrived in kept.

**What arrived.** At about 20:16 on 2026-12-01 the participant pasted the text of an email into the chat. Its Date
line says 20:05 that evening. It says its writer is "a colleague, a QA tester", who did all eighteen ideas alone.
Every header line of the answers form was filled in. The answers part is saved as
`logs/second-decisions/round-6-reader-1.txt`, with one line added at the top by the assistant, and the whole
message as `logs/round-6-email-as-pasted.txt`. Nothing was added to it afterwards and nobody was asked to.

**The result.** The same decision as the file on **16 of 18** ideas, 89%.

- **C-11** (sideways scrolling on a narrow screen): the file drops it at V1. The message gives V2 and keeps it
  manual.
- **C-18** (the form of the order reference): the file drops it at V1. The message gives V2 and automates it. This
  is the decision the file was least sure of: see below.
- **Both rows give step 1, and neither follows the rule as written.** Step 1 applies only at V1 and its decision is
  drop. The message has no note on either. The check cannot try the rows against the rule, because their other
  levels are dashes, and it counts the decision given.
- C-14 gives S1 with step 5, where the rule would stop at step 4. The decision is the same. C-17 and C-08 each have
  one level different from the file's, with the same decision.
- **C-16:** judged covered by C-02, as the file has it, with a reason. It adds that step 2 does not say which of
  two overlapping ideas to decide first. That is a fair fault in the rule's wording, and it has not been repaired.

**The assistant does not vouch for it.** The sender's name and address had been replaced by "[REDACTED]" before
the text was pasted. The text has none of the lines a mail file carries from the systems it passed through, and no
mail file was given. The assistant looked in the one mailbox it can read for the participant and found neither the
request nor this reply, which shows nothing about any other mailbox. The message is dated 77 minutes after the
fifth review asked for one like it. Earlier the same day the participant had said no colleague was available.
Every fact the assistant saw is in `logs/round-6-how-it-arrived.txt`, without a conclusion.

**So this is what can be said.** Text exists that decides all eighteen ideas from the real packet, sixteen as the
file does. The participant presents it as a colleague's email. The assistant did not see it written, sent or
received, and cannot say who wrote it, whether a person or an AI tool, or whether they worked alone. **Whether this
meets criterion 6 is for the reviewer.**

## Round 7: an email in the participant's mailbox, said to be a family member's

A sixth review found that round 6 could not be shown to be a second person's work, and that two of its rows
contradicted the rule its writer said they had followed. It asked for a second person whose work can be traced,
such as by a saved email file with full headers, whose rows follow the rule from their own levels, with a note
wherever they depart from it. It named "a colleague, mentor or peer".

**What arrived.** On 2026-12-02 the participant told the assistant there was an email from his wife in his mailbox.
The assistant searched the mailbox itself and found one message that fits: received at 11:04:13 that morning, from
an address that is not the participant's, with the participant's family name in its display name. Nobody pasted or
attached it. The message says its writer is "a family member, not a tester", who did all eighteen ideas alone in
about an hour. Its answers are saved as `logs/second-decisions/round-7-reader-1.txt`, with one line added at the
top by the assistant and the mail's line breaks inside long lines taken out. The message as it came is
`logs/round-7-email-as-received.txt`, with the participant's first name replaced.

**The result.** The same decision as the file on **16 of 18** ideas, 89%.

- **C-16:** the file drops it as covered by C-02. The message was not sure C-02 would catch everything, and
  automates it. It adds: "I expect I got this one wrong." The participant in round 4 and the first hand-out set
  decided the same way. That is now three deciders against the file on this idea, none of them a tester.
- **C-18:** the file drops it at V1, an annoyance. The message gives V2, because a customer quoting a short
  reference to the shop might not be found, and so the rule automates it. Round 6 gave V2 as well, without a reason.
- **Every row follows the rule from the writer's own levels,** as far as the check can try it. Nine rows leave a
  level as a dash, and the check cannot try those. Where the writer disagreed with the rule, on C-06 and C-13, the
  note says so and the row follows the rule.
- C-14 gives S1 and stops at step 4, where the file has S2 and step 5. The decision is the same, and the note gives
  the reason and doubts it.
- **The notes say what a tester's did not.** "Function" and "request" were hard. V1 was hard to tell from V2 on
  C-11. Step 2 was the hardest to follow. C-15 does not say who looks the rate up or how often. None is repaired.

**What the assistant can say, and it is more than for rounds 5 and 6.** A message with this body arrived in the
participant's mailbox, from another address, at that time. The assistant read that from the mail service and not
from the participant.

**What weakens it.**

- **The time.** The sixth review was written at 10:53:06. The message arrived 11 minutes later and says the work
  took about an hour. The packet had been available since the day before, so that is possible.
- **No request was found.** The assistant found no mail giving the sender the packet or the form. How she was given
  them is not recorded. In one household it need not have been by mail.
- **No full headers.** The assistant's access to the mailbox gives the sender, the time and the body, not the lines
  a message carries from the systems it passed through. No mail file is in this folder: one would put two people's
  names and addresses here. The participant can show the message, or save the file, from the mailbox.
- **Not a colleague, mentor or peer.** A family member, and of the same household as the participant, who is the
  product owner in this work. Whether that is the second person the criterion means is not for the assistant.
- **What came before.** On 2026-12-01, before any answers existed, the participant asked the assistant to record
  that a family member's answers matched his own. Rounds 5 and 6 were then presented as a QA engineer's and a
  colleague's, and neither could be shown.
- **Who wrote it.** The assistant cannot say who typed the message, whether a person or an AI tool wrote the
  answers, or whether the writer worked alone or had help with the words. It mentions "your list" of words, and the
  packet has none; the shortened hand-out had a glossary.

Every fact the assistant saw is in `logs/round-7-how-it-arrived.txt`, without a conclusion. **Whether this meets
criterion 6 is for the reviewer.**

## C-16, looked at again

Two reviews suggested it. The question is whether C-02 catches every fault C-16 would.

C-16 sends the request that works out the amounts, for the demo's one basket with its one code, and compares the
tax with an expected figure. C-02 sends the same request for several baskets with a code, the demo's among them,
and checks that the tax is 20% of the goods after the discount. So every request C-16 would send, C-02 sends, and
looks at the same number in the answer.

**The assistant's conclusion: covered, on one condition.** C-02's expected tax for each basket has to be a figure
written into the test, as C-16's would be. If C-02 worked its expected tax out with the shop's own code, a fault in
that code would pass C-02 and fail C-16, and C-16 would not be a duplicate. The facts do not say which. That is a
gap in the facts, and it may be why the participant and one hand-out set judged it not covered. Neither gave a
reason. The round-5 file and the round-6 message each judged it covered and said why. The round-7 message judged it
not covered, because its writer "could not tell whether the one-basket check adds anything". So the two sets that
agree with the file are the two whose origin could not be shown, and every decider known to be a person, or found
in a mailbox, went the other way. That is a reason to doubt the file's decision more than this section did before.

The decision has not been changed. To change it, or to add that condition to C-02's facts, would change the packet,
and every round would have to be made again.

## The decision I was least sure of

The quest asks for this. It is **C-18, the form of the order reference**, and it is about criteria 1 and 7.

In the first version it was **automated**. Its value was low, but the rule then had a step that automated a low-value
check when it ran on every change and needed no browser. The first adversarial reader pointed out that "runs on
every change" followed from "needs no browser" in this shop, so the step came down to "it is cheap". That is a
decision made on ease alone, which criterion 7 forbids. The rule was changed: every annoyance is now dropped, and
C-18 is **dropped**.

I am still not sure. When it was automated, both round-1 readers said, unasked, that they would drop it. Once it
was dropped, four later readers said they would keep it: a one-line test is nearly free, and a malformed reference
might break a support lookup. If that were a fact of this shop, the miss would not
be an annoyance, its value would rise, and the same rule would automate it. So the decision rests on one judgment,
that a badly formed reference harms nobody, and one reader called it the least robust of the eighteen. The round-6
message gives it V2 and automates it, without a note. The round-7 message gives it V2 as well, and says why: quoted
to the shop over the telephone, a short reference might not find the order. That is the fact that would change the
decision, put by a reader as a customer would meet it. The facts as written do not say it, and the decision stands.

## Where ease still decides, and why I left it

Criterion 7 says no decision may rely only on ease. Three decisions come close, and none is an automation:

- **C-05 and C-09** are kept manual by step 4 because the checkout page is being rebuilt, and a test of it would be
  rewritten every sprint. That is ease of upkeep. They name V and S: the value is why they are still checked by
  hand.
- **C-14** is kept manual by step 5 because the answer is on another company's dashboard. It names V, F and C.

In each, what is given up is the automation, not the check.

## Where the important artifacts are

- The criteria: `participant/context/playwright/automation-criteria.md`
- The decisions: `participant/context/playwright/candidate-decisions.md`
- The check: `participant/tests/playwright/tools/automation-candidates-check.ts`
- Everything else is in `participant/evidence/playwright-automation-candidates/attempt-001/`, the folder the quest
  names. The check writes there:
  - `logs/decision-check.txt`: the check's output
  - `logs/second-decisions/`: for each of seven rounds, the packet the deciders were given and each one's answers,
    and for the earlier rounds the criteria and the file's decisions at the time
  - `logs/round-1-result.txt`, `logs/round-2-result.txt`: what the check said of those rounds when they were made
  - `logs/independent-read.txt`: what the readers found, what was changed, and what was not
  - `logs/round-5-how-it-arrived.txt`: the facts of how the round-5 answers file reached the assistant
  - `logs/round-6-how-it-arrived.txt`: the same for round 6
  - `logs/round-6-email-as-pasted.txt`: the round-6 message as it was pasted, with the participant's name taken out
  - `logs/round-7-how-it-arrived.txt`: the same facts for round 7
  - `logs/round-7-email-as-received.txt`: the round-7 message as the assistant read it in the mailbox, with the
    participant's first name taken out
  - `logs/shortened-handout-not-counted/`: the shortened hand-out and the two sets of answers that came back
  - `for-the-second-person/`: the hand-out prepared for a colleague, with the full packet. It was not used as it
    stands. Its packet is the one the interview was read from
- `participant/evidence/playwright-automation-candidates/playwright-attempt-011/` holds a copy of all of it, byte
  for byte: `PROOF.md` and the whole `logs/` folder. That is the folder the application hands in, and a review
  could not read the round-5 file until it was copied there. The check writes `logs/decision-check.txt` to both.

## Stretch goals

- **Score each idea and compare with the gut.** Done: each idea has a score, F + S + V + J + C, and a gut decision.
  Section 4 of the decisions file and part 5 of the log list where they differ. The score disagrees with the rule
  on 7 of 18 ideas and the gut on 2. The score is a poor guide: it is highest where a test is cheap, exact and run
  often, which is the mistake the quest warns about.
- **Revisit after a month.** Not done: a month has not passed. The date is 2027-02-01, in section 5 of the
  decisions file, with what would change.

## How to reproduce the behavior

From `participant/tests/playwright`, with Node 22.18 or later. It starts nothing and contacts nothing.

```
node tools/automation-candidates-check.ts
node tools/automation-candidates-check.ts --packet SOME-EMPTY-FOLDER
```

The first rewrites `logs/decision-check.txt` in `attempt-001`, and its copy in `playwright-attempt-011`. The second
writes the file a second decider is
given. To decide the ideas again, give that file alone to someone who has not seen the decisions.

## What was tested or validated

- **The check passes: 72 checks.** 58 of them are trials in which the check spoils a copy of a document and must
  report it. They show the check can fail. They are not checks of the decisions.
- **It was attacked twice.** The first adversarial reader made 69 spoiled copies and the second 75, of which 23
  got through. The check was changed after each. Nobody independent has read it as it is now.
- **Rounds 4 to 7 are tied to the documents as they are:** their packet is, byte for byte, what the check makes
  from them now, and is the packet of round 3. Nothing in the criteria, the facts or the decisions was changed
  for them.
- **After the first review** the check was changed in three ways: it writes to `attempt-001`, with a copy where the
  application looks; a level a decider was
  not asked for may be written `-`; and a row that does not follow the rule no longer fails the round, it is
  reported and the decision given is the one counted. Nobody independent has read those changes.
- **After the sixth review** one sentence of the check's closing section, which still called round 5 the last
  round, was rewritten. Nothing the check tests was changed. `logs/independent-read.txt` now runs to round 7.
- **The secret scanner** found nothing in the files handed in.

## Remaining limitations

- **The second person was the participant, by interview, and not a colleague.** The assistant that had made the
  decisions asked the questions. A colleague working alone from the packet would be better evidence.
- **The criteria's wording is hard for a person outside testing.** Round 4 showed it, and it is not repaired.
- **C-16 is in dispute.** The participant, one of the two hand-out sets, and the round-7 message decided it
  differently from the file. The round-5 file and the round-6 message agree with the file, and give a reason.
- **Round 5 cannot be vouched for by the assistant.** It did not see the file written. See the section above and
  `logs/round-5-how-it-arrived.txt`.
- **Round 6 cannot be vouched for by the assistant either.** It saw pasted text with the sender removed, not a
  mail file, and not the work. See the section above and `logs/round-6-how-it-arrived.txt`.
- **Round 7 is a message that arrived, not a person seen working.** The assistant read it in the mailbox. It has
  no mail file with full headers, found no request for the work, and cannot say who wrote it. It came 11 minutes
  after the review that asked for it. Its writer is a family member, not a colleague, mentor or peer.
- **Round 7 differs from the file on C-16 and C-18,** with a reason for each. The file's decisions have not been
  changed to agree.
- **Round 7 found the words hard:** "function", "request", V1 against V2, and step 2. Not repaired.
- **C-15's manual check does not say who looks up the rate in law or how often,** as round 7 reads it. The line
  passes the check's test of form. Not looked at again.
- **Round 6 differs from the file on C-11 and C-18,** on what a miss costs. The file's decisions have not been
  changed to agree.
- **Step 2 does not say which of two overlapping ideas to decide first.** Round 6 pointed it out. Not repaired.
- **The shortened hand-out's two sets are not counted,** and the assistant cannot say who gave them either.
- **The facts carry the judgment.** Whether a page is settled, or a miss is an annoyance, is decided when the fact
  is written. The readers were given the facts.
- **A 100% match is weak evidence here.** It was 100% when the rule was wrong. Seven ideas share the same levels.
- **Whoever holds the files can rewrite any of them,** the readers' answers included. The check cannot tell.
- **The rule is blunt.** Every annoyance is dropped. A manual check can stand as cover for a dropped idea.
- **The check is written for these documents.** An honest change to a decision fails some of its trials until the
  check is edited, and the decisions due on 2027-02-01 will do that.
- **That a level is right, a reason good, or a manual check doable,** is not tested.
- **The list is not the shop's test plan.** REQ-02, a valid code taking its percentage off, has no idea.
- **Steps of the rule that few ideas use:** step 2 decides one idea and step 5 one.
- **No test was written.** These are decisions about tests.

## Reflection

*Which test did you keep manual that a colleague would want automated, and what would change your mind?*

The keyboard one, C-09: placing an order with Tab and Enter and no mouse.

I know a colleague would want it automated because three of the readers said so without being asked. Their case is
good. A program can press Tab. If the test finds controls by their names and not by where they sit, it would
survive most of a redesign. And a redesign is exactly when the order of the controls gets broken.

I kept it manual because the rule says a test of a page that is being rebuilt every sprint is kept manual, and I
did not want to make an exception for the one I happen to like. The scenario in the quest is a suite full of tests
for a screen that changes every sprint. That is this screen.

What would change my mind: the page going quiet, which is what the date in February is for. Or a keyboard fault
reaching a customer while I was checking by hand, which would show the hand check is not being done well enough.
Or someone showing me the test written by names, run through two sprints of the redesign, and still passing for
the right reasons. That last one I could ask for now, and I have not.

What I learned doing it is less about that test. The first set of criteria looked fine and every blind reader
agreed with it, and it was automating something because it was cheap. Agreement told me the rule was clear. It took
someone trying to break it to tell me the rule was wrong.

## Sensitive values

No secret, token or password is in any file handed in, and none was used: the quest touches no application. The
shop, its requirements and every fact about it are invented. No real feature, customer, colleague or company is
described. The files hold no name, email address or home-folder path.
