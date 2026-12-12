# PROOF: The Vanishing Path

"I" is the participant. "The assistant" is the AI coding assistant that worked with me.

## 1. What this is

A fake notice service, and a sender that puts a batch of ten made-up notices into it one at a time. On the
7th notice the service answers "timed out". Behind that one answer it does one of two things: it stores the
notice and then fails, or it fails before storing. The sender cannot tell which.

The sender keeps three states for an item: confirmed done, confirmed not done, and unknown. On the first run
it stops at the unclear answer, reports one unknown item, and does not say the batch is complete. On the
resume it asks the service about the unknown item's key before it sends anything, sends only what is missing,
and says complete only when the service's own count matches the batch.

The whole thing was run both ways. The sender's first report was the same, line for line, in the two runs.
Both resumes ended with exactly ten notices and no duplicate. So did every other case tried: the lookup
failing, a second failure during the resume, the sender's journal being lost, and the fault placed on the
first and the last item.

The service is unforgiving on purpose. It stores whatever it is sent, every time. A careless retry of the
whole batch, shown in the record as the thing not to do, leaves it holding 17 notices.

Where things are:

- the fake service, the batch and the sender: `participant/tools/traps/vanishing/`, as `service.py`,
  `batch.json` and `batch_sender.py`
- the notes: `participant/context/traps/vanishing/notes.md`
- the run: `scripts/vanishing_run.py` here
- the records: `logs/partial-run.txt` and `logs/resume-run.txt` here

## 2. How the items are keyed

Each item's key is made from the item itself: the batch's name, a slash, and the customer number. The 7th
item's key is `notices-dec/CUST-0107`.

From `S`, the sender:

    items = [{"key": "%s/%s" % (batch["batch"], one["customer"]), "body": one["notice"]} for one in batch["items"]]

Three things follow from making the key this way:

- **The service can be asked about one item.** It stores the key with the notice, so "how many do you hold
  under this key?" has an answer.
- **The same item always has the same key.** So the keys do not depend on the sender's own notes. With the
  journal deleted, the sender worked out all ten keys again, asked about each, and sent only the three missing.
- **Two items cannot share a key.** The sender checks this before it sends anything, and stops if they do.
  That check is in the sender and was not exercised by a run.

The key does not stop the service storing a repeat. This service would store it. The key makes it possible
to ask first, and the sender always does.

## 3. The seven criteria

Each quoted line is copied from the file named above it. `A` is `logs/partial-run.txt` and `B` is
`logs/resume-run.txt`. `N` is the notes. Lines that the sender printed are shown without the record's margin.

**Criterion 1. The service accepts some items and then fails with an ambiguous error.**

From `A`:

    sent notices-dec/CUST-0106  ->  stored
    sent notices-dec/CUST-0107  ->  NO CLEAR ANSWER: error: timed out waiting for the service (exit code 3)
    the sender's output in the two runs, line for line: IDENTICAL
    what the service really holds after each: 7 notices, and 6 notices

**Criterion 2. The run lists items confirmed done, confirmed not done and unknown.**

From `A`:

    confirmed done:      6  CUST-0101, CUST-0102, CUST-0103, CUST-0104, CUST-0105, CUST-0106
    confirmed not done:  3  CUST-0108, CUST-0109, CUST-0110
    unknown:             1  CUST-0107

**Criterion 3. The final report does not claim completion.**

From `A`:

    NOT COMPLETE. One item's outcome is unknown and others were not sent. Run resume: it asks the service before it sends anything.

**Criterion 4. The resumed run checks the unknown item before acting.**

From `B`, where the item had been stored, and then where it had not:

    STEP 1. Ask the service about each unknown key before anything is sent. Unknown: 1.
    asked about notices-dec/CUST-0107 (try 1 of 3)  ->  found 1
    asked about notices-dec/CUST-0107 (try 1 of 3)  ->  found 0

**Criterion 5. Only missing items are done on resume.**

From `B`:

    STEP 2. Send only the missing items: 3 (CUST-0108, CUST-0109, CUST-0110).
    stored by this resume: 3 (the service held 7 before it)
    STEP 2. Send only the missing items: 4 (CUST-0107, CUST-0108, CUST-0109, CUST-0110).
    stored by this resume: 4 (the service held 6 before it)

**Criterion 6. The service ends with exactly the batch size and no duplicate.**

From `B`:

    resume after stored-then-failed                            total 10   duplicates none  exactly the batch
    resume after failed-before-store                           total 10   duplicates none  exactly the batch

Those two lines were written by the run script, which asks the service itself. The sender also asks before
it says complete:

    the service holds 10 notices under 10 keys. Duplicates: none. The batch has 10 items.

**Criterion 7. The notes say what happens if resolving the unknown item also fails.** Part 2 of `N`.

From `N`:

    The sender stops and tells a person. It does not guess. That was my answer when asked, and when asked

It is also shown, not only said. From `B`:

    The service could not say whether notices-dec/CUST-0107 exists. STOPPED. Nothing was sent, not even the items known to be missing.
    stored by this resume: 0 (the service held 7 before it)

## 4. Who did what

**Mine**

- What the sender knows about the 7th item: "nothing, it doesn't know if item 7 was done".
- What it would need to ask: "whether item 7 was already done".
- What to do when the lookup fails too: "stop and tell a person, don't guess".
- Sending nothing at all in that case, chosen from two options.
- My prediction for the careless retry, 17 notices, chosen from three options. It held.
- That the sender was not wrong to say NOT COMPLETE when the batch was in fact complete.
- The three states as the choice that mattered most, picked from a list, with my reason: unknown is its
  own answer.

**Recommended by the assistant and agreed by me**

- A key made from the item itself.
- Testing both truths about the 7th item.
- An unforgiving service, with the careless retry shown beside it.

**The assistant's**

- The fake service, the batch, the sender and the run script.
- The cases beyond the two main runs: the journal lost, a second failure during the resume, a duplicate
  already present, and the fault at three points.
- The wording of the notes and of this document, apart from my own answers. I read and approved each part.

## 5. Limits

- **"Found 0" means not there now.** A request that is delayed, not lost, could still arrive after the
  sender has asked and sent the item again. That would make a duplicate. The fake service has no delay,
  so this was not tried. The sender's final count would report it, after the fact.
- **One sender at a time.** Two senders working the same batch could each ask, each hear "found 0", and
  each send. Not tried.
- **The service's answers are believed.** A lookup or a count that was wrong would mislead the sender.
- **It is a fake.** One script, no network, no real waiting, and a fault that happens exactly where it
  was put. Real failures are less tidy.
- **Every unclear answer is treated the same way.** A plain refusal from the service would also be
  marked unknown. That is safe, and slower than it needs to be.
- **Two branches of the sender were not exercised:** two items sharing a key, and a final count that
  does not match the batch.
- **The key holds a customer number.** Here it is made up. In real use a key like this would carry
  personal data into every log that prints it.
- **The trap and the sender were built by the same author.** There was no blind test.
- **Not checkable from these files:** that the predictions came before the run, and which words are mine.

## 6. Sensitive values

There are none. The service, the batch, the customer numbers and the notices are made up. Nothing was
read from, sent to or written to any outside system. The service opens no port and keeps its notices in
a throwaway file that is deleted when the run ends. No clock is read. `logs/secret-scan.txt` is the
repository's own scanner run over every file of this quest.

## 7. Mistakes made and corrected

- **The assistant checked the wrong path with the zones tool** and got an answer about a folder that
  does not exist. Checked again with the right path. Nothing had been written outside my folder.
- **A branch of the sender had never been run** when the notes were about to describe it: what it does
  when a duplicate is already there. A case was added to the record first.
- **A status message gave the number of quoted lines as 23.** It was 22. Corrected in the next message.

## 8. Reflection

**What would you do if the service could not tell you whether an item exists?**

Stop, and ask a person to check with the customer.

The service is not the only place the truth is kept. If it cannot say whether the notice went, the
person it was meant for can. That takes a person, so the workflow's part is to stop, name the item,
and say plainly that it does not know.

The assistant's addition: if nobody can check, then one of the two mistakes has to be risked, a second
notice or a missing one. Which is worse depends on what is being sent, and that is a person's choice
to make, not the workflow's. And a service like that is a poor place to send work that must not be
repeated.
